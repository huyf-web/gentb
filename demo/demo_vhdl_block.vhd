library ieee;
use ieee.std_logic_1164.all;

entity demo_vhdl_block is
    port (
        data_in  : in  std_logic_vector(7 downto 0);
        data_out : out std_logic_vector(7 downto 0)
    );
end entity demo_vhdl_block;

architecture rtl of demo_vhdl_block is
begin
    data_out <= not data_in;
end architecture rtl;
