class autotb_env extends uvm_env;
    `uvm_component_utils(autotb_env)

    autotb_cfg cfg;
    autotb_refmodel refmodel;
    autotb_scoreboard scoreboard;
    autotb_svt_vip_env svt_vip_env;

    function new(string name = "autotb_env", uvm_component parent = null);
        super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        if (!uvm_config_db#(autotb_cfg)::get(this, "", "cfg", cfg)) begin
            `uvm_fatal("NOCFG", "autotb_cfg is not configured")
        end
        `uvm_info("AGENT", "apb_cfg: number=1 type=master protocol=APB use_vip=1 reg_type=1 to_rm=0 to_sb=1", UVM_LOW)
        `uvm_info("AGENT", "gpio: number=1 type=slave protocol=GPIO use_vip=0 reg_type=0 to_rm=1 to_sb=1", UVM_LOW)
        if (cfg.has_refmodel) begin
            refmodel = autotb_refmodel::type_id::create("refmodel", this);
        end
        if (cfg.has_scoreboard) begin
            scoreboard = autotb_scoreboard::type_id::create("scoreboard", this);
        end
        svt_vip_env = autotb_svt_vip_env::type_id::create("svt_vip_env", this);
    endfunction
endclass
