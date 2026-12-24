library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_regfile is
    port(
        clk : in std_logic;
        rst : in std_logic;
        we : in std_logic;
        waddr : in std_logic_vector(4 downto 0);
        wdata : in std_logic_vector(31 downto 0);
        raddr1 : in std_logic_vector(4 downto 0);
        raddr2 : in std_logic_vector(4 downto 0);
        raddr3 : in std_logic_vector(4 downto 0);
        rdata1 : out std_logic_vector(31 downto 0);
        rdata2 : out std_logic_vector(31 downto 0);
        rdata3 : out std_logic_vector(31 downto 0)
    );
end fp_regfile;

architecture rtl of fp_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin

    -- Synchronous write with asynchronous clear; f0 is an ordinary register.
    write_proc : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process write_proc;

    -- Asynchronous reads with WB->ID write-through bypass; reset has priority.
    rdata1 <= (others => '0') when rst = '1' else
              wdata when we = '1' and waddr = raddr1 else
              regs(to_integer(unsigned(raddr1)));

    rdata2 <= (others => '0') when rst = '1' else
              wdata when we = '1' and waddr = raddr2 else
              regs(to_integer(unsigned(raddr2)));

    rdata3 <= (others => '0') when rst = '1' else
              wdata when we = '1' and waddr = raddr3 else
              regs(to_integer(unsigned(raddr3)));

end rtl;
