interface apb_if (
  input logic clk,
  input logic rst_n
);
  logic        psel;
  logic        penable;
  logic        pwrite;
  logic [15:0] paddr;
  logic [31:0] pwdata;
  logic        pready;
  logic [31:0] prdata;
  logic        pslverr;

  clocking drv_cb @(posedge clk);
    default input #1step output #1ns;
    output psel;
    output penable;
    output pwrite;
    output paddr;
    output pwdata;
    input  pready;
    input  prdata;
    input  pslverr;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step output #1ns;
    input psel;
    input penable;
    input pwrite;
    input paddr;
    input pwdata;
    input pready;
    input prdata;
    input pslverr;
  endclocking

  modport drv_mp (clocking drv_cb, input clk, input rst_n);
  modport mon_mp (clocking mon_cb, input clk, input rst_n);
endinterface

