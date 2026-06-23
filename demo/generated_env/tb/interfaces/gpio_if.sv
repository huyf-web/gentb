interface gpio_if (
    input logic clk,
    input logic rst_n
    );
    // protocol=GPIO type=slave use_vip=0
    logic [7:0] gpio_in;
    logic [7:0] gpio_out;
    logic gpio_enable;
    logic gpio_irq;
endinterface
