library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk, rst : in std_logic;
        en : in std_logic;
        csr_valid : in std_logic;
        csr_addr : in std_logic_vector(11 downto 0);
        csr_funct3 : in std_logic_vector(2 downto 0);
        csr_source : in std_logic_vector(31 downto 0);
        csr_source_is_zero, csr_rd_is_zero, csr_commit : in std_logic;
        csr_read_data : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        trap_valid : in std_logic;
        trap_pc, trap_cause, trap_value : in std_logic_vector(31 downto 0);
        mret_valid, retire_valid, fp_dirty : in std_logic;
        retire_fp_flags : in std_logic_vector(4 downto 0);
        frm : out std_logic_vector(2 downto 0);
        fs : out std_logic_vector(1 downto 0);
        trap_target, return_target : out std_logic_vector(31 downto 0)
    );
end entity csr_unit;

architecture rtl of csr_unit is
    signal mstatus_reg  : std_logic_vector(31 downto 0);
    signal fcsr_reg     : std_logic_vector(7 downto 0);
    signal mtvec_reg    : std_logic_vector(31 downto 0);
    signal mscratch_reg : std_logic_vector(31 downto 0);
    signal mepc_reg     : std_logic_vector(31 downto 0);
    signal mcause_reg   : std_logic_vector(31 downto 0);
    signal mtval_reg    : std_logic_vector(31 downto 0);
    signal mcycle_reg   : unsigned(63 downto 0);
    signal minstret_reg : unsigned(63 downto 0);

    signal write_enable : std_logic;
    signal write_value  : std_logic_vector(31 downto 0);
begin
    frm <= "000" when rst = '1' else fcsr_reg(7 downto 5);
    fs <= "01" when rst = '1' else mstatus_reg(14 downto 13);
    trap_target <= (others => '0') when rst = '1'
                   else mtvec_reg(31 downto 2) & "00";
    return_target <= (others => '0') when rst = '1'
                     else mepc_reg;

    process(all)
        variable old_value       : std_logic_vector(31 downto 0);
        variable new_value       : std_logic_vector(31 downto 0);
        variable address_exists  : boolean;
        variable selector_valid  : boolean;
        variable effective_write : boolean;
        variable access_illegal  : boolean;
        variable suppress_read   : boolean;
    begin
        csr_read_data <= (others => '0');
        csr_illegal <= '0';
        write_enable <= '0';
        write_value <= (others => '0');

        old_value := (others => '0');
        new_value := (others => '0');
        address_exists := true;
        selector_valid := true;
        effective_write := false;
        access_illegal := false;
        suppress_read := false;

        if rst = '0' and csr_valid = '1' then
            case csr_funct3 is
                when "001" | "101" =>
                    effective_write := true;
                    suppress_read := csr_rd_is_zero = '1';
                when "010" | "011" | "110" | "111" =>
                    effective_write := csr_source_is_zero = '0';
                when others =>
                    selector_valid := false;
            end case;

            case csr_addr is
                when x"001" =>
                    old_value(4 downto 0) := fcsr_reg(4 downto 0);
                when x"002" =>
                    old_value(2 downto 0) := fcsr_reg(7 downto 5);
                when x"003" =>
                    old_value(7 downto 0) := fcsr_reg;
                when x"300" =>
                    old_value := mstatus_reg;
                when x"301" =>
                    old_value := x"40001126";
                when x"305" =>
                    old_value := mtvec_reg;
                when x"340" =>
                    old_value := mscratch_reg;
                when x"341" =>
                    old_value := mepc_reg;
                when x"342" =>
                    old_value := mcause_reg;
                when x"343" =>
                    old_value := mtval_reg;
                when x"B00" | x"C00" =>
                    old_value := std_logic_vector(mcycle_reg(31 downto 0));
                when x"B80" | x"C80" =>
                    old_value := std_logic_vector(mcycle_reg(63 downto 32));
                when x"B02" | x"C02" =>
                    old_value := std_logic_vector(minstret_reg(31 downto 0));
                when x"B82" | x"C82" =>
                    old_value := std_logic_vector(minstret_reg(63 downto 32));
                when x"F14" =>
                    old_value := (others => '0');
                when others =>
                    address_exists := false;
            end case;

            if not selector_valid or not address_exists then
                access_illegal := true;
            end if;

            if effective_write and csr_addr(11 downto 10) = "11" then
                access_illegal := true;
            end if;

            if (csr_addr = x"001" or csr_addr = x"002" or
                csr_addr = x"003") and mstatus_reg(14 downto 13) = "00" then
                access_illegal := true;
            end if;

            if access_illegal then
                csr_illegal <= '1';
            else
                if csr_addr = x"300" and effective_write and
                   csr_commit = '1' and retire_valid = '1' and
                   mstatus_reg(14 downto 13) /= "00" and
                   (fp_dirty = '1' or retire_fp_flags /= "00000") then
                    old_value(14 downto 13) := "11";
                end if;

                if not suppress_read then
                    csr_read_data <= old_value;
                end if;

                case csr_funct3 is
                    when "001" | "101" =>
                        new_value := csr_source;
                    when "010" | "110" =>
                        new_value := old_value or csr_source;
                    when "011" | "111" =>
                        new_value := old_value and not csr_source;
                    when others =>
                        new_value := (others => '0');
                end case;

                write_value <= new_value;
                if effective_write and csr_commit = '1' then
                    write_enable <= '1';
                end if;
            end if;
        end if;
    end process;

    process(clk, rst)
        variable next_mstatus  : std_logic_vector(31 downto 0);
        variable next_fcsr     : std_logic_vector(7 downto 0);
        variable next_mcycle   : unsigned(63 downto 0);
        variable next_minstret : unsigned(63 downto 0);
    begin
        if rst = '1' then
            mstatus_reg <= x"00003800";
            fcsr_reg <= (others => '0');
            mtvec_reg <= (others => '0');
            mscratch_reg <= (others => '0');
            mepc_reg <= (others => '0');
            mcause_reg <= (others => '0');
            mtval_reg <= (others => '0');
            mcycle_reg <= (others => '0');
            minstret_reg <= (others => '0');
        elsif rising_edge(clk) then
            if en = '1' then
            next_mstatus := mstatus_reg;
            next_fcsr := fcsr_reg;
            next_mcycle := mcycle_reg + to_unsigned(1, 64);
            next_minstret := minstret_reg;

            if retire_valid = '1' then
                next_minstret := minstret_reg + to_unsigned(1, 64);
                next_fcsr(4 downto 0) :=
                    fcsr_reg(4 downto 0) or retire_fp_flags;
                if mstatus_reg(14 downto 13) /= "00" and
                   (fp_dirty = '1' or retire_fp_flags /= "00000") then
                    next_mstatus(14 downto 13) := "11";
                end if;
            end if;

            if write_enable = '1' then
                case csr_addr is
                    when x"001" =>
                        next_fcsr(4 downto 0) := write_value(4 downto 0);
                        next_mstatus(14 downto 13) := "11";
                    when x"002" =>
                        next_fcsr(7 downto 5) := write_value(2 downto 0);
                        next_mstatus(14 downto 13) := "11";
                    when x"003" =>
                        next_fcsr := write_value(7 downto 0);
                        next_mstatus(14 downto 13) := "11";
                    when x"300" =>
                        next_mstatus := (others => '0');
                        next_mstatus(3) := write_value(3);
                        next_mstatus(7) := write_value(7);
                        next_mstatus(12 downto 11) := "11";
                        next_mstatus(14 downto 13) := write_value(14 downto 13);
                    when x"301" =>
                        null;
                    when x"305" =>
                        mtvec_reg <= write_value;
                    when x"340" =>
                        mscratch_reg <= write_value;
                    when x"341" =>
                        mepc_reg <= write_value(31 downto 1) & '0';
                    when x"342" =>
                        mcause_reg <= write_value;
                    when x"343" =>
                        mtval_reg <= write_value;
                    when x"B00" =>
                        next_mcycle := mcycle_reg;
                        next_mcycle(31 downto 0) := unsigned(write_value);
                    when x"B80" =>
                        next_mcycle := mcycle_reg;
                        next_mcycle(63 downto 32) := unsigned(write_value);
                    when x"B02" =>
                        next_minstret := minstret_reg;
                        next_minstret(31 downto 0) := unsigned(write_value);
                    when x"B82" =>
                        next_minstret := minstret_reg;
                        next_minstret(63 downto 32) := unsigned(write_value);
                    when others =>
                        null;
                end case;
            end if;

            if trap_valid = '1' then
                mepc_reg <= trap_pc(31 downto 1) & '0';
                mcause_reg <= trap_cause;
                mtval_reg <= trap_value;
                next_mstatus(7) := mstatus_reg(3);
                next_mstatus(3) := '0';
            elsif mret_valid = '1' then
                next_mstatus(3) := mstatus_reg(7);
                next_mstatus(7) := '1';
            end if;

            next_mstatus(12 downto 11) := "11";
            mstatus_reg <= next_mstatus;
            fcsr_reg <= next_fcsr;
            mcycle_reg <= next_mcycle;
            minstret_reg <= next_minstret;
            end if;
        end if;
    end process;
end architecture rtl;
