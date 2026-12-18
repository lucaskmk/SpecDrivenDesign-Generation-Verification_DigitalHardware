library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity iterative_divider is
    port(
        clk            : in  std_logic;
        rst            : in  std_logic;
        start          : in  std_logic;
        signed_mode    : in  std_logic;
        remainder_mode : in  std_logic;
        dividend       : in  std_logic_vector(31 downto 0);
        divisor        : in  std_logic_vector(31 downto 0);
        busy           : out std_logic;
        done           : out std_logic;
        result         : out std_logic_vector(31 downto 0)
    );
end entity iterative_divider;

architecture rtl of iterative_divider is
    signal busy_reg           : std_logic := '0';
    signal done_reg           : std_logic := '0';
    signal result_reg         : std_logic_vector(31 downto 0) := (others => '0');

    signal quotient_reg       : unsigned(31 downto 0) := (others => '0');
    signal remainder_reg      : unsigned(32 downto 0) := (others => '0');
    signal divisor_reg        : unsigned(32 downto 0) := (others => '0');
    signal iteration_reg      : integer range 0 to 31 := 0;

    signal remainder_mode_reg : std_logic := '0';
    signal quotient_neg_reg   : std_logic := '0';
    signal remainder_neg_reg  : std_logic := '0';
    signal divide_zero_reg    : std_logic := '0';
    signal dividend_reg       : std_logic_vector(31 downto 0) := (others => '0');
begin
    busy   <= busy_reg;
    done   <= done_reg;
    result <= result_reg;

    process(clk, rst)
        variable abs_dividend    : unsigned(31 downto 0);
        variable abs_divisor     : unsigned(31 downto 0);
        variable trial           : unsigned(32 downto 0);
        variable next_quotient   : unsigned(31 downto 0);
        variable next_remainder  : unsigned(32 downto 0);
        variable quotient_value  : unsigned(31 downto 0);
        variable remainder_value : unsigned(31 downto 0);
    begin
        if rst = '1' then
            busy_reg           <= '0';
            done_reg           <= '0';
            result_reg         <= (others => '0');
            quotient_reg       <= (others => '0');
            remainder_reg      <= (others => '0');
            divisor_reg        <= (others => '0');
            iteration_reg      <= 0;
            remainder_mode_reg <= '0';
            quotient_neg_reg   <= '0';
            remainder_neg_reg  <= '0';
            divide_zero_reg    <= '0';
            dividend_reg       <= (others => '0');
        elsif rising_edge(clk) then
            done_reg <= '0';

            if busy_reg = '1' then
                trial := remainder_reg(31 downto 0) & quotient_reg(31);

                if trial >= divisor_reg then
                    next_remainder := trial - divisor_reg;
                    next_quotient := quotient_reg(30 downto 0) & '1';
                else
                    next_remainder := trial;
                    next_quotient := quotient_reg(30 downto 0) & '0';
                end if;

                quotient_reg  <= next_quotient;
                remainder_reg <= next_remainder;

                if iteration_reg = 31 then
                    busy_reg <= '0';
                    done_reg <= '1';

                    if divide_zero_reg = '1' then
                        if remainder_mode_reg = '1' then
                            result_reg <= dividend_reg;
                        else
                            result_reg <= (others => '1');
                        end if;
                    else
                        quotient_value := next_quotient;
                        remainder_value := next_remainder(31 downto 0);

                        if quotient_neg_reg = '1' then
                            quotient_value := to_unsigned(0, 32) - quotient_value;
                        end if;

                        if remainder_neg_reg = '1' then
                            remainder_value := to_unsigned(0, 32) - remainder_value;
                        end if;

                        if remainder_mode_reg = '1' then
                            result_reg <= std_logic_vector(remainder_value);
                        else
                            result_reg <= std_logic_vector(quotient_value);
                        end if;
                    end if;
                else
                    iteration_reg <= iteration_reg + 1;
                end if;

            elsif start = '1' then
                abs_dividend := unsigned(dividend);
                abs_divisor  := unsigned(divisor);

                quotient_neg_reg  <= '0';
                remainder_neg_reg <= '0';

                if signed_mode = '1' then
                    if dividend(31) = '1' then
                        abs_dividend := to_unsigned(0, 32) - unsigned(dividend);
                        remainder_neg_reg <= '1';
                    end if;

                    if divisor(31) = '1' then
                        abs_divisor := to_unsigned(0, 32) - unsigned(divisor);
                    end if;

                    if dividend(31) /= divisor(31) then
                        quotient_neg_reg <= '1';
                    end if;
                end if;

                quotient_reg       <= abs_dividend;
                remainder_reg      <= (others => '0');
                divisor_reg        <= resize(abs_divisor, 33);
                iteration_reg      <= 0;
                remainder_mode_reg <= remainder_mode;
                divide_zero_reg    <= '0';
                dividend_reg       <= dividend;

                if divisor = x"00000000" then
                    divide_zero_reg <= '1';
                end if;

                busy_reg <= '1';
            end if;
        end if;
    end process;
end architecture rtl;
