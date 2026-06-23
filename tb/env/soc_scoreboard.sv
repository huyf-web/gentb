class soc_scoreboard extends uvm_component;
  `uvm_component_utils(soc_scoreboard)

  uvm_analysis_imp #(soc_apb_item, soc_scoreboard) ap_imp;

  localparam bit [15:0] ADDR_CTRL   = 16'h0000;
  localparam bit [15:0] ADDR_STATUS = 16'h0004;
  localparam bit [15:0] ADDR_DATA   = 16'h0008;

  bit [31:0] mirror_ctrl;
  bit [31:0] mirror_status;
  bit [31:0] mirror_data;

  function new(string name = "soc_scoreboard", uvm_component parent = null);
    super.new(name, parent);
    ap_imp = new("ap_imp", this);
  endfunction

  function void reset_mirror();
    mirror_ctrl   = '0;
    mirror_status = 32'h1;
    mirror_data   = '0;
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    reset_mirror();
  endfunction

  function void write(soc_apb_item tr);
    bit [31:0] exp;
    bit        legal;

    legal = (tr.addr == ADDR_CTRL) || (tr.addr == ADDR_STATUS) || (tr.addr == ADDR_DATA);
    if (tr.slverr != !legal) begin
      `uvm_error("APB_SLVERR", $sformatf("addr=0x%04h slverr=%0b legal=%0b", tr.addr, tr.slverr, legal))
    end

    if (!legal) begin
      return;
    end

    if (tr.cmd == SOC_APB_WRITE) begin
      case (tr.addr)
        ADDR_CTRL: begin
          mirror_ctrl = tr.data;
        end
        ADDR_STATUS: begin
          mirror_status &= ~tr.data;
        end
        ADDR_DATA: begin
          mirror_data = tr.data;
          mirror_status[0] = 1'b1;
        end
        default: begin
        end
      endcase
    end else begin
      case (tr.addr)
        ADDR_CTRL:   exp = mirror_ctrl;
        ADDR_STATUS: exp = mirror_status;
        ADDR_DATA:   exp = mirror_data;
        default:     exp = 32'hDEAD_BEEF;
      endcase

      if (tr.rdata !== exp) begin
        `uvm_error("APB_RDATA", $sformatf("addr=0x%04h exp=0x%08h act=0x%08h", tr.addr, exp, tr.rdata))
      end
    end
  endfunction
endclass

