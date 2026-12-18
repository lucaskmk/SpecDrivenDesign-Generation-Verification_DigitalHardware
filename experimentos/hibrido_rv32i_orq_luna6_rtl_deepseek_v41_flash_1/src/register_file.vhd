-- register_file.vhd
-- RV32I integer register file: 32 x 32-bit registers, two combinational
-- read ports, one synchronous write port, asynchronous active-high reset,
-- and hardwired x0 semantics.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk      : in  std_logic;
        rst      : in  std_logic;
        rs1_addr : in  std_logic_vector(4 downto 0);
        rs2_addr : in  std_logic_vector(4 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0);
        rd_addr  : in  std_logic_vector(4 downto 0);
        rd_data  : in  std_logic_vector(31 downto 0);
        rd_write : in  std_logic
    );
end register_file;

architecture rtl of register_file is

    -- 32 registers of 32 bits each (index 0 is x0, kept hardwired to zero)
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t;

begin

    -- Synchronous write port with asynchronous, active-high reset.
    -- Writes are suppressed while reset is asserted and when writing x0.
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_write = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

    -- Combinational read ports; x0 always reads as zero, reset forces zero.
    process(rs1_addr, rs2_addr, regs, rst)
    begin
        if rst = '1' then
            rs1_data <= (others => '0');
            rs2_data <= (others => '0');
        else
            if rs1_addr = "00000" then
                rs1_data <= (others => '0');
            else
                rs1_data <= regs(to_integer(unsigned(rs1_addr)));
            end if;

            if rs2_addr = "00000" then
                rs2_data <= (others => '0');
            else
                rs2_data <= regs(to_integer(unsigned(rs2_addr)));
            end if;
        end if;
    end process;

end rtl;
