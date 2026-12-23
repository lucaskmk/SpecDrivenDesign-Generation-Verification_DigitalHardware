library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity iterative_divider is
    port(
        clk      : in  std_logic;
        rst      : in  std_logic;
        en : in std_logic;
        start    : in  std_logic;
        funct3   : in  std_logic_vector(2 downto 0);
        dividend : in  std_logic_vector(31 downto 0);
        divisor  : in  std_logic_vector(31 downto 0);
        ready    : out std_logic;
        busy     : out std_logic;
        done     : out std_logic;
        result   : out std_logic_vector(31 downto 0)
    );
end entity iterative_divider;

architecture rtl of iterative_divider is
    type state_type is (idle, computing, result_available);
    signal state : state_type;

    signal quotient_reg  : unsigned(31 downto 0);
    signal remainder_reg : unsigned(32 downto 0);
    signal divisor_reg   : unsigned(31 downto 0);
    signal iteration     : natural range 0 to 31;

    signal negate_quotient  : std_logic;
    signal negate_remainder : std_logic;
    signal select_remainder : std_logic;
    signal special_case     : std_logic;
    signal special_result   : std_logic_vector(31 downto 0);
    signal result_reg       : std_logic_vector(31 downto 0);
begin
    ready <= '1' when rst = '1' or state = idle else '0';
    busy  <= '1' when rst = '0' and state = computing else '0';
    done  <= '1' when rst = '0' and state = result_available else '0';
    result <= result_reg;

    process(clk, rst)
        variable next_remainder : unsigned(32 downto 0);
        variable next_quotient  : unsigned(31 downto 0);
        variable final_value    : unsigned(31 downto 0);
    begin
        if rst = '1' then
            state            <= idle;
            quotient_reg     <= (others => '0');
            remainder_reg    <= (others => '0');
            divisor_reg      <= (others => '0');
            iteration        <= 0;
            negate_quotient  <= '0';
            negate_remainder <= '0';
            select_remainder <= '0';
            special_case     <= '0';
            special_result   <= (others => '0');
            result_reg       <= (others => '0');
        elsif rising_edge(clk) then
            if en = '1' then
            case state is
                when idle =>
                    if start = '1' and
                       (funct3 = "100" or funct3 = "101" or
                        funct3 = "110" or funct3 = "111") then

                        remainder_reg <= (others => '0');
                        iteration <= 0;
                        select_remainder <= funct3(1);

                        if funct3(0) = '0' and dividend(31) = '1' then
                            quotient_reg <= unsigned(not dividend) + 1;
                            negate_remainder <= '1';
                        else
                            quotient_reg <= unsigned(dividend);
                            negate_remainder <= '0';
                        end if;

                        if funct3(0) = '0' and divisor(31) = '1' then
                            divisor_reg <= unsigned(not divisor) + 1;
                        else
                            divisor_reg <= unsigned(divisor);
                        end if;

                        if funct3(0) = '0' then
                            negate_quotient <= dividend(31) xor divisor(31);
                        else
                            negate_quotient <= '0';
                        end if;

                        if divisor = x"00000000" then
                            special_case <= '1';
                            if funct3(1) = '1' then
                                special_result <= dividend;
                            else
                                special_result <= x"FFFFFFFF";
                            end if;
                        else
                            special_case <= '0';
                            special_result <= (others => '0');
                        end if;

                        state <= computing;
                    end if;

                when computing =>
                    if special_case = '1' then
                        result_reg <= special_result;
                        state <= result_available;
                    else
                        next_remainder := remainder_reg(31 downto 0) &
                                          quotient_reg(31);
                        next_quotient := quotient_reg(30 downto 0) & '0';

                        if next_remainder >= resize(divisor_reg, 33) then
                            next_remainder := next_remainder -
                                              resize(divisor_reg, 33);
                            next_quotient(0) := '1';
                        end if;

                        remainder_reg <= next_remainder;
                        quotient_reg <= next_quotient;

                        if iteration = 31 then
                            if select_remainder = '1' then
                                final_value := next_remainder(31 downto 0);
                                if negate_remainder = '1' then
                                    final_value := not final_value + 1;
                                end if;
                            else
                                final_value := next_quotient;
                                if negate_quotient = '1' then
                                    final_value := not final_value + 1;
                                end if;
                            end if;

                            result_reg <= std_logic_vector(final_value);
                            state <= result_available;
                        else
                            iteration <= iteration + 1;
                        end if;
                    end if;

                when result_available =>
                    state <= idle;
            end case;
            end if;
        end if;
    end process;
end architecture rtl;
