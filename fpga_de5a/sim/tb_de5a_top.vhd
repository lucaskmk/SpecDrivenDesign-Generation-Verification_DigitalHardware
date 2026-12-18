-- GHDL testbench verifying de5a_spechdl_top end-to-end with CoreMark MIF.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_de5a_top is
end entity tb_de5a_top;

architecture sim of tb_de5a_top is
    signal clk_50      : std_logic := '0';
    signal cpu_reset_n : std_logic := '1';
    signal led         : std_logic_vector(3 downto 0);
    signal led_bracket : std_logic_vector(3 downto 0);
    signal hex0_d      : std_logic_vector(6 downto 0);
    signal hex0_dp     : std_logic;
    signal hex1_d      : std_logic_vector(6 downto 0);
    signal hex1_dp     : std_logic;
    signal done        : boolean := false;
begin
    clk_50 <= not clk_50 after 10 ns when not done else '0';

    dut : entity work.de5a_spechdl_top
        generic map (
            CLK_DIV_LOG2 => 2, -- 12.5 MHz for faster simulation
            INIT_FILE    => "fpga_de5a/sw/out/coremark_rv32imb_zicond_iter1.mif"
        )
        port map (
            CLK_50_B3D  => clk_50,
            CPU_RESET_n => cpu_reset_n,
            LED         => led,
            LED_BRACKET => led_bracket,
            HEX0_D      => hex0_d,
            HEX0_DP     => hex0_dp,
            HEX1_D      => hex1_d,
            HEX1_DP     => hex1_dp
        );

    p_monitor : process
        variable cycles : integer := 0;
    begin
        cpu_reset_n <= '0';
        wait for 100 ns;
        cpu_reset_n <= '1';

        -- LED(2) = not status_pass, LED(3) = not status_fail
        while cycles < 2500000 loop
            wait until rising_edge(clk_50);
            cycles := cycles + 1;
            if led(2) = '0' then
                report "SIM PASS! CoreMark finished with PASS (LED[2]=0) at clk_50 cycle " & integer'image(cycles);
                done <= true;
                wait;
            elsif led(3) = '0' then
                report "SIM FAIL! CoreMark signaled FAIL (LED[3]=0) at clk_50 cycle " & integer'image(cycles) severity failure;
                done <= true;
                wait;
            end if;
        end loop;

        report "SIM TIMEOUT after " & integer'image(cycles) & " clk_50 cycles" severity failure;
        done <= true;
        wait;
    end process;
end architecture sim;
