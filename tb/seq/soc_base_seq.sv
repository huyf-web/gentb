class soc_base_seq extends uvm_sequence #(soc_apb_item);
  `uvm_object_utils(soc_base_seq)

  function new(string name = "soc_base_seq");
    super.new(name);
  endfunction

  task apb_write(bit [15:0] addr, bit [31:0] data);
    soc_apb_item tr;
    tr = soc_apb_item::type_id::create("wr");
    start_item(tr);
    tr.cmd  = SOC_APB_WRITE;
    tr.addr = addr;
    tr.data = data;
    finish_item(tr);
  endtask

  task apb_read(bit [15:0] addr, output bit [31:0] data);
    soc_apb_item tr;
    tr = soc_apb_item::type_id::create("rd");
    start_item(tr);
    tr.cmd  = SOC_APB_READ;
    tr.addr = addr;
    tr.data = '0;
    finish_item(tr);
    data = tr.rdata;
  endtask
endclass

