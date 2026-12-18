library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        csr_addr    : in  std_logic_vector(11 downto 0);
        csr_op      : in  std_logic_vector(2 downto 0);
        csr_wdata   : in  std_logic_vector(31 downto 0);
        csr_we_req  : in  std_logic;
        csr_commit  : in  std_logic;
        fp_commit   : in  std_logic;
        fp_flags_in : in  std_logic_vector(4 downto 0);
        fp_dirty    : in  std_logic;
        trap_enter  : in  std_logic;
        trap_pc     : in  std_logic_vector(31 downto 0);
        trap_cause  : in  std_logic_vector(31 downto 0);
        trap_val    : in  std_logic_vector(31 downto 0);
        mret_exec   : in  std_logic;
        instret_inc : in  std_logic;
        csr_rdata   : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        frm_out     : out std_logic_vector(2 downto 0);
        fs_off_out  : out std_logic;
        mtvec_out   : out std_logic_vector(31 downto 0);
        mepc_out    : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    constant C_MISA : std_logic_vector(31 downto 0) := x"40001124";

    signal fflags_reg   : std_logic_vector(4 downto 0);
    signal frm_reg      : std_logic_vector(2 downto 0);
    signal mstatus_mie  : std_logic;
    signal mstatus_mpie : std_logic;
    signal mstatus_fs   : std_logic_vector(1 downto 0);
    signal mtvec_reg    : std_logic_vector(31 downto 0);
    signal mscratch_reg : std_logic_vector(31 downto 0);
    signal mepc_reg     : std_logic_vector(31 downto 0);
    signal mcause_reg   : std_logic_vector(31 downto 0);
    signal mtval_reg    : std_logic_vector(31 downto 0);
    signal mcycle_reg   : unsigned(63 downto 0);
    signal minstret_reg : unsigned(63 downto 0);

    signal mstatus_word    : std_logic_vector(31 downto 0);
    signal csr_rdata_sig   : std_logic_vector(31 downto 0);
    signal csr_illegal_sig : std_logic;
    signal csr_new_val     : std_logic_vector(31 downto 0);
    signal do_csr_write    : std_logic;
begin
    -- Assemble mstatus with MPP hardwired to "11" and reserved fields zeroed
    mstatus_word <= (31 downto 15 => '0') & mstatus_fs & "11" & "000" & mstatus_mpie & "000" & mstatus_mie & "000";

    -- Continuous status outputs
    frm_out    <= frm_reg;
    fs_off_out <= '1' when mstatus_fs = "00" else '0';
    mtvec_out  <= mtvec_reg(31 downto 2) & "00";
    mepc_out   <= mepc_reg(31 downto 1) & '0';
    csr_rdata  <= csr_rdata_sig;
    csr_illegal <= csr_illegal_sig;

    -- Combinational CSR read, legality check, and read-modify-write value
    comb_read_legal : process(
        csr_addr, csr_op, csr_wdata, csr_we_req,
        fflags_reg, frm_reg, mstatus_word, mstatus_fs,
        mtvec_reg, mscratch_reg, mepc_reg, mcause_reg, mtval_reg,
        mcycle_reg, minstret_reg, csr_rdata_sig
    )
        variable addr_implemented : std_logic;
        variable op_valid         : std_logic;
        variable fp_csr_blocked   : std_logic;
        variable ro_write_attempt : std_logic;
        variable rdata_v          : std_logic_vector(31 downto 0);
    begin
        addr_implemented := '1';
        rdata_v          := (others => '0');

        case csr_addr is
            when x"001" =>
                rdata_v := (31 downto 5 => '0') & fflags_reg;
            when x"002" =>
                rdata_v := (31 downto 3 => '0') & frm_reg;
            when x"003" =>
                rdata_v := (31 downto 8 => '0') & frm_reg & fflags_reg;
            when x"300" =>
                rdata_v := mstatus_word;
            when x"301" =>
                rdata_v := C_MISA;
            when x"305" =>
                rdata_v := mtvec_reg;
            when x"340" =>
                rdata_v := mscratch_reg;
            when x"341" =>
                rdata_v := mepc_reg(31 downto 1) & '0';
            when x"342" =>
                rdata_v := mcause_reg;
            when x"343" =>
                rdata_v := mtval_reg;
            when x"B00" | x"C00" =>
                rdata_v := std_logic_vector(mcycle_reg(31 downto 0));
            when x"B80" | x"C80" =>
                rdata_v := std_logic_vector(mcycle_reg(63 downto 32));
            when x"B02" | x"C02" =>
                rdata_v := std_logic_vector(minstret_reg(31 downto 0));
            when x"B82" | x"C82" =>
                rdata_v := std_logic_vector(minstret_reg(63 downto 32));
            when x"F14" =>
                rdata_v := (others => '0');
            when others =>
                addr_implemented := '0';
                rdata_v          := (others => '0');
        end case;

        csr_rdata_sig <= rdata_v;

        if csr_op = "001" or csr_op = "010" or csr_op = "011" or
           csr_op = "101" or csr_op = "110" or csr_op = "111" then
            op_valid := '1';
        else
            op_valid := '0';
        end if;

        if (csr_addr = x"001" or csr_addr = x"002" or csr_addr = x"003") and mstatus_fs = "00" then
            fp_csr_blocked := '1';
        else
            fp_csr_blocked := '0';
        end if;

        if csr_we_req = '1' and csr_addr(11 downto 10) = "11" then
            ro_write_attempt := '1';
        else
            ro_write_attempt := '0';
        end if;

        if op_valid = '0' or addr_implemented = '0' or fp_csr_blocked = '1' or ro_write_attempt = '1' then
            csr_illegal_sig <= '1';
        else
            csr_illegal_sig <= '0';
        end if;

        case csr_op is
            when "001" | "101" =>
                csr_new_val <= csr_wdata;
            when "010" | "110" =>
                csr_new_val <= csr_rdata_sig or csr_wdata;
            when "011" | "111" =>
                csr_new_val <= csr_rdata_sig and (not csr_wdata);
            when others =>
                csr_new_val <= csr_rdata_sig;
        end case;
    end process comb_read_legal;

    do_csr_write <= (not trap_enter) and (not mret_exec) and csr_commit and csr_we_req and (not csr_illegal_sig);

    -- Synchronous CSR state updates with asynchronous active-high reset
    seq_update : process(clk, rst)
    begin
        if rst = '1' then
            fflags_reg   <= (others => '0');
            frm_reg      <= (others => '0');
            mstatus_mie  <= '0';
            mstatus_mpie <= '0';
            mstatus_fs   <= "01";
            mtvec_reg    <= (others => '0');
            mscratch_reg <= (others => '0');
            mepc_reg     <= (others => '0');
            mcause_reg   <= (others => '0');
            mtval_reg    <= (others => '0');
            mcycle_reg   <= (others => '0');
            minstret_reg <= (others => '0');
        elsif rising_edge(clk) then
            -- 64-bit cycle counter: CSR write overrides increment on the targeted half
            if do_csr_write = '1' and csr_addr = x"B00" then
                mcycle_reg(31 downto 0) <= unsigned(csr_new_val);
            elsif do_csr_write = '1' and csr_addr = x"B80" then
                mcycle_reg(63 downto 32) <= unsigned(csr_new_val);
            else
                mcycle_reg <= mcycle_reg + 1;
            end if;

            -- 64-bit retired-instruction counter: suppressed on trap_enter, overridden by CSR write
            if do_csr_write = '1' and csr_addr = x"B02" then
                minstret_reg(31 downto 0) <= unsigned(csr_new_val);
            elsif do_csr_write = '1' and csr_addr = x"B82" then
                minstret_reg(63 downto 32) <= unsigned(csr_new_val);
            elsif trap_enter = '0' and instret_inc = '1' then
                minstret_reg <= minstret_reg + 1;
            end if;

            if trap_enter = '1' then
                mepc_reg     <= trap_pc(31 downto 1) & '0';
                mcause_reg   <= trap_cause;
                mtval_reg    <= trap_val;
                mstatus_mpie <= mstatus_mie;
                mstatus_mie  <= '0';
            elsif mret_exec = '1' then
                mstatus_mie  <= mstatus_mpie;
                mstatus_mpie <= '1';
            else
                -- Committed CSR writes
                if do_csr_write = '1' then
                    case csr_addr is
                        when x"001" =>
                            fflags_reg <= csr_new_val(4 downto 0);
                        when x"002" =>
                            frm_reg <= csr_new_val(2 downto 0);
                        when x"003" =>
                            frm_reg    <= csr_new_val(7 downto 5);
                            fflags_reg <= csr_new_val(4 downto 0);
                        when x"300" =>
                            mstatus_mie  <= csr_new_val(3);
                            mstatus_mpie <= csr_new_val(7);
                            mstatus_fs   <= csr_new_val(14 downto 13);
                        when x"305" =>
                            mtvec_reg <= csr_new_val;
                        when x"340" =>
                            mscratch_reg <= csr_new_val;
                        when x"341" =>
                            mepc_reg <= csr_new_val(31 downto 1) & '0';
                        when x"342" =>
                            mcause_reg <= csr_new_val;
                        when x"343" =>
                            mtval_reg <= csr_new_val;
                        when others =>
                            null;
                    end case;
                end if;

                -- Cumulative floating-point flags update
                if mstatus_fs /= "00" and fp_commit = '1' then
                    if do_csr_write = '0' or (csr_addr /= x"001" and csr_addr /= x"003") then
                        fflags_reg <= fflags_reg or fp_flags_in;
                    end if;
                end if;

                -- mstatus.FS dirty transition (explicit write to mstatus takes precedence)
                if not (do_csr_write = '1' and csr_addr = x"300") then
                    if mstatus_fs /= "00" then
                        if (do_csr_write = '1' and (csr_addr = x"001" or csr_addr = x"002" or csr_addr = x"003")) or
                           fp_dirty = '1' or (fp_commit = '1' and fp_flags_in /= "00000") then
                            mstatus_fs <= "11";
                        end if;
                    end if;
                end if;
            end if;
        end if;
    end process seq_update;
end rtl;
