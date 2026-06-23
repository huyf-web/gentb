package autotb_pkg;
    import uvm_pkg::*;
    import svt_apb_uvm_pkg::*;

    `include "uvm_macros.svh"

    `include "autotb_cfg.sv"
    `include "autotb_refmodel.sv"
    `include "autotb_scoreboard.sv"
    `include "autotb_svt_vip_env.sv"

    `include "autotb_env.sv"
    `include "autotb_base_test.sv"
    `include "autotb_smoke_test.sv"
endpackage
