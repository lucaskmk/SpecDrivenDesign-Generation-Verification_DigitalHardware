library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_register_file is
    port(
        clk               : in  std_logic;
        rst               : in  std_logic;
        fs1_addr          : in  std_logic_vector(4 downto 0);
        fs2_addr          : in  std_logic_vector(4 downto 0);
        fs3_addr          : in  std_logic_vector(4 downto 0);
        fs1_data          : out std_logic_vector(31 downto 0);
        fs2_data          : out std_logic_vector(31 downto 0);
        fs3_data          : out std_logic_vector(31 downto 0);
        fd_addr           : in  std_logic_vector(4 downto 0);
        fd_data           : in  std_logic_vector(31 downto 0);
        fd_write          : in  std_logic;
        wb_forward_enable : in  std_logic;
        wb_forward_addr   : in  std_logic_vector(4 downto 0);
        wb_forward_data   : in  std_logic_vector(31 downto 0)
    );
end entity fp_register_file;

architecture rtl of fp_register_file is
    type register_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal registers : register_array_t;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            for i in 0 to 31 loop
                registers(i) <= (others => '0');
            end loop;
        elsif rising_edge(clk) then
            if fd_write = '1' then
                registers(to_integer(unsigned(fd_addr))) <= fd_data;
            end if;
        end if;
    end process;

    process(all)
    begin
        fs1_data <= (others => '0');
        fs2_data <= (others => '0');
        fs3_data <= (others => '0');

        if rst = '0' then
            fs1_data <= registers(to_integer(unsigned(fs1_addr)));
            fs2_data <= registers(to_integer(unsigned(fs2_addr)));
            fs3_data <= registers(to_integer(unsigned(fs3_addr)));

            if wb_forward_enable = '1' then
                if wb_forward_addr = fs1_addr then
                    fs1_data <= wb_forward_data;
                end if;
                if wb_forward_addr = fs2_addr then
                    fs2_data <= wb_forward_data;
                end if;
                if wb_forward_addr = fs3_addr then
                    fs3_data <= wb_forward_data;
                end if;
            end if;
        end if;
    end process;
end architecture rtl;
