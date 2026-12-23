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
        dmm_response      : in  std_logic_vector(1 downto 0)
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

    -- 1-word instruction prefetch buffer (avoids redundant RV32C fetches)
    signal ic_valid : std_logic;
    signal ic_addr  : std_logic_vector(31 downto 0);
    signal ic_data  : std_logic_vector(31 downto 0);

    -- Registered Avalon-MM data host
    signal dmm_addr_r  : std_logic_vector(31 downto 0);
    signal dmm_read_r  : std_logic;
    signal dmm_write_r : std_logic;
    signal dmm_be_r    : std_logic_vector(3 downto 0);
    signal dmm_wdata_r : std_logic_vector(31 downto 0);
    signal d_rd_pend   : std_logic;
    signal d_wr_pend   : std_logic;
    signal d_done      : std_logic;
    signal d_rdata_r   : std_logic_vector(31 downto 0);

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
begin
    imm_address    <= imm_addr_r;
    imm_read       <= imm_read_r;
    imm_byteenable <= "1111";

    dmm_address    <= dmm_addr_r;
    dmm_read       <= dmm_read_r;
    dmm_write      <= dmm_write_r;
    dmm_byteenable <= dmm_be_r;
    dmm_writedata  <= dmm_wdata_r;

    -- Keep core frozen except for the single registered S_STEP cycle.
    core_en <= '1' when (state = S_STEP and rst = '0') else '0';

    -- Assemble aligned or unaligned (RV32C spanning 2 words) instruction.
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
            data_read_data  => core_data_rdata
        );

    process(clk, rst)
        variable aligned_i0   : std_logic_vector(31 downto 0);
        variable aligned_i1   : std_logic_vector(31 downto 0);
        variable aligned_d    : std_logic_vector(31 downto 0);
        variable next_i_lo_ok : std_logic;
        variable next_i_hi_ok : std_logic;
        variable next_i_hi_nd : std_logic;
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

                    -- Check 1-word instruction buffer first.
                    if ic_valid = '1' and ic_addr = aligned_i0 then
                        i_lo_word <= ic_data;
                        i_have_lo <= '1';
                        next_i_lo_ok := '1';
                        -- Only need second word if unaligned AND 32-bit opcode (bits 1:0 = "11").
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

                    -- Launch data transaction if MEM stage has a load or store.
                    dmm_read_r  <= '0';
                    dmm_write_r <= '0';
                    d_rd_pend   <= '0';
                    d_wr_pend   <= '0';
                    if core_data_write = '1' then
                        dmm_addr_r  <= aligned_d;
                        dmm_write_r <= '1';
                        dmm_be_r    <= calc_byteenable(core_data_width, core_data_addr(1 downto 0));
                        dmm_wdata_r <= calc_writedata(core_data_width, core_data_addr(1 downto 0), core_data_wdata);
                        d_wr_pend   <= '1';
                        d_done      <= '0';
                        next_d_ok   := '0';
                        -- Invalidate 1-word instruction buffer on stores (self-modifying safety).
                        ic_valid    <= '0';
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
                    next_i_hi_nd := i_need_hi;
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
                                next_i_hi_nd := '1';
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

                    -- 2. Data host handshake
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
                        d_done    <= '1';
                        next_d_ok := '1';
                    end if;

                    ic_valid <= next_ic_v;
                    ic_addr  <= next_ic_a;
                    ic_data  <= next_ic_d;

                    if next_i_lo_ok = '1' and next_i_hi_ok = '1' and next_d_ok = '1' then
                        state <= S_STEP;
                    end if;

                when S_STEP =>
                    -- core_en is '1' for this single cycle; advance pipeline once.
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end architecture rtl;
