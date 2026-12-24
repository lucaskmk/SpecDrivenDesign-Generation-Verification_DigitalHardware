library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        valid : in std_logic;
        pc : in std_logic_vector(31 downto 0);
        raw_instr : in std_logic_vector(31 downto 0);
        mem_addr : in std_logic_vector(31 downto 0);
        is_csr : in std_logic;
        csr_write : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        csr_addr : in std_logic_vector(11 downto 0);
        csr_wdata : in std_logic_vector(31 downto 0);
        csr_rdata : out std_logic_vector(31 downto 0);
        illegal : in std_logic;
        is_ecall : in std_logic;
        is_ebreak : in std_logic;
        is_mret : in std_logic;
        load_misaligned : in std_logic;
        store_misaligned : in std_logic;
        fp_we : in std_logic;
        fp_flags_we : in std_logic;
        fp_flags : in std_logic_vector(4 downto 0);
        frm : out std_logic_vector(2 downto 0);
        fs : out std_logic_vector(1 downto 0);
        trap : out std_logic;
        redirect : out std_logic;
        redirect_pc : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    constant MISA_VALUE : std_logic_vector(31 downto 0) := x"40001126";

    -- Architectural state
    signal fflags_q : std_logic_vector(4 downto 0);
    signal frm_q : std_logic_vector(2 downto 0);
    signal mie_q : std_logic;
    signal mpie_q : std_logic;
    signal fs_q : std_logic_vector(1 downto 0);
    signal mtvec_q : std_logic_vector(31 downto 0);
    signal mscratch_q : std_logic_vector(31 downto 0);
    signal mepc_q : std_logic_vector(31 downto 0);
    signal mcause_q : std_logic_vector(31 downto 0);
    signal mtval_q : std_logic_vector(31 downto 0);
    signal mcycle_q : unsigned(63 downto 0);
    signal minstret_q : unsigned(63 downto 0);

    -- Combinational signals
    signal rdata : std_logic_vector(31 downto 0);
    signal csr_exists : std_logic;
    signal csr_read_only : std_logic;
    signal csr_is_fp : std_logic;
    signal csr_illegal : std_logic;
    signal trap_i : std_logic;
    signal trap_cause : std_logic_vector(31 downto 0);
    signal trap_value : std_logic_vector(31 downto 0);
    signal commit : std_logic;
    signal mret_taken : std_logic;
    signal write_en : std_logic;
    signal new_value : std_logic_vector(31 downto 0);
begin

    -- CSR read multiplexer and address classification
    read_proc : process(all)
    begin
        rdata <= (others => '0');
        csr_exists <= '1';
        csr_read_only <= '0';
        csr_is_fp <= '0';
        case csr_addr is
            when x"001" =>
                rdata(4 downto 0) <= fflags_q;
                csr_is_fp <= '1';
            when x"002" =>
                rdata(2 downto 0) <= frm_q;
                csr_is_fp <= '1';
            when x"003" =>
                rdata(7 downto 5) <= frm_q;
                rdata(4 downto 0) <= fflags_q;
                csr_is_fp <= '1';
            when x"300" =>
                rdata(14 downto 13) <= fs_q;
                rdata(12 downto 11) <= "11";
                rdata(7) <= mpie_q;
                rdata(3) <= mie_q;
            when x"301" =>
                rdata <= MISA_VALUE;
            when x"305" =>
                rdata <= mtvec_q;
            when x"340" =>
                rdata <= mscratch_q;
            when x"341" =>
                rdata <= mepc_q;
            when x"342" =>
                rdata <= mcause_q;
            when x"343" =>
                rdata <= mtval_q;
            when x"B00" =>
                rdata <= std_logic_vector(mcycle_q(31 downto 0));
            when x"B80" =>
                rdata <= std_logic_vector(mcycle_q(63 downto 32));
            when x"B02" =>
                rdata <= std_logic_vector(minstret_q(31 downto 0));
            when x"B82" =>
                rdata <= std_logic_vector(minstret_q(63 downto 32));
            when x"C00" =>
                rdata <= std_logic_vector(mcycle_q(31 downto 0));
                csr_read_only <= '1';
            when x"C80" =>
                rdata <= std_logic_vector(mcycle_q(63 downto 32));
                csr_read_only <= '1';
            when x"C02" =>
                rdata <= std_logic_vector(minstret_q(31 downto 0));
                csr_read_only <= '1';
            when x"C82" =>
                rdata <= std_logic_vector(minstret_q(63 downto 32));
                csr_read_only <= '1';
            when x"F14" =>
                csr_read_only <= '1';
            when others =>
                csr_exists <= '0';
        end case;
    end process;

    -- CSR access legality
    legality_proc : process(all)
    begin
        csr_illegal <= '0';
        if is_csr = '1' then
            if csr_exists = '0' then
                csr_illegal <= '1';
            elsif csr_write = '1' and csr_read_only = '1' then
                csr_illegal <= '1';
            elsif csr_is_fp = '1' and fs_q = "00" then
                csr_illegal <= '1';
            end if;
        end if;
    end process;

    -- Trap detection with fixed priority
    trap_proc : process(all)
    begin
        trap_i <= '0';
        trap_cause <= (others => '0');
        trap_value <= (others => '0');
        if valid = '1' then
            if illegal = '1' or csr_illegal = '1' then
                trap_i <= '1';
                trap_cause <= x"00000002";
                trap_value <= raw_instr;
            elsif is_ebreak = '1' then
                trap_i <= '1';
                trap_cause <= x"00000003";
                trap_value <= pc;
            elsif is_ecall = '1' then
                trap_i <= '1';
                trap_cause <= x"0000000B";
            elsif load_misaligned = '1' then
                trap_i <= '1';
                trap_cause <= x"00000004";
                trap_value <= mem_addr;
            elsif store_misaligned = '1' then
                trap_i <= '1';
                trap_cause <= x"00000006";
                trap_value <= mem_addr;
            end if;
        end if;
    end process;

    commit <= '1' when valid = '1' and trap_i = '0' else '0';
    mret_taken <= '1' when commit = '1' and is_mret = '1' else '0';
    write_en <= '1' when commit = '1' and is_csr = '1' and csr_write = '1'
                         and funct3(1 downto 0) /= "00" else '0';

    -- Write, set or clear operation on the full read value
    write_value_proc : process(all)
    begin
        case funct3(1 downto 0) is
            when "01" =>
                new_value <= csr_wdata;
            when "10" =>
                new_value <= rdata or csr_wdata;
            when "11" =>
                new_value <= rdata and (not csr_wdata);
            when others =>
                new_value <= rdata;
        end case;
    end process;

    -- Redirect selection
    redirect_proc : process(all)
    begin
        redirect <= '0';
        redirect_pc <= (others => '0');
        if trap_i = '1' then
            redirect <= '1';
            redirect_pc <= mtvec_q(31 downto 2) & "00";
        elsif mret_taken = '1' then
            redirect <= '1';
            redirect_pc <= mepc_q;
        end if;
    end process;

    csr_rdata <= rdata;
    trap <= trap_i;
    frm <= frm_q;
    fs <= fs_q;

    -- State update; later assignments override earlier ones
    state_proc : process(clk, rst)
    begin
        if rst = '1' then
            fflags_q <= (others => '0');
            frm_q <= (others => '0');
            mie_q <= '0';
            mpie_q <= '0';
            fs_q <= "01";
            mtvec_q <= (others => '0');
            mscratch_q <= (others => '0');
            mepc_q <= (others => '0');
            mcause_q <= (others => '0');
            mtval_q <= (others => '0');
            mcycle_q <= (others => '0');
            minstret_q <= (others => '0');
        elsif rising_edge(clk) then
            mcycle_q <= mcycle_q + 1;

            if trap_i = '1' then
                mepc_q <= pc(31 downto 1) & '0';
                mcause_q <= trap_cause;
                mtval_q <= trap_value;
                mpie_q <= mie_q;
                mie_q <= '0';
            elsif commit = '1' then
                minstret_q <= minstret_q + 1;

                if mret_taken = '1' then
                    mie_q <= mpie_q;
                    mpie_q <= '1';
                end if;

                if fp_flags_we = '1' then
                    fflags_q <= fflags_q or fp_flags;
                    if (fp_flags and (not fflags_q)) /= "00000" then
                        fs_q <= "11";
                    end if;
                end if;
                if fp_we = '1' then
                    fs_q <= "11";
                end if;

                if write_en = '1' then
                    case csr_addr is
                        when x"001" =>
                            fflags_q <= new_value(4 downto 0);
                            fs_q <= "11";
                        when x"002" =>
                            frm_q <= new_value(2 downto 0);
                            fs_q <= "11";
                        when x"003" =>
                            frm_q <= new_value(7 downto 5);
                            fflags_q <= new_value(4 downto 0);
                            fs_q <= "11";
                        when x"300" =>
                            fs_q <= new_value(14 downto 13);
                            mpie_q <= new_value(7);
                            mie_q <= new_value(3);
                        when x"305" =>
                            mtvec_q <= new_value;
                        when x"340" =>
                            mscratch_q <= new_value;
                        when x"341" =>
                            mepc_q <= new_value(31 downto 1) & '0';
                        when x"342" =>
                            mcause_q <= new_value;
                        when x"343" =>
                            mtval_q <= new_value;
                        -- A counter write replaces the whole increment
                        when x"B00" =>
                            mcycle_q <= mcycle_q(63 downto 32) & unsigned(new_value);
                        when x"B80" =>
                            mcycle_q <= unsigned(new_value) & mcycle_q(31 downto 0);
                        when x"B02" =>
                            minstret_q <= minstret_q(63 downto 32) & unsigned(new_value);
                        when x"B82" =>
                            minstret_q <= unsigned(new_value) & minstret_q(31 downto 0);
                        when others =>
                            null;
                    end case;
                end if;
            end if;
        end if;
    end process;

end rtl;
