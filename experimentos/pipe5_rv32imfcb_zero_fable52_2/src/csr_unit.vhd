library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        valid : in std_logic;
        pc : in std_logic_vector(31 downto 0);
        exc_valid : in std_logic;
        exc_cause : in std_logic_vector(4 downto 0);
        exc_tval : in std_logic_vector(31 downto 0);
        mret : in std_logic;
        csr_en : in std_logic;
        csr_op : in std_logic_vector(2 downto 0);
        csr_addr : in std_logic_vector(11 downto 0);
        csr_wdata : in std_logic_vector(31 downto 0);
        csr_src_zero : in std_logic;
        fp_flags_valid : in std_logic;
        fp_flags : in std_logic_vector(4 downto 0);
        fp_dirty : in std_logic;
        csr_rdata : out std_logic_vector(31 downto 0);
        trap_taken : out std_logic;
        redirect : out std_logic;
        redirect_pc : out std_logic_vector(31 downto 0);
        frm : out std_logic_vector(2 downto 0);
        fs_off : out std_logic
    );
end csr_unit;

architecture rtl of csr_unit is
    signal fflags_r   : std_logic_vector(4 downto 0);
    signal frm_r      : std_logic_vector(2 downto 0);
    signal mie_r      : std_logic;
    signal mpie_r     : std_logic;
    signal fs_r       : std_logic_vector(1 downto 0);
    signal mtvec_r    : std_logic_vector(31 downto 0);
    signal mscratch_r : std_logic_vector(31 downto 0);
    signal mepc_r     : std_logic_vector(31 downto 0);
    signal mcause_r   : std_logic_vector(31 downto 0);
    signal mtval_r    : std_logic_vector(31 downto 0);
    signal mcycle_r   : unsigned(63 downto 0);
    signal minstret_r : unsigned(63 downto 0);

    signal rdata_s     : std_logic_vector(31 downto 0);
    signal new_val     : std_logic_vector(31 downto 0);
    signal addr_exists : std_logic;
    signal addr_fp     : std_logic;
    signal addr_ro     : std_logic;
    signal write_eff   : std_logic;
    signal csr_illegal : std_logic;
    signal trap_s      : std_logic;
    signal do_mret     : std_logic;
    signal commit_s    : std_logic;
    signal csr_write   : std_logic;
begin

    -- Combinational CSR read (old value) and address existence decode
    read_proc : process(csr_addr, fflags_r, frm_r, mie_r, mpie_r, fs_r, mtvec_r,
                        mscratch_r, mepc_r, mcause_r, mtval_r, mcycle_r, minstret_r)
        variable v : std_logic_vector(31 downto 0);
        variable e : std_logic;
    begin
        v := (others => '0');
        e := '1';
        case csr_addr is
            when x"001" =>
                v(4 downto 0) := fflags_r;
            when x"002" =>
                v(2 downto 0) := frm_r;
            when x"003" =>
                v(7 downto 5) := frm_r;
                v(4 downto 0) := fflags_r;
            when x"300" =>
                v(3) := mie_r;
                v(7) := mpie_r;
                v(12 downto 11) := "11";
                v(14 downto 13) := fs_r;
            when x"301" =>
                v := x"40001126";
            when x"304" | x"344" =>
                v := (others => '0');
            when x"305" =>
                v := mtvec_r;
            when x"340" =>
                v := mscratch_r;
            when x"341" =>
                v := mepc_r;
            when x"342" =>
                v := mcause_r;
            when x"343" =>
                v := mtval_r;
            when x"B00" | x"C00" =>
                v := std_logic_vector(mcycle_r(31 downto 0));
            when x"B80" | x"C80" =>
                v := std_logic_vector(mcycle_r(63 downto 32));
            when x"B02" | x"C02" =>
                v := std_logic_vector(minstret_r(31 downto 0));
            when x"B82" | x"C82" =>
                v := std_logic_vector(minstret_r(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" =>
                v := (others => '0');
            when others =>
                v := (others => '0');
                e := '0';
        end case;
        rdata_s <= v;
        addr_exists <= e;
    end process;

    addr_fp <= '1' when (csr_addr = x"001" or csr_addr = x"002" or csr_addr = x"003") else '0';
    addr_ro <= '1' when csr_addr(11 downto 10) = "11" else '0';

    write_eff <= '1' when (csr_op(1 downto 0) = "01") or
                          ((csr_op(1 downto 0) = "10" or csr_op(1 downto 0) = "11")
                           and csr_src_zero = '0')
                 else '0';

    new_val <= csr_wdata when csr_op(1 downto 0) = "01" else
               (rdata_s or csr_wdata) when csr_op(1 downto 0) = "10" else
               (rdata_s and (not csr_wdata)) when csr_op(1 downto 0) = "11" else
               rdata_s;

    csr_illegal <= '1' when csr_en = '1' and
                            (addr_exists = '0' or
                             (write_eff = '1' and addr_ro = '1') or
                             (addr_fp = '1' and fs_r = "00"))
                   else '0';

    trap_s    <= '1' when valid = '1' and (exc_valid = '1' or csr_illegal = '1') else '0';
    do_mret   <= '1' when valid = '1' and mret = '1' and trap_s = '0' else '0';
    commit_s  <= '1' when valid = '1' and trap_s = '0' else '0';
    csr_write <= '1' when commit_s = '1' and csr_en = '1' and write_eff = '1' else '0';

    -- Outputs
    csr_rdata   <= rdata_s;
    trap_taken  <= trap_s;
    redirect    <= trap_s or do_mret;
    redirect_pc <= (mtvec_r(31 downto 2) & "00") when trap_s = '1' else mepc_r;
    frm         <= frm_r;
    fs_off      <= '1' when fs_r = "00" else '0';

    -- State update
    state_proc : process(clk, rst)
        variable wr_mcycle   : boolean;
        variable wr_minstret : boolean;
        variable wr_fflags   : boolean;
        variable wr_fpcsr    : boolean;
        variable wr_mstatus  : boolean;
    begin
        if rst = '1' then
            fflags_r   <= (others => '0');
            frm_r      <= (others => '0');
            mie_r      <= '0';
            mpie_r     <= '0';
            fs_r       <= "01";
            mtvec_r    <= (others => '0');
            mscratch_r <= (others => '0');
            mepc_r     <= (others => '0');
            mcause_r   <= (others => '0');
            mtval_r    <= (others => '0');
            mcycle_r   <= (others => '0');
            minstret_r <= (others => '0');
        elsif rising_edge(clk) then
            wr_mcycle   := false;
            wr_minstret := false;
            wr_fflags   := false;
            wr_fpcsr    := false;
            wr_mstatus  := false;

            if trap_s = '1' then
                mepc_r <= pc(31 downto 1) & '0';
                if exc_valid = '1' then
                    mcause_r <= std_logic_vector(resize(unsigned(exc_cause), 32));
                else
                    mcause_r <= x"00000002";
                end if;
                mtval_r <= exc_tval;
                mpie_r  <= mie_r;
                mie_r   <= '0';
            elsif commit_s = '1' then
                -- mret effect (may be overridden by an explicit write below,
                -- which is outside the contract anyway)
                if do_mret = '1' then
                    mie_r  <= mpie_r;
                    mpie_r <= '1';
                end if;

                -- explicit CSR write
                if csr_write = '1' then
                    case csr_addr is
                        when x"001" =>
                            fflags_r <= new_val(4 downto 0);
                            wr_fflags := true;
                            wr_fpcsr := true;
                        when x"002" =>
                            frm_r <= new_val(2 downto 0);
                            wr_fpcsr := true;
                        when x"003" =>
                            frm_r <= new_val(7 downto 5);
                            fflags_r <= new_val(4 downto 0);
                            wr_fflags := true;
                            wr_fpcsr := true;
                        when x"300" =>
                            mie_r  <= new_val(3);
                            mpie_r <= new_val(7);
                            fs_r   <= new_val(14 downto 13);
                            wr_mstatus := true;
                        when x"305" =>
                            mtvec_r <= new_val;
                        when x"340" =>
                            mscratch_r <= new_val;
                        when x"341" =>
                            mepc_r <= new_val(31 downto 1) & '0';
                        when x"342" =>
                            mcause_r <= new_val;
                        when x"343" =>
                            mtval_r <= new_val;
                        when x"B00" =>
                            mcycle_r(31 downto 0) <= unsigned(new_val);
                            wr_mcycle := true;
                        when x"B80" =>
                            mcycle_r(63 downto 32) <= unsigned(new_val);
                            wr_mcycle := true;
                        when x"B02" =>
                            minstret_r(31 downto 0) <= unsigned(new_val);
                            wr_minstret := true;
                        when x"B82" =>
                            minstret_r(63 downto 32) <= unsigned(new_val);
                            wr_minstret := true;
                        when others =>
                            null;
                    end case;
                end if;

                -- flag accumulation
                if fp_flags_valid = '1' and not wr_fflags then
                    fflags_r <= fflags_r or fp_flags;
                end if;

                -- FS dirty tracking
                if not wr_mstatus and fs_r /= "00" then
                    if fp_dirty = '1' or
                       (fp_flags_valid = '1' and fp_flags /= "00000") or
                       wr_fpcsr then
                        fs_r <= "11";
                    end if;
                end if;

                -- retired instruction counter
                if not wr_minstret then
                    minstret_r <= minstret_r + 1;
                end if;
            end if;

            -- cycle counter
            if not wr_mcycle then
                mcycle_r <= mcycle_r + 1;
            end if;
        end if;
    end process;

end rtl;
