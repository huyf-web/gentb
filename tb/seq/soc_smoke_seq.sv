class soc_smoke_seq extends soc_base_seq;
  `uvm_object_utils(soc_smoke_seq)

  localparam bit [15:0] ADDR_CTRL   = 16'h0000;
  localparam bit [15:0] ADDR_STATUS = 16'h0004;
  localparam bit [15:0] ADDR_DATA   = 16'h0008;

  function new(string name = "soc_smoke_seq");
    super.new(name);
  endfunction

  task body();
    bit [31:0] rdata;

    `uvm_info(get_type_name(), "Starting SOC smoke sequence", UVM_MEDIUM)
    apb_read(ADDR_STATUS, rdata);
    apb_write(ADDR_CTRL, 32'h1);
    apb_write(ADDR_DATA, 32'hA5A5_5A5A);
    apb_read(ADDR_DATA, rdata);
    apb_write(ADDR_STATUS, 32'h1);
    apb_read(ADDR_STATUS, rdata);
  endtask
endclass

