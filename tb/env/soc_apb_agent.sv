class soc_apb_agent extends uvm_agent;
  `uvm_component_utils(soc_apb_agent)

  soc_apb_sequencer sequencer;
  soc_apb_driver    driver;
  soc_apb_monitor   monitor;
  bit               is_active = 1'b1;

  function new(string name = "soc_apb_agent", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    void'(uvm_config_db#(bit)::get(this, "", "is_active", is_active));

    monitor = soc_apb_monitor::type_id::create("monitor", this);
    if (is_active) begin
      sequencer = soc_apb_sequencer::type_id::create("sequencer", this);
      driver    = soc_apb_driver::type_id::create("driver", this);
    end
  endfunction

  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    if (is_active) begin
      driver.seq_item_port.connect(sequencer.seq_item_export);
    end
  endfunction
endclass

