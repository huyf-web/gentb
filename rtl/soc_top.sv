module soc_top (
  input  logic        clk,
  input  logic        rst_n,
  input  logic        psel,
  input  logic        penable,
  input  logic        pwrite,
  input  logic [15:0] paddr,
  input  logic [31:0] pwdata,
  output logic        pready,
  output logic [31:0] prdata,
  output logic        pslverr,
  output logic        irq
);

  localparam logic [15:0] ADDR_CTRL   = 16'h0000;
  localparam logic [15:0] ADDR_STATUS = 16'h0004;
  localparam logic [15:0] ADDR_DATA   = 16'h0008;

  logic [31:0] ctrl_reg;
  logic [31:0] status_reg;
  logic [31:0] data_reg;

  assign pready  = 1'b1;
  assign pslverr = psel && penable &&
                   !(paddr inside {ADDR_CTRL, ADDR_STATUS, ADDR_DATA});
  assign irq     = ctrl_reg[0] & status_reg[0];

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      ctrl_reg   <= '0;
      status_reg <= 32'h1;
      data_reg   <= '0;
    end else if (psel && penable && pwrite && !pslverr) begin
      unique case (paddr)
        ADDR_CTRL: begin
          ctrl_reg <= pwdata;
        end
        ADDR_STATUS: begin
          status_reg <= status_reg & ~pwdata;
        end
        ADDR_DATA: begin
          data_reg <= pwdata;
          status_reg[0] <= 1'b1;
        end
        default: begin
        end
      endcase
    end
  end

  always_comb begin
    unique case (paddr)
      ADDR_CTRL:   prdata = ctrl_reg;
      ADDR_STATUS: prdata = status_reg;
      ADDR_DATA:   prdata = data_reg;
      default:     prdata = 32'hDEAD_BEEF;
    endcase
  end

endmodule

