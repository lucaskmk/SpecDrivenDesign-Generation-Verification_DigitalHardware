-- Minimal SiFive-compatible PLIC (1 external IRQ source, 1 context = Hart 0 M-mode)
-- Base address: 0x0C00_0000 .. 0x0C3F_FFFF (4 MB)
-- Source 1: altera_avalon_jtag_uart IRQ
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity plic_avalon is
    port (
        clk          : in  std_logic;
        rst          : in  std_logic;
        addr_offset  : in  std_logic_vector(21 downto 0);
        cs           : in  std_logic;
        rd           : in  std_logic;
        wr           : in  std_logic;
        writedata    : in  std_logic_vector(31 downto 0);
        readdata     : out std_logic_vector(31 downto 0);
        irq_src1     : in  std_logic;
        irq_external : out std_logic
    );
end entity plic_avalon;

architecture rtl of plic_avalon is
    signal prio1     : unsigned(2 downto 0) := "001";
    signal enable1   : std_logic := '0';
    signal threshold : unsigned(2 downto 0) := "000";
    signal claimed1  : std_logic := '0';
    signal rdata_r   : std_logic_vector(31 downto 0) := (others => '0');

    signal irq_ready : std_logic;
begin
    irq_ready <= '1' when (enable1 = '1' and claimed1 = '0' and irq_src1 = '1' and prio1 > threshold)
                 else '0';
    irq_external <= irq_ready;
    readdata     <= rdata_r;

    process(clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                prio1     <= "001";
                enable1   <= '0';
                threshold <= "000";
                claimed1  <= '0';
                rdata_r   <= (others => '0');
            else
                if cs = '1' and wr = '1' then
                    case addr_offset is
                        when "00" & x"00004" => -- 0x000004: priority[1]
                            prio1 <= unsigned(writedata(2 downto 0));
                        when "00" & x"02000" => -- 0x002000: enable[0][0]
                            enable1 <= writedata(1);
                        when "10" & x"00000" => -- 0x200000: threshold[0]
                            threshold <= unsigned(writedata(2 downto 0));
                        when "10" & x"00004" => -- 0x200004: complete[0]
                            if writedata = x"00000001" then
                                claimed1 <= '0';
                            end if;
                        when others =>
                            null;
                    end case;
                end if;

                if cs = '1' and rd = '1' then
                    case addr_offset is
                        when "00" & x"00004" => -- 0x000004: priority[1]
                            rdata_r <= (31 downto 3 => '0') & std_logic_vector(prio1);
                        when "00" & x"01000" => -- 0x001000: pending[0]
                            rdata_r <= (31 downto 2 => '0') & irq_src1 & '0';
                        when "00" & x"02000" => -- 0x002000: enable[0][0]
                            rdata_r <= (31 downto 2 => '0') & enable1 & '0';
                        when "10" & x"00000" => -- 0x200000: threshold[0]
                            rdata_r <= (31 downto 3 => '0') & std_logic_vector(threshold);
                        when "10" & x"00004" => -- 0x200004: claim[0]
                            if irq_ready = '1' then
                                rdata_r  <= x"00000001";
                                claimed1 <= '1';
                            else
                                rdata_r  <= (others => '0');
                            end if;
                        when others =>
                            rdata_r <= (others => '0');
                    end case;
                end if;
            end if;
        end if;
    end process;
end architecture rtl;
