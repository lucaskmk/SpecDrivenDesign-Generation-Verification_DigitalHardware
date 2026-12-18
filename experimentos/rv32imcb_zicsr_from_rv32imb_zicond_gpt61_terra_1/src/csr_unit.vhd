library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk              : in  std_logic;
        rst              : in  std_logic;
        csr_addr         : in  std_logic_vector(11 downto 0);
        csr_read_data    : out std_logic_vector(31 downto 0);
        csr_exists       : out std_logic;
        csr_read_only    : out std_logic;
        csr_write_enable : in  std_logic;
        csr_write_data   : in  std_logic_vector(31 downto 0);
        trap_enter       : in  std_logic;
        trap_pc          : in  std_logic_vector(31 downto 0);
        trap_cause       : in  std_logic_vector(31 downto 0);
        trap_value       : in  std_logic_vector(31 downto 0);
        mret             : in  std_logic;
        retire           : in  std_logic;
        mtvec_value      : out std_logic_vector(31 downto 0);
        mepc_value       : out std_logic_vector(31 downto 0)
    );
end entity csr_unit;

architecture rtl of csr_unit is
    signal status_mie  : std_logic;
    signal status_mpie : std_logic;
    signal mtvec_reg   : std_logic_vector(31 downto 0);
    signal mscratch_reg : std_logic_vector(31 downto 0);
    signal mepc_reg    : std_logic_vector(31 downto 0);
    signal mcause_reg  : std_logic_vector(31 downto 0);
    signal mtval_reg   : std_logic_vector(31 downto 0);
    signal mcycle_reg  : unsigned(63 downto 0);
    signal minstret_reg : unsigned(63 downto 0);
begin
    mtvec_value <= mtvec_reg;
    mepc_value <= mepc_reg;
    csr_read_only <= '1' when csr_addr(11 downto 10) = "11" else '0';

    process(all)
        variable read_value : std_logic_vector(31 downto 0);
        variable exists_value : std_logic;
    begin
        read_value := (others => '0');
        exists_value := '1';

        case csr_addr is
            when x"300" =>
                read_value(12 downto 11) := "11";
                read_value(7) := status_mpie;
                read_value(3) := status_mie;
            when x"301" =>
                read_value := x"40001106";
            when x"305" =>
                read_value := mtvec_reg;
            when x"340" =>
                read_value := mscratch_reg;
            when x"341" =>
                read_value := mepc_reg;
            when x"342" =>
                read_value := mcause_reg;
            when x"343" =>
                read_value := mtval_reg;
            when x"B00" | x"C00" =>
                read_value := std_logic_vector(mcycle_reg(31 downto 0));
            when x"B80" | x"C80" =>
                read_value := std_logic_vector(mcycle_reg(63 downto 32));
            when x"B02" | x"C02" =>
                read_value := std_logic_vector(minstret_reg(31 downto 0));
            when x"B82" | x"C82" =>
                read_value := std_logic_vector(minstret_reg(63 downto 32));
            when x"F14" =>
                null;
            when others =>
                exists_value := '0';
        end case;

        csr_read_data <= read_value;
        csr_exists <= exists_value;
    end process;

    process(clk, rst)
        variable write_allowed : boolean;
    begin
        if rst = '1' then
            status_mie <= '0';
            status_mpie <= '0';
            mtvec_reg <= (others => '0');
            mscratch_reg <= (others => '0');
            mepc_reg <= (others => '0');
            mcause_reg <= (others => '0');
            mtval_reg <= (others => '0');
            mcycle_reg <= (others => '0');
            minstret_reg <= (others => '0');
        elsif rising_edge(clk) then
            write_allowed := csr_write_enable = '1' and
                             trap_enter = '0' and mret = '0';

            if write_allowed and csr_addr = x"B00" then
                mcycle_reg(31 downto 0) <= unsigned(csr_write_data);
            elsif write_allowed and csr_addr = x"B80" then
                mcycle_reg(63 downto 32) <= unsigned(csr_write_data);
            else
                mcycle_reg <= mcycle_reg + 1;
            end if;

            if write_allowed and csr_addr = x"B02" then
                minstret_reg(31 downto 0) <= unsigned(csr_write_data);
            elsif write_allowed and csr_addr = x"B82" then
                minstret_reg(63 downto 32) <= unsigned(csr_write_data);
            elsif retire = '1' then
                minstret_reg <= minstret_reg + 1;
            end if;

            if trap_enter = '1' then
                mepc_reg <= trap_pc(31 downto 1) & '0';
                mcause_reg <= '0' & trap_cause(30 downto 0);
                mtval_reg <= trap_value;
                status_mpie <= status_mie;
                status_mie <= '0';
            elsif mret = '1' then
                status_mie <= status_mpie;
                status_mpie <= '1';
            elsif write_allowed then
                case csr_addr is
                    when x"300" =>
                        status_mie <= csr_write_data(3);
                        status_mpie <= csr_write_data(7);
                    when x"305" =>
                        mtvec_reg <= csr_write_data;
                    when x"340" =>
                        mscratch_reg <= csr_write_data;
                    when x"341" =>
                        mepc_reg <= csr_write_data(31 downto 1) & '0';
                    when x"342" =>
                        mcause_reg <= '0' & csr_write_data(30 downto 0);
                    when x"343" =>
                        mtval_reg <= csr_write_data;
                    when others =>
                        null;
                end case;
            end if;
        end if;
    end process;
end architecture rtl;
