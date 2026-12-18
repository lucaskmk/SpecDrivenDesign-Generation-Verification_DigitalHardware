library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_reg is
    port(
        clk     : in  std_logic;
        rst     : in  std_logic;
        next_pc : in  std_logic_vector(31 downto 0);
        pc      : out std_logic_vector(31 downto 0)
    );
end pc_reg;

architecture rtl of pc_reg is
begin
    -- Single driver for pc: asynchronous active-high reset to 0x00000000,
    -- otherwise a verbatim 32-bit load of next_pc on each rising clock edge.
    p_pc : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process p_pc;
end rtl;
