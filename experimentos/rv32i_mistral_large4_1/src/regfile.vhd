library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk        : in  std_logic;
        rst        : in  std_logic;
        rs1_addr   : in  std_logic_vector(4 downto 0);
        rs2_addr   : in  std_logic_vector(4 downto 0);
        rd_addr    : in  std_logic_vector(4 downto 0);
        write_data : in  std_logic_vector(31 downto 0);
        write_en   : in  std_logic;
        rs1_data   : out std_logic_vector(31 downto 0);
        rs2_data   : out std_logic_vector(31 downto 0)
    );
end regfile;

architecture rtl of regfile is
    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array := (others => (others => '0'));
begin
    write_proc: process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if write_en = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= write_data;
            end if;
        end if;
    end process write_proc;

    rs1_data <= (others => '0') when rst = '1' else
                (others => '0') when rs1_addr = "00000" else
                regs(to_integer(unsigned(rs1_addr)));

    rs2_data <= (others => '0') when rst = '1' else
                (others => '0') when rs2_addr = "00000" else
                regs(to_integer(unsigned(rs2_addr)));

end architecture rtl;
