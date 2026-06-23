class autotb_cfg extends uvm_object;
    `uvm_object_utils(autotb_cfg)

    virtual clk_rst_if clk_rst_vif;
    virtual gpio_if gpio_0_vif;

    bit has_refmodel = 1;
    bit has_scoreboard = 1;

    function new(string name = "autotb_cfg");
        super.new(name);
    endfunction
endclass
