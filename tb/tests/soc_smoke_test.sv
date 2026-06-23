class soc_smoke_test extends soc_base_test;
  `uvm_component_utils(soc_smoke_test)

  function new(string name = "soc_smoke_test", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  task run_phase(uvm_phase phase);
    soc_smoke_seq seq;

    phase.raise_objection(this);
    cfg.clk_rst_vif.apply_reset();

    seq = soc_smoke_seq::type_id::create("seq");
    seq.start(env.apb_agent.sequencer);

    repeat (10) @(posedge cfg.clk_rst_vif.clk);
    phase.drop_objection(this);
  endtask
endclass

