library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_div_sqrt is
    port(
        clk, rst, start, consume : in std_logic;
        en : in std_logic;
        operation : in std_logic_vector(7 downto 0);
        operand1, operand2 : in std_logic_vector(31 downto 0);
        rounding_mode : in std_logic_vector(2 downto 0);
        ready, busy, done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end entity fp_div_sqrt;

architecture rtl of fp_div_sqrt is
    type state_type is (idle, divide_step, sqrt_step, pack_result,
                        special_result, result_pending);
    signal state : state_type;

    signal result_reg : std_logic_vector(31 downto 0);
    signal flags_reg : std_logic_vector(4 downto 0);
    signal special_value : std_logic_vector(31 downto 0);
    signal special_flags : std_logic_vector(4 downto 0);

    signal saved_mode : std_logic_vector(2 downto 0);
    signal saved_sign : std_logic;
    signal result_exponent : integer range -512 to 512;

    signal step_count : integer range 0 to 26;
    signal quotient : unsigned(26 downto 0);
    signal remainder_bit : std_logic;

    signal div_remainder : unsigned(24 downto 0);
    signal div_denominator : unsigned(24 downto 0);

    signal sqrt_radicand : unsigned(53 downto 0);
    signal sqrt_remainder : unsigned(55 downto 0);

    -- The leaves are ordered from the most significant bit to the least
    -- significant bit. Each tree node selects the first valid leaf in its
    -- subtree, forming a balanced priority encoder.
    function leading_zeros_24(value : unsigned(23 downto 0))
        return natural is
        type index_array is array (1 to 63) of unsigned(4 downto 0);
        variable valid : std_logic_vector(63 downto 1);
        variable indices : index_array;
    begin
        for i in 0 to 31 loop
            if i < 24 then
                valid(32 + i) := value(23 - i);
            else
                valid(32 + i) := '0';
            end if;
            indices(32 + i) := to_unsigned(i, 5);
        end loop;

        for i in 31 downto 1 loop
            valid(i) := valid(2 * i) or valid(2 * i + 1);
            if valid(2 * i) = '1' then
                indices(i) := indices(2 * i);
            else
                indices(i) := indices(2 * i + 1);
            end if;
        end loop;

        if valid(1) = '1' then
            return to_integer(indices(1));
        else
            -- Match the original 23-iteration normalization for zero.
            return 23;
        end if;
    end function leading_zeros_24;

begin
    ready <= '1' when rst = '1' or state = idle else '0';
    busy <= '1' when rst = '0' and
                     (state = divide_step or state = sqrt_step or
                      state = pack_result or state = special_result)
            else '0';
    done <= '1' when rst = '0' and state = result_pending else '0';

    result <= (others => '0') when rst = '1' else result_reg;
    flags <= (others => '0') when rst = '1' else flags_reg;

    process(clk, rst)
        variable a_zero, b_zero : boolean;
        variable a_inf, b_inf : boolean;
        variable a_nan, b_nan : boolean;
        variable a_snan, b_snan : boolean;
        variable special : boolean;
        variable special_v : std_logic_vector(31 downto 0);
        variable special_f : std_logic_vector(4 downto 0);
        variable sign_v : std_logic;

        variable mant_a, mant_b : unsigned(23 downto 0);
        variable exp_a, exp_b : integer;
        variable leading_a, leading_b : natural range 0 to 23;
        variable div_num : unsigned(24 downto 0);
        variable div_den : unsigned(24 downto 0);
        variable div_rem_v : unsigned(24 downto 0);
        variable q_v : unsigned(26 downto 0);

        variable root_rem_v : unsigned(55 downto 0);
        variable root_trial_v : unsigned(55 downto 0);
        variable root_rad_v : unsigned(53 downto 0);
        variable root_q_v : unsigned(26 downto 0);

        variable packed_q : unsigned(26 downto 0);
        variable rounded : unsigned(24 downto 0);
        variable sticky_v : std_logic;
        variable inexact_v : boolean;
        variable increment_v : boolean;
        variable exponent_v : integer;
        variable shift_count : integer;
        variable packed_result : std_logic_vector(31 downto 0);
        variable packed_flags : std_logic_vector(4 downto 0);
        variable infinity_v : boolean;
    begin
        if rst = '1' then
            state <= idle;
            result_reg <= (others => '0');
            flags_reg <= (others => '0');
            special_value <= (others => '0');
            special_flags <= (others => '0');
            saved_mode <= (others => '0');
            saved_sign <= '0';
            result_exponent <= 0;
            step_count <= 0;
            quotient <= (others => '0');
            remainder_bit <= '0';
            div_remainder <= (others => '0');
            div_denominator <= (others => '0');
            sqrt_radicand <= (others => '0');
            sqrt_remainder <= (others => '0');

        elsif rising_edge(clk) then
            if en = '1' then
            case state is
                when idle =>
                    if start = '1' and
                       (operation = x"0C" or operation = x"2C") and
                       unsigned(rounding_mode) <= to_unsigned(4, 3) then

                        a_zero := unsigned(operand1(30 downto 0)) = 0;
                        b_zero := unsigned(operand2(30 downto 0)) = 0;
                        a_inf := operand1(30 downto 23) = x"FF" and
                                 unsigned(operand1(22 downto 0)) = 0;
                        b_inf := operand2(30 downto 23) = x"FF" and
                                 unsigned(operand2(22 downto 0)) = 0;
                        a_nan := operand1(30 downto 23) = x"FF" and
                                 unsigned(operand1(22 downto 0)) /= 0;
                        b_nan := operand2(30 downto 23) = x"FF" and
                                 unsigned(operand2(22 downto 0)) /= 0;
                        a_snan := a_nan and operand1(22) = '0';
                        b_snan := b_nan and operand2(22) = '0';

                        special := false;
                        special_v := (others => '0');
                        special_f := (others => '0');
                        sign_v := operand1(31) xor operand2(31);

                        if operation = x"0C" then
                            if a_nan or b_nan then
                                special := true;
                                special_v := x"7FC00000";
                                if a_snan or b_snan then
                                    special_f(4) := '1';
                                end if;
                            elsif (a_zero and b_zero) or (a_inf and b_inf) then
                                special := true;
                                special_v := x"7FC00000";
                                special_f(4) := '1';
                            elsif a_inf then
                                special := true;
                                special_v := x"7F800000";
                                special_v(31) := sign_v;
                            elsif b_inf then
                                special := true;
                                special_v(31) := sign_v;
                            elsif b_zero then
                                special := true;
                                special_v := x"7F800000";
                                special_v(31) := sign_v;
                                special_f(3) := '1';
                            elsif a_zero then
                                special := true;
                                special_v(31) := sign_v;
                            end if;
                        else
                            sign_v := '0';
                            if a_nan then
                                special := true;
                                special_v := x"7FC00000";
                                if a_snan then
                                    special_f(4) := '1';
                                end if;
                            elsif a_zero then
                                special := true;
                                special_v := operand1;
                            elsif operand1(31) = '1' then
                                special := true;
                                special_v := x"7FC00000";
                                special_f(4) := '1';
                            elsif a_inf then
                                special := true;
                                special_v := x"7F800000";
                            end if;
                        end if;

                        saved_mode <= rounding_mode;
                        saved_sign <= sign_v;

                        if special then
                            special_value <= special_v;
                            special_flags <= special_f;
                            state <= special_result;
                        else
                            if operand1(30 downto 23) = x"00" then
                                mant_a := unsigned('0' & operand1(22 downto 0));
                                exp_a := -126;
                            else
                                mant_a := unsigned('1' & operand1(22 downto 0));
                                exp_a := to_integer(unsigned(operand1(30 downto 23))) - 127;
                            end if;

                            leading_a := leading_zeros_24(mant_a);
                            mant_a := shift_left(mant_a, leading_a);
                            exp_a := exp_a - leading_a;

                            quotient <= (others => '0');
                            remainder_bit <= '0';
                            step_count <= 0;

                            if operation = x"0C" then
                                if operand2(30 downto 23) = x"00" then
                                    mant_b := unsigned('0' & operand2(22 downto 0));
                                    exp_b := -126;
                                else
                                    mant_b := unsigned('1' & operand2(22 downto 0));
                                    exp_b := to_integer(unsigned(operand2(30 downto 23))) - 127;
                                end if;

                                leading_b := leading_zeros_24(mant_b);
                                mant_b := shift_left(mant_b, leading_b);
                                exp_b := exp_b - leading_b;

                                div_num := resize(mant_a, 25);
                                div_den := resize(mant_b, 25);
                                if mant_a < mant_b then
                                    div_num := shift_left(div_num, 1);
                                    result_exponent <= exp_a - exp_b - 1;
                                else
                                    result_exponent <= exp_a - exp_b;
                                end if;
                                div_remainder <= div_num;
                                div_denominator <= div_den;
                                state <= divide_step;
                            else
                                root_rad_v := shift_left(
                                    resize(mant_a, 54), 29 + (exp_a mod 2));
                                sqrt_radicand <= root_rad_v;
                                sqrt_remainder <= (others => '0');
                                if exp_a < 0 and (exp_a mod 2) /= 0 then
                                    result_exponent <= (exp_a - 1) / 2;
                                else
                                    result_exponent <= exp_a / 2;
                                end if;
                                state <= sqrt_step;
                            end if;
                        end if;
                    end if;

                when divide_step =>
                    div_rem_v := div_remainder;
                    q_v := shift_left(quotient, 1);
                    if div_rem_v >= div_denominator then
                        div_rem_v := div_rem_v - div_denominator;
                        q_v(0) := '1';
                    end if;
                    quotient <= q_v;
                    div_remainder <= shift_left(div_rem_v, 1);

                    if step_count = 26 then
                        if div_rem_v /= 0 then
                            remainder_bit <= '1';
                        else
                            remainder_bit <= '0';
                        end if;
                        state <= pack_result;
                    else
                        step_count <= step_count + 1;
                    end if;

                when sqrt_step =>
                    root_rem_v := shift_left(sqrt_remainder, 2);
                    root_rem_v(1 downto 0) := sqrt_radicand(53 downto 52);
                    root_trial_v := shift_left(resize(quotient, 56), 2);
                    root_trial_v(0) := '1';
                    root_q_v := shift_left(quotient, 1);

                    if root_rem_v >= root_trial_v then
                        root_rem_v := root_rem_v - root_trial_v;
                        root_q_v(0) := '1';
                    end if;

                    sqrt_remainder <= root_rem_v;
                    sqrt_radicand <= shift_left(sqrt_radicand, 2);
                    quotient <= root_q_v;

                    if step_count = 26 then
                        if root_rem_v /= 0 then
                            remainder_bit <= '1';
                        else
                            remainder_bit <= '0';
                        end if;
                        state <= pack_result;
                    else
                        step_count <= step_count + 1;
                    end if;

                when pack_result =>
                    packed_q := quotient;
                    sticky_v := remainder_bit;
                    exponent_v := result_exponent;

                    if exponent_v < -126 then
                        shift_count := -126 - exponent_v;
                        for i in 1 to 27 loop
                            if i <= shift_count then
                                sticky_v := sticky_v or packed_q(0);
                                packed_q := shift_right(packed_q, 1);
                            end if;
                        end loop;
                        exponent_v := -126;
                    end if;

                    inexact_v := packed_q(2) = '1' or
                                 packed_q(1) = '1' or
                                 packed_q(0) = '1' or
                                 sticky_v = '1';
                    increment_v := false;

                    case saved_mode is
                        when "000" =>
                            increment_v := packed_q(2) = '1' and
                                (packed_q(1) = '1' or packed_q(0) = '1' or
                                 sticky_v = '1' or packed_q(3) = '1');
                        when "001" =>
                            increment_v := false;
                        when "010" =>
                            increment_v := saved_sign = '1' and inexact_v;
                        when "011" =>
                            increment_v := saved_sign = '0' and inexact_v;
                        when "100" =>
                            increment_v := packed_q(2) = '1';
                        when others =>
                            increment_v := false;
                    end case;

                    rounded := resize(packed_q(26 downto 3), 25);
                    if increment_v then
                        rounded := rounded + 1;
                    end if;

                    if rounded(24) = '1' then
                        rounded := shift_right(rounded, 1);
                        exponent_v := exponent_v + 1;
                    end if;

                    packed_result := (others => '0');
                    packed_flags := (others => '0');
                    packed_result(31) := saved_sign;

                    if exponent_v > 127 then
                        infinity_v := saved_mode = "000" or saved_mode = "100" or
                            (saved_mode = "010" and saved_sign = '1') or
                            (saved_mode = "011" and saved_sign = '0');

                        if infinity_v then
                            packed_result(30 downto 0) := "1111111100000000000000000000000";
                        else
                            packed_result(30 downto 0) := "1111111011111111111111111111111";
                        end if;
                        packed_flags(2) := '1';
                        packed_flags(0) := '1';
                    else
                        if exponent_v = -126 and rounded(23) = '0' then
                            packed_result(30 downto 23) := (others => '0');
                            if inexact_v then
                                packed_flags(1) := '1';
                            end if;
                        else
                            packed_result(30 downto 23) :=
                                std_logic_vector(to_unsigned(exponent_v + 127, 8));
                        end if;
                        packed_result(22 downto 0) :=
                            std_logic_vector(rounded(22 downto 0));
                        if inexact_v then
                            packed_flags(0) := '1';
                        end if;
                    end if;

                    result_reg <= packed_result;
                    flags_reg <= packed_flags;
                    state <= result_pending;

                when special_result =>
                    result_reg <= special_value;
                    flags_reg <= special_flags;
                    state <= result_pending;

                when result_pending =>
                    if consume = '1' then
                        state <= idle;
                    end if;
            end case;
            end if;
        end if;
    end process;
end architecture rtl;
