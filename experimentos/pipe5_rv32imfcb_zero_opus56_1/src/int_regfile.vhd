library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0);
        we : in std_logic;
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0)
    );
end int_regfile;

architecture rtl of int_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Register storage: asynchronous reset, rising-edge write, x0 never written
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

    -- Read port 1: reset mask, x0, write bypass, then stored value
    read1_proc : process(all)
    begin
        rs1_data <= (others => '0');
        if rst = '1' then
            rs1_data <= (others => '0');
        elsif rs1_addr = "00000" then
            rs1_data <= (others => '0');
        elsif we = '1' and rd_addr = rs1_addr then
            rs1_data <= rd_data;
        else
            rs1_data <= regs(to_integer(unsigned(rs1_addr)));
        end if;
    end process read1_proc;

    -- Read port 2: reset mask, x0, write bypass, then stored value
    read2_proc : process(all)
    begin
        rs2_data <= (others => '0');
        if rst = '1' then
            rs2_data <= (others => '0');
        elsif rs2_addr = "00000" then
            rs2_data <= (others => '0');
        elsif we = '1' and rd_addr = rs2_addr then
            rs2_data <= rd_data;
        else
            rs2_data <= regs(to_integer(unsigned(rs2_addr)));
        end if;
    end process read2_proc;

end rtl;
