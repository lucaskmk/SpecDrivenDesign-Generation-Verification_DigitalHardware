-- src/regfile.vhd
-- 32 x 32-bit integer register file for the RV32I CPU.
-- x0 is hardwired to zero. Two asynchronous read ports, one synchronous
-- write port. All registers are cleared asynchronously while rst = '1'.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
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
end regfile;

architecture rtl of regfile is

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));

begin

    -- Synchronous write with asynchronous clear.
    -- Writes are ignored while rst = '1', when rd_addr is x0, or when rd_we = '0'.
    write_proc : process (clk, rst)
        variable idx : integer range 0 to 31;
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_we = '1' and rd_addr /= "00000" then
                idx := to_integer(unsigned(rd_addr));
                regs(idx) <= rd_data;
            end if;
        end if;
    end process write_proc;

    -- Asynchronous read ports. Address 0 is forced to zero, and reset
    -- forces zero on both ports for every address.
    rs1_proc : process (rs1_addr, regs, rst)
        variable idx : integer range 0 to 31;
    begin
        if rst = '1' then
            rs1_data <= (others => '0');
        else
            idx := to_integer(unsigned(rs1_addr));
            if idx = 0 then
                rs1_data <= (others => '0');
            else
                rs1_data <= regs(idx);
            end if;
        end if;
    end process rs1_proc;

    rs2_proc : process (rs2_addr, regs, rst)
        variable idx : integer range 0 to 31;
    begin
        if rst = '1' then
            rs2_data <= (others => '0');
        else
            idx := to_integer(unsigned(rs2_addr));
            if idx = 0 then
                rs2_data <= (others => '0');
            else
                rs2_data <= regs(idx);
            end if;
        end if;
    end process rs2_proc;

end rtl;
