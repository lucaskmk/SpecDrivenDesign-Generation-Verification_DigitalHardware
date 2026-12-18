library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity reg_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        rd_we : in std_logic;
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0)
    );
end reg_file;

architecture rtl of reg_file is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Synchronous write with asynchronous reset
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_we = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

    -- Combinational read ports
    read_proc : process(regs, rs1_addr, rs2_addr, rst)
    begin
        if rst = '1' or rs1_addr = "00000" then
            rs1_data <= (others => '0');
        else
            rs1_data <= regs(to_integer(unsigned(rs1_addr)));
        end if;

        if rst = '1' or rs2_addr = "00000" then
            rs2_data <= (others => '0');
        else
            rs2_data <= regs(to_integer(unsigned(rs2_addr)));
        end if;
    end process;

end rtl;
