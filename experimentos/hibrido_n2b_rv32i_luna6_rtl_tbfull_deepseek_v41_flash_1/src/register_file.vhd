library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        rd_write : in std_logic
    );
end register_file;

architecture rtl of register_file is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Asynchronous read ports. x0 always reads as zero, and all reads
    -- return zero while reset is asserted.
    rs1_data <= (others => '0') when rst = '1' else
                (others => '0') when rs1_addr = "00000" else
                regs(to_integer(unsigned(rs1_addr)));

    rs2_data <= (others => '0') when rst = '1' else
                (others => '0') when rs2_addr = "00000" else
                regs(to_integer(unsigned(rs2_addr)));

    -- Asynchronous active-high reset and synchronous write port.
    process(clk, rst)
    begin
        if rst = '1' then
            for i in 1 to 31 loop
                regs(i) <= (others => '0');
            end loop;
        elsif rising_edge(clk) then
            if rd_write = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

end rtl;
