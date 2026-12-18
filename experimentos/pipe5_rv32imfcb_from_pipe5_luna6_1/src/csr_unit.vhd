library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk                       : in  std_logic;
        rst                       : in  std_logic;
        instr                     : in  std_logic_vector(31 downto 0);
        pc                        : in  std_logic_vector(31 downto 0);
        valid                     : in  std_logic;
        rs1_data                  : in  std_logic_vector(31 downto 0);
        csr_commit                : in  std_logic;
        fp_flags_valid            : in  std_logic;
        fp_flags                  : in  std_logic_vector(4 downto 0);
        fp_state_dirty            : in  std_logic;
        external_exception_valid  : in  std_logic;
        external_exception_cause  : in  std_logic_vector(31 downto 0);
        external_exception_tval   : in  std_logic_vector(31 downto 0);
        retire_valid              : in  std_logic;
        csr_read_data             : out std_logic_vector(31 downto 0);
        csr_result_write          : out std_logic;
        csr_result                : out std_logic_vector(31 downto 0);
        csr_illegal               : out std_logic;
        trap_valid                : out std_logic;
        trap_cause                : out std_logic_vector(31 downto 0);
        trap_tval                 : out std_logic_vector(31 downto 0);
        trap_target               : out std_logic_vector(31 downto 0);
        mret                      : out std_logic;
        mret_target               : out std_logic_vector(31 downto 0);
        fs_enabled                : out std_logic;
        frm                       : out std_logic_vector(2 downto 0);
        mepc                      : out std_logic_vector(31 downto 0)
    );
end entity csr_unit;

architecture rtl of csr_unit is
    signal fflags_reg   : std_logic_vector(4 downto 0);
    signal frm_reg      : std_logic_vector(2 downto 0);
    signal mstatus_reg  : std_logic_vector(31 downto 0);
    signal mtvec_reg    : std_logic_vector(31 downto 0);
    signal mepc_reg     : std_logic_vector(31 downto 0);
    signal mcause_reg   : std_logic_vector(31 downto 0);
    signal mtval_reg    : std_logic_vector(31 downto 0);
    signal mscratch_reg : std_logic_vector(31 downto 0);
    signal mcycle_reg   : unsigned(63 downto 0);
    signal minstret_reg : unsigned(63 downto 0);

    signal csr_old_value       : std_logic_vector(31 downto 0);
    signal csr_access_legal    : std_logic;
    signal csr_write_requested : std_logic;
    signal csr_write_value     : std_logic_vector(31 downto 0);
    signal csr_write_enable    : std_logic;
    signal csr_write_address   : std_logic_vector(11 downto 0);
    signal fp_csr_write        : std_logic;
    signal internal_illegal    : std_logic;
    signal internal_trap       : std_logic;
    signal internal_cause      : std_logic_vector(31 downto 0);
    signal internal_tval       : std_logic_vector(31 downto 0);
    signal trap_active         : std_logic;
    signal mret_active         : std_logic;
begin
    fs_enabled <= '1' when mstatus_reg(14 downto 13) /= "00" else '0';
    frm <= frm_reg;
    mepc <= mepc_reg(31 downto 1) & '0';

    process(all)
        variable address_v            : std_logic_vector(11 downto 0);
        variable old_value_v          : std_logic_vector(31 downto 0);
        variable address_exists_v     : boolean;
        variable csr_opcode_v         : boolean;
        variable write_request_v      : boolean;
        variable write_value_v        : std_logic_vector(31 downto 0);
        variable csr_legal_v          : boolean;
        variable fp_opcode_v          : boolean;
        variable rounding_sensitive_v : boolean;
        variable effective_rm_v       : std_logic_vector(2 downto 0);
        variable rounding_illegal_v   : boolean;
        variable illegal_v            : boolean;
        variable trap_v               : boolean;
        variable cause_v              : std_logic_vector(31 downto 0);
        variable tval_v               : std_logic_vector(31 downto 0);
        variable mret_v               : boolean;
    begin
        address_v := instr(31 downto 20);
        old_value_v := (others => '0');
        address_exists_v := true;
        csr_opcode_v := instr(6 downto 0) = "1110011" and
                        instr(14 downto 12) /= "000";
        write_request_v := false;
        write_value_v := (others => '0');
        csr_legal_v := false;
        fp_opcode_v := false;
        rounding_sensitive_v := false;
        effective_rm_v := instr(14 downto 12);
        rounding_illegal_v := false;
        illegal_v := false;
        trap_v := false;
        cause_v := (others => '0');
        tval_v := (others => '0');
        mret_v := false;

        case address_v is
            when x"001" =>
                old_value_v(4 downto 0) := fflags_reg;
            when x"002" =>
                old_value_v(2 downto 0) := frm_reg;
            when x"003" =>
                old_value_v(7 downto 5) := frm_reg;
                old_value_v(4 downto 0) := fflags_reg;
            when x"300" =>
                old_value_v(3) := mstatus_reg(3);
                old_value_v(7) := mstatus_reg(7);
                old_value_v(12 downto 11) := "11";
                old_value_v(14 downto 13) := mstatus_reg(14 downto 13);
            when x"301" =>
                old_value_v := x"40001126";
            when x"305" =>
                old_value_v := mtvec_reg;
            when x"340" =>
                old_value_v := mscratch_reg;
            when x"341" =>
                old_value_v := mepc_reg(31 downto 1) & '0';
            when x"342" =>
                old_value_v := '0' & mcause_reg(30 downto 0);
            when x"343" =>
                old_value_v := mtval_reg;
            when x"B00" =>
                old_value_v := std_logic_vector(mcycle_reg(31 downto 0));
            when x"B80" =>
                old_value_v := std_logic_vector(mcycle_reg(63 downto 32));
            when x"B02" =>
                old_value_v := std_logic_vector(minstret_reg(31 downto 0));
            when x"B82" =>
                old_value_v := std_logic_vector(minstret_reg(63 downto 32));
            when x"C00" =>
                old_value_v := std_logic_vector(mcycle_reg(31 downto 0));
            when x"C80" =>
                old_value_v := std_logic_vector(mcycle_reg(63 downto 32));
            when x"C02" =>
                old_value_v := std_logic_vector(minstret_reg(31 downto 0));
            when x"C82" =>
                old_value_v := std_logic_vector(minstret_reg(63 downto 32));
            when x"F14" =>
                old_value_v := (others => '0');
            when others =>
                address_exists_v := false;
        end case;

        case instr(14 downto 12) is
            when "001" =>
                write_request_v := true;
                write_value_v := rs1_data;
            when "010" =>
                write_request_v := instr(19 downto 15) /= "00000";
                write_value_v := old_value_v or rs1_data;
            when "011" =>
                write_request_v := instr(19 downto 15) /= "00000";
                write_value_v := old_value_v and not rs1_data;
            when "101" =>
                write_request_v := true;
                write_value_v := (31 downto 5 => '0') & instr(19 downto 15);
            when "110" =>
                write_request_v := instr(19 downto 15) /= "00000";
                write_value_v := old_value_v or
                                 ((31 downto 5 => '0') & instr(19 downto 15));
            when "111" =>
                write_request_v := instr(19 downto 15) /= "00000";
                write_value_v := old_value_v and
                                 not ((31 downto 5 => '0') & instr(19 downto 15));
            when others =>
                write_request_v := false;
        end case;

        csr_legal_v := address_exists_v and
                       instr(14 downto 12) /= "000" and
                       instr(14 downto 12) /= "100";

        if (address_v = x"001" or address_v = x"002" or address_v = x"003") and
           mstatus_reg(14 downto 13) = "00" then
            csr_legal_v := false;
        end if;

        if write_request_v and address_v(11 downto 10) = "11" then
            csr_legal_v := false;
        end if;

        fp_opcode_v :=
            instr(6 downto 0) = "0000111" or
            instr(6 downto 0) = "0100111" or
            instr(6 downto 0) = "1000011" or
            instr(6 downto 0) = "1000111" or
            instr(6 downto 0) = "1001011" or
            instr(6 downto 0) = "1001111" or
            instr(6 downto 0) = "1010011";

        if instr(6 downto 0) = "1000011" or
           instr(6 downto 0) = "1000111" or
           instr(6 downto 0) = "1001011" or
           instr(6 downto 0) = "1001111" then
            rounding_sensitive_v := true;
        elsif instr(6 downto 0) = "1010011" then
            case instr(31 downto 25) is
                when "0000000" | "0000100" | "0001000" | "0001100" |
                     "0101100" | "1100000" | "1101000" =>
                    rounding_sensitive_v := true;
                when others =>
                    rounding_sensitive_v := false;
            end case;
        end if;

        if effective_rm_v = "111" then
            effective_rm_v := frm_reg;
        end if;

        if rounding_sensitive_v then
            if effective_rm_v = "101" or effective_rm_v = "110" or
               (instr(14 downto 12) = "111" and frm_reg = "111") then
                rounding_illegal_v := true;
            end if;
        end if;

        if valid = '1' and rst = '0' then
            if csr_opcode_v and not csr_legal_v then
                illegal_v := true;
            end if;

            if instr(6 downto 0) = "1110011" and
               instr(14 downto 12) = "000" and
               instr /= x"00000073" and instr /= x"00100073" and
               instr /= x"30200073" then
                illegal_v := true;
            end if;

            if fp_opcode_v and mstatus_reg(14 downto 13) = "00" then
                illegal_v := true;
            end if;

            if fp_opcode_v and rounding_illegal_v then
                illegal_v := true;
            end if;
        end if;

        if valid = '1' and rst = '0' and
           (instr = x"00000073" or instr = x"00100073") then
            trap_v := true;
            if instr = x"00000073" then
                cause_v := x"0000000B";
                tval_v := (others => '0');
            else
                cause_v := x"00000003";
                tval_v := pc;
            end if;
        elsif valid = '1' and rst = '0' and illegal_v then
            trap_v := true;
            cause_v := x"00000002";
            tval_v := instr;
        end if;

        if valid = '1' and rst = '0' and external_exception_valid = '1' then
            trap_v := true;
            cause_v := external_exception_cause;
            tval_v := external_exception_tval;
        end if;

        if valid = '1' and rst = '0' and instr = x"30200073" and not trap_v then
            mret_v := true;
        end if;

        csr_read_data <= (others => '0');
        csr_result <= (others => '0');
        csr_result_write <= '0';
        csr_illegal <= '0';
        csr_access_legal <= '0';
        csr_write_requested <= '0';
        csr_write_value <= (others => '0');
        csr_write_address <= address_v;
        fp_csr_write <= '0';
        internal_illegal <= '0';
        internal_trap <= '0';
        internal_cause <= (others => '0');
        internal_tval <= (others => '0');
        trap_active <= '0';
        mret_active <= '0';
        trap_valid <= '0';
        trap_cause <= (others => '0');
        trap_tval <= (others => '0');
        trap_target <= mtvec_reg(31 downto 2) & "00";
        mret <= '0';
        mret_target <= (others => '0');

        if rst = '0' then
            if valid = '1' and csr_opcode_v and csr_legal_v then
                csr_read_data <= old_value_v;
                csr_result <= old_value_v;
                if instr(11 downto 7) /= "00000" then
                    csr_result_write <= '1';
                end if;
            end if;

            if valid = '1' and illegal_v then
                csr_illegal <= '1';
                internal_illegal <= '1';
            end if;

            if valid = '1' and
               (instr = x"00000073" or instr = x"00100073") then
                internal_trap <= '1';
                internal_cause <= cause_v;
                internal_tval <= tval_v;
            elsif valid = '1' and illegal_v then
                internal_trap <= '1';
                internal_cause <= x"00000002";
                internal_tval <= instr;
            end if;

            if trap_v then
                trap_valid <= '1';
                trap_cause <= cause_v;
                trap_tval <= tval_v;
                trap_active <= '1';
            end if;

            if mret_v then
                mret <= '1';
                mret_target <= mepc_reg(31 downto 1) & '0';
                mret_active <= '1';
            end if;

            if valid = '1' and csr_opcode_v and csr_legal_v then
                csr_access_legal <= '1';
                if write_request_v then
                    csr_write_requested <= '1';
                    csr_write_value <= write_value_v;
                    if address_v = x"001" or address_v = x"002" or
                       address_v = x"003" then
                        fp_csr_write <= '1';
                    end if;
                end if;
            end if;
        end if;
    end process;

    csr_write_enable <= '1' when csr_access_legal = '1' and
                                 csr_write_requested = '1' and
                                 csr_commit = '1' and
                                 trap_active = '0' and
                                 mret_active = '0' else '0';

    process(clk, rst)
        variable status_v  : std_logic_vector(31 downto 0);
        variable flags_v   : std_logic_vector(4 downto 0);
        variable cycle_v   : unsigned(63 downto 0);
        variable instret_v : unsigned(63 downto 0);
    begin
        if rst = '1' then
            fflags_reg   <= (others => '0');
            frm_reg      <= (others => '0');
            mstatus_reg  <= (others => '0');
            mstatus_reg(12 downto 11) <= "11";
            mstatus_reg(14 downto 13) <= "01";
            mtvec_reg    <= (others => '0');
            mepc_reg     <= (others => '0');
            mcause_reg   <= (others => '0');
            mtval_reg    <= (others => '0');
            mscratch_reg <= (others => '0');
            mcycle_reg   <= (others => '0');
            minstret_reg <= (others => '0');
        elsif rising_edge(clk) then
            status_v := mstatus_reg;
            flags_v := fflags_reg;
            cycle_v := mcycle_reg;
            instret_v := minstret_reg;

            if trap_active = '1' then
                mepc_reg <= pc(31 downto 1) & '0';
                mcause_reg <= '0' & trap_cause(30 downto 0);
                mtval_reg <= trap_tval;
                status_v(7) := mstatus_reg(3);
                status_v(3) := '0';
                status_v(12 downto 11) := "11";
            elsif mret_active = '1' then
                status_v(3) := mstatus_reg(7);
                status_v(7) := '1';
                status_v(12 downto 11) := "11";
            else
                if csr_write_enable = '1' then
                    case csr_write_address is
                        when x"001" =>
                            flags_v := csr_write_value(4 downto 0);
                        when x"002" =>
                            frm_reg <= csr_write_value(2 downto 0);
                        when x"003" =>
                            frm_reg <= csr_write_value(7 downto 5);
                            flags_v := csr_write_value(4 downto 0);
                        when x"300" =>
                            status_v(3) := csr_write_value(3);
                            status_v(7) := csr_write_value(7);
                            status_v(12 downto 11) := "11";
                            status_v(14 downto 13) := csr_write_value(14 downto 13);
                        when x"301" =>
                            null;
                        when x"305" =>
                            mtvec_reg <= csr_write_value;
                        when x"340" =>
                            mscratch_reg <= csr_write_value;
                        when x"341" =>
                            mepc_reg <= csr_write_value(31 downto 1) & '0';
                        when x"342" =>
                            mcause_reg <= '0' & csr_write_value(30 downto 0);
                        when x"343" =>
                            mtval_reg <= csr_write_value;
                        when x"B00" =>
                            cycle_v(31 downto 0) := unsigned(csr_write_value);
                        when x"B80" =>
                            cycle_v(63 downto 32) := unsigned(csr_write_value);
                        when x"B02" =>
                            instret_v(31 downto 0) := unsigned(csr_write_value);
                        when x"B82" =>
                            instret_v(63 downto 32) := unsigned(csr_write_value);
                        when others =>
                            null;
                    end case;
                end if;

                if valid = '1' and fp_flags_valid = '1' and
                   mstatus_reg(14 downto 13) /= "00" then
                    flags_v := flags_v or fp_flags;
                end if;

                if valid = '1' and mstatus_reg(14 downto 13) /= "00" and
                   (fp_state_dirty = '1' or
                    fp_flags_valid = '1' or
                    (csr_write_enable = '1' and fp_csr_write = '1')) then
                    status_v(14 downto 13) := "11";
                end if;
            end if;

            mstatus_reg <= status_v;
            fflags_reg <= flags_v;

            if trap_active = '0' then
                if not (csr_write_enable = '1' and
                        (csr_write_address = x"B00" or
                         csr_write_address = x"B80")) then
                    cycle_v := cycle_v + to_unsigned(1, 64);
                end if;

                if not (csr_write_enable = '1' and
                        (csr_write_address = x"B02" or
                         csr_write_address = x"B82")) then
                    if retire_valid = '1' then
                        instret_v := instret_v + to_unsigned(1, 64);
                    end if;
                end if;
            else
                if not (csr_write_enable = '1' and
                        (csr_write_address = x"B00" or
                         csr_write_address = x"B80")) then
                    cycle_v := cycle_v + to_unsigned(1, 64);
                end if;
            end if;

            mcycle_reg <= cycle_v;
            minstret_reg <= instret_v;
        end if;
    end process;
end architecture rtl;
