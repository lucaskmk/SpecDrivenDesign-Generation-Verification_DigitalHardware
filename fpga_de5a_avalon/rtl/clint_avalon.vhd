-- Standard RISC-V CLINT (Core-Local Interruptor) with Avalon-MM interface.
-- Base address (in interconnect): 0x0200_0000
--   +0x0000 : msip        (bit 0 = irq_software)
--   +0x4000 : mtimecmp_lo
--   +0x4004 : mtimecmp_hi
--   +0xBFF8 : mtime_lo
--   +0xBFFC : mtime_hi
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity clint_avalon is
    port (
        clk          : in  std_logic;
        rst          : in  std_logic;
        addr_offset  : in  std_logic_vector(15 downto 0);
        cs           : in  std_logic;
        rd           : in  std_logic;
        wr           : in  std_logic;
        writedata    : in  std_logic_vector(31 downto 0);
        readdata     : out std_logic_vector(31 downto 0);
        irq_software : out std_logic;
        irq_timer    : out std_logic
    );
end entity clint_avalon;

architecture rtl of clint_avalon is
    signal msip     : std_logic := '0';
    signal mtime    : unsigned(63 downto 0) := (others => '0');
    signal mtimecmp : unsigned(63 downto 0) := (others => '1');
    signal rdata_r  : std_logic_vector(31 downto 0) := (others => '0');
begin
    process(clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                msip     <= '0';
                mtime    <= (others => '0');
                mtimecmp <= (others => '1');
                rdata_r  <= (others => '0');
            else
                mtime <= mtime + 1;

                if cs = '1' and wr = '1' then
                    case addr_offset is
                        when x"0000" => msip <= writedata(0);
                        when x"4000" => mtimecmp(31 downto 0)  <= unsigned(writedata);
                        when x"4004" => mtimecmp(63 downto 32) <= unsigned(writedata);
                        when x"BFF8" => mtime(31 downto 0)     <= unsigned(writedata);
                        when x"BFFC" => mtime(63 downto 32)    <= unsigned(writedata);
                        when others  => null;
                    end case;
                end if;

                if cs = '1' and rd = '1' then
                    case addr_offset is
                        when x"0000" => rdata_r <= (31 downto 1 => '0') & msip;
                        when x"4000" => rdata_r <= std_logic_vector(mtimecmp(31 downto 0));
                        when x"4004" => rdata_r <= std_logic_vector(mtimecmp(63 downto 32));
                        when x"BFF8" => rdata_r <= std_logic_vector(mtime(31 downto 0));
                        when x"BFFC" => rdata_r <= std_logic_vector(mtime(63 downto 32));
                        when others  => rdata_r <= (others => '0');
                    end case;
                end if;
            end if;
        end if;
    end process;

    readdata     <= rdata_r;
    irq_software <= msip;
    irq_timer    <= '1' when mtime >= mtimecmp else '0';
end architecture rtl;
