library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        rs1_index    : in  std_logic_vector(4 downto 0);
        rs2_index    : in  std_logic_vector(4 downto 0);
        rd_index     : in  std_logic_vector(4 downto 0);
        write_enable : in  std_logic;
        write_data   : in  std_logic_vector(31 downto 0);
        rs1_data     : out std_logic_vector(31 downto 0);
        rs2_data     : out std_logic_vector(31 downto 0)
    );
end entity register_file;

architecture rtl of register_file is
    type register_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal registers : register_array;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            registers <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if write_enable = '1' and rd_index /= "00000" then
                registers(to_integer(unsigned(rd_index))) <= write_data;
            end if;
        end if;
    end process;

    rs1_data <= (others => '0')
        when rst = '1' or rs1_index = "00000"
        else registers(to_integer(unsigned(rs1_index)));

    rs2_data <= (others => '0')
        when rst = '1' or rs2_index = "00000"
        else registers(to_integer(unsigned(rs2_index)));
end architecture rtl;
