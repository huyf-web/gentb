module demo_dut (
    input  logic        clk,
    input  logic        rst_n,

    input  logic        pclk,
    input  logic        presetn,
    input  logic        psel,
    input  logic        penable,
    input  logic        pwrite,
    input  logic [31:0] paddr,
    input  logic [31:0] pwdata,
    output logic        pready,
    output logic [31:0] prdata,
    output logic        pslverr,

    input  logic [7:0]  gpio_in,
    output logic [7:0]  gpio_out,
    input  logic        gpio_enable,
    output logic        gpio_irq
);

    logic [7:0] vhdl_gpio_data;

    demo_vhdl_block u_demo_vhdl_block (
        .data_in  (gpio_in),
        .data_out (vhdl_gpio_data)
    );

    assign pready = psel && penable;
    assign prdata = pwrite ? 32'b0 : {24'b0, gpio_in};
    assign pslverr = 1'b0;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            gpio_out <= '0;
            gpio_irq <= 1'b0;
        end else begin
            gpio_out <= gpio_enable ? vhdl_gpio_data : '0;
            gpio_irq <= gpio_enable && (|gpio_in);
        end
    end

    logic unused_apb;
    assign unused_apb = pclk ^ presetn ^ paddr[0] ^ pwdata[0];
endmodule