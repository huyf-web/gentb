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
