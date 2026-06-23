class autotb_svt_vip_env extends uvm_env;
    `uvm_component_utils(autotb_svt_vip_env)

    virtual svt_apb_if apb_cfg_0_vif;
    svt_apb_system_configuration apb_cfg_0_cfg;
    svt_apb_system_env apb_cfg_0_env;

    function new(string name = "autotb_svt_vip_env", uvm_component parent = null);
        super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        if (!uvm_config_db#(virtual svt_apb_if)::get(this, "", "apb_cfg_0_vif", apb_cfg_0_vif)) begin
            `uvm_fatal("NOVIPVIF", "apb_cfg_0_vif was not received from tb_top")
        end
        uvm_config_db#(virtual svt_apb_if)::set(this, "apb_cfg_0_env*", "vif", apb_cfg_0_vif);
        apb_cfg_0_cfg = svt_apb_system_configuration::type_id::create("apb_cfg_0_cfg");
        uvm_config_db#(svt_apb_system_configuration)::set(this, "apb_cfg_0_env", "cfg", apb_cfg_0_cfg);
        apb_cfg_0_env = svt_apb_system_env::type_id::create("apb_cfg_0_env", this);
    endfunction
endclass
