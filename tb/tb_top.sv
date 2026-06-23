`timescale 1ns/1ps

module tb_top;
  import uvm_pkg::*;
  import soc_tb_pkg::*;

  clk_rst_if clk_rst_vif();
  apb_if apb_vif(
    .clk   (clk_rst_vif.clk),
    .rst_n (clk_rst_vif.rst_n)
  );

  soc_top u_soc_top (
    .clk     (clk_rst_vif.clk),
    .rst_n   (clk_rst_vif.rst_n),
    .psel    (apb_vif.psel),
    .penable (apb_vif.penable),
    .pwrite  (apb_vif.pwrite),
    .paddr   (apb_vif.paddr),
    .pwdata  (apb_vif.pwdata),
    .pready  (apb_vif.pready),
    .prdata  (apb_vif.prdata),
    .pslverr (apb_vif.pslverr),
    .irq     ()
  );

  initial begin
    uvm_config_db#(virtual clk_rst_if)::set(null, "uvm_test_top", "clk_rst_vif", clk_rst_vif);
    uvm_config_db#(virtual apb_if)::set(null, "uvm_test_top", "apb_vif", apb_vif);
    run_test();
  end

`ifdef FSDB_ON
  initial begin
    string fsdbfile;
    if (!$value$plusargs("fsdbfile=%s", fsdbfile)) begin
      fsdbfile = "sim/run/soc.fsdb";
    end
    $fsdbDumpfile(fsdbfile);
    $fsdbDumpvars(0, tb_top);
    $fsdbDumpMDA();
  end
`endif
endmodule

