-- Behavioral simulation stub for Intel jtag_uart_sys (prints TX bytes to stdout)
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity jtag_uart_sys is
    port (
        clk_clk          : in  std_logic := '0';
        reset_reset_n    : in  std_logic := '1';
        uart_chipselect  : in  std_logic := '0';
        uart_address     : in  std_logic := '0';
        uart_read_n      : in  std_logic := '1';
        uart_readdata    : out std_logic_vector(31 downto 0);
        uart_write_n     : in  std_logic := '1';
        uart_writedata   : in  std_logic_vector(31 downto 0);
        uart_waitrequest : out std_logic;
        irq_irq          : out std_logic
    );
end entity jtag_uart_sys;

architecture sim of jtag_uart_sys is
begin
    uart_waitrequest <= '0';
    irq_irq          <= '0';
    -- WSPACE = 64 (0x0040_0000) in CONTROL register (addr=1)
    uart_readdata    <= x"00400000" when uart_address = '1' else (others => '0');

    process(clk_clk)
        variable ch : character;
        variable l  : line;
    begin
        if rising_edge(clk_clk) then
            if reset_reset_n = '1' and uart_chipselect = '1' and uart_write_n = '0' and uart_address = '0' then
                ch := character'val(to_integer(unsigned(uart_writedata(7 downto 0))));
                write(l, ch);
                if ch = lf then
                    writeline(output, l);
                end if;
            end if;
        end if;
    end process;
end architecture sim;
