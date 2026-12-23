library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_arithmetic is
    port(
        clk, rst : in std_logic;
        en : in std_logic;
        flush : in std_logic;
        start, consume : in std_logic;
        operation : in std_logic_vector(7 downto 0);
        operand1, operand2, operand3 : in std_logic_vector(31 downto 0);
        rounding_mode : in std_logic_vector(2 downto 0);
        ready, done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end entity fp_arithmetic;

architecture rtl of fp_arithmetic is
    constant datapath_width : positive := 80;
    constant leading_position : natural := 78;

    subtype significand_t is unsigned(23 downto 0);
    subtype raw_term_t is unsigned(47 downto 0);
    subtype datapath_t is unsigned(datapath_width - 1 downto 0);
    subtype exponent_t is integer range -600 to 600;

    type raw_stage_t is record
        special : boolean;
        special_result : std_logic_vector(31 downto 0);
        special_flags : std_logic_vector(4 downto 0);
        mode : std_logic_vector(2 downto 0);
        multiplication : boolean;
        sign_first : std_logic;
        sign_second : std_logic;
        raw_first : raw_term_t;
        raw_second : raw_term_t;
        base_exponent_first : exponent_t;
        base_exponent_second : exponent_t;
    end record;

    constant raw_stage_reset : raw_stage_t := (
        special => true,
        special_result => (others => '0'),
        special_flags => (others => '0'),
        mode => (others => '0'),
        multiplication => false,
        sign_first => '0',
        sign_second => '0',
        raw_first => (others => '0'),
        raw_second => (others => '0'),
        base_exponent_first => 0,
        base_exponent_second => 0
    );

    type term_stage_t is record
        special : boolean;
        special_result : std_logic_vector(31 downto 0);
        special_flags : std_logic_vector(4 downto 0);
        mode : std_logic_vector(2 downto 0);
        multiplication : boolean;
        sign_first : std_logic;
        sign_second : std_logic;
        first_valid : boolean;
        second_valid : boolean;
        term_first : datapath_t;
        term_second : datapath_t;
        exponent_first : exponent_t;
        exponent_second : exponent_t;
    end record;

    constant term_stage_reset : term_stage_t := (
        special => true,
        special_result => (others => '0'),
        special_flags => (others => '0'),
        mode => (others => '0'),
        multiplication => false,
        sign_first => '0',
        sign_second => '0',
        first_valid => false,
        second_valid => false,
        term_first => (others => '0'),
        term_second => (others => '0'),
        exponent_first => 0,
        exponent_second => 0
    );

    type magnitude_stage_t is record
        special : boolean;
        special_result : std_logic_vector(31 downto 0);
        special_flags : std_logic_vector(4 downto 0);
        magnitude : datapath_t;
        common_exponent : exponent_t;
        sign_value : std_logic;
        mode : std_logic_vector(2 downto 0);
    end record;

    constant magnitude_stage_reset : magnitude_stage_t := (
        special => true,
        special_result => (others => '0'),
        special_flags => (others => '0'),
        magnitude => (others => '0'),
        common_exponent => 0,
        sign_value => '0',
        mode => (others => '0')
    );

    type state_t is (
        idle,
        normalize_terms,
        align_terms,
        normalize_result,
        result_valid
    );

    signal state : state_t;
    signal raw_next, raw_reg : raw_stage_t;
    signal term_next, term_reg : term_stage_t;
    signal magnitude_next, magnitude_reg : magnitude_stage_t;
    signal rounded_result : std_logic_vector(31 downto 0);
    signal rounded_flags : std_logic_vector(4 downto 0);
    signal result_reg : std_logic_vector(31 downto 0);
    signal flags_reg : std_logic_vector(4 downto 0);

    function significand(value : std_logic_vector(31 downto 0))
        return significand_t is
        variable s : significand_t;
    begin
        s := unsigned('0' & value(22 downto 0));
        if value(30 downto 23) /= x"00" then
            s(23) := '1';
        end if;
        return s;
    end function;

    function significand_exponent(value : std_logic_vector(31 downto 0))
        return exponent_t is
    begin
        if value(30 downto 23) = x"00" then
            return -149;
        end if;
        return to_integer(unsigned(value(30 downto 23))) - 150;
    end function;

    function is_nan(value : std_logic_vector(31 downto 0))
        return boolean is
    begin
        return value(30 downto 23) = x"FF" and
               value(22 downto 0) /= "00000000000000000000000";
    end function;

    function is_snan(value : std_logic_vector(31 downto 0))
        return boolean is
    begin
        return is_nan(value) and value(22) = '0';
    end function;

    function is_infinity(value : std_logic_vector(31 downto 0))
        return boolean is
    begin
        return value(30 downto 23) = x"FF" and
               value(22 downto 0) = "00000000000000000000000";
    end function;

    function is_zero(value : std_logic_vector(31 downto 0))
        return boolean is
    begin
        return value(30 downto 0) =
               "0000000000000000000000000000000";
    end function;

    function encoder_leaf_count(width : positive) return positive is
    begin
        if width <= 64 then
            return 64;
        else
            return 128;
        end if;
    end function;

    function leading_bit(value : unsigned) return integer is
        constant leaves : positive := encoder_leaf_count(value'length);

        type encoder_node_t is record
            valid : boolean;
            index : natural range 0 to 127;
        end record;

        type encoder_tree_t is array (positive range <>) of encoder_node_t;
        variable tree : encoder_tree_t(1 to 2 * leaves - 1);
    begin
        tree := (others => (valid => false, index => 0));

        for i in 0 to value'length - 1 loop
            if value(value'low + i) = '1' then
                tree(leaves + i).valid := true;
                tree(leaves + i).index := i;
            end if;
        end loop;

        for i in leaves - 1 downto 1 loop
            if tree(2 * i + 1).valid then
                tree(i) := tree(2 * i + 1);
            else
                tree(i) := tree(2 * i);
            end if;
        end loop;

        if tree(1).valid then
            return tree(1).index;
        end if;
        return -1;
    end function;

    function shift_right_jam(value : datapath_t; count : natural)
        return datapath_t is
        variable shifted_value : datapath_t;
        variable sticky : std_logic;
    begin
        shifted_value := shift_right(value, count);
        sticky := '0';

        for i in 0 to datapath_width - 1 loop
            if i < count and value(i) = '1' then
                sticky := '1';
            end if;
        end loop;

        shifted_value(0) := shifted_value(0) or sticky;
        return shifted_value;
    end function;

    function round_increment(
        mode : std_logic_vector(2 downto 0);
        sign_value : std_logic;
        guard_value : std_logic;
        sticky_value : std_logic;
        retained_lsb : std_logic
    ) return boolean is
        variable discarded : boolean;
    begin
        discarded := guard_value = '1' or sticky_value = '1';

        case mode is
            when "000" =>
                return guard_value = '1' and
                       (sticky_value = '1' or retained_lsb = '1');
            when "001" =>
                return false;
            when "010" =>
                return sign_value = '1' and discarded;
            when "011" =>
                return sign_value = '0' and discarded;
            when "100" =>
                return guard_value = '1';
            when others =>
                return false;
        end case;
    end function;
begin
    -- Start is accepted only in idle. All forwarded operand effects are
    -- captured at that edge. Flush cancels work in every state.
    ready <= '1' when state = idle and rst = '0' and flush = '0' else '0';
    done <= '1' when state = result_valid and rst = '0' and flush = '0'
            else '0';
    result <= result_reg;
    flags <= flags_reg;

    -- Stage 1: classify the operands and capture exact raw terms.
    process(all)
        variable v : raw_stage_t;
        variable supported, addition, multiplication, fused : boolean;
        variable nan_a, nan_b, nan_c : boolean;
        variable inf_a, inf_b, inf_c : boolean;
        variable zero_a, zero_b : boolean;
        variable product_infinite, invalid_operation : boolean;
        variable any_nan, any_snan : boolean;
        variable sign_first, sign_second : std_logic;
        variable sig_a, sig_b, sig_c : significand_t;
        variable exp_a, exp_b, exp_c : exponent_t;
    begin
        v := raw_stage_reset;
        v.special_result := x"7FC00000";
        v.mode := rounding_mode;

        supported := operation = x"00" or operation = x"01" or
                     operation = x"02" or operation = x"03" or
                     operation = x"04" or operation = x"05" or
                     operation = x"06";
        addition := operation = x"00" or operation = x"01";
        multiplication := operation = x"02";
        fused := operation = x"03" or operation = x"04" or
                 operation = x"05" or operation = x"06";

        nan_a := is_nan(operand1);
        nan_b := is_nan(operand2);
        nan_c := is_nan(operand3);
        inf_a := is_infinity(operand1);
        inf_b := is_infinity(operand2);
        inf_c := is_infinity(operand3);
        zero_a := is_zero(operand1);
        zero_b := is_zero(operand2);

        sign_first := operand1(31);
        sign_second := operand2(31);

        if addition then
            if operation = x"01" then
                sign_second := not sign_second;
            end if;
        else
            sign_first := operand1(31) xor operand2(31);
            if operation = x"05" or operation = x"06" then
                sign_first := not sign_first;
            end if;

            sign_second := operand3(31);
            if operation = x"04" or operation = x"06" then
                sign_second := not sign_second;
            end if;
        end if;

        any_nan := nan_a or nan_b or (fused and nan_c);
        any_snan := is_snan(operand1) or is_snan(operand2) or
                    (fused and is_snan(operand3));

        product_infinite :=
            (inf_a and not nan_b and not zero_b) or
            (inf_b and not nan_a and not zero_a);

        invalid_operation := false;
        if addition then
            if inf_a and inf_b and sign_first /= sign_second then
                invalid_operation := true;
            end if;
        elsif multiplication or fused then
            if (zero_a and inf_b) or (inf_a and zero_b) then
                invalid_operation := true;
            end if;
            if fused and product_infinite and inf_c and
               sign_first /= sign_second then
                invalid_operation := true;
            end if;
        end if;

        sig_a := significand(operand1);
        sig_b := significand(operand2);
        sig_c := significand(operand3);
        exp_a := significand_exponent(operand1);
        exp_b := significand_exponent(operand2);
        exp_c := significand_exponent(operand3);

        v.multiplication := multiplication;
        v.sign_first := sign_first;
        v.sign_second := sign_second;

        if addition then
            v.raw_first := resize(sig_a, v.raw_first'length);
            v.raw_second := resize(sig_b, v.raw_second'length);
            v.base_exponent_first := exp_a;
            v.base_exponent_second := exp_b;
        else
            v.raw_first := sig_a * sig_b;
            v.base_exponent_first := exp_a + exp_b;
            if fused then
                v.raw_second := resize(sig_c, v.raw_second'length);
                v.base_exponent_second := exp_c;
            end if;
        end if;

        if supported and
           (rounding_mode = "000" or rounding_mode = "001" or
            rounding_mode = "010" or rounding_mode = "011" or
            rounding_mode = "100") then

            if any_nan or invalid_operation then
                if any_snan or invalid_operation then
                    v.special_flags(4) := '1';
                end if;

            elsif addition and (inf_a or inf_b) then
                v.special_result := x"7F800000";
                if inf_a then
                    v.special_result(31) := sign_first;
                else
                    v.special_result(31) := sign_second;
                end if;

            elsif (multiplication or fused) and
                  (product_infinite or (fused and inf_c)) then
                v.special_result := x"7F800000";
                if product_infinite then
                    v.special_result(31) := sign_first;
                else
                    v.special_result(31) := sign_second;
                end if;

            else
                v.special := false;
            end if;
        end if;

        raw_next <= v;
    end process;

    -- Stage 2: find the leading bit of each registered raw term and
    -- form its normalized term and corresponding exponent.
    process(all)
        variable v : term_stage_t;
        variable top_first, top_second : integer range -1 to 47;
    begin
        v := term_stage_reset;
        top_first := -1;
        top_second := -1;

        v.special := raw_reg.special;
        v.special_result := raw_reg.special_result;
        v.special_flags := raw_reg.special_flags;
        v.mode := raw_reg.mode;
        v.multiplication := raw_reg.multiplication;
        v.sign_first := raw_reg.sign_first;
        v.sign_second := raw_reg.sign_second;

        if not raw_reg.special then
            top_first := leading_bit(raw_reg.raw_first);
            top_second := leading_bit(raw_reg.raw_second);

            if top_first >= 0 then
                v.first_valid := true;
                v.term_first := shift_left(
                    resize(raw_reg.raw_first, datapath_width),
                    leading_position - top_first);
                v.exponent_first := raw_reg.base_exponent_first + top_first;
            end if;

            if top_second >= 0 then
                v.second_valid := true;
                v.term_second := shift_left(
                    resize(raw_reg.raw_second, datapath_width),
                    leading_position - top_second);
                v.exponent_second := raw_reg.base_exponent_second + top_second;
            end if;
        end if;

        term_next <= v;
    end process;

    -- Stage 3: align with sticky-bit preservation, then form magnitude.
    process(all)
        variable v : magnitude_stage_t;
        variable term_first, term_second : datapath_t;
        variable exponent_difference : natural range 0 to 1200;
    begin
        v := magnitude_stage_reset;
        term_first := term_reg.term_first;
        term_second := term_reg.term_second;
        exponent_difference := 0;

        v.special := term_reg.special;
        v.special_result := term_reg.special_result;
        v.special_flags := term_reg.special_flags;
        v.mode := term_reg.mode;

        if not term_reg.special then
            if not term_reg.first_valid and term_reg.second_valid then
                v.common_exponent := term_reg.exponent_second;
            elsif not term_reg.second_valid and term_reg.first_valid then
                v.common_exponent := term_reg.exponent_first;
            elsif term_reg.first_valid and term_reg.second_valid then
                if term_reg.exponent_first >= term_reg.exponent_second then
                    v.common_exponent := term_reg.exponent_first;
                    exponent_difference :=
                        term_reg.exponent_first - term_reg.exponent_second;
                    term_second :=
                        shift_right_jam(term_second, exponent_difference);
                else
                    v.common_exponent := term_reg.exponent_second;
                    exponent_difference :=
                        term_reg.exponent_second - term_reg.exponent_first;
                    term_first :=
                        shift_right_jam(term_first, exponent_difference);
                end if;
            end if;

            if term_reg.multiplication then
                v.magnitude := term_first;
                v.sign_value := term_reg.sign_first;
            elsif term_reg.sign_first = term_reg.sign_second then
                v.magnitude := term_first + term_second;
                v.sign_value := term_reg.sign_first;
            elsif term_first > term_second then
                v.magnitude := term_first - term_second;
                v.sign_value := term_reg.sign_first;
            elsif term_second > term_first then
                v.magnitude := term_second - term_first;
                v.sign_value := term_reg.sign_second;
            else
                v.magnitude := (others => '0');
                if term_reg.mode = "010" then
                    v.sign_value := '1';
                else
                    v.sign_value := '0';
                end if;
            end if;
        end if;

        magnitude_next <= v;
    end process;

    -- Stage 4: normalize the registered magnitude, round, and pack.
    process(all)
        variable r : std_logic_vector(31 downto 0);
        variable f : std_logic_vector(4 downto 0);
        variable shifted : datapath_t;
        variable highest_bit : integer range -1 to datapath_width - 1;
        variable result_exponent : exponent_t;
        variable shift_count : integer range -600 to 1200;
        variable rounded_sig : unsigned(24 downto 0);
        variable guard_bit, sticky_bit : std_logic;
        variable inexact, increment, overflow_to_infinity : boolean;
    begin
        r := magnitude_reg.special_result;
        f := magnitude_reg.special_flags;
        shifted := (others => '0');
        highest_bit := -1;
        result_exponent := 0;
        shift_count := 0;
        rounded_sig := (others => '0');
        guard_bit := '0';
        sticky_bit := '0';
        inexact := false;
        increment := false;
        overflow_to_infinity := false;

        if not magnitude_reg.special then
            r := (others => '0');
            f := (others => '0');
            r(31) := magnitude_reg.sign_value;
            highest_bit := leading_bit(magnitude_reg.magnitude);

            if highest_bit >= 0 then
                result_exponent :=
                    magnitude_reg.common_exponent -
                    leading_position + highest_bit;

                if result_exponent >= -126 then
                    shift_count := highest_bit - 23;
                else
                    shift_count :=
                        leading_position - 149 -
                        magnitude_reg.common_exponent;
                end if;

                if shift_count > 0 then
                    shifted := shift_right(magnitude_reg.magnitude, shift_count);
                    for i in 0 to datapath_width - 1 loop
                        if i = shift_count - 1 then
                            guard_bit := magnitude_reg.magnitude(i);
                        elsif i < shift_count - 1 and
                              magnitude_reg.magnitude(i) = '1' then
                            sticky_bit := '1';
                        end if;
                    end loop;
                elsif shift_count < 0 then
                    shifted := shift_left(magnitude_reg.magnitude, -shift_count);
                else
                    shifted := magnitude_reg.magnitude;
                end if;

                rounded_sig := shifted(24 downto 0);
                inexact := guard_bit = '1' or sticky_bit = '1';
                increment := round_increment(
                    magnitude_reg.mode, magnitude_reg.sign_value, guard_bit,
                    sticky_bit, rounded_sig(0));

                if increment then
                    rounded_sig := rounded_sig + 1;
                end if;

                if result_exponent >= -126 then
                    if rounded_sig(24) = '1' then
                        rounded_sig := shift_right(rounded_sig, 1);
                        result_exponent := result_exponent + 1;
                    end if;

                    if result_exponent > 127 then
                        f(2) := '1';
                        f(0) := '1';

                        case magnitude_reg.mode is
                            when "000" | "100" =>
                                overflow_to_infinity := true;
                            when "010" =>
                                overflow_to_infinity :=
                                    magnitude_reg.sign_value = '1';
                            when "011" =>
                                overflow_to_infinity :=
                                    magnitude_reg.sign_value = '0';
                            when others =>
                                overflow_to_infinity := false;
                        end case;

                        if overflow_to_infinity then
                            r(30 downto 0) :=
                                "1111111100000000000000000000000";
                        else
                            r(30 downto 0) :=
                                "1111111011111111111111111111111";
                        end if;
                    else
                        r(30 downto 23) := std_logic_vector(
                            to_unsigned(result_exponent + 127, 8));
                        r(22 downto 0) :=
                            std_logic_vector(rounded_sig(22 downto 0));
                        if inexact then
                            f(0) := '1';
                        end if;
                    end if;
                else
                    if rounded_sig(23) = '1' then
                        r(30 downto 23) := x"01";
                    else
                        r(30 downto 23) := x"00";
                    end if;
                    r(22 downto 0) :=
                        std_logic_vector(rounded_sig(22 downto 0));

                    if inexact then
                        f(0) := '1';
                        if rounded_sig(23) = '0' then
                            f(1) := '1';
                        end if;
                    end if;
                end if;
            end if;
        end if;

        rounded_result <= r;
        rounded_flags <= f;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            state <= idle;
            raw_reg <= raw_stage_reset;
            term_reg <= term_stage_reset;
            magnitude_reg <= magnitude_stage_reset;
            result_reg <= (others => '0');
            flags_reg <= (others => '0');
        elsif rising_edge(clk) then
            if en = '1' then
            if flush = '1' then
                state <= idle;
                raw_reg <= raw_stage_reset;
                term_reg <= term_stage_reset;
                magnitude_reg <= magnitude_stage_reset;
                result_reg <= (others => '0');
                flags_reg <= (others => '0');
            else
                case state is
                    when idle =>
                        if start = '1' then
                            raw_reg <= raw_next;
                            state <= normalize_terms;
                        end if;

                    when normalize_terms =>
                        term_reg <= term_next;
                        state <= align_terms;

                    when align_terms =>
                        magnitude_reg <= magnitude_next;
                        state <= normalize_result;

                    when normalize_result =>
                        result_reg <= rounded_result;
                        flags_reg <= rounded_flags;
                        state <= result_valid;

                    when result_valid =>
                        if consume = '1' then
                            state <= idle;
                        end if;
                end case;
            end if;
            end if;
        end if;
    end process;
end architecture rtl;
