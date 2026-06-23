class soc_tb_cfg extends uvm_object;
  `uvm_object_utils(soc_tb_cfg)

  virtual clk_rst_if clk_rst_vif;
  virtual apb_if     apb_vif;

  bit has_scoreboard = 1'b1;
  bit is_active      = 1'b1;

  function new(string name = "soc_tb_cfg");
    super.new(name);
  endfunction
endclass

