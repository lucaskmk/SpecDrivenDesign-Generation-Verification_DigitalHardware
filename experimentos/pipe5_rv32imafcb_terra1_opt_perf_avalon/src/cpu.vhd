library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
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
end entity cpu;

architecture rtl of cpu is
    signal core_en          : std_logic;
    signal core_instr_addr  : std_logic_vector(31 downto 0);
    signal core_instr_data  : std_logic_vector(31 downto 0);
    signal core_data_addr   : std_logic_vector(31 downto 0);
    signal core_data_read   : std_logic;
    signal core_data_write  : std_logic;
    signal core_data_width  : std_logic_vector(1 downto 0);
    signal core_data_wdata  : std_logic_vector(31 downto 0);
    signal core_data_rdata  : std_logic_vector(31 downto 0);
    signal core_amo_valid   : std_logic;
    signal core_amo_op      : std_logic_vector(3 downto 0);
    signal core_trap_flush  : std_logic;

    type wrapper_state_t is (
        S_IDLE,
        S_WAIT_MEM,
        S_STEP
    );
    signal state : wrapper_state_t;

    -- Registered Avalon-MM instruction host
    signal imm_addr_r  : std_logic_vector(31 downto 0);
    signal imm_read_r  : std_logic;
    signal imm_pending : std_logic;
    signal i_need_hi   : std_logic;
    signal i_have_lo   : std_logic;
    signal i_have_hi   : std_logic;
    signal i_lo_word   : std_logic_vector(31 downto 0);
    signal i_hi_word   : std_logic_vector(31 downto 0);
    signal i_unaligned : std_logic;
    signal i_next_addr : std_logic_vector(31 downto 0);

    -- 1-word instruction prefetch buffer
    signal ic_valid : std_logic;
    signal ic_addr  : std_logic_vector(31 downto 0);
    signal ic_data  : std_logic_vector(31 downto 0);

    -- Registered Avalon-MM data host + RV32A AMO/LR/SC engine
    signal dmm_addr_r  : std_logic_vector(31 downto 0);
    signal dmm_read_r  : std_logic;
    signal dmm_write_r : std_logic;
    signal dmm_be_r    : std_logic_vector(3 downto 0);
    signal dmm_wdata_r : std_logic_vector(31 downto 0);
    signal d_rd_pend   : std_logic;
    signal d_wr_pend   : std_logic;
    signal d_done      : std_logic;
    signal d_rdata_r   : std_logic_vector(31 downto 0);

    -- RV32A state
    signal amo_active  : std_logic;
    signal amo_op_r    : std_logic_vector(3 downto 0);
    signal amo_rs2_r   : std_logic_vector(31 downto 0);
    signal res_valid   : std_logic;
    signal res_addr    : std_logic_vector(31 downto 0);

    function calc_byteenable(
        width   : std_logic_vector(1 downto 0);
        addr_lo : std_logic_vector(1 downto 0)
    ) return std_logic_vector is
    begin
        case width is
            when "00" =>
                case addr_lo is
                    when "00"   => return "0001";
                    when "01"   => return "0010";
                    when "10"   => return "0100";
                    when others => return "1000";
                end case;
            when "01" =>
                if addr_lo(1) = '0' then
                    return "0011";
                else
                    return "1100";
                end if;
            when others =>
                return "1111";
        end case;
    end function;

    function calc_writedata(
        width   : std_logic_vector(1 downto 0);
        addr_lo : std_logic_vector(1 downto 0);
        wdata   : std_logic_vector(31 downto 0)
    ) return std_logic_vector is
        variable res : std_logic_vector(31 downto 0);
    begin
        res := (others => '0');
        case width is
            when "00" =>
                case addr_lo is
                    when "00"   => res(7 downto 0)   := wdata(7 downto 0);
                    when "01"   => res(15 downto 8)  := wdata(7 downto 0);
                    when "10"   => res(23 downto 16) := wdata(7 downto 0);
                    when others => res(31 downto 24) := wdata(7 downto 0);
                end case;
            when "01" =>
                if addr_lo(1) = '0' then
                    res(15 downto 0)  := wdata(15 downto 0);
                else
                    res(31 downto 16) := wdata(15 downto 0);
                end if;
            when others =>
                res := wdata;
        end case;
        return res;
    end function;

    function amo_alu(
        op  : std_logic_vector(3 downto 0);
        old : std_logic_vector(31 downto 0);
        rs2 : std_logic_vector(31 downto 0)
    ) return std_logic_vector is
    begin
        case op is
            when "0010" => return rs2; -- AMOSWAP.W
            when "0011" => return std_logic_vector(unsigned(old) + unsigned(rs2)); -- AMOADD.W
            when "0100" => return old xor rs2; -- AMOXOR.W
            when "0101" => return old and rs2; -- AMOAND.W
            when "0110" => return old or  rs2; -- AMOOR.W
            when "0111" => -- AMOMIN.W
                if signed(old) < signed(rs2) then return old; else return rs2; end if;
            when "1000" => -- AMOMAX.W
                if signed(old) > signed(rs2) then return old; else return rs2; end if;
            when "1001" => -- AMOMINU.W
                if unsigned(old) < unsigned(rs2) then return old; else return rs2; end if;
            when "1010" => -- AMOMAXU.W
                if unsigned(old) > unsigned(rs2) then return old; else return rs2; end if;
            when others => return rs2;
        end case;
    end function;
begin
    imm_address    <= imm_addr_r;
    imm_read       <= imm_read_r;
    imm_byteenable <= "1111";

    dmm_address    <= dmm_addr_r;
    dmm_read       <= dmm_read_r;
    dmm_write      <= dmm_write_r;
    dmm_byteenable <= dmm_be_r;
    dmm_writedata  <= dmm_wdata_r;

    core_en <= '1' when (state = S_STEP and rst = '0') else '0';

    core_instr_data <= i_hi_word(15 downto 0) & i_lo_word(31 downto 16)
                       when i_unaligned = '1'
                       else i_lo_word;
    core_data_rdata <= d_rdata_r;

    u_core : entity work.cpu_core
        port map (
            clk             => clk,
            rst             => rst,
            core_en         => core_en,
            instr_addr      => core_instr_addr,
            instr_data      => core_instr_data,
            data_addr       => core_data_addr,
            data_read       => core_data_read,
            data_write      => core_data_write,
            data_width      => core_data_width,
            data_write_data => core_data_wdata,
            data_read_data  => core_data_rdata,
            data_amo_valid  => core_amo_valid,
            data_amo_op     => core_amo_op,
            trap_flush      => core_trap_flush,
            irq_timer       => irq_timer,
            irq_software    => irq_software,
            irq_external    => irq_external
        );

    process(clk, rst)
        variable aligned_i0   : std_logic_vector(31 downto 0);
        variable aligned_i1   : std_logic_vector(31 downto 0);
        variable aligned_d    : std_logic_vector(31 downto 0);
        variable next_i_lo_ok : std_logic;
        variable next_i_hi_ok : std_logic;
        variable next_d_ok    : std_logic;
        variable next_ic_v    : std_logic;
        variable next_ic_a    : std_logic_vector(31 downto 0);
        variable next_ic_d    : std_logic_vector(31 downto 0);
    begin
        if rst = '1' then
            state       <= S_IDLE;
            imm_addr_r  <= (others => '0');
            imm_read_r  <= '0';
            imm_pending <= '0';
            i_need_hi   <= '0';
            i_have_lo   <= '0';
            i_have_hi   <= '0';
            i_lo_word   <= (others => '0');
            i_hi_word   <= (others => '0');
            i_unaligned <= '0';
            i_next_addr <= (others => '0');
            ic_valid    <= '0';
            ic_addr     <= (others => '0');
            ic_data     <= (others => '0');

            dmm_addr_r  <= (others => '0');
            dmm_read_r  <= '0';
            dmm_write_r <= '0';
            dmm_be_r    <= "1111";
            dmm_wdata_r <= (others => '0');
            d_rd_pend   <= '0';
            d_wr_pend   <= '0';
            d_done      <= '0';
            d_rdata_r   <= (others => '0');

            amo_active  <= '0';
            amo_op_r    <= (others => '0');
            amo_rs2_r   <= (others => '0');
            res_valid   <= '0';
            res_addr    <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    aligned_i0 := core_instr_addr(31 downto 2) & "00";
                    aligned_i1 := std_logic_vector(unsigned(aligned_i0) + 4);
                    aligned_d  := core_data_addr(31 downto 2) & "00";

                    i_unaligned <= core_instr_addr(1);
                    i_next_addr <= aligned_i1;
                    i_have_hi   <= '0';
                    i_need_hi   <= '0';
                    imm_read_r  <= '0';
                    imm_pending <= '0';

                    -- 1-word instruction prefetch buffer
                    if ic_valid = '1' and ic_addr = aligned_i0 then
                        i_lo_word <= ic_data;
                        i_have_lo <= '1';
                        next_i_lo_ok := '1';
                        if core_instr_addr(1) = '1' and ic_data(17 downto 16) = "11" then
                            i_need_hi   <= '1';
                            imm_addr_r  <= aligned_i1;
                            imm_read_r  <= '1';
                            imm_pending <= '1';
                            next_i_hi_ok := '0';
                        else
                            i_have_hi    <= '1';
                            next_i_hi_ok := '1';
                        end if;
                    else
                        i_have_lo    <= '0';
                        next_i_lo_ok := '0';
                        next_i_hi_ok := '0';
                        imm_addr_r   <= aligned_i0;
                        imm_read_r   <= '1';
                        imm_pending  <= '1';
                    end if;

                    -- Data / RV32A launch
                    dmm_read_r  <= '0';
                    dmm_write_r <= '0';
                    d_rd_pend   <= '0';
                    d_wr_pend   <= '0';
                    amo_active  <= '0';
                    if core_amo_valid = '1' then
                        amo_op_r  <= core_amo_op;
                        amo_rs2_r <= core_data_wdata;
                        if core_amo_op = "0000" then
                            -- LR.W: read word and record reservation
                            dmm_addr_r <= aligned_d;
                            dmm_read_r <= '1';
                            dmm_be_r   <= "1111";
                            d_rd_pend  <= '1';
                            d_done     <= '0';
                            next_d_ok  := '0';
                            res_valid  <= '1';
                            res_addr   <= aligned_d;
                        elsif core_amo_op = "0001" then
                            -- SC.W: conditional write
                            res_valid <= '0';
                            if res_valid = '1' and res_addr = aligned_d then
                                dmm_addr_r  <= aligned_d;
                                dmm_write_r <= '1';
                                dmm_be_r    <= "1111";
                                dmm_wdata_r <= core_data_wdata;
                                d_wr_pend   <= '1';
                                d_rdata_r   <= x"00000000";
                                d_done      <= '0';
                                next_d_ok   := '0';
                                ic_valid    <= '0';
                            else
                                d_rdata_r <= x"00000001";
                                d_done    <= '1';
                                next_d_ok := '1';
                            end if;
                        else
                            -- AMO*.W: phase 1 read, phase 2 compute & write
                            res_valid  <= '0';
                            amo_active <= '1';
                            dmm_addr_r <= aligned_d;
                            dmm_read_r <= '1';
                            dmm_be_r   <= "1111";
                            d_rd_pend  <= '1';
                            d_done     <= '0';
                            next_d_ok  := '0';
                            ic_valid   <= '0';
                        end if;
                    elsif core_data_write = '1' then
                        dmm_addr_r  <= aligned_d;
                        dmm_write_r <= '1';
                        dmm_be_r    <= calc_byteenable(core_data_width, core_data_addr(1 downto 0));
                        dmm_wdata_r <= calc_writedata(core_data_width, core_data_addr(1 downto 0), core_data_wdata);
                        d_wr_pend   <= '1';
                        d_done      <= '0';
                        next_d_ok   := '0';
                        ic_valid    <= '0';
                        -- Any ordinary store invalidates LR/SC reservation (conservatively)
                        res_valid   <= '0';
                    elsif core_data_read = '1' then
                        dmm_addr_r <= aligned_d;
                        dmm_read_r <= '1';
                        dmm_be_r   <= calc_byteenable(core_data_width, core_data_addr(1 downto 0));
                        d_rd_pend  <= '1';
                        d_done     <= '0';
                        next_d_ok  := '0';
                    else
                        d_done    <= '1';
                        next_d_ok := '1';
                    end if;

                    if next_i_lo_ok = '1' and next_i_hi_ok = '1' and next_d_ok = '1' then
                        state <= S_STEP;
                    else
                        state <= S_WAIT_MEM;
                    end if;

                when S_WAIT_MEM =>
                    next_i_lo_ok := i_have_lo;
                    next_i_hi_ok := i_have_hi;
                    next_d_ok    := d_done;
                    next_ic_v    := ic_valid;
                    next_ic_a    := ic_addr;
                    next_ic_d    := ic_data;

                    -- 1. Instruction host handshake
                    if imm_read_r = '1' and imm_waitrequest = '0' then
                        imm_read_r <= '0';
                    end if;

                    if imm_pending = '1' and imm_readdatavalid = '1' then
                        imm_pending <= '0';
                        next_ic_v   := '1';
                        next_ic_a   := imm_addr_r;
                        next_ic_d   := imm_readdata;

                        if i_have_lo = '0' then
                            i_lo_word    <= imm_readdata;
                            i_have_lo    <= '1';
                            next_i_lo_ok := '1';
                            if i_unaligned = '1' and imm_readdata(17 downto 16) = "11" then
                                i_need_hi    <= '1';
                                imm_addr_r   <= i_next_addr;
                                imm_read_r   <= '1';
                                imm_pending  <= '1';
                            else
                                i_have_hi    <= '1';
                                next_i_hi_ok := '1';
                            end if;
                        else
                            i_hi_word    <= imm_readdata;
                            i_have_hi    <= '1';
                            next_i_hi_ok := '1';
                        end if;
                    end if;

                    -- 2. Data / AMO host handshake
                    if dmm_write_r = '1' and dmm_waitrequest = '0' then
                        dmm_write_r <= '0';
                        d_wr_pend   <= '0';
                        d_done      <= '1';
                        next_d_ok   := '1';
                    end if;

                    if dmm_read_r = '1' and dmm_waitrequest = '0' then
                        dmm_read_r <= '0';
                    end if;

                    if d_rd_pend = '1' and dmm_readdatavalid = '1' then
                        d_rd_pend <= '0';
                        d_rdata_r <= dmm_readdata;
                        if amo_active = '1' then
                            -- Phase 2 of AMO*.W: issue write of op(old, rs2)
                            amo_active  <= '0';
                            dmm_write_r <= '1';
                            dmm_be_r    <= "1111";
                            dmm_wdata_r <= amo_alu(amo_op_r, dmm_readdata, amo_rs2_r);
                            d_wr_pend   <= '1';
                            d_done      <= '0';
                            next_d_ok   := '0';
                        else
                            d_done    <= '1';
                            next_d_ok := '1';
                        end if;
                    end if;

                    ic_valid <= next_ic_v;
                    ic_addr  <= next_ic_a;
                    ic_data  <= next_ic_d;

                    if next_i_lo_ok = '1' and next_i_hi_ok = '1' and next_d_ok = '1' then
                        state <= S_STEP;
                    end if;

                when S_STEP =>
                    -- Invalidate LR/SC reservation on any trap/MRET
                    if core_trap_flush = '1' then
                        res_valid <= '0';
                    end if;
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end architecture rtl;
