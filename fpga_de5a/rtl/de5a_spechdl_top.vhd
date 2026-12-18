-- Golden Top-Level for running any standardized SpecHDL RISC-V CPU
-- on Terasic DE5a-Net (Intel Arria 10 10AX115N2F45E1SG) with Quartus 19.1.
--
-- Architecture:
--   - Memory subsystem (ROM_I, ROM_D, RAM0, MMIO) runs at 50 MHz (CLK_50_B3D).
--   - CPU runs at 50 MHz / 2^CLK_DIV_LOG2 (default 6.25 MHz, zero PLL).
--   - 100% compatible with single-cycle (Stages 1-3) and 5-stage pipeline (Stages 4-5),
--     including compressed C instructions (Zca/Zcf) via 2-port ROM_I.
--   - Zero changes needed to any generated `entity cpu`.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity de5a_spechdl_top is
    generic (
        CLK_DIV_LOG2 : positive := 3; -- 3 => 50/8 = 6.25 MHz; 2 => 50/4 = 12.5 MHz
        INIT_FILE    : string   := "program_rom.mif"
    );
    port (
        CLK_50_B3D  : in  std_logic;
        CPU_RESET_n : in  std_logic;
        LED         : out std_logic_vector(3 downto 0); -- Active-low on DE5a-Net
        LED_BRACKET : out std_logic_vector(3 downto 0); -- Active-low on DE5a-Net
        HEX0_D      : out std_logic_vector(6 downto 0); -- Active-low 7-seg
        HEX0_DP     : out std_logic;
        HEX1_D      : out std_logic_vector(6 downto 0); -- Active-low 7-seg
        HEX1_DP     : out std_logic
    );
end entity de5a_spechdl_top;

architecture rtl of de5a_spechdl_top is
    -- Standardized SpecHDL CPU component
    component cpu is
        port (
            clk             : in  std_logic;
            rst             : in  std_logic;
            instr_addr      : out std_logic_vector(31 downto 0);
            instr_data      : in  std_logic_vector(31 downto 0);
            data_addr       : out std_logic_vector(31 downto 0);
            data_write      : out std_logic;
            data_width      : out std_logic_vector(1 downto 0);
            data_write_data : out std_logic_vector(31 downto 0);
            data_read_data  : in  std_logic_vector(31 downto 0)
        );
    end component;

    signal clk_mem : std_logic;

    -- Power-on reset + JTAG reset + board button reset
    signal por_cnt    : unsigned(4 downto 0) := (others => '0');
    signal por_rst    : std_logic := '1';
    signal btn_rst_s1 : std_logic := '1';
    signal btn_rst_s2 : std_logic := '1';
    signal jtag_rst_s1: std_logic := '0';
    signal jtag_rst_s2: std_logic := '0';
    signal rst_eff    : std_logic;

    -- Synchronous clock divider: clk_cpu = clk_mem / 2^CLK_DIV_LOG2
    signal div_cnt   : unsigned(CLK_DIV_LOG2 - 1 downto 0) := (others => '0');
    signal clk_cpu   : std_logic := '0';
    signal commit_en : std_logic;

    -- CPU bus signals
    signal instr_addr      : std_logic_vector(31 downto 0);
    signal instr_data      : std_logic_vector(31 downto 0);
    signal data_addr       : std_logic_vector(31 downto 0);
    signal data_write      : std_logic;
    signal data_width      : std_logic_vector(1 downto 0);
    signal data_write_data : std_logic_vector(31 downto 0);
    signal data_read_data  : std_logic_vector(31 downto 0);

    -- ROM_I signals
    signal rom_i_addr_a : std_logic_vector(13 downto 0);
    signal rom_i_addr_b : std_logic_vector(13 downto 0);
    signal rom_i_q_a    : std_logic_vector(31 downto 0);
    signal rom_i_q_b    : std_logic_vector(31 downto 0);

    -- ROM_D & RAM0 signals
    signal rom_d_addr  : std_logic_vector(13 downto 0);
    signal rom_d_q     : std_logic_vector(31 downto 0);
    signal ram_addr    : std_logic_vector(13 downto 0);
    signal ram_byteena : std_logic_vector(3 downto 0);
    signal ram_wren    : std_logic;
    signal ram_data    : std_logic_vector(31 downto 0);
    signal ram_q       : std_logic_vector(31 downto 0);

    -- Telemetry & ISSP
    signal hw_cycles_lo   : std_logic_vector(31 downto 0);
    signal hw_cycles_hi   : std_logic_vector(31 downto 0);
    signal tohost_out     : std_logic_vector(31 downto 0);
    signal status_running : std_logic;
    signal status_pass    : std_logic;
    signal status_fail    : std_logic;
    signal last_pc        : std_logic_vector(31 downto 0) := (others => '0');

    signal issp_source : std_logic_vector(3 downto 0);
    signal issp_probe  : std_logic_vector(127 downto 0);
    signal status_word : std_logic_vector(31 downto 0);
    signal heartbeat   : unsigned(24 downto 0) := (others => '0');
begin
    clk_mem <= CLK_50_B3D;

    -- Reset synchronizer + 16-cycle power-on reset
    p_rst : process(clk_mem)
    begin
        if rising_edge(clk_mem) then
            if por_cnt(4) = '0' then
                por_cnt <= por_cnt + 1;
                por_rst <= '1';
            else
                por_rst <= '0';
            end if;

            btn_rst_s1  <= not CPU_RESET_n;
            btn_rst_s2  <= btn_rst_s1;
            jtag_rst_s1 <= issp_source(0);
            jtag_rst_s2 <= jtag_rst_s1;
            heartbeat   <= heartbeat + 1;
        end if;
    end process p_rst;

    rst_eff <= por_rst or btn_rst_s2 or jtag_rst_s2;

    -- Clock divider:
    --   div_cnt = 0..2^(N-1)-1 : clk_cpu = '1'
    --   div_cnt = 2^(N-1)..2^N-1 : clk_cpu = '0'
    --   commit_en = '1' on div_cnt = 2^N - 1 (last clk_mem cycle before clk_cpu rising edge)
    p_div : process(clk_mem)
    begin
        if rising_edge(clk_mem) then
            if rst_eff = '1' then
                div_cnt <= (others => '0');
                clk_cpu <= '0';
                last_pc <= (others => '0');
            else
                div_cnt <= div_cnt + 1;
                -- clk_cpu rises on transition from all-1s -> 0
                if div_cnt = (div_cnt'range => '1') then
                    clk_cpu <= '1';
                    last_pc <= instr_addr;
                elsif div_cnt = to_unsigned(2**(CLK_DIV_LOG2 - 1) - 1, CLK_DIV_LOG2) then
                    clk_cpu <= '0';
                end if;
            end if;
        end if;
    end process p_div;

    commit_en <= '1' when (rst_eff = '0' and div_cnt = (div_cnt'range => '1')) else '0';

    -- Instruction ROM (2-Port M20K + 16-bit alignment mux for RV32C)
    rom_i_addr_a <= instr_addr(15 downto 2);
    rom_i_addr_b <= std_logic_vector(unsigned(instr_addr(15 downto 2)) + 1);

    u_rom_i : entity work.rom_i_m20k
        generic map (
            INIT_FILE => INIT_FILE
        )
        port map (
            clk      => clk_mem,
            addr_a   => rom_i_addr_a,
            addr_b   => rom_i_addr_b,
            wr_dummy => issp_source(1),
            q_a      => rom_i_q_a,
            q_b      => rom_i_q_b
        );

    instr_data <= rom_i_q_a when instr_addr(1) = '0' else
                  (rom_i_q_b(15 downto 0) & rom_i_q_a(31 downto 16));

    -- Data ROM (.rodata + LMA .data)
    u_rom_d : entity work.rom_d_m20k
        generic map (
            INIT_FILE => INIT_FILE
        )
        port map (
            clk  => clk_mem,
            addr => rom_d_addr,
            q    => rom_d_q
        );

    -- Data RAM (64 KB M20K with byte enables + JTAG readback)
    u_ram0 : entity work.ram_m20k
        port map (
            clk     => clk_mem,
            addr    => ram_addr,
            byteena => ram_byteena,
            wren    => ram_wren,
            data    => ram_data,
            q       => ram_q
        );

    -- Bus bridge & MMIO telemetry
    u_bridge : entity work.cpu_bus_bridge
        port map (
            clk_mem         => clk_mem,
            rst             => rst_eff,
            commit_en       => commit_en,
            data_addr       => data_addr,
            data_write      => data_write,
            data_width      => data_width,
            data_write_data => data_write_data,
            data_read_data  => data_read_data,
            rom_d_addr      => rom_d_addr,
            rom_d_q         => rom_d_q,
            ram_addr        => ram_addr,
            ram_byteena     => ram_byteena,
            ram_wren        => ram_wren,
            ram_data        => ram_data,
            ram_q           => ram_q,
            hw_cycles_lo    => hw_cycles_lo,
            hw_cycles_hi    => hw_cycles_hi,
            tohost_out      => tohost_out,
            status_running  => status_running,
            status_pass     => status_pass,
            status_fail     => status_fail
        );

    -- Standardized SpecHDL CPU under test (DUT)
    u_cpu : cpu
        port map (
            clk             => clk_cpu,
            rst             => rst_eff,
            instr_addr      => instr_addr,
            instr_data      => instr_data,
            data_addr       => data_addr,
            data_write      => data_write,
            data_width      => data_width,
            data_write_data => data_write_data,
            data_read_data  => data_read_data
        );

    -- Remote JTAG ISSP control & telemetry
    status_word <= x"5EC0" & x"000" & rst_eff & status_fail & status_pass & status_running;
    issp_probe  <= status_word & tohost_out & last_pc & hw_cycles_lo;

    u_issp : entity work.issp_ctrl
        port map (
            probe  => issp_probe,
            source => issp_source
        );

    -- Board LEDs (active-low on DE5a-Net)
    LED(0)         <= not heartbeat(24);   -- Heartbeat (~1.5 Hz)
    LED(1)         <= not status_running;  -- Running
    LED(2)         <= not status_pass;     -- PASS
    LED(3)         <= not status_fail;     -- FAIL
    LED_BRACKET(0) <= not heartbeat(24);
    LED_BRACKET(1) <= not status_running;
    LED_BRACKET(2) <= not status_pass;
    LED_BRACKET(3) <= not status_fail;

    -- 7-segment display (active-low): "P" for PASS, "F" for FAIL, "-" for running
    HEX0_D  <= "0001100" when status_pass = '1' else -- 'P'
               "0001110" when status_fail = '1' else -- 'F'
               "0111111";                            -- '-'
    HEX0_DP <= not status_pass;
    HEX1_D  <= "0001000" when status_pass = '1' else -- 'A'
               "0000110" when status_fail = '1' else -- 'E'
               "0111111";
    HEX1_DP <= '1';
end architecture rtl;
