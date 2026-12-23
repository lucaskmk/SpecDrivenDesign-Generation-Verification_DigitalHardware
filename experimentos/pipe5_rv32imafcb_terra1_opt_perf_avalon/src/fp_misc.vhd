library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_misc is
    port(
        operation : in std_logic_vector(7 downto 0);
        operand1, operand2 : in std_logic_vector(31 downto 0);
        rounding_mode : in std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end entity fp_misc;

architecture rtl of fp_misc is
    function round_up(
        mode_value : std_logic_vector(2 downto 0);
        sign_value : std_logic;
        guard_bit  : boolean;
        sticky_bit : boolean;
        lsb_bit    : std_logic;
        inexact    : boolean
    ) return boolean is
    begin
        case mode_value is
            when "000" =>
                return guard_bit and (sticky_bit or lsb_bit = '1');
            when "001" =>
                return false;
            when "010" =>
                return sign_value = '1' and inexact;
            when "011" =>
                return sign_value = '0' and inexact;
            when "100" =>
                return guard_bit;
            when others =>
                return false;
        end case;
    end function;
begin
    process(all)
        variable out_value : std_logic_vector(31 downto 0);
        variable out_flags : std_logic_vector(4 downto 0);
        variable exp1, exp2 : unsigned(7 downto 0);
        variable frac1, frac2 : unsigned(22 downto 0);
        variable nan1, nan2 : boolean;
        variable snan1, snan2 : boolean;
        variable zero1, zero2 : boolean;
        variable equal_values, less_values : boolean;
        variable negative : std_logic;
        variable unbiased_exp : integer;
        variable shift_count : integer;
        variable top_bit : integer;
        variable significand : unsigned(23 downto 0);
        variable magnitude : unsigned(63 downto 0);
        variable int_magnitude : unsigned(31 downto 0);
        variable rounded_sig : unsigned(24 downto 0);
        variable guard_bit, sticky_bit, inexact : boolean;
        variable invalid_conversion : boolean;
    begin
        out_value := (others => '0');
        out_flags := (others => '0');

        exp1 := unsigned(operand1(30 downto 23));
        exp2 := unsigned(operand2(30 downto 23));
        frac1 := unsigned(operand1(22 downto 0));
        frac2 := unsigned(operand2(22 downto 0));

        nan1 := exp1 = 255 and frac1 /= 0;
        nan2 := exp2 = 255 and frac2 /= 0;
        snan1 := nan1 and operand1(22) = '0';
        snan2 := nan2 and operand2(22) = '0';
        zero1 := exp1 = 0 and frac1 = 0;
        zero2 := exp2 = 0 and frac2 = 0;

        equal_values := operand1 = operand2 or (zero1 and zero2);
        less_values := false;
        if not equal_values then
            if operand1(31) /= operand2(31) then
                less_values := operand1(31) = '1';
            elsif operand1(31) = '0' then
                less_values := unsigned(operand1(30 downto 0)) <
                               unsigned(operand2(30 downto 0));
            else
                less_values := unsigned(operand1(30 downto 0)) >
                               unsigned(operand2(30 downto 0));
            end if;
        end if;

        negative := '0';
        unbiased_exp := 0;
        shift_count := 0;
        top_bit := 0;
        significand := (others => '0');
        magnitude := (others => '0');
        int_magnitude := (others => '0');
        rounded_sig := (others => '0');
        guard_bit := false;
        sticky_bit := false;
        inexact := false;
        invalid_conversion := false;

        case operation is
            when x"00" =>
                out_value := operand2(31) & operand1(30 downto 0);

            when x"01" =>
                out_value := (not operand2(31)) & operand1(30 downto 0);

            when x"02" =>
                out_value := (operand1(31) xor operand2(31)) &
                             operand1(30 downto 0);

            when x"03" | x"04" =>
                if snan1 or snan2 then
                    out_flags(4) := '1';
                end if;

                if nan1 and nan2 then
                    out_value := x"7FC00000";
                elsif nan1 then
                    out_value := operand2;
                elsif nan2 then
                    out_value := operand1;
                elsif zero1 and zero2 then
                    if operation = x"03" then
                        out_value(31) := operand1(31) or operand2(31);
                    else
                        out_value(31) := operand1(31) and operand2(31);
                    end if;
                elsif operation = x"03" then
                    if less_values then
                        out_value := operand1;
                    else
                        out_value := operand2;
                    end if;
                else
                    if less_values then
                        out_value := operand2;
                    else
                        out_value := operand1;
                    end if;
                end if;

            when x"05" | x"06" | x"07" =>
                if nan1 or nan2 then
                    if operation /= x"05" or snan1 or snan2 then
                        out_flags(4) := '1';
                    end if;
                else
                    case operation is
                        when x"05" =>
                            if equal_values then
                                out_value(0) := '1';
                            end if;
                        when x"06" =>
                            if less_values then
                                out_value(0) := '1';
                            end if;
                        when others =>
                            if less_values or equal_values then
                                out_value(0) := '1';
                            end if;
                    end case;
                end if;

            when x"08" =>
                if nan1 then
                    if operand1(22) = '1' then
                        out_value(9) := '1';
                    else
                        out_value(8) := '1';
                    end if;
                elsif exp1 = 255 then
                    if operand1(31) = '1' then
                        out_value(0) := '1';
                    else
                        out_value(7) := '1';
                    end if;
                elsif exp1 = 0 then
                    if frac1 = 0 then
                        if operand1(31) = '1' then
                            out_value(3) := '1';
                        else
                            out_value(4) := '1';
                        end if;
                    else
                        if operand1(31) = '1' then
                            out_value(2) := '1';
                        else
                            out_value(5) := '1';
                        end if;
                    end if;
                else
                    if operand1(31) = '1' then
                        out_value(1) := '1';
                    else
                        out_value(6) := '1';
                    end if;
                end if;

            when x"09" | x"0A" =>
                out_value := operand1;

            when x"0B" | x"0C" =>
                if unsigned(rounding_mode) <= 4 then
                    negative := operand1(31);

                    if exp1 = 255 then
                        invalid_conversion := true;
                    else
                        significand(22 downto 0) := frac1;
                        if exp1 = 0 then
                            significand(23) := '0';
                            unbiased_exp := -126;
                        else
                            significand(23) := '1';
                            unbiased_exp := to_integer(exp1) - 127;
                        end if;

                        if unbiased_exp >= 32 then
                            invalid_conversion := true;
                        else
                            shift_count := 23 - unbiased_exp;
                            if shift_count > 0 then
                                magnitude := shift_right(
                                    resize(significand, 64), shift_count
                                );
                                for i in 0 to 23 loop
                                    if i < shift_count and
                                       significand(i) = '1' then
                                        inexact := true;
                                        if i = shift_count - 1 then
                                            guard_bit := true;
                                        else
                                            sticky_bit := true;
                                        end if;
                                    end if;
                                end loop;
                            else
                                magnitude := shift_left(
                                    resize(significand, 64), -shift_count
                                );
                            end if;

                            if round_up(rounding_mode, negative, guard_bit,
                                        sticky_bit, magnitude(0), inexact) then
                                magnitude := magnitude + 1;
                            end if;

                            if operation = x"0B" then
                                if negative = '1' then
                                    if magnitude >
                                       unsigned'(x"0000000080000000") then
                                        invalid_conversion := true;
                                    end if;
                                elsif magnitude >
                                      unsigned'(x"000000007FFFFFFF") then
                                    invalid_conversion := true;
                                end if;
                            else
                                if negative = '1' and magnitude /= 0 then
                                    invalid_conversion := true;
                                elsif magnitude >
                                      unsigned'(x"00000000FFFFFFFF") then
                                    invalid_conversion := true;
                                end if;
                            end if;
                        end if;
                    end if;

                    if invalid_conversion then
                        out_flags(4) := '1';
                        if operation = x"0B" then
                            if negative = '1' and not nan1 then
                                out_value := x"80000000";
                            else
                                out_value := x"7FFFFFFF";
                            end if;
                        else
                            if negative = '1' and not nan1 then
                                out_value := x"00000000";
                            else
                                out_value := x"FFFFFFFF";
                            end if;
                        end if;
                    else
                        if negative = '1' then
                            out_value := std_logic_vector(
                                (not magnitude(31 downto 0)) + 1
                            );
                        else
                            out_value := std_logic_vector(
                                magnitude(31 downto 0)
                            );
                        end if;
                        if inexact then
                            out_flags(0) := '1';
                        end if;
                    end if;
                end if;

            when x"0D" | x"0E" =>
                if unsigned(rounding_mode) <= 4 then
                    if operation = x"0D" and operand1(31) = '1' then
                        negative := '1';
                        int_magnitude := (not unsigned(operand1)) + 1;
                    else
                        negative := '0';
                        int_magnitude := unsigned(operand1);
                    end if;

                    if int_magnitude /= 0 then
                        top_bit := 0;
                        for i in 0 to 31 loop
                            if int_magnitude(i) = '1' then
                                top_bit := i;
                            end if;
                        end loop;

                        shift_count := top_bit - 23;
                        if shift_count > 0 then
                            rounded_sig := resize(
                                shift_right(int_magnitude, shift_count), 25
                            );
                            for i in 0 to 31 loop
                                if i < shift_count and
                                   int_magnitude(i) = '1' then
                                    inexact := true;
                                    if i = shift_count - 1 then
                                        guard_bit := true;
                                    else
                                        sticky_bit := true;
                                    end if;
                                end if;
                            end loop;
                        else
                            rounded_sig := resize(
                                shift_left(int_magnitude, -shift_count), 25
                            );
                        end if;

                        if round_up(rounding_mode, negative, guard_bit,
                                    sticky_bit, rounded_sig(0), inexact) then
                            rounded_sig := rounded_sig + 1;
                        end if;

                        if rounded_sig(24) = '1' then
                            rounded_sig := shift_right(rounded_sig, 1);
                            top_bit := top_bit + 1;
                        end if;

                        out_value(31) := negative;
                        out_value(30 downto 23) :=
                            std_logic_vector(to_unsigned(top_bit + 127, 8));
                        out_value(22 downto 0) :=
                            std_logic_vector(rounded_sig(22 downto 0));
                        if inexact then
                            out_flags(0) := '1';
                        end if;
                    end if;
                end if;

            when others =>
                null;
        end case;

        result <= out_value;
        flags <= out_flags;
    end process;
end architecture rtl;
