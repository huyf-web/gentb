class soc_apb_sequencer extends uvm_sequencer #(soc_apb_item);
  `uvm_component_utils(soc_apb_sequencer)

  function new(string name = "soc_apb_sequencer", uvm_component parent = null);
    super.new(name, parent);
  endfunction
endclass

