library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity reg_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        we : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0)
    );
end reg_file;

architecture rtl of reg_file is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Write port: asynchronous reset has priority over the clocked write.
    -- Register 0 is never written, so it keeps its reset value of zero.
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and rd_addr /= "00000" then
                regs(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process write_proc;

    -- Asynchronous read ports without write-to-read bypass.
    -- Outputs are forced to zero for x0 and during reset.
    read_proc : process(all)
    begin
        rs1_data <= (others => '0');
        rs2_data <= (others => '0');

        if rst /= '1' and rs1_addr /= "00000" then
            rs1_data <= regs(to_integer(unsigned(rs1_addr)));
        end if;

        if rst /= '1' and rs2_addr /= "00000" then
            rs2_data <= regs(to_integer(unsigned(rs2_addr)));
        end if;
    end process read_proc;

end architecture rtl;
