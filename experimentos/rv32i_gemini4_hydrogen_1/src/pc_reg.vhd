library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_reg is
    port(
        clk : in std_logic;
        rst : in std_logic;
        next_pc : in std_logic_vector(31 downto 0);
        pc : out std_logic_vector(31 downto 0)
    );
end pc_reg;

architecture rtl of pc_reg is
    signal pc_q : std_logic_vector(31 downto 0) := (others => '0');
begin
    -- Asynchronous active-high reset and synchronous rising-edge PC update
    process(clk, rst)
    begin
        if rst = '1' then
            pc_q <= (others => '0');
        elsif rising_edge(clk) then
            pc_q <= next_pc;
        end if;
    end process;

    pc <= pc_q;
end rtl;
