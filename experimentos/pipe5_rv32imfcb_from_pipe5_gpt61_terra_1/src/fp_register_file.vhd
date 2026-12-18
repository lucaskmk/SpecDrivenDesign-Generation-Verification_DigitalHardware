library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_register_file is
    port(
        clk, rst : in std_logic;
        rs1_index, rs2_index, rs3_index, rd_index : in std_logic_vector(4 downto 0);
        write_enable : in std_logic;
        write_data : in std_logic_vector(31 downto 0);
        rs1_data, rs2_data, rs3_data : out std_logic_vector(31 downto 0)
    );
end entity fp_register_file;

architecture rtl of fp_register_file is
    type register_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal registers : register_array;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            registers <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if write_enable = '1' then
                registers(to_integer(unsigned(rd_index))) <= write_data;
            end if;
        end if;
    end process;

    rs1_data <= (others => '0') when rst = '1'
                else registers(to_integer(unsigned(rs1_index)));
    rs2_data <= (others => '0') when rst = '1'
                else registers(to_integer(unsigned(rs2_index)));
    rs3_data <= (others => '0') when rst = '1'
                else registers(to_integer(unsigned(rs3_index)));
end architecture rtl;
