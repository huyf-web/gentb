class soc_env extends uvm_env;
  `uvm_component_utils(soc_env)

  soc_tb_cfg     cfg;
  soc_apb_agent  apb_agent;
  soc_scoreboard scoreboard;

  function new(string name = "soc_env", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);

    if (!uvm_config_db#(soc_tb_cfg)::get(this, "", "cfg", cfg)) begin
      `uvm_fatal("NOCFG", "soc_tb_cfg is not configured")
    end

    uvm_config_db#(bit)::set(this, "apb_agent", "is_active", cfg.is_active);
    uvm_config_db#(virtual apb_if)::set(this, "apb_agent.driver", "vif", cfg.apb_vif);
    uvm_config_db#(virtual apb_if)::set(this, "apb_agent.monitor", "vif", cfg.apb_vif);

    apb_agent = soc_apb_agent::type_id::create("apb_agent", this);
    if (cfg.has_scoreboard) begin
      scoreboard = soc_scoreboard::type_id::create("scoreboard", this);
    end
  endfunction

  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    if (cfg.has_scoreboard) begin
      apb_agent.monitor.ap.connect(scoreboard.ap_imp);
    end
  endfunction
endclass
