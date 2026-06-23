#!/usr/bin/env python3
"""Generate a SOC UVM testbench skeleton from an xlsx agent definition."""

from __future__ import annotations

import argparse
import posixpath
import re
import shutil
import sys
import textwrap
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET


NS_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NS_REL_PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"

SUPPORTED_VIP = {"AXI", "AHB", "APB"}
VIP_PACKAGES = {
    "AXI": ("svt_axi.uvm.pkg", "svt_axi_uvm_pkg"),
    "AHB": ("svt_ahb.uvm.pkg", "svt_ahb_uvm_pkg"),
    "APB": ("svt_apb.uvm.pkg", "svt_apb_uvm_pkg"),
}

VIP_INTERFACE_TYPES = {
    "AXI": "svt_axi_if",
    "AHB": "svt_ahb_if",
    "APB": "svt_apb_if",
}
VIP_CLOCK_RESET = {
    "AXI": ("aclk", "aresetn"),
    "AHB": ("hclk", "hresetn"),
    "APB": ("pclk", "presetn"),
}
VIP_SIGNAL_NAMES = {
    "APB": ("psel", "penable", "pwrite", "paddr", "pwdata", "pready", "prdata", "pslverr"),
    "AHB": ("hsel", "haddr", "hwrite", "htrans", "hsize", "hburst", "hwdata", "hrdata", "hready", "hreadyout", "hresp"),
    "AXI": (
        "awvalid", "awready", "awaddr", "awlen", "awsize", "awburst",
        "wvalid", "wready", "wdata", "wstrb", "wlast",
        "bvalid", "bready", "bresp",
        "arvalid", "arready", "araddr", "arlen", "arsize", "arburst",
        "rvalid", "rready", "rdata", "rresp", "rlast",
    ),
}
REQUIRED_AGENT_COLUMNS = {
    "AGENT_NAME",
    "NUMBER",
    "AGENT_TYPE",
    "PROTOCAL_TYPE",
    "REG_TYPE",
    "TO_RM",
    "TOSB",
}


@dataclass
class Signal:
    direction: str
    name: str
    width: str = "1"


@dataclass
class Agent:
    name: str
    number: int
    agent_type: str
    protocol: str
    reg_type: bool
    to_rm: bool
    to_sb: bool
    use_vip: bool
    signals: List[Signal] = field(default_factory=list)


@dataclass
class DutInfo:
    module: str
    source_name: str


def die(message: str) -> None:
    print(f"gentb: error: {message}", file=sys.stderr)
    raise SystemExit(1)


def sanitize_id(value: str, fallback: str = "item") -> str:
    value = re.sub(r"\W+", "_", value.strip())
    value = value.strip("_").lower()
    if not value:
        value = fallback
    if value[0].isdigit():
        value = f"{fallback}_{value}"
    return value


def parse_bool(value: object) -> bool:
    text = str(value).strip().lower()
    return text in {"1", "y", "yes", "true", "on", "enable", "enabled", "是", "需要"}


def parse_count(value: object) -> int:
    text = str(value).strip()
    if not text:
        return 1
    try:
        count = int(float(text))
    except ValueError:
        die(f"NUMBER must be an integer, got {text!r}")
    if count < 1:
        die(f"NUMBER must be greater than 0, got {count}")
    return count


def strip_xml_ns(tag: str) -> str:
    return tag.split("}", 1)[-1]


def cell_column(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha())
    col = 0
    for ch in letters:
        col = col * 26 + ord(ch.upper()) - ord("A") + 1
    return col - 1


def read_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    try:
        raw = zf.read("xl/sharedStrings.xml")
    except KeyError:
        return []

    root = ET.fromstring(raw)
    strings: List[str] = []
    for si in root.findall(f"{NS_MAIN}si"):
        parts = []
        for node in si.iter():
            if strip_xml_ns(node.tag) == "t" and node.text is not None:
                parts.append(node.text)
        strings.append("".join(parts))
    return strings


def read_workbook_sheets(zf: zipfile.ZipFile) -> List[Tuple[str, str]]:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))

    rel_map: Dict[str, str] = {}
    for rel in rels.findall(f"{NS_REL_PKG}Relationship"):
        rid = rel.attrib.get("Id", "")
        target = rel.attrib.get("Target", "").lstrip("/")
        if target:
            if not target.startswith("xl/"):
                target = posixpath.join("xl", target)
            rel_map[rid] = posixpath.normpath(target)

    sheets = []
    for sheet in workbook.findall(f".//{NS_MAIN}sheet"):
        name = sheet.attrib.get("name", "")
        rid = sheet.attrib.get(f"{NS_REL}id", "")
        if name and rid in rel_map:
            sheets.append((name, rel_map[rid]))
    return sheets


def read_sheet_rows(
    zf: zipfile.ZipFile, sheet_path: str, shared_strings: Sequence[str]
) -> List[List[str]]:
    root = ET.fromstring(zf.read(sheet_path))
    rows: List[List[str]] = []

    for row in root.findall(f".//{NS_MAIN}row"):
        values: Dict[int, str] = {}
        max_col = -1
        for cell in row.findall(f"{NS_MAIN}c"):
            ref = cell.attrib.get("r", "")
            col = cell_column(ref) if ref else max_col + 1
            max_col = max(max_col, col)
            typ = cell.attrib.get("t", "")

            text = ""
            if typ == "inlineStr":
                parts = []
                inline = cell.find(f"{NS_MAIN}is")
                if inline is not None:
                    for node in inline.iter():
                        if strip_xml_ns(node.tag) == "t" and node.text is not None:
                            parts.append(node.text)
                text = "".join(parts)
            else:
                value = cell.find(f"{NS_MAIN}v")
                if value is not None and value.text is not None:
                    text = value.text
                    if typ == "s":
                        idx = int(text)
                        text = shared_strings[idx] if idx < len(shared_strings) else ""

            values[col] = text.strip()

        if max_col >= 0:
            rows.append([values.get(i, "") for i in range(max_col + 1)])
    return rows


def read_xlsx(path: Path) -> Dict[str, List[List[str]]]:
    if not path.exists():
        die(f"xlsx file does not exist: {path}")
    if path.suffix.lower() != ".xlsx":
        die(f"input file must be .xlsx: {path}")

    try:
        with zipfile.ZipFile(path) as zf:
            shared = read_shared_strings(zf)
            return {
                name: read_sheet_rows(zf, sheet_path, shared)
                for name, sheet_path in read_workbook_sheets(zf)
            }
    except zipfile.BadZipFile:
        die(f"not a valid xlsx file: {path}")
    except KeyError as exc:
        die(f"xlsx is missing required workbook data: {exc}")


def row_dicts(rows: List[List[str]], sheet_name: str) -> List[Dict[str, str]]:
    if not rows:
        die(f"sheet {sheet_name!r} is empty")

    headers = [cell.strip().upper().lstrip("\ufeff") for cell in rows[0]]
    records = []
    for row in rows[1:]:
        if not any(cell.strip() for cell in row):
            continue
        record = {header: row[idx].strip() if idx < len(row) else "" for idx, header in enumerate(headers)}
        records.append(record)
    return records


def vip_protocols(agents: Sequence[Agent]) -> List[str]:
    seen = []
    for agent in agents:
        if agent.use_vip and agent.protocol in VIP_PACKAGES and agent.protocol not in seen:
            seen.append(agent.protocol)
    return seen


def parse_agents(sheets: Dict[str, List[List[str]]]) -> List[Agent]:
    sheet_lookup = {name.lower(): name for name in sheets}
    define_name = sheet_lookup.get("agent_define")
    if not define_name:
        die("xlsx must contain a sheet named agent_define")

    rows = sheets[define_name]
    headers = {cell.strip().upper().lstrip("\ufeff") for cell in rows[0]} if rows else set()
    if "PROTOCOL_TYPE" in headers and "PROTOCAL_TYPE" not in headers:
        headers.add("PROTOCAL_TYPE")
    missing = REQUIRED_AGENT_COLUMNS - headers
    if missing:
        die(f"agent_define is missing columns: {', '.join(sorted(missing))}")

    agents: List[Agent] = []
    for idx, record in enumerate(row_dicts(rows, define_name), start=2):
        if "PROTOCAL_TYPE" not in record and "PROTOCOL_TYPE" in record:
            record["PROTOCAL_TYPE"] = record["PROTOCOL_TYPE"]

        raw_name = record.get("AGENT_NAME", "")
        if not raw_name:
            die(f"agent_define row {idx}: AGENT_NAME is empty")
        name = sanitize_id(raw_name, "agent")
        protocol = record.get("PROTOCAL_TYPE", "").strip().upper()
        agent_type = record.get("AGENT_TYPE", "master").strip().lower() or "master"
        if agent_type not in {"master", "slave"}:
            die(f"agent_define row {idx}: AGENT_TYPE must be master or slave")

        use_vip = protocol in SUPPORTED_VIP
        signals: List[Signal] = []
        if not use_vip:
            sig_sheet = sheet_lookup.get(raw_name.lower()) or sheet_lookup.get(name.lower())
            if not sig_sheet:
                die(
                    f"agent {raw_name!r} uses non-VIP protocol {protocol!r}; "
                    "a sheet named AGENT_NAME is required"
                )
            sig_rows = row_dicts(sheets[sig_sheet], sig_sheet)
            for sig_idx, sig_record in enumerate(sig_rows, start=2):
                sig_name = sig_record.get("NAME", "").strip()
                if not sig_name:
                    die(f"sheet {sig_sheet!r} row {sig_idx}: NAME is empty")
                direction = sig_record.get("INOUT", "input").strip().lower() or "input"
                if direction not in {"input", "output", "inout"}:
                    die(f"sheet {sig_sheet!r} row {sig_idx}: INOUT must be input/output/inout")
                signals.append(Signal(direction, sanitize_id(sig_name, "sig"), sig_record.get("WIDTH", "1")))

        agents.append(
            Agent(
                name=name,
                number=parse_count(record.get("NUMBER", "1")),
                agent_type=agent_type,
                protocol=protocol or "CUSTOM",
                reg_type=parse_bool(record.get("REG_TYPE", "")),
                to_rm=parse_bool(record.get("TO_RM", "")),
                to_sb=parse_bool(record.get("TOSB", "")),
                use_vip=use_vip,
                signals=signals,
            )
        )

    if not agents:
        die("agent_define does not contain any agent rows")
    return agents


def sv_width(width: str) -> str:
    text = str(width).strip()
    if not text or text == "1":
        return ""
    if text.startswith("[") and text.endswith("]"):
        return text
    if re.fullmatch(r"\d+", text):
        value = int(text)
        return "" if value <= 1 else f"[{value - 1}:0]"
    return f"[{text}-1:0]"


def remove_sv_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    return text



def parse_dut(path: Path) -> DutInfo:
    text = remove_sv_comments(path.read_text(encoding="utf-8", errors="ignore"))
    match = re.search(r"\bmodule\s+([A-Za-z_]\w*)\b", text)
    if not match:
        die(f"cannot find a module declaration in DUT file: {path}")
    return DutInfo(module=match.group(1), source_name=path.name)

def indent(text: str, spaces: int = 2) -> str:
    prefix = " " * spaces
    return "\n".join(prefix + line if line else "" for line in text.splitlines())


def format_sv(text: str) -> str:
    source = textwrap.dedent(text).lstrip("\n")
    output = []
    level = 0
    paren_levels = 0

    close_prefixes = (
        "endclass", "endfunction", "endtask", "endmodule", "endinterface",
        "endpackage", "endcase", "join", "`endif", "end",
    )
    block_prefixes = ("class ", "module ", "interface ", "package ", "function ", "task ")

    for raw in source.splitlines():
        line = raw.strip()
        if not line:
            output.append("")
            continue

        if line == ");" and paren_levels:
            level = max(0, level - 1)
            paren_levels -= 1
        elif line.startswith(close_prefixes):
            level = max(0, level - 1)

        output.append("    " * level + line)

        opens_block = (
            line.startswith(block_prefixes)
            or line.endswith(" begin")
            or line.startswith("case ")
            or line.startswith("case(")
            or line.startswith("`ifdef")
        )
        if opens_block:
            level += 1

        if line.endswith("(") and not line.startswith(("module ", "interface ")):
            level += 1
            paren_levels += 1

    return "\n".join(output).rstrip() + "\n"


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = format_sv(text) if path.suffix.lower() == ".sv" else textwrap.dedent(text).lstrip("\n")
    path.write_text(content, encoding="utf-8")


def interface_type(agent: Agent) -> str:
    return f"{agent.name}_if"


def interface_instances(agents: Sequence[Agent]) -> Iterable[Tuple[Agent, int, str]]:
    for agent in agents:
        if agent.use_vip:
            continue
        for idx in range(agent.number):
            yield agent, idx, f"{agent.name}_{idx}_vif"


def vip_instances(agents: Sequence[Agent]) -> Iterable[Tuple[Agent, int, str]]:
    for agent in agents:
        if not agent.use_vip:
            continue
        for idx in range(agent.number):
            yield agent, idx, f"{agent.name}_{idx}"


def render_interface(agent: Agent) -> str:
    lines = [
        f"interface {interface_type(agent)} (",
        "  input logic clk,",
        "  input logic rst_n",
        ");",
        f"  // protocol={agent.protocol} type={agent.agent_type} use_vip={int(agent.use_vip)}",
    ]
    for sig in agent.signals:
        width = sv_width(sig.width)
        spacer = " " if width else ""
        lines.append(f"  logic {width}{spacer}{sig.name};")
    lines.append("endinterface")
    return "\n".join(lines) + "\n"


def render_clk_rst_if() -> str:
    return """
    interface clk_rst_if;
      logic clk;
      logic rst_n;

      initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
      end

      task automatic apply_reset(int unsigned cycles = 5);
        rst_n = 1'b0;
        repeat (cycles) @(posedge clk);
        rst_n = 1'b1;
        repeat (2) @(posedge clk);
      endtask
    endinterface
    """


def render_cfg(agents: Sequence[Agent]) -> str:
    vif_fields = []
    for agent, idx, inst in interface_instances(agents):
        vif_fields.append(f"  virtual {interface_type(agent)} {inst};")

    return f"""
    class autotb_cfg extends uvm_object;
      `uvm_object_utils(autotb_cfg)

      virtual clk_rst_if clk_rst_vif;
    {chr(10).join(vif_fields)}

      bit has_refmodel = {int(any(agent.to_rm for agent in agents))};
      bit has_scoreboard = {int(any(agent.to_sb for agent in agents))};

      function new(string name = "autotb_cfg");
        super.new(name);
      endfunction
    endclass
    """


def render_refmodel() -> str:
    return """
    class autotb_refmodel extends uvm_component;
      `uvm_component_utils(autotb_refmodel)

      function new(string name = "autotb_refmodel", uvm_component parent = null);
        super.new(name, parent);
      endfunction
    endclass
    """


def render_scoreboard() -> str:
    return """
    class autotb_scoreboard extends uvm_component;
      `uvm_component_utils(autotb_scoreboard)

      function new(string name = "autotb_scoreboard", uvm_component parent = null);
        super.new(name, parent);
      endfunction
    endclass
    """


def render_svt_vip_env(agents: Sequence[Agent]) -> str:
    decls = []
    builds = []
    for agent, idx, inst in vip_instances(agents):
        proto = agent.protocol.lower()
        vif_type = VIP_INTERFACE_TYPES[agent.protocol]
        vif_name = f"{inst}_vif"
        cfg_name = f"{inst}_cfg"
        env_name = f"{inst}_env"
        decls.extend(
            [
                f"virtual {vif_type} {vif_name};",
                f"svt_{proto}_system_configuration {cfg_name};",
                f"svt_{proto}_system_env {env_name};",
            ]
        )
        builds.extend(
            [
                f'if (!uvm_config_db#(virtual {vif_type})::get(this, "", "{vif_name}", {vif_name})) begin',
                f'    `uvm_fatal("NOVIPVIF", "{vif_name} was not received from tb_top")',
                "end",
                f'uvm_config_db#(virtual {vif_type})::set(this, "{env_name}*", "vif", {vif_name});',
                f'{cfg_name} = svt_{proto}_system_configuration::type_id::create("{cfg_name}");',
                f'uvm_config_db#(svt_{proto}_system_configuration)::set(this, "{env_name}", "cfg", {cfg_name});',
                f'{env_name} = svt_{proto}_system_env::type_id::create("{env_name}", this);',
            ]
        )

    return f"""
    class autotb_svt_vip_env extends uvm_env;
        `uvm_component_utils(autotb_svt_vip_env)

        {chr(10).join(decls)}

        function new(string name = "autotb_svt_vip_env", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            {chr(10).join(builds)}
        endfunction
    endclass
    """


def render_env(agents: Sequence[Agent]) -> str:
    info_lines = []
    for agent in agents:
        info_lines.append(
            f'    `uvm_info("AGENT", "{agent.name}: number={agent.number} '
            f'type={agent.agent_type} protocol={agent.protocol} '
            f'use_vip={int(agent.use_vip)} reg_type={int(agent.reg_type)} '
            f'to_rm={int(agent.to_rm)} to_sb={int(agent.to_sb)}", UVM_LOW)'
        )

    vip_decl = "  autotb_svt_vip_env svt_vip_env;" if vip_protocols(agents) else ""
    vip_build = '    svt_vip_env = autotb_svt_vip_env::type_id::create("svt_vip_env", this);' if vip_protocols(agents) else ""
    return f"""
    class autotb_env extends uvm_env;
      `uvm_component_utils(autotb_env)

      autotb_cfg cfg;
      autotb_refmodel refmodel;
      autotb_scoreboard scoreboard;
    {vip_decl}

      function new(string name = "autotb_env", uvm_component parent = null);
        super.new(name, parent);
      endfunction

      function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        if (!uvm_config_db#(autotb_cfg)::get(this, "", "cfg", cfg)) begin
          `uvm_fatal("NOCFG", "autotb_cfg is not configured")
        end
    {chr(10).join(info_lines)}
        if (cfg.has_refmodel) begin
          refmodel = autotb_refmodel::type_id::create("refmodel", this);
        end
        if (cfg.has_scoreboard) begin
          scoreboard = autotb_scoreboard::type_id::create("scoreboard", this);
        end
    {vip_build}
      endfunction
    endclass
    """


def render_tests(agents: Sequence[Agent]) -> Tuple[str, str]:
    get_lines = [
        '    if (!uvm_config_db#(virtual clk_rst_if)::get(this, "", "clk_rst_vif", cfg.clk_rst_vif)) begin',
        '      `uvm_fatal("NOVIF", "Clock/reset virtual interface is not configured")',
        "    end",
    ]
    for agent, idx, inst in interface_instances(agents):
        if_type = interface_type(agent)
        get_lines.extend(
            [
                f'    if (!uvm_config_db#(virtual {if_type})::get(this, "", "{inst}", cfg.{inst})) begin',
                f'      `uvm_warning("NOVIF", "{inst} virtual interface is not configured")',
                "    end",
            ]
        )

    base_test = f"""
    class autotb_base_test extends uvm_test;
      `uvm_component_utils(autotb_base_test)

      autotb_cfg cfg;
      autotb_env env;

      function new(string name = "autotb_base_test", uvm_component parent = null);
        super.new(name, parent);
      endfunction

      function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        cfg = autotb_cfg::type_id::create("cfg");
    {chr(10).join(get_lines)}
        uvm_config_db#(autotb_cfg)::set(this, "env", "cfg", cfg);
        env = autotb_env::type_id::create("env", this);
      endfunction
    endclass
    """

    smoke_test = """
    class autotb_smoke_test extends autotb_base_test;
      `uvm_component_utils(autotb_smoke_test)

      function new(string name = "autotb_smoke_test", uvm_component parent = null);
        super.new(name, parent);
      endfunction

      task run_phase(uvm_phase phase);
        phase.raise_objection(this);
        cfg.clk_rst_vif.apply_reset();
        repeat (20) @(posedge cfg.clk_rst_vif.clk);
        phase.drop_objection(this);
      endtask
    endclass
    """
    return base_test, smoke_test


def render_pkg(agents: Sequence[Agent]) -> str:
    vip_imports = []
    for protocol in vip_protocols(agents):
        _pkg_file, pkg_name = VIP_PACKAGES[protocol]
        vip_imports.append(f"  import {pkg_name}::*;")

    return """
    package autotb_pkg;
      import uvm_pkg::*;
    """ + ("\n".join(vip_imports) + "\n" if vip_imports else "") + """
      `include "uvm_macros.svh"

      `include "autotb_cfg.sv"
      `include "autotb_refmodel.sv"
      `include "autotb_scoreboard.sv"
""" + ('      `include "autotb_svt_vip_env.sv"\n' if vip_protocols(agents) else "") + """
      `include "autotb_env.sv"
      `include "autotb_base_test.sv"
      `include "autotb_smoke_test.sv"
    endpackage
    """


def dut_connections(agents: Sequence[Agent]) -> List[Tuple[str, str]]:
    candidates: List[Tuple[str, str, str]] = [
        ("clk", "clk_rst_vif.clk", "clk_rst"),
        ("rst_n", "clk_rst_vif.rst_n", "clk_rst"),
    ]

    for agent, _idx, inst in interface_instances(agents):
        for signal in agent.signals:
            prefix = inst[:-4] if inst.endswith("_vif") else inst
            candidates.append((signal.name, f"{inst}.{signal.name}", prefix))

    for agent, _idx, inst in vip_instances(agents):
        vif_name = f"{inst}_vif"
        clock_name, reset_name = VIP_CLOCK_RESET[agent.protocol]
        for signal_name in (clock_name, reset_name, *VIP_SIGNAL_NAMES[agent.protocol]):
            candidates.append((signal_name, f"{vif_name}.{signal_name}", inst))

    name_counts: Dict[str, int] = {}
    for name, _expr, _prefix in candidates:
        name_counts[name.lower()] = name_counts.get(name.lower(), 0) + 1

    connections = []
    for name, expr, prefix in candidates:
        port_name = name if name_counts[name.lower()] == 1 else f"{prefix}_{name}"
        connections.append((port_name, expr))
    return connections

def render_tb_top(agents: Sequence[Agent], dut: Optional[DutInfo]) -> str:
    interface_lines = ["clk_rst_if clk_rst_vif();"]
    set_lines = [
        'uvm_config_db#(virtual clk_rst_if)::set(null, "uvm_test_top", "clk_rst_vif", clk_rst_vif);'
    ]

    for agent, _idx, inst in interface_instances(agents):
        if_type = interface_type(agent)
        interface_lines.append(f"{if_type} {inst}(.clk(clk_rst_vif.clk), .rst_n(clk_rst_vif.rst_n));")
        set_lines.append(
            f'uvm_config_db#(virtual {if_type})::set(null, "uvm_test_top", "{inst}", {inst});'
        )

    for agent, _idx, inst in vip_instances(agents):
        vif_type = VIP_INTERFACE_TYPES[agent.protocol]
        vif_name = f"{inst}_vif"
        clock_name, reset_name = VIP_CLOCK_RESET[agent.protocol]
        interface_lines.extend(
            [
                f"{vif_type} {vif_name}();",
                f"assign {vif_name}.{clock_name} = clk_rst_vif.clk;",
                f"assign {vif_name}.{reset_name} = clk_rst_vif.rst_n;",
            ]
        )
        set_lines.extend(
            [
                f'uvm_config_db#(virtual {vif_type})::set(null, "uvm_test_top.env.svt_vip_env", "{vif_name}", {vif_name});',
                f'uvm_config_db#(virtual {vif_type})::set(null, "uvm_test_top.env.svt_vip_env.{inst}_env*", "vif", {vif_name});',
            ]
        )

    dut_lines: List[str] = []
    if dut:
        conns = [f".{port_name}({expr})" for port_name, expr in dut_connections(agents)]
        joined = ",\n".join(conns)
        dut_lines = [f"{dut.module} u_{dut.module} (", joined, ");"]

    return f"""
    `timescale 1ns/1ps

    module tb_top;
        import uvm_pkg::*;
        import autotb_pkg::*;

        {chr(10).join(interface_lines)}

        {chr(10).join(dut_lines)}

        initial begin
            {chr(10).join(set_lines)}
            run_test();
        end

        `ifdef FSDB_ON
        initial begin
            string fsdbfile;
            if (!$value$plusargs("fsdbfile=%s", fsdbfile)) begin
                fsdbfile = "../output/wave/autotb.fsdb";
            end
            $fsdbDumpfile(fsdbfile);
            $fsdbDumpvars(0, tb_top);
            $fsdbDumpMDA();
        end
        `endif
    endmodule
    """


def render_makefile(agents: Sequence[Agent]) -> str:
    protocols = vip_protocols(agents)
    has_vip = bool(protocols)
    vip_pkg_paths = " ".join(f"$(AMBA_SVT_INC)/{VIP_PACKAGES[protocol][0]}" for protocol in protocols)
    vip_compile_inputs = "$(VIP_PKGS) " if has_vip else ""
    vip_verdi_inputs = "+incdir+$(AMBA_SVT_INC) $(VIP_PKGS) " if has_vip else ""

    svt_variables = ""
    svt_options = ""
    if has_vip:
        svt_variables = f"""DESIGNWARE_HOME ?=
VIP_BASE ?= $(DESIGNWARE_HOME)/vip/svt
AMBA_SVT_VER ?= V-2023.09
COMMON_SVT_VER ?= U-2023.03
AMBA_SVT_ROOT ?= $(VIP_BASE)/amba_svt/$(AMBA_SVT_VER)
COMMON_SVT_ROOT ?= $(VIP_BASE)/common/$(COMMON_SVT_VER)
AMBA_SVT_INC ?= $(AMBA_SVT_ROOT)/sverilog/include
AMBA_SVT_VCS_SRC ?= $(AMBA_SVT_ROOT)/sverilog/src/vcs
COMMON_SVT_INC ?= $(COMMON_SVT_ROOT)/sverilog/include
COMMON_SVT_VCS_SRC ?= $(COMMON_SVT_ROOT)/sverilog/src/vcs
VIP_PKGS := {vip_pkg_paths}
"""
        svt_options = """VLOGAN_TB_OPTS += +incdir+$(VIP_BASE)
VLOGAN_TB_OPTS += +incdir+$(AMBA_SVT_INC) +incdir+$(AMBA_SVT_VCS_SRC)
VLOGAN_TB_OPTS += +incdir+$(COMMON_SVT_INC) +incdir+$(COMMON_SVT_VCS_SRC)
VLOGAN_TB_OPTS += +define+DEGISNWARE_INCDIR=$(DESIGNWARE_HOME)
VLOGAN_TB_OPTS += +define+DESIGNWARE_INCDIR=$(DESIGNWARE_HOME)
"""

    return f"""SHELL := /bin/bash

PROJ_ROOT := $(abspath ..)
SYNOPSYS_SIM_SETUP := $(CURDIR)/synopsys_sim.setup
export SYNOPSYS_SIM_SETUP
TOP ?= tb_top
TEST ?= autotb_smoke_test
seed ?= 1
cov ?= off
xprop ?= off
fsdb ?= off

OUTPUT_DIR := $(PROJ_ROOT)/output
CSRC_DIR := $(OUTPUT_DIR)/csrc
LOG_DIR := $(OUTPUT_DIR)/log
COV_DIR := $(OUTPUT_DIR)/cov/cov.vdb
WAVE_DIR := $(OUTPUT_DIR)/wave
PARTCOMP_DIR := $(CSRC_DIR)/partitionlib
SIMV := $(CSRC_DIR)/simv

RTL_FLIST := $(CURDIR)/filelist/rtl.f
TB_FLIST := $(CURDIR)/filelist/tb.f
VHDL_FLIST := $(CURDIR)/filelist/vhdl.f
VHDL_ARGS ?= -f $(VHDL_FLIST)
RTL_ARGS ?= -f $(RTL_FLIST)
TB_ARGS ?= -f $(TB_FLIST)

VHDL_WORK_DIR := $(CURDIR)/work
RTL_WORK_DIR := $(CURDIR)/rtl_work
TB_WORK_DIR := $(CURDIR)/tb_work

VHDLAN ?= vhdlan
VLOGAN ?= vlogan
VCS ?= vcs
VERDI ?= verdi
VHDLAN_EXTRA ?=
VLOGAN_EXTRA ?=
VCS_EXTRA ?=
VCS_HOME ?=
UVM_HOME ?= $(VCS_HOME)/etc/uvm-1.2
UVM_DPI_SRC ?= $(UVM_HOME)/src/dpi/uvm_dpi.cc
NOVAS_HOME ?=
{svt_variables}FSDB_PLI ?= $(if $(NOVAS_HOME),-P $(NOVAS_HOME)/share/PLI/VCS/LINUX64/novas.tab $(NOVAS_HOME)/share/PLI/VCS/LINUX64/pli.a,)

VHDLAN_OPTS := -full64 -work WORK $(VHDLAN_EXTRA)

VLOGAN_BASE := -full64 -sverilog -timescale=1ns/1ps +v2k +lint=TFIPC-L
VLOGAN_RTL_OPTS := $(VLOGAN_BASE) -work RTLLIB $(VLOGAN_EXTRA)
VLOGAN_TB_OPTS := $(VLOGAN_BASE) -ntb_opts uvm-1.2 -work TBLIB
VLOGAN_TB_OPTS += $(VLOGAN_EXTRA)
VLOGAN_TB_OPTS += +define+UVM_PACKER_MAX_BYTES=1500000
VLOGAN_TB_OPTS += +define+uvm_packer_max_bytes=1500000
{svt_options}
VCS_ELAB_OPTS := -full64 -debug_access+all -kdb
VCS_ELAB_OPTS += TBLIB.$(TOP) -liblist TBLIB+RTLLIB+WORK
VCS_ELAB_OPTS += $(UVM_DPI_SRC) -CFLAGS -DVCS
VCS_ELAB_OPTS += -Mdir=$(CSRC_DIR) -Mupdate -partcomp -partcomp_dir=$(PARTCOMP_DIR)
VCS_ELAB_OPTS += -o $(SIMV) $(VCS_EXTRA)

ifeq ($(cov),on)
VCS_ELAB_OPTS += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
RUN_OPTS += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
endif

ifeq ($(xprop),on)
VCS_ELAB_OPTS += -xprop=tmerge
endif

ifeq ($(fsdb),on)
VLOGAN_TB_OPTS += +define+FSDB_ON
VCS_ELAB_OPTS += $(FSDB_PLI)
RUN_OPTS += +fsdbfile+$(WAVE_DIR)/$(TEST)_$(seed).fsdb
endif

RUN_OPTS += +UVM_TESTNAME=$(TEST) +ntb_random_seed=$(seed)
RUN_OPTS += +UVM_VERBOSITY=UVM_MEDIUM
RUN_OPTS += -l $(LOG_DIR)/run_$(TEST)_$(seed).log

VERDI_OPTS := -sv {vip_verdi_inputs}-f $(RTL_FLIST) -f $(TB_FLIST) -top $(TOP)
ifeq ($(fsdb),on)
VERDI_OPTS += -ssf $(WAVE_DIR)/$(TEST)_$(seed).fsdb
endif

.PHONY: all com com_vhdl com_rtl com_tb elaborate run verdi clean help
all: com
	$(MAKE) run

$(CSRC_DIR) $(LOG_DIR) $(WAVE_DIR) $(OUTPUT_DIR)/cov $(VHDL_WORK_DIR) $(RTL_WORK_DIR) $(TB_WORK_DIR) $(PARTCOMP_DIR):
	mkdir -p $@

com_vhdl: $(LOG_DIR) $(VHDL_WORK_DIR)
	$(VHDLAN) $(VHDLAN_OPTS) $(VHDL_ARGS) -l $(LOG_DIR)/vhdlan_analysis.log

com_rtl: com_vhdl $(LOG_DIR) $(RTL_WORK_DIR)
	$(VLOGAN) $(VLOGAN_RTL_OPTS) $(RTL_ARGS) -l $(LOG_DIR)/vlogan_rtl_analysis.log

com_tb: com_rtl $(LOG_DIR) $(TB_WORK_DIR)
	$(VLOGAN) $(VLOGAN_TB_OPTS) -l $(LOG_DIR)/vlogan_uvm_analysis.log
	$(VLOGAN) $(VLOGAN_TB_OPTS) {vip_compile_inputs}$(TB_ARGS) -l $(LOG_DIR)/vlogan_tb_analysis.log

elaborate: com_tb $(CSRC_DIR) $(OUTPUT_DIR)/cov $(PARTCOMP_DIR)
	$(VCS) $(VCS_ELAB_OPTS) -l $(LOG_DIR)/vcs_elaboration.log
com: elaborate

run: $(WAVE_DIR) $(LOG_DIR) $(OUTPUT_DIR)/cov
	$(SIMV) $(RUN_OPTS)

verdi: $(WAVE_DIR)
	$(VERDI) $(VERDI_OPTS) &

clean:
	rm -rf $(OUTPUT_DIR) $(CURDIR)/csrc $(CURDIR)/partitionlib $(CURDIR)/simv* $(CURDIR)/urgReport $(CURDIR)/novas.* $(CURDIR)/verdiLog $(CURDIR)/*.log $(CURDIR)/*.key $(CURDIR)/*.fsdb $(CURDIR)/*.vpd $(CURDIR)/ucli.key $(CURDIR)/vc_hdrs.h $(VHDL_WORK_DIR) $(RTL_WORK_DIR) $(TB_WORK_DIR) $(CURDIR)/AN.DB $(CURDIR)/64

help:
	@echo "Targets: make com | make com_vhdl | make com_rtl | make com_tb | make elaborate"
	@echo "Targets: make run | make verdi | make clean"
	@echo "Switches: cov=on/off xprop=on/off fsdb=on/off seed=<num> TEST=<uvm_test>"
"""

def render_readme(agents: Sequence[Agent], dut: Optional[DutInfo]) -> str:
    rows = []
    for agent in agents:
        rows.append(
            f"{agent.name}: number={agent.number}, type={agent.agent_type}, "
            f"protocol={agent.protocol}, vip={'yes' if agent.use_vip else 'custom'}, "
            f"reg_type={int(agent.reg_type)}, to_rm={int(agent.to_rm)}, to_sb={int(agent.to_sb)}"
        )

    dut_text = f"已生成DUT例化，module={dut.module}，文件=tb/dut/{dut.source_name}" if dut else "未生成DUT例化"
    protocols = vip_protocols(agents)
    vip_lines = []
    for protocol in protocols:
        pkg_file, pkg_name = VIP_PACKAGES[protocol]
        vip_lines.append(f"{protocol}: $(AMBA_SVT_INC)/{pkg_file}, import {pkg_name}::*")
    vip_section = (
        "\nSVT VIP集成\n\n"
        "AXI/AHB/APB通过Synopsys DesignWare SVT AMBA VIP集成，不生成自研协议agent。\n"
        "默认路径为：$(DESIGNWARE_HOME)/vip/svt/amba_svt/V-2023.09/sverilog/include\n"
        "实际使用的VIP package如下：\n"
        + "\n".join(vip_lines)
        + "\n"
    ) if protocols else ""
    return f"""
    生成SOC UVM验证环境说明

    {dut_text}

    常用命令

    cd sim
    make com
    make run
    make verdi

    常用开关

    make com cov=on xprop=on fsdb=on
    make run seed=123 cov=on fsdb=on
    make verdi fsdb=on seed=123

    agent列表

    {chr(10).join(rows)}

    {vip_section}
    目录结构

    env：UVM环境结构
    output：仿真输出，包含cov、csrc、log、wave
    ral：寄存器模型目录
    sim：仿真目录，包含小写makefile和filelist
    tb：顶层testbench、接口、DUT拷贝和package
    tc：测试用例
    """


def render_vip_notes(agents: Sequence[Agent]) -> str:
    protocols = vip_protocols(agents)
    rows = [
        f"{protocol}: package文件={VIP_PACKAGES[protocol][0]}, package名={VIP_PACKAGES[protocol][1]}"
        for protocol in protocols
    ]
    return f"""
    SVT VIP集成说明

    gentb.py使用Synopsys DesignWare SVT AMBA VIP支持AXI、AHB、APB。
    脚本不会生成自研AXI、AHB、APB协议agent。

    生成的Makefile会在编译testbench package之前编译所需的uvm.pkg文件，
    并加入+incdir+$(AMBA_SVT_INC)。

    使用的VIP package如下：

    {chr(10).join(rows)}

    默认路径：

    $(DESIGNWARE_HOME)/vip/svt/amba_svt/V-2023.09/sverilog/include

    如果本地SVT VIP安装中提供了项目定制的interface wrapper或example env，
    可以在tb/tb_top.sv和env/autotb_env.sv中按生成的agent名称继续连接。
    """


def render_operation_guide(agents: Sequence[Agent], dut: Optional[DutInfo]) -> str:
    protocols = vip_protocols(agents)
    vip_text = """
    SVT VIP设置

    该环境使用 Synopsys DesignWare SVT AMBA VIP 支持 AXI/AHB/APB。
    执行make com之前需要设置DESIGNWARE_HOME。

    export DESIGNWARE_HOME=/path/to/designware

    默认生成路径：

    $(DESIGNWARE_HOME)/vip/svt/amba_svt/V-2023.09/sverilog/include

    如果安装版本或路径不同，可以覆盖 VIP 版本或路径：

    make com AMBA_SVT_VER=V-2023.09
    make com AMBA_SVT_HOME=/path/to/amba_svt/V-2023.09

    """ if protocols else ""
    dut_text = "该环境已经生成 DUT 例化。" if dut else "该环境未生成 DUT 例化。"
    return f"""
    gentb脚本操作指南

    {dut_text}

    编译和仿真

    cd sim
    make com
    make run
    make verdi

    常用开关：

    make com cov=on xprop=on fsdb=on
    make run seed=123 cov=on fsdb=on
    make verdi fsdb=on seed=123

    支持的变量：

    cov=on/off：打开或关闭VCS覆盖率
    xprop=on/off：打开或关闭VCS xprop
    fsdb=on/off：打开或关闭FSDB波形
    seed=<num>：设置仿真随机种子
    TEST=<name>：设置UVM test名称

    {vip_text}
    重新生成

    使用源 xlsx 重新生成该环境：

    python gentb.py -i spec.xlsx -n autotb -d top.sv --force

    额外RTL与VHDL设计文件

    用户自行把额外RTL文件加入sim/filelist/rtl.f，
    把VHDL文件加入sim/filelist/vhdl.f。
    makefile直接调用vhdlan、vlogan和vcs，不再依赖sim/scripts辅助脚本。
    默认从三个filelist读取输入，也可通过VHDL_ARGS、RTL_ARGS和TB_ARGS覆盖编译输入。

    make com按以下顺序执行分步编译：
    vhdlan分析VHDL到WORK；
    vlogan分析RTL到RTLLIB；
    vlogan先独立装载UVM 1.2，再分析VIP和testbench到TBLIB；
    vcs执行elaboration并把分区数据保存到output/csrc/partitionlib。

    阶段日志分别是vhdlan_analysis.log、vlogan_rtl_analysis.log、vlogan_uvm_analysis.log、
    vlogan_tb_analysis.log和vcs_elaboration.log。vcs显式链接UVM 1.2的uvm_dpi.cc。

    makefile显式导出sim/synopsys_sim.setup。VCS elaboration搜索TBLIB、RTLLIB和WORK，
    避免顶层只在DEFAULT库中查找而报告top module/entity not found。

    DUT连接来源

    -d只解析DUT顶层module名称，不扫描端口。
    自定义接口端口使用xlsx同名sheet的NAME列；
    AXI、AHB、APB端口使用SVT协议标准信号。

    VHDL编译参数

    com_vhdl直接调用vhdlan，默认参数为-f sim/filelist/vhdl.f。
    多个VHDL filelist可通过VHDL_ARGS="-f /path/a.f -f /path/b.f"传入。
    filelist中的路径和换行格式由用户维护，避免BOM、CRLF尾部字符和错误引号。
    """


def render_structure_doc(agents: Sequence[Agent], dut: Optional[DutInfo]) -> str:
    protocols = vip_protocols(agents)
    custom_agents = [agent.name for agent in agents if not agent.use_vip]
    vip_agents = [agent.name for agent in agents if agent.use_vip]
    return f"""
    生成环境结构说明

    概览

    DUT 例化：{"有" if dut else "无"}

    VIP 协议：{", ".join(protocols) if protocols else "无"}

    VIP agents：{", ".join(vip_agents) if vip_agents else "无"}

    自定义 agents：{", ".join(custom_agents) if custom_agents else "无"}

    目录树

    README.txt
    docs/
      gentb操作指南.txt
      环境结构说明.txt
    env/
    output/
      cov/
      csrc/
      log/
      wave/
    ral/
    sim/
      makefile
      synopsys_sim.setup
      filelist/
        rtl.f
        tb.f
        vhdl.f
    tb/
      dut/
      interfaces/
      pkg/
      tb_top.sv
    tc/

    关键文件

    sim/makefile：VCS编译、仿真、Verdi和clean入口
    sim/filelist/rtl.f：DUT及额外RTL filelist，由用户维护
    sim/filelist/tb.f：生成的testbench filelist
    sim/filelist/vhdl.f：VHDL源文件filelist，由用户维护
    sim/synopsys_sim.setup：WORK、RTLLIB、TBLIB逻辑库映射
    tb/tb_top.sv：按xlsx和VIP标准信号连接接口、可选DUT例化和UVM启动入口
    tb/pkg/autotb_pkg.sv：UVM package和SVT VIP import
    env/autotb_env.sv：顶层UVM env
    env/autotb_svt_vip_env.sv：使用AXI/AHB/APB时生成的SVT VIP wrapper env
    tb/interfaces/*.sv：时钟复位接口和自定义协议接口
    tc/autotb_smoke_test.sv：基础smoke test

    VIP集成

    AXI/AHB/APB由AMBA_SVT_INC下的SVT VIP package提供。
    自定义协议接口由xlsx中与AGENT_NAME同名的sheet生成。

    DUT连接

    -d只读取DUT顶层module名称，不解析端口列表。
    自定义端口来自xlsx的NAME列，VIP端口来自协议标准信号。
    额外RTL和VHDL路径由用户分别维护在rtl.f和vhdl.f。

    分步与分区编译

    vhdlan分析VHDL到WORK，vlogan分别分析RTL和TB到RTLLIB、TBLIB，
    vcs最后执行elaboration，并依次搜索TBLIB、RTLLIB和WORK。
    partitionlib保存VCS分区编译数据，
    RTL和验证环境使用独立逻辑库，便于只修改TB时复用RTL分析结果。
    """


def generate_env(out_dir: Path, agents: Sequence[Agent], dut_path: Optional[Path], force: bool) -> None:
    if out_dir.exists() and any(out_dir.iterdir()):
        if not force:
            die(f"output directory is not empty: {out_dir}; pass --force to overwrite generated files")
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dut_info: Optional[DutInfo] = None
    rtl_entries: List[str] = []
    if dut_path:
        if not dut_path.exists():
            die(f"DUT file does not exist: {dut_path}")
        dut_info = parse_dut(dut_path)
        dst = out_dir / "tb" / "dut" / dut_path.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dut_path, dst)
        dut_info.source_name = dst.name
        rtl_entries.append(f"../tb/dut/{dst.name}")

    for agent in agents:
        if agent.use_vip:
            continue
        write_file(out_dir / "tb" / "interfaces" / f"{interface_type(agent)}.sv", render_interface(agent))
    write_file(out_dir / "tb" / "interfaces" / "clk_rst_if.sv", render_clk_rst_if())

    write_file(out_dir / "env" / "autotb_cfg.sv", render_cfg(agents))
    write_file(out_dir / "env" / "autotb_refmodel.sv", render_refmodel())
    write_file(out_dir / "env" / "autotb_scoreboard.sv", render_scoreboard())
    if vip_protocols(agents):
        write_file(out_dir / "env" / "autotb_svt_vip_env.sv", render_svt_vip_env(agents))
    write_file(out_dir / "env" / "autotb_env.sv", render_env(agents))
    base_test, smoke_test = render_tests(agents)
    write_file(out_dir / "tc" / "autotb_base_test.sv", base_test)
    write_file(out_dir / "tc" / "autotb_smoke_test.sv", smoke_test)
    write_file(out_dir / "tb" / "pkg" / "autotb_pkg.sv", render_pkg(agents))
    write_file(out_dir / "tb" / "tb_top.sv", render_tb_top(agents, dut_info))
    write_file(out_dir / "ral" / "README.txt", "ral目录用于存放UVM寄存器模型文件。\n")
    write_file(out_dir / "sim" / "makefile", render_makefile(agents))
    write_file(out_dir / "README.txt", render_readme(agents, dut_info))
    write_file(out_dir / "docs" / "gentb操作指南.txt", render_operation_guide(agents, dut_info))
    write_file(out_dir / "docs" / "环境结构说明.txt", render_structure_doc(agents, dut_info))
    if vip_protocols(agents):
        write_file(out_dir / "env" / "vip" / "SVT_VIP集成说明.txt", render_vip_notes(agents))

    tb_entries = [
        "+incdir+../tb",
        "+incdir+../tb/interfaces",
        "+incdir+../tb/pkg",
        "+incdir+../env",
        "+incdir+../tc",
        "+incdir+../ral",
        "../tb/interfaces/clk_rst_if.sv",
    ]
    tb_entries.extend(f"../tb/interfaces/{interface_type(agent)}.sv" for agent in agents if not agent.use_vip)
    tb_entries.extend(
        [
            "../tb/pkg/autotb_pkg.sv",
            "../tb/tb_top.sv",
        ]
    )
    write_file(out_dir / "sim" / "filelist" / "tb.f", "\n".join(tb_entries) + "\n")
    write_file(out_dir / "sim" / "filelist" / "rtl.f", "\n".join(rtl_entries) + ("\n" if rtl_entries else ""))
    write_file(out_dir / "sim" / "filelist" / "vhdl.f", "")
    write_file(out_dir / "sim" / "synopsys_sim.setup", "WORK > DEFAULT\nDEFAULT : ./work\nRTLLIB : ./rtl_work\nTBLIB : ./tb_work\n")

    for output_subdir in ("cov", "csrc", "log", "wave"):
        (out_dir / "output" / output_subdir).mkdir(parents=True, exist_ok=True)

    write_file(
        out_dir / ".gitignore",
        """
        output/
        sim/simv
        simv
        simv.daidir/
        *.log
        *.fsdb
        *.vpd
        *.key
        urgReport/
        novas.*
        verdiLog/
        """,
    )


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a SOC UVM environment from an xlsx file.")
    parser.add_argument("-i", "--input", required=True, help="xlsx file path")
    parser.add_argument("-n", "--name", default="autotb", help="output environment directory name")
    parser.add_argument("-d", "--dut", help="optional DUT top .v/.sv file path")
    parser.add_argument("--force", action="store_true", help="overwrite files in an existing output directory")
    return parser.parse_args(argv)


def main(argv: Sequence[str]) -> int:
    args = parse_args(argv)
    xlsx_path = Path(args.input).expanduser().resolve()
    out_dir = Path(args.name).expanduser()
    if not out_dir.is_absolute():
        out_dir = Path.cwd() / out_dir
    dut_path = Path(args.dut).expanduser().resolve() if args.dut else None
    sheets = read_xlsx(xlsx_path)
    agents = parse_agents(sheets)
    generate_env(out_dir.resolve(), agents, dut_path, args.force)

    print(f"Generated SOC UVM environment: {out_dir.resolve()}")
    print(f"Agents: {len(agents)}")
    print("Next:")
    print(f"  cd {out_dir / 'sim'}")
    print("  make com")
    print("  make run seed=1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))




