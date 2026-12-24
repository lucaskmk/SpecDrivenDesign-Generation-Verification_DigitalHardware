library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        raddr1 : in std_logic_vector(4 downto 0);
        raddr2 : in std_logic_vector(4 downto 0);
        rdata1 : out std_logic_vector(31 downto 0);
        rdata2 : out std_logic_vector(31 downto 0);
        we : in std_logic;
        waddr : in std_logic_vector(4 downto 0);
        wdata : in std_logic_vector(31 downto 0)
    );
end regfile;

architecture rtl of regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Synchronous write port with asynchronous reset; x0 is never written.
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and waddr /= "00000" and not is_x(waddr) then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process write_proc;

    -- Combinational read port 1 with WB->ID bypass.
    read1_proc : process(rst, raddr1, regs, we, waddr, wdata)
    begin
        if rst = '1' then
            rdata1 <= (others => '0');
        elsif is_x(raddr1) then
            rdata1 <= (others => '0');
        elsif raddr1 = "00000" then
            rdata1 <= (others => '0');
        elsif we = '1' and waddr = raddr1 then
            rdata1 <= wdata;
        else
            rdata1 <= regs(to_integer(unsigned(raddr1)));
        end if;
    end process read1_proc;

    -- Combinational read port 2 with WB->ID bypass.
    read2_proc : process(rst, raddr2, regs, we, waddr, wdata)
    begin
        if rst = '1' then
            rdata2 <= (others => '0');
        elsif is_x(raddr2) then
            rdata2 <= (others => '0');
        elsif raddr2 = "00000" then
            rdata2 <= (others => '0');
        elsif we = '1' and waddr = raddr2 then
            rdata2 <= wdata;
        else
            rdata2 <= regs(to_integer(unsigned(raddr2)));
        end if;
    end process read2_proc;

end rtl;
