library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        csr_req      : in  std_logic;
        csr_addr     : in  std_logic_vector(11 downto 0);
        csr_funct3   : in  std_logic_vector(2 downto 0);
        csr_rs1_data : in  std_logic_vector(31 downto 0);
        csr_zimm     : in  std_logic_vector(4 downto 0);
        csr_read_data: out std_logic_vector(31 downto 0);
        csr_illegal  : out std_logic;
        trap_enter   : in  std_logic;
        trap_pc      : in  std_logic_vector(31 downto 0);
        trap_cause   : in  std_logic_vector(31 downto 0);
        trap_tval    : in  std_logic_vector(31 downto 0);
        mret         : in  std_logic;
        retire       : in  std_logic;
        mtvec_base   : out std_logic_vector(31 downto 0);
        mepc_value   : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    constant MISA_VALUE : std_logic_vector(31 downto 0) := x"40001106";

    signal mstatus_mie  : std_logic;
    signal mstatus_mpie : std_logic;
    signal mtvec_reg    : std_logic_vector(31 downto 0);
    signal mscratch_reg : std_logic_vector(31 downto 0);
    signal mepc_reg     : std_logic_vector(31 downto 0);
    signal mcause_reg   : std_logic_vector(31 downto 0);
    signal mtval_reg    : std_logic_vector(31 downto 0);
    signal mcycle_reg   : unsigned(63 downto 0);
    signal minstret_reg : unsigned(63 downto 0);

    signal write_effective : std_logic;
    signal write_value     : std_logic_vector(31 downto 0);
    signal csr_supported   : std_logic;
    signal csr_op_valid    : std_logic;
begin
    mtvec_base <= mtvec_reg(31 downto 2) & "00";
    mepc_value <= mepc_reg;

    process(all)
        variable old_value  : std_logic_vector(31 downto 0);
        variable new_value  : std_logic_vector(31 downto 0);
        variable source     : std_logic_vector(31 downto 0);
        variable supported  : boolean;
        variable op_valid   : boolean;
        variable is_readonly: boolean;
        variable effective  : boolean;
    begin
        old_value := (others => '0');
        supported := true;
        is_readonly := false;

        case csr_addr is
            when x"300" =>
                old_value := (others => '0');
                old_value(3) := mstatus_mie;
                old_value(7) := mstatus_mpie;
                old_value(12 downto 11) := "11";
            when x"301" =>
                old_value := MISA_VALUE;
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
            when x"B00" =>
                old_value := std_logic_vector(mcycle_reg(31 downto 0));
            when x"B80" =>
                old_value := std_logic_vector(mcycle_reg(63 downto 32));
            when x"B02" =>
                old_value := std_logic_vector(minstret_reg(31 downto 0));
            when x"B82" =>
                old_value := std_logic_vector(minstret_reg(63 downto 32));
            when x"C00" =>
                old_value := std_logic_vector(mcycle_reg(31 downto 0));
                is_readonly := true;
            when x"C80" =>
                old_value := std_logic_vector(mcycle_reg(63 downto 32));
                is_readonly := true;
            when x"C02" =>
                old_value := std_logic_vector(minstret_reg(31 downto 0));
                is_readonly := true;
            when x"C82" =>
                old_value := std_logic_vector(minstret_reg(63 downto 32));
                is_readonly := true;
            when x"F14" =>
                old_value := (others => '0');
                is_readonly := true;
            when others =>
                supported := false;
        end case;

        op_valid := false;
        effective := false;
        source := (others => '0');
        new_value := old_value;

        case csr_funct3 is
            when "001" =>
                op_valid := true;
                effective := true;
                source := csr_rs1_data;
                new_value := source;
            when "010" =>
                op_valid := true;
                source := csr_rs1_data;
                effective := source /= x"00000000";
                new_value := old_value or source;
            when "011" =>
                op_valid := true;
                source := csr_rs1_data;
                effective := source /= x"00000000";
                new_value := old_value and not source;
            when "101" =>
                op_valid := true;
                effective := true;
                source := std_logic_vector(resize(unsigned(csr_zimm), 32));
                new_value := source;
            when "110" =>
                op_valid := true;
                source := std_logic_vector(resize(unsigned(csr_zimm), 32));
                effective := csr_zimm /= "00000";
                new_value := old_value or source;
            when "111" =>
                op_valid := true;
                source := std_logic_vector(resize(unsigned(csr_zimm), 32));
                effective := csr_zimm /= "00000";
                new_value := old_value and not source;
            when others =>
                null;
        end case;

        csr_supported <= '0';
        if supported then
            csr_supported <= '1';
        end if;

        csr_op_valid <= '0';
        if op_valid then
            csr_op_valid <= '1';
        end if;

        write_effective <= '0';
        if effective then
            write_effective <= '1';
        end if;
        write_value <= new_value;

        csr_read_data <= (others => '0');
        csr_illegal <= '0';

        if csr_req = '1' then
            if supported and op_valid then
                csr_read_data <= old_value;
            end if;

            if (not supported) or (not op_valid) or (is_readonly and effective) then
                csr_illegal <= '1';
            end if;
        end if;
    end process;

    process(clk, rst)
        variable mcycle_write  : boolean;
        variable minstret_write: boolean;
    begin
        if rst = '1' then
            mstatus_mie  <= '0';
            mstatus_mpie <= '0';
            mtvec_reg    <= (others => '0');
            mscratch_reg <= (others => '0');
            mepc_reg     <= (others => '0');
            mcause_reg   <= (others => '0');
            mtval_reg    <= (others => '0');
            mcycle_reg   <= (others => '0');
            minstret_reg <= (others => '0');
        elsif rising_edge(clk) then
            mcycle_write := csr_req = '1' and csr_illegal = '0' and
                            write_effective = '1' and
                            (csr_addr = x"B00" or csr_addr = x"B80");
            minstret_write := csr_req = '1' and csr_illegal = '0' and
                              write_effective = '1' and
                              (csr_addr = x"B02" or csr_addr = x"B82");

            if mcycle_write then
                if csr_addr = x"B00" then
                    mcycle_reg(31 downto 0) <= unsigned(write_value);
                else
                    mcycle_reg(63 downto 32) <= unsigned(write_value);
                end if;
            else
                mcycle_reg <= mcycle_reg + 1;
            end if;

            if minstret_write then
                if csr_addr = x"B02" then
                    minstret_reg(31 downto 0) <= unsigned(write_value);
                else
                    minstret_reg(63 downto 32) <= unsigned(write_value);
                end if;
            elsif retire = '1' and trap_enter = '0' then
                minstret_reg <= minstret_reg + 1;
            end if;

            if trap_enter = '1' then
                mepc_reg <= trap_pc(31 downto 1) & '0';
                mcause_reg <= '0' & trap_cause(30 downto 0);
                mtval_reg <= trap_tval;
                mstatus_mpie <= mstatus_mie;
                mstatus_mie <= '0';
            else
                if mret = '1' then
                    mstatus_mie <= mstatus_mpie;
                    mstatus_mpie <= '1';
                elsif csr_req = '1' and csr_illegal = '0' and
                      write_effective = '1' and csr_addr = x"300" then
                    mstatus_mie <= write_value(3);
                    mstatus_mpie <= write_value(7);
                end if;

                if csr_req = '1' and csr_illegal = '0' and
                   write_effective = '1' and csr_addr = x"341" then
                    mepc_reg <= write_value(31 downto 1) & '0';
                end if;

                if csr_req = '1' and csr_illegal = '0' and
                   write_effective = '1' and csr_addr = x"342" then
                    mcause_reg <= '0' & write_value(30 downto 0);
                end if;

                if csr_req = '1' and csr_illegal = '0' and
                   write_effective = '1' and csr_addr = x"343" then
                    mtval_reg <= write_value;
                end if;
            end if;

            if csr_req = '1' and csr_illegal = '0' and
               write_effective = '1' then
                case csr_addr is
                    when x"305" =>
                        mtvec_reg(31 downto 2) <= write_value(31 downto 2);
                        if write_value(1 downto 0) = "00" or
                           write_value(1 downto 0) = "01" then
                            mtvec_reg(1 downto 0) <= write_value(1 downto 0);
                        else
                            mtvec_reg(1 downto 0) <= "00";
                        end if;
                    when x"340" =>
                        mscratch_reg <= write_value;
                    when others =>
                        null;
                end case;
            end if;
        end if;
    end process;
end rtl;
