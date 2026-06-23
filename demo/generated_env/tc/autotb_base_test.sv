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
        if (!uvm_config_db#(virtual clk_rst_if)::get(this, "", "clk_rst_vif", cfg.clk_rst_vif)) begin
            `uvm_fatal("NOVIF", "Clock/reset virtual interface is not configured")
        end
        if (!uvm_config_db#(virtual gpio_if)::get(this, "", "gpio_0_vif", cfg.gpio_0_vif)) begin
            `uvm_warning("NOVIF", "gpio_0_vif virtual interface is not configured")
        end
        uvm_config_db#(autotb_cfg)::set(this, "env", "cfg", cfg);
        env = autotb_env::type_id::create("env", this);
    endfunction
endclass
