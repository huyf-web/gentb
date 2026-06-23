typedef enum bit {SOC_APB_READ = 1'b0, SOC_APB_WRITE = 1'b1} soc_apb_cmd_e;

class soc_apb_item extends uvm_sequence_item;
  rand soc_apb_cmd_e cmd;
  rand bit [15:0]    addr;
  rand bit [31:0]    data;
       bit [31:0]    rdata;
       bit           slverr;

  constraint aligned_c {
    addr[1:0] == 2'b00;
  }

  `uvm_object_utils_begin(soc_apb_item)
    `uvm_field_enum(soc_apb_cmd_e, cmd, UVM_ALL_ON)
    `uvm_field_int(addr, UVM_ALL_ON | UVM_HEX)
    `uvm_field_int(data, UVM_ALL_ON | UVM_HEX)
    `uvm_field_int(rdata, UVM_ALL_ON | UVM_HEX)
    `uvm_field_int(slverr, UVM_ALL_ON)
  `uvm_object_utils_end

  function new(string name = "soc_apb_item");
    super.new(name);
  endfunction
endclass

