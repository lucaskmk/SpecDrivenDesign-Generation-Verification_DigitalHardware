library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_arithmetic is
    port(
        operation : in std_logic_vector(7 downto 0);
        operand1, operand2, operand3 : in std_logic_vector(31 downto 0);
        rounding_mode : in std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end entity fp_arithmetic;

architecture rtl of fp_arithmetic is
    constant datapath_width : positive := 80;
    constant leading_position : natural := 78;
    constant group_width : positive := 8;
    constant group_count : positive := datapath_width / group_width;

    subtype significand_t is unsigned(23 downto 0);
    subtype raw_term_t is unsigned(47 downto 0);
    subtype datapath_t is unsigned(datapath_width - 1 downto 0);
    subtype exponent_t is integer range -600 to 600;

    type bit_prefix_array_t is array (0 to 3) of datapath_t;
    type group_prefix_array_t is array (0 to 4)
        of unsigned(group_count - 1 downto 0);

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

    -- Compare independent byte groups, with the most significant unequal
    -- group determining the result.
    function magnitude_greater(a, b : datapath_t) return boolean is
        variable greater : boolean;
    begin
        greater := false;
        for group_index in 0 to group_count - 1 loop
            if a(group_index * group_width + group_width - 1 downto
                 group_index * group_width) >
               b(group_index * group_width + group_width - 1 downto
                 group_index * group_width) then
                greater := true;
            elsif a(group_index * group_width + group_width - 1 downto
                    group_index * group_width) <
                  b(group_index * group_width + group_width - 1 downto
                    group_index * group_width) then
                greater := false;
            end if;
        end loop;
        return greater;
    end function;

    -- Parallel-prefix addition/subtraction. Carries within each byte and
    -- between bytes are formed with bounded-depth Boolean prefix networks,
    -- rather than an 80-bit arithmetic carry chain.
    function combine_magnitudes(
        a, b : datapath_t;
        subtract : std_logic
    ) return datapath_t is
        variable b_selected : datapath_t;
        variable bit_p, bit_g : bit_prefix_array_t;
        variable group_p, group_g : group_prefix_array_t;
        variable combined : datapath_t;
        variable distance : natural;
        variable group_carry, bit_carry : std_logic;
        variable index_value : natural;
    begin
        if subtract = '1' then
            b_selected := not b;
        else
            b_selected := b;
        end if;

        bit_p(0) := a xor b_selected;
        bit_g(0) := a and b_selected;

        for stage in 0 to 2 loop
            distance := 2 ** stage;
            for i in 0 to datapath_width - 1 loop
                if (i mod group_width) >= distance then
                    bit_g(stage + 1)(i) :=
                        bit_g(stage)(i) or
                        (bit_p(stage)(i) and bit_g(stage)(i - distance));
                    bit_p(stage + 1)(i) :=
                        bit_p(stage)(i) and bit_p(stage)(i - distance);
                else
                    bit_g(stage + 1)(i) := bit_g(stage)(i);
                    bit_p(stage + 1)(i) := bit_p(stage)(i);
                end if;
            end loop;
        end loop;

        for group_index in 0 to group_count - 1 loop
            index_value := group_index * group_width + group_width - 1;
            group_g(0)(group_index) := bit_g(3)(index_value);
            group_p(0)(group_index) := bit_p(3)(index_value);
        end loop;

        for stage in 0 to 3 loop
            distance := 2 ** stage;
            for group_index in 0 to group_count - 1 loop
                if group_index >= distance then
                    group_g(stage + 1)(group_index) :=
                        group_g(stage)(group_index) or
                        (group_p(stage)(group_index) and
                         group_g(stage)(group_index - distance));
                    group_p(stage + 1)(group_index) :=
                        group_p(stage)(group_index) and
                        group_p(stage)(group_index - distance);
                else
                    group_g(stage + 1)(group_index) :=
                        group_g(stage)(group_index);
                    group_p(stage + 1)(group_index) :=
                        group_p(stage)(group_index);
                end if;
            end loop;
        end loop;

        for group_index in 0 to group_count - 1 loop
            if group_index = 0 then
                group_carry := subtract;
            else
                group_carry :=
                    group_g(4)(group_index - 1) or
                    (group_p(4)(group_index - 1) and subtract);
            end if;

            for bit_index in 0 to group_width - 1 loop
                index_value := group_index * group_width + bit_index;
                if bit_index = 0 then
                    bit_carry := group_carry;
                else
                    bit_carry :=
                        bit_g(3)(index_value - 1) or
                        (bit_p(3)(index_value - 1) and group_carry);
                end if;
                combined(index_value) := bit_p(0)(index_value) xor bit_carry;
            end loop;
        end loop;

        return combined;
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
    process(all)
        variable r : std_logic_vector(31 downto 0);
        variable f : std_logic_vector(4 downto 0);

        variable supported : boolean;
        variable addition : boolean;
        variable multiplication : boolean;
        variable fused : boolean;
        variable nan_a, nan_b, nan_c : boolean;
        variable inf_a, inf_b, inf_c : boolean;
        variable zero_a, zero_b : boolean;
        variable product_infinite : boolean;
        variable invalid_operation : boolean;
        variable any_nan, any_snan : boolean;

        variable sign_first, sign_second, sign_result : std_logic;
        variable sig_a, sig_b, sig_c : significand_t;
        variable exp_a, exp_b, exp_c : exponent_t;

        variable raw_first, raw_second : raw_term_t;
        variable top_first, top_second : integer range -1 to 47;
        variable exponent_first, exponent_second : exponent_t;
        variable common_exponent : exponent_t;
        variable exponent_difference : natural range 0 to 1200;

        variable term_first, term_second : datapath_t;
        variable magnitude, shifted : datapath_t;
        variable highest_bit : integer range -1 to datapath_width - 1;
        variable result_exponent : exponent_t;
        variable shift_count : integer range -600 to 1200;

        variable rounded_sig : unsigned(24 downto 0);
        variable guard_bit, sticky_bit : std_logic;
        variable inexact, increment : boolean;
        variable overflow_to_infinity : boolean;
    begin
        r := x"7FC00000";
        f := (others => '0');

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

        raw_first := (others => '0');
        raw_second := (others => '0');
        top_first := -1;
        top_second := -1;
        exponent_first := 0;
        exponent_second := 0;
        common_exponent := 0;
        exponent_difference := 0;
        term_first := (others => '0');
        term_second := (others => '0');
        magnitude := (others => '0');
        shifted := (others => '0');
        sign_result := '0';
        highest_bit := -1;
        result_exponent := 0;
        shift_count := 0;
        rounded_sig := (others => '0');
        guard_bit := '0';
        sticky_bit := '0';
        inexact := false;
        increment := false;
        overflow_to_infinity := false;

        if supported and
           (rounding_mode = "000" or rounding_mode = "001" or
            rounding_mode = "010" or rounding_mode = "011" or
            rounding_mode = "100") then

            if any_nan or invalid_operation then
                r := x"7FC00000";
                if any_snan or invalid_operation then
                    f(4) := '1';
                end if;

            elsif addition and (inf_a or inf_b) then
                r := x"7F800000";
                if inf_a then
                    r(31) := sign_first;
                else
                    r(31) := sign_second;
                end if;

            elsif (multiplication or fused) and
                  (product_infinite or (fused and inf_c)) then
                r := x"7F800000";
                if product_infinite then
                    r(31) := sign_first;
                else
                    r(31) := sign_second;
                end if;

            else
                if addition then
                    raw_first := resize(sig_a, raw_first'length);
                    raw_second := resize(sig_b, raw_second'length);
                else
                    raw_first := sig_a * sig_b;
                    if fused then
                        raw_second := resize(sig_c, raw_second'length);
                    end if;
                end if;

                for i in raw_term_t'range loop
                    if raw_first(i) = '1' and top_first = -1 then
                        top_first := i;
                    end if;
                    if raw_second(i) = '1' and top_second = -1 then
                        top_second := i;
                    end if;
                end loop;

                if top_first >= 0 then
                    term_first := shift_left(
                        resize(raw_first, datapath_width),
                        leading_position - top_first);
                    if addition then
                        exponent_first := exp_a + top_first;
                    else
                        exponent_first := exp_a + exp_b + top_first;
                    end if;
                end if;

                if top_second >= 0 then
                    term_second := shift_left(
                        resize(raw_second, datapath_width),
                        leading_position - top_second);
                    if addition then
                        exponent_second := exp_b + top_second;
                    else
                        exponent_second := exp_c + top_second;
                    end if;
                end if;

                -- A discarded alignment tail occurs only when the terms
                -- are too far apart for deep cancellation.
                if top_first < 0 and top_second >= 0 then
                    common_exponent := exponent_second;
                elsif top_second < 0 and top_first >= 0 then
                    common_exponent := exponent_first;
                elsif top_first >= 0 and top_second >= 0 then
                    if exponent_first >= exponent_second then
                        common_exponent := exponent_first;
                        exponent_difference :=
                            exponent_first - exponent_second;
                        term_second :=
                            shift_right_jam(term_second, exponent_difference);
                    else
                        common_exponent := exponent_second;
                        exponent_difference :=
                            exponent_second - exponent_first;
                        term_first :=
                            shift_right_jam(term_first, exponent_difference);
                    end if;
                end if;

                if multiplication then
                    magnitude := term_first;
                    sign_result := sign_first;
                elsif sign_first = sign_second then
                    magnitude := combine_magnitudes(
                        term_first, term_second, '0');
                    sign_result := sign_first;
                elsif term_first = term_second then
                    magnitude := (others => '0');
                    if rounding_mode = "010" then
                        sign_result := '1';
                    else
                        sign_result := '0';
                    end if;
                elsif magnitude_greater(term_first, term_second) then
                    magnitude := combine_magnitudes(
                        term_first, term_second, '1');
                    sign_result := sign_first;
                else
                    magnitude := combine_magnitudes(
                        term_second, term_first, '1');
                    sign_result := sign_second;
                end if;

                for i in datapath_t'range loop
                    if magnitude(i) = '1' and highest_bit = -1 then
                        highest_bit := i;
                    end if;
                end loop;

                r := (others => '0');
                r(31) := sign_result;

                if highest_bit >= 0 then
                    result_exponent :=
                        common_exponent - leading_position + highest_bit;

                    if result_exponent >= -126 then
                        shift_count := highest_bit - 23;
                    else
                        shift_count :=
                            leading_position - 149 - common_exponent;
                    end if;

                    if shift_count > 0 then
                        shifted := shift_right(magnitude, shift_count);
                        for i in 0 to datapath_width - 1 loop
                            if i = shift_count - 1 then
                                guard_bit := magnitude(i);
                            elsif i < shift_count - 1 and
                                  magnitude(i) = '1' then
                                sticky_bit := '1';
                            end if;
                        end loop;
                    elsif shift_count < 0 then
                        shifted := shift_left(magnitude, -shift_count);
                    else
                        shifted := magnitude;
                    end if;

                    rounded_sig := shifted(24 downto 0);
                    inexact := guard_bit = '1' or sticky_bit = '1';
                    increment := round_increment(
                        rounding_mode, sign_result, guard_bit,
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

                            case rounding_mode is
                                when "000" | "100" =>
                                    overflow_to_infinity := true;
                                when "010" =>
                                    overflow_to_infinity :=
                                        sign_result = '1';
                                when "011" =>
                                    overflow_to_infinity :=
                                        sign_result = '0';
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
        end if;

        result <= r;
        flags <= f;
    end process;
end architecture rtl;
