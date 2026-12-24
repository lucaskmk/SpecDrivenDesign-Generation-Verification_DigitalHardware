library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        kill : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        op_a : in std_logic_vector(31 downto 0);
        op_b : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_ITERATE, S_DONE);

    signal state : state_t := S_IDLE;
    signal count : unsigned(4 downto 0) := (others => '0');

    -- quotient_reg starts as the dividend magnitude; dividend bits leave at
    -- the top while quotient bits enter at the bottom.
    signal quotient_reg : unsigned(31 downto 0) := (others => '0');
    signal remainder_reg : unsigned(31 downto 0) := (others => '0');
    signal divisor_reg : unsigned(31 downto 0) := (others => '0');

    signal select_rem : std_logic := '0';
    signal negate_quotient : std_logic := '0';
    signal negate_remainder : std_logic := '0';

    signal partial : unsigned(32 downto 0);
    signal difference : unsigned(32 downto 0);
    signal fits : std_logic;
begin

    -- One restoring division step
    partial <= remainder_reg & quotient_reg(31);
    difference <= partial - resize(divisor_reg, 33);
    fits <= '1' when partial >= resize(divisor_reg, 33) else '0';

    sequential : process(clk, rst)
        variable is_signed_op : std_logic;
    begin
        if rst = '1' then
            state <= S_IDLE;
            count <= (others => '0');
            quotient_reg <= (others => '0');
            remainder_reg <= (others => '0');
            divisor_reg <= (others => '0');
            select_rem <= '0';
            negate_quotient <= '0';
            negate_remainder <= '0';
        elsif rising_edge(clk) then
            if kill = '1' then
                state <= S_IDLE;
            else
                case state is
                    when S_IDLE =>
                        if start = '1' then
                            is_signed_op := not funct3(0);
                            select_rem <= funct3(1);
                            count <= (others => '0');
                            remainder_reg <= (others => '0');

                            if is_signed_op = '1' and op_a(31) = '1' then
                                quotient_reg <= unsigned(not op_a) + 1;
                            else
                                quotient_reg <= unsigned(op_a);
                            end if;

                            if is_signed_op = '1' and op_b(31) = '1' then
                                divisor_reg <= unsigned(not op_b) + 1;
                            else
                                divisor_reg <= unsigned(op_b);
                            end if;

                            -- A zero divisor naturally iterates to an all-ones
                            -- quotient, which must not be negated.
                            if op_b = x"00000000" then
                                negate_quotient <= '0';
                            else
                                negate_quotient <= is_signed_op and (op_a(31) xor op_b(31));
                            end if;
                            negate_remainder <= is_signed_op and op_a(31);

                            state <= S_ITERATE;
                        end if;

                    when S_ITERATE =>
                        if fits = '1' then
                            remainder_reg <= difference(31 downto 0);
                        else
                            remainder_reg <= partial(31 downto 0);
                        end if;
                        quotient_reg <= quotient_reg(30 downto 0) & fits;

                        if count = 31 then
                            state <= S_DONE;
                        else
                            count <= count + 1;
                        end if;

                    when S_DONE =>
                        state <= S_IDLE;
                end case;
            end if;
        end if;
    end process;

    busy <= '1' when state = S_ITERATE else '0';
    done <= '1' when state = S_DONE else '0';

    -- Sign correction, dependent on registered state only
    correction : process(select_rem, negate_quotient, negate_remainder,
                         quotient_reg, remainder_reg)
        variable magnitude : unsigned(31 downto 0);
        variable negate : std_logic;
    begin
        if select_rem = '1' then
            magnitude := remainder_reg;
            negate := negate_remainder;
        else
            magnitude := quotient_reg;
            negate := negate_quotient;
        end if;

        if negate = '1' then
            result <= std_logic_vector((not magnitude) + 1);
        else
            result <= std_logic_vector(magnitude);
        end if;
    end process;

end rtl;
