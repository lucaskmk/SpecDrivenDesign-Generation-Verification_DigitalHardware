library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        read_addr1  : in  std_logic_vector(4 downto 0);
        read_addr2  : in  std_logic_vector(4 downto 0);
        read_data1  : out std_logic_vector(31 downto 0);
        read_data2  : out std_logic_vector(31 downto 0);
        write_enable : in std_logic;
        write_addr  : in  std_logic_vector(4 downto 0);
        write_data  : in  std_logic_vector(31 downto 0)
    );
end register_file;

architecture rtl of register_file is

    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array;

begin

    -- Storage: asynchronous active-high reset, writes on the rising clock edge.
    -- Register 0 is hardwired to zero and is never written.
    process (clk, rst)
    begin
        if rst = '1' then
            for i in 0 to 31 loop
                regs(i) <= (others => '0');
            end loop;
        elsif rising_edge(clk) then
            if write_enable = '1' and write_addr /= "00000" then
                regs(to_integer(unsigned(write_addr))) <= write_data;
            end if;
        end if;
    end process;

    -- Asynchronous read ports; address 0 always reads as zero.
    read_data1 <= (others => '0') when read_addr1 = "00000"
                  else regs(to_integer(unsigned(read_addr1)));

    read_data2 <= (others => '0') when read_addr2 = "00000"
                  else regs(to_integer(unsigned(read_addr2)));

end rtl;
