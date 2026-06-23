class soc_base_test extends uvm_test;
  `uvm_component_utils(soc_base_test)

  soc_tb_cfg cfg;
  soc_env    env;

  function new(string name = "soc_base_test", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);

    cfg = soc_tb_cfg::type_id::create("cfg");
    if (!uvm_config_db#(virtual clk_rst_if)::get(this, "", "clk_rst_vif", cfg.clk_rst_vif)) begin
      `uvm_fatal("NOVIF", "Clock/reset virtual interface is not configured")
    end
    if (!uvm_config_db#(virtual apb_if)::get(this, "", "apb_vif", cfg.apb_vif)) begin
      `uvm_fatal("NOVIF", "APB virtual interface is not configured")
    end

    uvm_config_db#(soc_tb_cfg)::set(this, "env", "cfg", cfg);
    env = soc_env::type_id::create("env", this);
  endfunction

  task run_phase(uvm_phase phase);
    phase.raise_objection(this);
    cfg.clk_rst_vif.apply_reset();
    phase.drop_objection(this);
  endtask
endclass

