`timescale 1ns/1ps

module tb_top;
    import uvm_pkg::*;
    import autotb_pkg::*;

    clk_rst_if clk_rst_vif();
    gpio_if gpio_0_vif(.clk(clk_rst_vif.clk), .rst_n(clk_rst_vif.rst_n));
    svt_apb_if apb_cfg_0_vif();
    assign apb_cfg_0_vif.pclk = clk_rst_vif.clk;
    assign apb_cfg_0_vif.presetn = clk_rst_vif.rst_n;

    demo_dut u_demo_dut (
        .clk(clk_rst_vif.clk),
        .rst_n(clk_rst_vif.rst_n),
        .gpio_in(gpio_0_vif.gpio_in),
        .gpio_out(gpio_0_vif.gpio_out),
        .gpio_enable(gpio_0_vif.gpio_enable),
        .gpio_irq(gpio_0_vif.gpio_irq),
        .pclk(apb_cfg_0_vif.pclk),
        .presetn(apb_cfg_0_vif.presetn),
        .psel(apb_cfg_0_vif.psel),
        .penable(apb_cfg_0_vif.penable),
        .pwrite(apb_cfg_0_vif.pwrite),
        .paddr(apb_cfg_0_vif.paddr),
        .pwdata(apb_cfg_0_vif.pwdata),
        .pready(apb_cfg_0_vif.pready),
        .prdata(apb_cfg_0_vif.prdata),
        .pslverr(apb_cfg_0_vif.pslverr)
    );

    initial begin
        uvm_config_db#(virtual clk_rst_if)::set(null, "uvm_test_top", "clk_rst_vif", clk_rst_vif);
        uvm_config_db#(virtual gpio_if)::set(null, "uvm_test_top", "gpio_0_vif", gpio_0_vif);
        uvm_config_db#(virtual svt_apb_if)::set(null, "uvm_test_top.env.svt_vip_env", "apb_cfg_0_vif", apb_cfg_0_vif);
        uvm_config_db#(virtual svt_apb_if)::set(null, "uvm_test_top.env.svt_vip_env.apb_cfg_0_env*", "vif", apb_cfg_0_vif);
        run_test();
    end

    `ifdef FSDB_ON
        initial begin
            string fsdbfile;
            if (!$value$plusargs("fsdbfile=%s", fsdbfile)) begin
                fsdbfile = "../output/wave/autotb.fsdb";
            end
            $fsdbDumpfile(fsdbfile);
            $fsdbDumpvars(0, tb_top);
            $fsdbDumpMDA();
        end
    `endif
endmodule
