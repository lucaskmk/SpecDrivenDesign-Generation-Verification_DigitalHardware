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
    -- The complete product occupies at most 48 bits. The remaining low
    -- bits preserve alignment and rounding information.
    constant datapath_width : positive := 80;
    constant leading_position : natural := 78;

    subtype significand_t is unsigned(23 downto 0);
    subtype raw_term_t is unsigned(47 downto 0);
    subtype datapath_t is unsigned(datapath_width - 1 downto 0);
    subtype exponent_t is integer range -600 to 600;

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

    -- Seven fixed-distance stages implement the bounded barrel shifter.
    -- Each stage jams discarded bits into bit zero. Counts at least as
    -- large as the datapath produce only the sticky bit.
    function shift_right_jam(value : datapath_t; count : natural)
        return datapath_t is
        variable shifted_value : datapath_t;
        variable count_bits : unsigned(6 downto 0);
        variable sticky : std_logic;
    begin
        shifted_value := value;

        if count >= datapath_width then
            sticky := '0';
            for i in datapath_t'range loop
                sticky := sticky or value(i);
            end loop;
            shifted_value := (others => '0');
            shifted_value(0) := sticky;
        else
            count_bits := to_unsigned(count, count_bits'length);
            for stage in 0 to 6 loop
                if count_bits(stage) = '1' then
                    sticky := '0';
                    for i in 0 to datapath_width - 1 loop
                        if i < 2 ** stage then
                            sticky := sticky or shifted_value(i);
                        end if;
                    end loop;
                    shifted_value :=
                        shift_right(shifted_value, 2 ** stage);
                    shifted_value(0) := shifted_value(0) or sticky;
                end if;
            end loop;
        end if;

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
        variable smaller_term, aligned_term : datapath_t;
        variable first_is_smaller : boolean;
        variable magnitude, round_window : datapath_t;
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
        smaller_term := (others => '0');
        aligned_term := (others => '0');
        first_is_smaller := false;
        magnitude := (others => '0');
        round_window := (others => '0');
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

                if top_first < 0 and top_second >= 0 then
                    common_exponent := exponent_second;
                elsif top_second < 0 and top_first >= 0 then
                    common_exponent := exponent_first;
                elsif top_first >= 0 and top_second >= 0 then
                    -- Select the smaller term before the alignment shifter
                    -- so that both operand orders share the same datapath.
                    if exponent_first >= exponent_second then
                        common_exponent := exponent_first;
                        exponent_difference :=
                            exponent_first - exponent_second;
                        smaller_term := term_second;
                        first_is_smaller := false;
                    else
                        common_exponent := exponent_second;
                        exponent_difference :=
                            exponent_second - exponent_first;
                        smaller_term := term_first;
                        first_is_smaller := true;
                    end if;

                    aligned_term :=
                        shift_right_jam(smaller_term, exponent_difference);
                    if first_is_smaller then
                        term_first := aligned_term;
                    else
                        term_second := aligned_term;
                    end if;
                end if;

                -- Alignment loses bits only when the operands are too far
                -- apart for deep cancellation. The jammed bit then retains
                -- the information needed for the final rounding decision.
                if multiplication then
                    magnitude := term_first;
                    sign_result := sign_first;
                elsif sign_first = sign_second then
                    magnitude := term_first + term_second;
                    sign_result := sign_first;
                elsif term_first > term_second then
                    magnitude := term_first - term_second;
                    sign_result := sign_first;
                elsif term_second > term_first then
                    magnitude := term_second - term_first;
                    sign_result := sign_second;
                else
                    magnitude := (others => '0');
                    if rounding_mode = "010" then
                        sign_result := '1';
                    else
                        sign_result := '0';
                    end if;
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
                        -- Subnormal units have weight 2**(-149).
                        shift_count :=
                            leading_position - 149 - common_exponent;
                    end if;

                    if shift_count >= 2 then
                        -- Keep the guard bit separate from the jammed
                        -- sticky bit while sharing one bounded shifter.
                        round_window :=
                            shift_right_jam(magnitude, shift_count - 2);
                        rounded_sig := round_window(26 downto 2);
                        guard_bit := round_window(1);
                        sticky_bit := round_window(0);
                    elsif shift_count = 1 then
                        rounded_sig := magnitude(25 downto 1);
                        guard_bit := magnitude(0);
                        sticky_bit := '0';
                    elsif shift_count = 0 then
                        rounded_sig := magnitude(24 downto 0);
                    else
                        rounded_sig := shift_left(
                            magnitude(24 downto 0), -shift_count);
                    end if;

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
