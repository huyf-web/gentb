interface clk_rst_if;
    logic clk;
    logic rst_n;

    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    task automatic apply_reset(int unsigned cycles = 5);
        rst_n = 1'b0;
        repeat (cycles) @(posedge clk);
        rst_n = 1'b1;
        repeat (2) @(posedge clk);
    endtask
endinterface
