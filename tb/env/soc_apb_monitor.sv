class soc_apb_monitor extends uvm_component;
  `uvm_component_utils(soc_apb_monitor)

  virtual apb_if vif;
  uvm_analysis_port #(soc_apb_item) ap;

  function new(string name = "soc_apb_monitor", uvm_component parent = null);
    super.new(name, parent);
    ap = new("ap", this);
  endfunction

  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual apb_if)::get(this, "", "vif", vif)) begin
      `uvm_fatal("NOVIF", "APB monitor virtual interface is not configured")
    end
  endfunction

  task run_phase(uvm_phase phase);
    soc_apb_item tr;

    forever begin
      @(vif.mon_cb);
      if (vif.rst_n && vif.mon_cb.psel && vif.mon_cb.penable && vif.mon_cb.pready) begin
        tr = soc_apb_item::type_id::create("tr");
        tr.cmd    = vif.mon_cb.pwrite ? SOC_APB_WRITE : SOC_APB_READ;
        tr.addr   = vif.mon_cb.paddr;
        tr.data   = vif.mon_cb.pwdata;
        tr.rdata  = vif.mon_cb.prdata;
        tr.slverr = vif.mon_cb.pslverr;
        ap.write(tr);
      end
    end
  endtask
endclass
