library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        csr_valid : in std_logic;
        csr_op : in std_logic_vector(1 downto 0);
        csr_addr : in std_logic_vector(11 downto 0);
        csr_wdata : in std_logic_vector(31 downto 0);
        csr_src_nonzero : in std_logic;
        csr_rdata : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        trap_take : in std_logic;
        trap_cause : in std_logic_vector(3 downto 0);
        trap_pc : in std_logic_vector(31 downto 0);
        trap_tval : in std_logic_vector(31 downto 0);
        mret_take : in std_logic;
        fflags_we : in std_logic;
        fflags_in : in std_logic_vector(4 downto 0);
        fp_dirty : in std_logic;
        retire : in std_logic;
        trap_vector : out std_logic_vector(31 downto 0);
        mepc_out : out std_logic_vector(31 downto 0);
        frm_out : out std_logic_vector(2 downto 0);
        fs_off : out std_logic
    );
end csr_unit;

architecture rtl of csr_unit is
    constant CSR_FFLAGS    : std_logic_vector(11 downto 0) := x"001";
    constant CSR_FRM       : std_logic_vector(11 downto 0) := x"002";
    constant CSR_FCSR      : std_logic_vector(11 downto 0) := x"003";
    constant CSR_MSTATUS   : std_logic_vector(11 downto 0) := x"300";
    constant CSR_MISA      : std_logic_vector(11 downto 0) := x"301";
    constant CSR_MTVEC     : std_logic_vector(11 downto 0) := x"305";
    constant CSR_MSCRATCH  : std_logic_vector(11 downto 0) := x"340";
    constant CSR_MEPC      : std_logic_vector(11 downto 0) := x"341";
    constant CSR_MCAUSE    : std_logic_vector(11 downto 0) := x"342";
    constant CSR_MTVAL     : std_logic_vector(11 downto 0) := x"343";
    constant CSR_MCYCLE    : std_logic_vector(11 downto 0) := x"B00";
    constant CSR_MCYCLEH   : std_logic_vector(11 downto 0) := x"B80";
    constant CSR_MINSTRET  : std_logic_vector(11 downto 0) := x"B02";
    constant CSR_MINSTRETH : std_logic_vector(11 downto 0) := x"B82";
    constant CSR_CYCLE     : std_logic_vector(11 downto 0) := x"C00";
    constant CSR_CYCLEH    : std_logic_vector(11 downto 0) := x"C80";
    constant CSR_INSTRET   : std_logic_vector(11 downto 0) := x"C02";
    constant CSR_INSTRETH  : std_logic_vector(11 downto 0) := x"C82";
    constant CSR_MHARTID   : std_logic_vector(11 downto 0) := x"F14";

    constant MISA_VALUE : std_logic_vector(31 downto 0) := x"40001124";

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

    signal read_value    : std_logic_vector(31 downto 0);
    signal new_value     : std_logic_vector(31 downto 0);
    signal known_addr    : std_logic;
    signal fp_addr       : std_logic;
    signal write_attempt : std_logic;
    signal illegal_i     : std_logic;
    signal write_en      : std_logic;
begin

    read_proc : process(all)
    begin
        read_value <= (others => '0');
        known_addr <= '1';
        case csr_addr is
            when CSR_FFLAGS =>
                read_value(4 downto 0) <= fflags_r;
            when CSR_FRM =>
                read_value(2 downto 0) <= frm_r;
            when CSR_FCSR =>
                read_value(7 downto 5) <= frm_r;
                read_value(4 downto 0) <= fflags_r;
            when CSR_MSTATUS =>
                read_value(3) <= mie_r;
                read_value(7) <= mpie_r;
                read_value(12 downto 11) <= "11";
                read_value(14 downto 13) <= fs_r;
            when CSR_MISA =>
                read_value <= MISA_VALUE;
            when CSR_MTVEC =>
                read_value <= mtvec_r;
            when CSR_MSCRATCH =>
                read_value <= mscratch_r;
            when CSR_MEPC =>
                read_value <= mepc_r;
            when CSR_MCAUSE =>
                read_value <= mcause_r;
            when CSR_MTVAL =>
                read_value <= mtval_r;
            when CSR_MCYCLE | CSR_CYCLE =>
                read_value <= std_logic_vector(mcycle_r(31 downto 0));
            when CSR_MCYCLEH | CSR_CYCLEH =>
                read_value <= std_logic_vector(mcycle_r(63 downto 32));
            when CSR_MINSTRET | CSR_INSTRET =>
                read_value <= std_logic_vector(minstret_r(31 downto 0));
            when CSR_MINSTRETH | CSR_INSTRETH =>
                read_value <= std_logic_vector(minstret_r(63 downto 32));
            when CSR_MHARTID =>
                read_value <= (others => '0');
            when others =>
                known_addr <= '0';
        end case;
    end process;

    fp_addr <= '1' when csr_addr = CSR_FFLAGS or csr_addr = CSR_FRM or csr_addr = CSR_FCSR
               else '0';

    write_attempt <= '1' when csr_op = "01" or
                              ((csr_op = "10" or csr_op = "11") and csr_src_nonzero = '1')
                     else '0';

    illegal_i <= '1' when csr_valid = '1' and
                          (known_addr = '0' or
                           (write_attempt = '1' and csr_addr(11 downto 10) = "11") or
                           (fp_addr = '1' and fs_r = "00"))
                 else '0';

    write_en <= '1' when csr_valid = '1' and write_attempt = '1' and
                         illegal_i = '0' and trap_take = '0'
                else '0';

    with csr_op select new_value <=
        csr_wdata                    when "01",
        read_value or csr_wdata      when "10",
        read_value and not csr_wdata when "11",
        read_value                   when others;

    state_proc : process(clk, rst)
        variable dirty         : boolean;
        variable mstatus_write : boolean;
        variable cycle_write   : boolean;
        variable instret_write : boolean;
    begin
        if rst = '1' then
            fflags_r <= (others => '0');
            frm_r <= (others => '0');
            mie_r <= '0';
            mpie_r <= '0';
            fs_r <= "01";
            mtvec_r <= (others => '0');
            mscratch_r <= (others => '0');
            mepc_r <= (others => '0');
            mcause_r <= (others => '0');
            mtval_r <= (others => '0');
            mcycle_r <= (others => '0');
            minstret_r <= (others => '0');
        elsif rising_edge(clk) then
            dirty := false;
            mstatus_write := false;
            cycle_write := false;
            instret_write := false;

            if trap_take = '1' then
                mepc_r <= trap_pc(31 downto 1) & '0';
                mcause_r <= x"0000000" & trap_cause;
                mtval_r <= trap_tval;
                mpie_r <= mie_r;
                mie_r <= '0';
            else
                if fp_dirty = '1' then
                    dirty := true;
                end if;
                if fflags_we = '1' then
                    fflags_r <= fflags_r or fflags_in;
                    if fflags_in /= "00000" then
                        dirty := true;
                    end if;
                end if;

                -- An explicit CSR write overrides flag accumulation
                if write_en = '1' then
                    case csr_addr is
                        when CSR_FFLAGS =>
                            fflags_r <= new_value(4 downto 0);
                            dirty := true;
                        when CSR_FRM =>
                            frm_r <= new_value(2 downto 0);
                            dirty := true;
                        when CSR_FCSR =>
                            frm_r <= new_value(7 downto 5);
                            fflags_r <= new_value(4 downto 0);
                            dirty := true;
                        when CSR_MSTATUS =>
                            mie_r <= new_value(3);
                            mpie_r <= new_value(7);
                            fs_r <= new_value(14 downto 13);
                            mstatus_write := true;
                        when CSR_MTVEC =>
                            mtvec_r <= new_value;
                        when CSR_MSCRATCH =>
                            mscratch_r <= new_value;
                        when CSR_MEPC =>
                            mepc_r <= new_value(31 downto 1) & '0';
                        when CSR_MCAUSE =>
                            mcause_r <= new_value;
                        when CSR_MTVAL =>
                            mtval_r <= new_value;
                        when CSR_MCYCLE =>
                            mcycle_r(31 downto 0) <= unsigned(new_value);
                            cycle_write := true;
                        when CSR_MCYCLEH =>
                            mcycle_r(63 downto 32) <= unsigned(new_value);
                            cycle_write := true;
                        when CSR_MINSTRET =>
                            minstret_r(31 downto 0) <= unsigned(new_value);
                            instret_write := true;
                        when CSR_MINSTRETH =>
                            minstret_r(63 downto 32) <= unsigned(new_value);
                            instret_write := true;
                        when others =>
                            null;
                    end case;
                end if;

                -- MRET determines MIE/MPIE even with a simultaneous mstatus write
                if mret_take = '1' then
                    mie_r <= mpie_r;
                    mpie_r <= '1';
                end if;

                if dirty and not mstatus_write and fs_r /= "00" then
                    fs_r <= "11";
                end if;
            end if;

            if not cycle_write then
                mcycle_r <= mcycle_r + 1;
            end if;
            if retire = '1' and trap_take = '0' and not instret_write then
                minstret_r <= minstret_r + 1;
            end if;
        end if;
    end process;

    csr_rdata <= read_value;
    csr_illegal <= illegal_i;
    trap_vector <= mtvec_r(31 downto 2) & "00";
    mepc_out <= mepc_r;
    frm_out <= frm_r;
    fs_off <= '1' when fs_r = "00" else '0';

end rtl;
