class soc_apb_driver extends uvm_driver #(soc_apb_item);
  `uvm_component_utils(soc_apb_driver)

  virtual apb_if vif;

  function new(string name = "soc_apb_driver", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual apb_if)::get(this, "", "vif", vif)) begin
      `uvm_fatal("NOVIF", "APB driver virtual interface is not configured")
    end
  endfunction

  task run_phase(uvm_phase phase);
    soc_apb_item tr;

    reset_bus();
    forever begin
      seq_item_port.get_next_item(tr);
      drive_transfer(tr);
      seq_item_port.item_done();
    end
  endtask

  task reset_bus();
    vif.drv_cb.psel    <= 1'b0;
    vif.drv_cb.penable <= 1'b0;
    vif.drv_cb.pwrite  <= 1'b0;
    vif.drv_cb.paddr   <= '0;
    vif.drv_cb.pwdata  <= '0;
    wait (vif.rst_n === 1'b1);
    @(vif.drv_cb);
  endtask

  task drive_transfer(soc_apb_item tr);
    @(vif.drv_cb);
    vif.drv_cb.psel    <= 1'b1;
    vif.drv_cb.penable <= 1'b0;
    vif.drv_cb.pwrite  <= (tr.cmd == SOC_APB_WRITE);
    vif.drv_cb.paddr   <= tr.addr;
    vif.drv_cb.pwdata  <= tr.data;

    @(vif.drv_cb);
    vif.drv_cb.penable <= 1'b1;
    do begin
      @(vif.drv_cb);
    end while (vif.drv_cb.pready !== 1'b1);

    tr.rdata  = vif.drv_cb.prdata;
    tr.slverr = vif.drv_cb.pslverr;

    vif.drv_cb.psel    <= 1'b0;
    vif.drv_cb.penable <= 1'b0;
    vif.drv_cb.pwrite  <= 1'b0;
    vif.drv_cb.paddr   <= '0;
    vif.drv_cb.pwdata  <= '0;
  endtask
endclass
