-- GHDL testbench for de5a_avalon_top + rv32i_luna6_avalon_1 + hello_soc.mif
library ieee;
use ieee.std_logic_1164.all;

entity tb_de5a_avalon is
end entity tb_de5a_avalon;

architecture sim of tb_de5a_avalon is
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

    dut : entity work.de5a_avalon_top
        generic map (
            INIT_FILE => "fpga_de5a_avalon/sw/hello_soc.mif"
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

    process
        variable cycles : integer := 0;
    begin
        cpu_reset_n <= '0';
        wait for 100 ns;
        cpu_reset_n <= '1';

        while cycles < 200000 loop
            wait until rising_edge(clk_50);
            cycles := cycles + 1;
            if led(2) = '0' then
                report "SIM PASS! Avalon-MM SoC finished PASS (LED[2]=0) at cycle " & integer'image(cycles);
                done <= true;
                wait;
            elsif led(3) = '0' then
                report "SIM FAIL! Avalon-MM SoC signaled FAIL (LED[3]=0) at cycle " & integer'image(cycles) severity failure;
                done <= true;
                wait;
            end if;
        end loop;

        report "SIM TIMEOUT after " & integer'image(cycles) & " cycles" severity failure;
        done <= true;
        wait;
    end process;
end architecture sim;
