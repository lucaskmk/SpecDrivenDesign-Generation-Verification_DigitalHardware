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
        rd_we : in std_logic;
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0)
    );
end register_file;

architecture rtl of register_file is
    type register_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal registers : register_array;

    signal rs1_select : std_logic_vector(31 downto 0);
    signal rs2_select : std_logic_vector(31 downto 0);
begin
    process(clk, rst)
    begin
        if rst = '1' then
            for i in 0 to 31 loop
                registers(i) <= (others => '0');
            end loop;
        elsif rising_edge(clk) then
            if rd_we = '1' and rd_addr /= "00000" then
                registers(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

    rs1_select(0) <= '0';
    rs2_select(0) <= '0';

    decode_reads : for i in 1 to 31 generate
        rs1_select(i) <= '1' when rs1_addr = std_logic_vector(to_unsigned(i, 5)) else '0';
        rs2_select(i) <= '1' when rs2_addr = std_logic_vector(to_unsigned(i, 5)) else '0';
    end generate;

    process(all)
        variable rs1_value : std_logic_vector(31 downto 0);
        variable rs2_value : std_logic_vector(31 downto 0);
        variable rs1_mask  : std_logic_vector(31 downto 0);
        variable rs2_mask  : std_logic_vector(31 downto 0);
    begin
        rs1_value := (others => '0');
        rs2_value := (others => '0');
        rs1_mask := (others => '0');
        rs2_mask := (others => '0');

        if rst /= '1' then
            for i in 1 to 31 loop
                rs1_mask := (others => rs1_select(i));
                rs2_mask := (others => rs2_select(i));
                rs1_value := rs1_value or (registers(i) and rs1_mask);
                rs2_value := rs2_value or (registers(i) and rs2_mask);
            end loop;
        end if;

        rs1_data <= rs1_value;
        rs2_data <= rs2_value;
    end process;
end rtl;
