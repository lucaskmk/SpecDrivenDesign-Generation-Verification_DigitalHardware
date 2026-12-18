library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        csr_addr    : in  std_logic_vector(11 downto 0);
        csr_op      : in  std_logic_vector(2 downto 0);
        is_csr      : in  std_logic;
        rs1_addr    : in  std_logic_vector(4 downto 0);
        rs1_data    : in  std_logic_vector(31 downto 0);
        trap_enter  : in  std_logic;
        trap_cause  : in  std_logic_vector(31 downto 0);
        trap_pc     : in  std_logic_vector(31 downto 0);
        trap_val    : in  std_logic_vector(31 downto 0);
        is_mret     : in  std_logic;
        instret_inc : in  std_logic;
        csr_rdata   : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        mtvec_out   : out std_logic_vector(31 downto 0);
        mepc_out    : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    constant CSR_MSTATUS   : std_logic_vector(11 downto 0) := x"300";
    constant CSR_MISA      : std_logic_vector(11 downto 0) := x"301";
    constant CSR_MTVEC     : std_logic_vector(11 downto 0) := x"305";
    constant CSR_MSCRATCH  : std_logic_vector(11 downto 0) := x"340";
    constant CSR_MEPC      : std_logic_vector(11 downto 0) := x"341";
    constant CSR_MCAUSE    : std_logic_vector(11 downto 0) := x"342";
    constant CSR_MTVAL     : std_logic_vector(11 downto 0) := x"343";
    constant CSR_MCYCLE    : std_logic_vector(11 downto 0) := x"B00";
    constant CSR_MINSTRET  : std_logic_vector(11 downto 0) := x"B02";
    constant CSR_MCYCLEH   : std_logic_vector(11 downto 0) := x"B80";
    constant CSR_MINSTRETH : std_logic_vector(11 downto 0) := x"B82";
    constant CSR_CYCLE     : std_logic_vector(11 downto 0) := x"C00";
    constant CSR_INSTRET   : std_logic_vector(11 downto 0) := x"C02";
    constant CSR_CYCLEH    : std_logic_vector(11 downto 0) := x"C80";
    constant CSR_INSTRETH  : std_logic_vector(11 downto 0) := x"C82";
    constant CSR_MHARTID   : std_logic_vector(11 downto 0) := x"F14";

    constant MISA_VALUE    : std_logic_vector(31 downto 0) := x"40001104";

    signal mstatus_mie_q  : std_logic;
    signal mstatus_mpie_q : std_logic;
    signal mtvec_q        : std_logic_vector(31 downto 0);
    signal mscratch_q     : std_logic_vector(31 downto 0);
    signal mepc_q         : std_logic_vector(31 downto 0);
    signal mcause_q       : std_logic_vector(31 downto 0);
    signal mtval_q        : std_logic_vector(31 downto 0);
    signal mcycle_q       : unsigned(63 downto 0);
    signal minstret_q     : unsigned(63 downto 0);

    signal csr_rdata_c    : std_logic_vector(31 downto 0);
    signal csr_wdata_c    : std_logic_vector(31 downto 0);
    signal csr_we_c       : std_logic;
    signal csr_illegal_c  : std_logic;
begin

    mtvec_out   <= mtvec_q(31 downto 2) & "00";
    mepc_out    <= mepc_q(31 downto 1) & '0';
    csr_rdata   <= csr_rdata_c;
    csr_illegal <= csr_illegal_c;

    -- Combinational CSR readback, write data computation, and legality check
    comb_proc : process(
        csr_addr, csr_op, is_csr, rs1_addr, rs1_data,
        mstatus_mie_q, mstatus_mpie_q, mtvec_q, mscratch_q,
        mepc_q, mcause_q, mtval_q, mcycle_q, minstret_q
    )
        variable rdata_v          : std_logic_vector(31 downto 0);
        variable wdata_v          : std_logic_vector(31 downto 0);
        variable zimm_v           : std_logic_vector(31 downto 0);
        variable addr_valid_v     : std_logic;
        variable op_valid_v       : std_logic;
        variable eff_write_v      : std_logic;
        variable is_ro_v          : std_logic;
        variable illegal_v        : std_logic;
        variable rs1_nonzero_v    : std_logic;
    begin
        rdata_v       := (others => '0');
        wdata_v       := (others => '0');
        addr_valid_v  := '1';
        op_valid_v    := '0';
        eff_write_v   := '0';
        illegal_v     := '0';

        zimm_v := (31 downto 5 => '0') & rs1_addr;
        if rs1_addr /= "00000" then
            rs1_nonzero_v := '1';
        else
            rs1_nonzero_v := '0';
        end if;

        if csr_addr(11 downto 10) = "11" then
            is_ro_v := '1';
        else
            is_ro_v := '0';
        end if;

        case csr_addr is
            when CSR_MSTATUS =>
                rdata_v := (31 downto 13 => '0') & "11" & "000" &
                           mstatus_mpie_q & "000" & mstatus_mie_q & "000";
            when CSR_MISA =>
                rdata_v := MISA_VALUE;
            when CSR_MTVEC =>
                rdata_v := mtvec_q;
            when CSR_MSCRATCH =>
                rdata_v := mscratch_q;
            when CSR_MEPC =>
                rdata_v := mepc_q(31 downto 1) & '0';
            when CSR_MCAUSE =>
                rdata_v := mcause_q;
            when CSR_MTVAL =>
                rdata_v := mtval_q;
            when CSR_MCYCLE | CSR_CYCLE =>
                rdata_v := std_logic_vector(mcycle_q(31 downto 0));
            when CSR_MCYCLEH | CSR_CYCLEH =>
                rdata_v := std_logic_vector(mcycle_q(63 downto 32));
            when CSR_MINSTRET | CSR_INSTRET =>
                rdata_v := std_logic_vector(minstret_q(31 downto 0));
            when CSR_MINSTRETH | CSR_INSTRETH =>
                rdata_v := std_logic_vector(minstret_q(63 downto 32));
            when CSR_MHARTID =>
                rdata_v := (others => '0');
            when others =>
                rdata_v      := (others => '0');
                addr_valid_v := '0';
        end case;

        case csr_op is
            when "001" => -- CSRRW
                op_valid_v  := '1';
                eff_write_v := '1';
                wdata_v     := rs1_data;
            when "010" => -- CSRRS
                op_valid_v  := '1';
                eff_write_v := rs1_nonzero_v;
                wdata_v     := rdata_v or rs1_data;
            when "011" => -- CSRRC
                op_valid_v  := '1';
                eff_write_v := rs1_nonzero_v;
                wdata_v     := rdata_v and (not rs1_data);
            when "101" => -- CSRRWI
                op_valid_v  := '1';
                eff_write_v := '1';
                wdata_v     := zimm_v;
            when "110" => -- CSRRSI
                op_valid_v  := '1';
                eff_write_v := rs1_nonzero_v;
                wdata_v     := rdata_v or zimm_v;
            when "111" => -- CSRRCI
                op_valid_v  := '1';
                eff_write_v := rs1_nonzero_v;
                wdata_v     := rdata_v and (not zimm_v);
            when others => -- "000" and "100" are unencoded for Zicsr
                op_valid_v  := '0';
                eff_write_v := '0';
                wdata_v     := (others => '0');
        end case;

        if is_csr = '1' then
            if op_valid_v = '0' or addr_valid_v = '0' or (eff_write_v = '1' and is_ro_v = '1') then
                illegal_v := '1';
            end if;
        end if;

        csr_rdata_c   <= rdata_v;
        csr_wdata_c   <= wdata_v;
        csr_illegal_c <= illegal_v;
        csr_we_c      <= is_csr and eff_write_v and (not illegal_v);
    end process comb_proc;

    -- Synchronous CSR state updates with asynchronous active-high reset
    seq_proc : process(clk, rst)
        variable mcycle_next_v   : unsigned(63 downto 0);
        variable minstret_next_v : unsigned(63 downto 0);
        variable csr_commit_v    : std_logic;
    begin
        if rst = '1' then
            mstatus_mie_q  <= '0';
            mstatus_mpie_q <= '0';
            mtvec_q        <= (others => '0');
            mscratch_q     <= (others => '0');
            mepc_q         <= (others => '0');
            mcause_q       <= (others => '0');
            mtval_q        <= (others => '0');
            mcycle_q       <= (others => '0');
            minstret_q     <= (others => '0');
        elsif rising_edge(clk) then
            mcycle_next_v := mcycle_q + 1;

            if instret_inc = '1' and trap_enter = '0' then
                minstret_next_v := minstret_q + 1;
            else
                minstret_next_v := minstret_q;
            end if;

            csr_commit_v := '0';
            if trap_enter = '0' and is_mret = '0' and csr_we_c = '1' then
                csr_commit_v := '1';
            end if;

            -- Default counter advances
            mcycle_q   <= mcycle_next_v;
            minstret_q <= minstret_next_v;

            if trap_enter = '1' then
                mepc_q         <= trap_pc(31 downto 1) & '0';
                mcause_q       <= '0' & trap_cause(30 downto 0);
                mtval_q        <= trap_val;
                mstatus_mpie_q <= mstatus_mie_q;
                mstatus_mie_q  <= '0';
            elsif is_mret = '1' then
                mstatus_mie_q  <= mstatus_mpie_q;
                mstatus_mpie_q <= '1';
            elsif csr_commit_v = '1' then
                case csr_addr is
                    when CSR_MSTATUS =>
                        mstatus_mie_q  <= csr_wdata_c(3);
                        mstatus_mpie_q <= csr_wdata_c(7);
                    when CSR_MISA =>
                        null; -- Read-only WARL constant
                    when CSR_MTVEC =>
                        mtvec_q <= csr_wdata_c;
                    when CSR_MSCRATCH =>
                        mscratch_q <= csr_wdata_c;
                    when CSR_MEPC =>
                        mepc_q <= csr_wdata_c(31 downto 1) & '0';
                    when CSR_MCAUSE =>
                        mcause_q <= csr_wdata_c;
                    when CSR_MTVAL =>
                        mtval_q <= csr_wdata_c;
                    when CSR_MCYCLE =>
                        -- Explicit low write suppresses carry into mcycleh
                        mcycle_q(31 downto 0)  <= unsigned(csr_wdata_c);
                        mcycle_q(63 downto 32) <= mcycle_q(63 downto 32);
                    when CSR_MCYCLEH =>
                        mcycle_q(63 downto 32) <= unsigned(csr_wdata_c);
                    when CSR_MINSTRET =>
                        -- Explicit low write suppresses carry into minstreth
                        minstret_q(31 downto 0)  <= unsigned(csr_wdata_c);
                        minstret_q(63 downto 32) <= minstret_q(63 downto 32);
                    when CSR_MINSTRETH =>
                        minstret_q(63 downto 32) <= unsigned(csr_wdata_c);
                    when others =>
                        null;
                end case;
            end if;
        end if;
    end process seq_proc;

end rtl;
