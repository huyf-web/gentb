package soc_tb_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  `include "soc_tb_cfg.sv"
  `include "soc_apb_item.sv"
  `include "soc_apb_sequencer.sv"
  `include "soc_apb_driver.sv"
  `include "soc_apb_monitor.sv"
  `include "soc_apb_agent.sv"
  `include "soc_scoreboard.sv"
  `include "soc_env.sv"
  `include "soc_base_seq.sv"
  `include "soc_smoke_seq.sv"
  `include "soc_base_test.sv"
  `include "soc_smoke_test.sv"
endpackage

