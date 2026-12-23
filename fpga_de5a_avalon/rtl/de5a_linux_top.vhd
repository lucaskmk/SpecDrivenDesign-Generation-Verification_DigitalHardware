-- Native Avalon-MM Golden Top-Level for DE5a-Net (Intel Arria 10 10AX115N2F45E1SG)
-- Peripherals:
--   0x0000_0000 .. 0x0000_FFFF : ROM (64 KB M20K, updatable via quartus_cdb --update_mif)
--   0x0001_0000 .. 0x0001_FFFF : RAM (64 KB M20K with byteena + JTAG readback RAM0)
--   0x0200_0000 .. 0x0200_FFFF : CLINT (msip, mtimecmp, mtime)
--   0x1000_0000 .. 0x1000_0007 : altera_avalon_jtag_uart (DATA +0x00, CTRL +0x04)
--   0x2000_0000 .. 0x2000_001F : SYS_CTRL (CYCLE_LO/HI, MARK, TOHOST, DDR_STATUS)
--   0x8000_0000 .. 0x8FFF_FFFF : DDR4B (256 MB window into 4 GB SODIMM via ddr4b_sys)
--   Unmapped reads return readdatavalid='1' with response="11" (DECODEERROR).
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library altera_mf;
use altera_mf.altera_mf_components.all;

entity de5a_avalon_top is
    generic (
        INIT_FILE : string := "program_rom.mif"
    );
    port (
        CLK_50_B3D      : in    std_logic;
        CLK_50_B2J      : in    std_logic;
        CPU_RESET_n     : in    std_logic;
        LED             : out   std_logic_vector(3 downto 0);
        LED_BRACKET     : out   std_logic_vector(3 downto 0);
        HEX0_D          : out   std_logic_vector(6 downto 0);
        HEX0_DP         : out   std_logic;
        HEX1_D          : out   std_logic_vector(6 downto 0);
        HEX1_DP         : out   std_logic;

        -- SI5340B clock synthesizer (generates 300 MHz DDR4B_REFCLK_p)
        SI5340B_I2C_SCL : out   std_logic;
        SI5340B_I2C_SDA : inout std_logic;
        SI5340B_OE_n    : out   std_logic;
        SI5340B_RST_n   : out   std_logic;

        -- DDR4B (4 GB SODIMM, rank 0)
        DDR4B_REFCLK_p  : in    std_logic;
        RZQ_DDR4_B      : in    std_logic;
        DDR4B_CK        : out   std_logic_vector(0 downto 0);
        DDR4B_CK_n      : out   std_logic_vector(0 downto 0);
        DDR4B_A         : out   std_logic_vector(16 downto 0);
        DDR4B_ACT_n     : out   std_logic_vector(0 downto 0);
        DDR4B_BA        : out   std_logic_vector(1 downto 0);
        DDR4B_BG        : out   std_logic_vector(0 downto 0);
        DDR4B_CKE       : out   std_logic_vector(0 downto 0);
        DDR4B_CS_n      : out   std_logic_vector(0 downto 0);
        DDR4B_ODT       : out   std_logic_vector(0 downto 0);
        DDR4B_RESET_n   : out   std_logic_vector(0 downto 0);
        DDR4B_PAR       : out   std_logic_vector(0 downto 0);
        DDR4B_ALERT_n   : in    std_logic_vector(0 downto 0);
        DDR4B_DQS       : inout std_logic_vector(7 downto 0);
        DDR4B_DQS_n     : inout std_logic_vector(7 downto 0);
        DDR4B_DQ        : inout std_logic_vector(63 downto 0);
        DDR4B_DBI_n     : inout std_logic_vector(7 downto 0)
    );
end entity de5a_avalon_top;

architecture rtl of de5a_avalon_top is
    component cpu is
        port (
            clk               : in  std_logic;
            rst               : in  std_logic;
            imm_address       : out std_logic_vector(31 downto 0);
            imm_read          : out std_logic;
            imm_byteenable    : out std_logic_vector(3 downto 0);
            imm_waitrequest   : in  std_logic;
            imm_readdata      : in  std_logic_vector(31 downto 0);
            imm_readdatavalid : in  std_logic;
            imm_response      : in  std_logic_vector(1 downto 0);
            dmm_address       : out std_logic_vector(31 downto 0);
            dmm_read          : out std_logic;
            dmm_write         : out std_logic;
            dmm_byteenable    : out std_logic_vector(3 downto 0);
            dmm_writedata     : out std_logic_vector(31 downto 0);
            dmm_waitrequest   : in  std_logic;
            dmm_readdata      : in  std_logic_vector(31 downto 0);
            dmm_readdatavalid : in  std_logic;
            dmm_response      : in  std_logic_vector(1 downto 0);
            irq_timer         : in  std_logic := '0';
            irq_software      : in  std_logic := '0';
            irq_external      : in  std_logic := '0'
        );
    end component;

    component jtag_uart_sys is
        port (
            clk_clk          : in  std_logic := 'X';
            reset_reset_n    : in  std_logic := 'X';
            uart_chipselect  : in  std_logic := 'X';
            uart_address     : in  std_logic := 'X';
            uart_read_n      : in  std_logic := 'X';
            uart_readdata    : out std_logic_vector(31 downto 0);
            uart_write_n     : in  std_logic := 'X';
            uart_writedata   : in  std_logic_vector(31 downto 0);
            uart_waitrequest : out std_logic;
            irq_irq          : out std_logic
        );
    end component;

    component ddr4b_sys is
        port (
            clk_50_clk                           : in    std_logic := 'X';
            reset_50_reset_n                     : in    std_logic := 'X';
            ddr_s0_waitrequest                   : out   std_logic;
            ddr_s0_readdata                      : out   std_logic_vector(31 downto 0);
            ddr_s0_readdatavalid                 : out   std_logic;
            ddr_s0_burstcount                    : in    std_logic_vector(0 downto 0) := (others => '0');
            ddr_s0_writedata                     : in    std_logic_vector(31 downto 0) := (others => '0');
            ddr_s0_address                       : in    std_logic_vector(31 downto 0) := (others => '0');
            ddr_s0_write                         : in    std_logic := '0';
            ddr_s0_read                          : in    std_logic := '0';
            ddr_s0_byteenable                    : in    std_logic_vector(3 downto 0) := (others => '0');
            ddr_s0_debugaccess                   : in    std_logic := '0';
            emif_ddr4_b_mem_mem_ck               : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_ck_n             : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_a                : out   std_logic_vector(16 downto 0);
            emif_ddr4_b_mem_mem_act_n            : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_ba               : out   std_logic_vector(1 downto 0);
            emif_ddr4_b_mem_mem_bg               : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_cke              : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_cs_n             : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_odt              : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_reset_n          : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_par              : out   std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_alert_n          : in    std_logic_vector(0 downto 0);
            emif_ddr4_b_mem_mem_dqs              : inout std_logic_vector(7 downto 0);
            emif_ddr4_b_mem_mem_dqs_n            : inout std_logic_vector(7 downto 0);
            emif_ddr4_b_mem_mem_dq               : inout std_logic_vector(63 downto 0);
            emif_ddr4_b_mem_mem_dbi_n            : inout std_logic_vector(7 downto 0);
            emif_ddr4_b_oct_oct_rzqin            : in    std_logic := 'X';
            emif_ddr4_b_pll_ref_clk_clk          : in    std_logic := 'X';
            emif_ddr4_b_status_local_cal_success : out   std_logic;
            emif_ddr4_b_status_local_cal_fail    : out   std_logic;
            emif_reset_n_reset_n                 : in    std_logic := 'X'
        );
    end component;

    component si5340b_controller is
        port (
            iCLK                 : in    std_logic;
            iRST_n               : in    std_logic;
            iStart               : in    std_logic;
            iPLL_OUT_FREQ_SEL    : in    std_logic_vector(4 downto 0);
            I2C_CLK              : out   std_logic;
            I2C_DATA             : inout std_logic;
            oPLL_REG_CONFIG_DONE : out   std_logic
        );
    end component;

    signal clk : std_logic;

    -- Synchronized reset
    signal por_cnt     : unsigned(4 downto 0) := (others => '0');
    signal por_rst     : std_logic := '1';
    signal btn_s1      : std_logic := '1';
    signal btn_s2      : std_logic := '1';
    signal jtag_rst_s1 : std_logic := '0';
    signal jtag_rst_s2 : std_logic := '0';
    signal rst         : std_logic;
    signal rst_n       : std_logic;

    -- CPU Avalon-MM Host signals
    signal imm_address       : std_logic_vector(31 downto 0);
    signal imm_read          : std_logic;
    signal imm_byteenable    : std_logic_vector(3 downto 0);
    signal imm_waitrequest   : std_logic;
    signal imm_readdata      : std_logic_vector(31 downto 0);
    signal imm_readdatavalid : std_logic;
    signal imm_response      : std_logic_vector(1 downto 0);

    signal dmm_address       : std_logic_vector(31 downto 0);
    signal dmm_read          : std_logic;
    signal dmm_write         : std_logic;
    signal dmm_byteenable    : std_logic_vector(3 downto 0);
    signal dmm_writedata     : std_logic_vector(31 downto 0);
    signal dmm_waitrequest   : std_logic;
    signal dmm_readdata      : std_logic_vector(31 downto 0);
    signal dmm_readdatavalid : std_logic;
    signal dmm_response      : std_logic_vector(1 downto 0);

    -- Instruction ROM response tracking
    signal imm_sel_rom   : std_logic;
    signal imm_sel_ddr   : std_logic;
    signal ddr_imm_req   : std_logic;
    signal ddr_dmm_req   : std_logic;
    signal ddr_grant_imm : std_logic;
    signal ddr_imm_pend  : std_logic;
    signal ddr_dmm_pend  : std_logic;
    signal ddr_be_mux    : std_logic_vector(3 downto 0);
    signal imm_rvalid_r  : std_logic := '0';
    signal imm_resp_r    : std_logic_vector(1 downto 0) := "00";
    signal rom_i_q       : std_logic_vector(31 downto 0);

    -- Data address decode
    signal dmm_sel_rom   : std_logic;
    signal dmm_sel_ram   : std_logic;
    signal dmm_sel_clint : std_logic;
    signal dmm_sel_plic  : std_logic;
    signal dmm_sel_uart  : std_logic;
    signal dmm_sel_sys   : std_logic;
    signal dmm_sel_ddr   : std_logic;

    type rd_src_t is (SRC_ROM, SRC_RAM, SRC_CLINT, SRC_PLIC, SRC_UART, SRC_SYS, SRC_ERR);
    signal rd_src_r      : rd_src_t := SRC_ROM;
    signal dmm_rvalid_r  : std_logic := '0';

    -- Memories
    signal rom_d_q       : std_logic_vector(31 downto 0);
    signal ram_q         : std_logic_vector(31 downto 0);
    signal ram_wren      : std_logic;

    -- CLINT
    signal clint_q       : std_logic_vector(31 downto 0);
    signal irq_software  : std_logic;
    signal irq_timer     : std_logic;

    -- PLIC (0x0C00_0000 .. 0x0C3F_FFFF)
    signal plic_q        : std_logic_vector(31 downto 0);
    signal irq_plic_ext  : std_logic;

    -- JTAG-UART
    signal uart_cs       : std_logic;
    signal uart_rd_n     : std_logic;
    signal uart_wr_n     : std_logic;
    signal uart_q        : std_logic_vector(31 downto 0);
    signal uart_waitreq  : std_logic;
    signal irq_uart      : std_logic;
    signal uart_rdata_r  : std_logic_vector(31 downto 0) := (others => '0');

    -- DDR4B & SI5340B
    signal si_config_done   : std_logic;
    signal ddr_emif_rst_n   : std_logic;
    signal ddr_waitreq      : std_logic;
    signal ddr_rdata        : std_logic_vector(31 downto 0);
    signal ddr_rvalid       : std_logic;
    signal ddr_rd           : std_logic;
    signal ddr_wr           : std_logic;
    signal ddr_addr_win     : std_logic_vector(31 downto 0);
    signal ddr_cal_success  : std_logic;
    signal ddr_cal_fail     : std_logic;
    signal ddr_rd_pending   : std_logic := '0';
    signal ddr_cal_ok_s1    : std_logic := '0';
    signal ddr_cal_ok_s2    : std_logic := '0';
    signal ddr_cal_fl_s1    : std_logic := '0';
    signal ddr_cal_fl_s2    : std_logic := '0';
    signal si_done_s1       : std_logic := '0';
    signal si_done_s2       : std_logic := '0';

    -- SYS_CTRL telemetry
    signal cycles_cnt     : unsigned(63 downto 0) := (others => '0');
    signal counting       : std_logic := '0';
    signal tohost_reg     : std_logic_vector(31 downto 0) := (others => '0');
    signal sys_rdata_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal status_pass    : std_logic := '0';
    signal status_fail    : std_logic := '0';
    signal status_running : std_logic;
    signal last_pc        : std_logic_vector(31 downto 0) := (others => '0');

    -- ISSP
    signal issp_source    : std_logic_vector(3 downto 0);
    signal issp_probe     : std_logic_vector(127 downto 0);
    signal status_word    : std_logic_vector(31 downto 0);
    signal heartbeat      : unsigned(24 downto 0) := (others => '0');
begin
    clk <= CLK_50_B3D;

    -- Synchronized reset generator + CDC sync for DDR4B status signals
    process(clk)
    begin
        if rising_edge(clk) then
            if por_cnt(4) = '0' then
                por_cnt <= por_cnt + 1;
                por_rst <= '1';
            else
                por_rst <= '0';
            end if;
            btn_s1        <= not CPU_RESET_n;
            btn_s2        <= btn_s1;
            jtag_rst_s1   <= issp_source(0);
            jtag_rst_s2   <= jtag_rst_s1;
            ddr_cal_ok_s1 <= ddr_cal_success;
            ddr_cal_ok_s2 <= ddr_cal_ok_s1;
            ddr_cal_fl_s1 <= ddr_cal_fail;
            ddr_cal_fl_s2 <= ddr_cal_fl_s1;
            si_done_s1    <= si_config_done;
            si_done_s2    <= si_done_s1;
            heartbeat     <= heartbeat + 1;
        end if;
    end process;

    rst   <= por_rst or btn_s2 or jtag_rst_s2;
    rst_n <= not rst;

    -- SI5340B clock synthesizer -> 300 MHz DDR4B_REFCLK_p
    u_si5340b : si5340b_controller
        port map (
            iCLK                 => CLK_50_B2J,
            iRST_n               => CPU_RESET_n,
            iStart               => '0',
            iPLL_OUT_FREQ_SEL    => "00000", -- DDR300_QDR275_PCIE100
            I2C_CLK              => SI5340B_I2C_SCL,
            I2C_DATA             => SI5340B_I2C_SDA,
            oPLL_REG_CONFIG_DONE => si_config_done
        );
    SI5340B_OE_n  <= '0';
    SI5340B_RST_n <= CPU_RESET_n;

    -- Keep EMIF out of reset only after SI5340B PLL config finishes
    ddr_emif_rst_n <= CPU_RESET_n and si_config_done;

    -- =========================================================================
    -- Instruction Port (imm_*) -> ROM_I (0x0000_0000 .. 0x0000_FFFF)
    -- =========================================================================
    imm_sel_rom     <= '1' when imm_address(31 downto 16) = x"0000" else '0';
    imm_sel_ddr     <= '1' when imm_address(31 downto 28) = x"8" else '0';
    ddr_imm_req     <= imm_sel_ddr and imm_read and (not rst);
    ddr_dmm_req     <= dmm_sel_ddr and (dmm_read or dmm_write) and (not rst);
    -- Grant DDR4B to dmm_* with priority unless an imm_* read is already pending
    ddr_grant_imm   <= ddr_imm_req and (not ddr_dmm_req) and (not ddr_dmm_pend) and (not ddr_imm_pend);
    imm_waitrequest <= rst or (imm_sel_ddr and (ddr_waitreq or (not ddr_grant_imm)));

    u_rom_i : entity work.avalon_rom_i
        generic map (INIT_FILE => INIT_FILE)
        port map (
            clk      => clk,
            addr     => imm_address(15 downto 2),
            wr_dummy => issp_source(1),
            q        => rom_i_q
        );

    process(clk)
    begin
        if rising_edge(clk) then
            if rst = '1' then
                imm_rvalid_r <= '0';
                imm_resp_r   <= "00";
                last_pc      <= (others => '0');
            else
                imm_rvalid_r <= '0';
                if imm_read = '1' and imm_waitrequest = '0' then
                    last_pc <= imm_address;
                    if imm_sel_rom = '1' then
                        imm_rvalid_r <= '1';
                        imm_resp_r   <= "00";
                    elsif imm_sel_ddr = '0' then
                        imm_rvalid_r <= '1';
                        imm_resp_r   <= "11";
                    end if;
                end if;
            end if;
        end if;
    end process;

    imm_readdata      <= ddr_rdata when ddr_imm_pend = '1' else
                         rom_i_q   when imm_resp_r = "00" else
                         (others => '0');
    imm_readdatavalid <= ddr_rvalid when ddr_imm_pend = '1' else imm_rvalid_r;
    imm_response      <= "00" when ddr_imm_pend = '1' else imm_resp_r;

    -- =========================================================================
    -- Data Port (dmm_*) Decode
    -- =========================================================================
    dmm_sel_rom   <= '1' when dmm_address(31 downto 16) = x"0000" else '0';
    dmm_sel_ram   <= '1' when dmm_address(31 downto 16) = x"0001" else '0';
    dmm_sel_clint <= '1' when dmm_address(31 downto 16) = x"0200" else '0';
    dmm_sel_plic  <= '1' when dmm_address(31 downto 22) = "0000110000" else '0';
    dmm_sel_uart  <= '1' when dmm_address(31 downto 4)  = x"1000000" else '0';
    dmm_sel_sys   <= '1' when dmm_address(31 downto 8)  = x"200000" else '0';
    dmm_sel_ddr   <= '1' when dmm_address(31 downto 28) = x"8" else '0';

    dmm_waitrequest <= rst or
                       (dmm_sel_uart and uart_waitreq) or
                       (dmm_sel_ddr and (ddr_waitreq or ddr_imm_pend or (dmm_read and ddr_dmm_pend)));

    -- Data ROM
    u_rom_d : entity work.avalon_rom_d
        generic map (INIT_FILE => INIT_FILE)
        port map (
            clk  => clk,
            addr => dmm_address(15 downto 2),
            q    => rom_d_q
        );

    -- Data RAM (64 KB M20K)
    ram_wren <= '1' when (rst = '0' and dmm_sel_ram = '1' and dmm_write = '1') else '0';

    u_ram0 : entity work.avalon_ram
        port map (
            clk     => clk,
            addr    => dmm_address(15 downto 2),
            byteena => dmm_byteenable,
            wren    => ram_wren,
            data    => dmm_writedata,
            q       => ram_q
        );

    -- CLINT (0x0200_0000)
    u_clint : entity work.clint_avalon
        port map (
            clk          => clk,
            rst          => rst,
            addr_offset  => dmm_address(15 downto 0),
            cs           => dmm_sel_clint,
            rd           => dmm_read,
            wr           => dmm_write,
            writedata    => dmm_writedata,
            readdata     => clint_q,
            irq_software => irq_software,
            irq_timer    => irq_timer
        );

    -- PLIC (0x0C00_0000 .. 0x0C3F_FFFF, Source 1 = JTAG-UART)
    u_plic : entity work.plic_avalon
        port map (
            clk          => clk,
            rst          => rst,
            addr_offset  => dmm_address(21 downto 0),
            cs           => dmm_sel_plic,
            rd           => dmm_read,
            wr           => dmm_write,
            writedata    => dmm_writedata,
            readdata     => plic_q,
            irq_src1     => irq_uart,
            irq_external => irq_plic_ext
        );

    -- Intel altera_avalon_jtag_uart (0x1000_0000)
    uart_cs   <= dmm_sel_uart and (dmm_read or dmm_write) and (not rst);
    uart_rd_n <= not (dmm_sel_uart and dmm_read and (not rst));
    uart_wr_n <= not (dmm_sel_uart and dmm_write and (not rst));

    u_jtag_uart : jtag_uart_sys
        port map (
            clk_clk          => clk,
            reset_reset_n    => rst_n,
            uart_chipselect  => uart_cs,
            uart_address     => dmm_address(2),
            uart_read_n      => uart_rd_n,
            uart_readdata    => uart_q,
            uart_write_n     => uart_wr_n,
            uart_writedata   => dmm_writedata,
            uart_waitrequest => uart_waitreq,
            irq_irq          => irq_uart
        );

    -- DDR4B Subsystem (0x8000_0000 .. 0x8FFF_FFFF -> 256 MB window)
    ddr_rd       <= (dmm_sel_ddr and dmm_read and (not rst) and (not ddr_imm_pend) and (not ddr_dmm_pend)) or ddr_grant_imm;
    ddr_wr       <= dmm_sel_ddr and dmm_write and (not rst) and (not ddr_imm_pend);
    ddr_addr_win <= ("0000" & imm_address(27 downto 0)) when ddr_grant_imm = '1' else
                    ("0000" & dmm_address(27 downto 0));
    ddr_be_mux   <= "1111" when ddr_grant_imm = '1' else dmm_byteenable;

    u_ddr4b : ddr4b_sys
        port map (
            clk_50_clk                           => clk,
            reset_50_reset_n                     => rst_n,
            ddr_s0_waitrequest                   => ddr_waitreq,
            ddr_s0_readdata                      => ddr_rdata,
            ddr_s0_readdatavalid                 => ddr_rvalid,
            ddr_s0_burstcount                    => "1",
            ddr_s0_writedata                     => dmm_writedata,
            ddr_s0_address                       => ddr_addr_win,
            ddr_s0_write                         => ddr_wr,
            ddr_s0_read                          => ddr_rd,
            ddr_s0_byteenable                    => ddr_be_mux,
            ddr_s0_debugaccess                   => '0',
            emif_ddr4_b_mem_mem_ck               => DDR4B_CK,
            emif_ddr4_b_mem_mem_ck_n             => DDR4B_CK_n,
            emif_ddr4_b_mem_mem_a                => DDR4B_A,
            emif_ddr4_b_mem_mem_act_n            => DDR4B_ACT_n,
            emif_ddr4_b_mem_mem_ba               => DDR4B_BA,
            emif_ddr4_b_mem_mem_bg               => DDR4B_BG,
            emif_ddr4_b_mem_mem_cke              => DDR4B_CKE,
            emif_ddr4_b_mem_mem_cs_n             => DDR4B_CS_n,
            emif_ddr4_b_mem_mem_odt              => DDR4B_ODT,
            emif_ddr4_b_mem_mem_reset_n          => DDR4B_RESET_n,
            emif_ddr4_b_mem_mem_par              => DDR4B_PAR,
            emif_ddr4_b_mem_mem_alert_n          => DDR4B_ALERT_n,
            emif_ddr4_b_mem_mem_dqs              => DDR4B_DQS,
            emif_ddr4_b_mem_mem_dqs_n            => DDR4B_DQS_n,
            emif_ddr4_b_mem_mem_dq               => DDR4B_DQ,
            emif_ddr4_b_mem_mem_dbi_n            => DDR4B_DBI_n,
            emif_ddr4_b_oct_oct_rzqin            => RZQ_DDR4_B,
            emif_ddr4_b_pll_ref_clk_clk          => DDR4B_REFCLK_p,
            emif_ddr4_b_status_local_cal_success => ddr_cal_success,
            emif_ddr4_b_status_local_cal_fail    => ddr_cal_fail,
            emif_reset_n_reset_n                 => ddr_emif_rst_n
        );

    -- SYS_CTRL + local read response pipeline + DDR4B pending tracker
    process(clk)
        variable dmm_rd_accept : boolean;
    begin
        if rising_edge(clk) then
            if rst = '1' then
                cycles_cnt     <= (others => '0');
                counting       <= '0';
                tohost_reg     <= (others => '0');
                status_pass    <= '0';
                status_fail    <= '0';
                sys_rdata_r    <= (others => '0');
                dmm_rvalid_r   <= '0';
                rd_src_r       <= SRC_ROM;
                uart_rdata_r   <= (others => '0');
                ddr_rd_pending <= '0';
                ddr_imm_pend   <= '0';
                ddr_dmm_pend   <= '0';
            else
                if counting = '1' then
                    cycles_cnt <= cycles_cnt + 1;
                end if;

                if dmm_sel_sys = '1' and dmm_write = '1' then
                    case dmm_address(5 downto 2) is
                        when "0010" =>
                            if dmm_writedata = x"00000001" then
                                cycles_cnt <= (others => '0');
                                counting   <= '1';
                            elsif dmm_writedata = x"00000002" then
                                counting   <= '0';
                            end if;
                        when "0011" =>
                            tohost_reg <= dmm_writedata;
                            if dmm_writedata = x"00000001" then
                                status_pass <= '1';
                                status_fail <= '0';
                            elsif dmm_writedata /= x"00000000" then
                                status_pass <= '0';
                                status_fail <= '1';
                            end if;
                        when others =>
                            null;
                    end case;
                end if;

                -- Track variable-latency DDR4B read response owner (imm vs dmm)
                if ddr_grant_imm = '1' and ddr_waitreq = '0' then
                    ddr_imm_pend <= '1';
                elsif ddr_rvalid = '1' and ddr_imm_pend = '1' then
                    ddr_imm_pend <= '0';
                end if;
                if ddr_dmm_req = '1' and dmm_read = '1' and ddr_imm_pend = '0' and ddr_dmm_pend = '0' and ddr_waitreq = '0' then
                    ddr_dmm_pend <= '1';
                elsif ddr_rvalid = '1' and ddr_dmm_pend = '1' then
                    ddr_dmm_pend <= '0';
                end if;
                ddr_rd_pending <= ddr_dmm_pend;

                -- Local 1-cycle reads (non-DDR4B)
                dmm_rd_accept := (dmm_read = '1') and (dmm_waitrequest = '0') and (dmm_sel_ddr = '0');
                if dmm_rd_accept then
                    dmm_rvalid_r <= '1';
                    if dmm_sel_rom = '1' then
                        rd_src_r <= SRC_ROM;
                    elsif dmm_sel_ram = '1' then
                        rd_src_r <= SRC_RAM;
                    elsif dmm_sel_clint = '1' then
                        rd_src_r <= SRC_CLINT;
                    elsif dmm_sel_plic = '1' then
                        rd_src_r <= SRC_PLIC;
                    elsif dmm_sel_uart = '1' then
                        rd_src_r     <= SRC_UART;
                        uart_rdata_r <= uart_q;
                    elsif dmm_sel_sys = '1' then
                        rd_src_r <= SRC_SYS;
                        case dmm_address(5 downto 2) is
                            when "0000" => sys_rdata_r <= std_logic_vector(cycles_cnt(31 downto 0));
                            when "0001" => sys_rdata_r <= std_logic_vector(cycles_cnt(63 downto 32));
                            when "0010" => sys_rdata_r <= (31 downto 1 => '0') & counting;
                            when "0011" => sys_rdata_r <= tohost_reg;
                            when "0100" => sys_rdata_r <= (31 downto 3 => '0') & si_done_s2 & ddr_cal_fl_s2 & ddr_cal_ok_s2;
                            when others => sys_rdata_r <= (others => '0');
                        end case;
                    else
                        rd_src_r <= SRC_ERR;
                    end if;
                else
                    dmm_rvalid_r <= '0';
                end if;
            end if;
        end if;
    end process;

    dmm_readdatavalid <= ddr_rvalid when ddr_dmm_pend = '1' else dmm_rvalid_r;
    dmm_readdata      <= ddr_rdata  when ddr_dmm_pend = '1' else
                         rom_d_q      when rd_src_r = SRC_ROM else
                         ram_q        when rd_src_r = SRC_RAM else
                         clint_q      when rd_src_r = SRC_CLINT else
                         plic_q       when rd_src_r = SRC_PLIC else
                         uart_rdata_r when rd_src_r = SRC_UART else
                         sys_rdata_r  when rd_src_r = SRC_SYS else
                         (others => '0');
    dmm_response      <= "00" when ddr_dmm_pend = '1' else
                         "11" when rd_src_r = SRC_ERR else
                         "00";

    -- =========================================================================
    -- CPU Under Test (native Avalon-MM Host at 50 MHz)
    -- =========================================================================
    u_cpu : cpu
        port map (
            clk               => clk,
            rst               => rst,
            imm_address       => imm_address,
            imm_read          => imm_read,
            imm_byteenable    => imm_byteenable,
            imm_waitrequest   => imm_waitrequest,
            imm_readdata      => imm_readdata,
            imm_readdatavalid => imm_readdatavalid,
            imm_response      => imm_response,
            dmm_address       => dmm_address,
            dmm_read          => dmm_read,
            dmm_write         => dmm_write,
            dmm_byteenable    => dmm_byteenable,
            dmm_writedata     => dmm_writedata,
            dmm_waitrequest   => dmm_waitrequest,
            dmm_readdata      => dmm_readdata,
            dmm_readdatavalid => dmm_readdatavalid,
            dmm_response      => dmm_response,
            irq_timer         => irq_timer,
            irq_software      => irq_software,
            irq_external      => irq_plic_ext
        );

    -- =========================================================================
    -- ISSP Remote Control & Telemetry + Board LEDs/HEX
    -- =========================================================================
    status_running <= not (status_pass or status_fail);
    status_word    <= x"A7A4" & "0" & si_done_s2 & ddr_cal_fl_s2 & ddr_cal_ok_s2 & x"0" &
                      (irq_uart & irq_timer & irq_software & '0') &
                      (rst & status_fail & status_pass & status_running);
    issp_probe     <= status_word & tohost_reg & last_pc & std_logic_vector(cycles_cnt(31 downto 0));

    u_issp : altsource_probe
        generic map (
            enable_metastability    => "NO",
            instance_id             => "CTRL",
            probe_width             => 128,
            sld_auto_instance_index => "YES",
            sld_instance_index      => 0,
            source_initial_value    => "0",
            source_width            => 4
        )
        port map (
            probe  => issp_probe,
            source => issp_source
        );

    LED(0)         <= not heartbeat(24);
    LED(1)         <= not status_running;
    LED(2)         <= not status_pass;
    LED(3)         <= not status_fail;
    LED_BRACKET(0) <= not si_done_s2;
    LED_BRACKET(1) <= not status_pass;
    LED_BRACKET(2) <= not ddr_cal_ok_s2;
    LED_BRACKET(3) <= not ddr_cal_fl_s2;

    HEX0_D  <= "0001100" when status_pass = '1' else
               "0001110" when status_fail = '1' else
               "0111111";
    HEX0_DP <= not ddr_cal_ok_s2;
    HEX1_D  <= "0001000" when status_pass = '1' else
               "0000110" when status_fail = '1' else
               "0111111";
    HEX1_DP <= '1';
end architecture rtl;
