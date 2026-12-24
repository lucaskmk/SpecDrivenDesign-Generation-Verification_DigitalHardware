library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_round is
    port(
        sign : in std_logic;
        exp : in signed(11 downto 0);
        sig : in std_logic_vector(26 downto 0);
        rm : in std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fp_round;

architecture rtl of fp_round is

    -- Rounding increment decision: l = least significant kept bit,
    -- g = first discarded bit, t = OR of the remaining discarded bits.
    function round_inc(
        mode : std_logic_vector(2 downto 0);
        s : std_logic;
        l : std_logic;
        g : std_logic;
        t : std_logic
    ) return std_logic is
    begin
        case mode is
            when "001" =>
                return '0';
            when "010" =>
                return s and (g or t);
            when "011" =>
                return (not s) and (g or t);
            when "100" =>
                return g;
            when others =>
                return g and (t or l);
        end case;
    end function;

begin

    process(sign, exp, sig, rm)
        variable e : integer;
        variable d : integer;
        variable ext : unsigned(53 downto 0);
        variable shifted : unsigned(53 downto 0);
        variable kept : unsigned(23 downto 0);
        variable r : unsigned(24 downto 0);
        variable l_bit : std_logic;
        variable g_bit : std_logic;
        variable t_bit : std_logic;
        variable inc : std_logic;
        variable nx : std_logic;
        variable uf : std_logic;
        variable overflow : std_logic;
        variable tiny : std_logic;
        variable all_ones : std_logic;
        variable inc_norm : std_logic;
        variable mag : std_logic_vector(30 downto 0);
        variable to_inf : std_logic;
        variable exp_field : unsigned(7 downto 0);
    begin
        e := to_integer(exp);
        mag := (others => '0');
        nx := '0';
        uf := '0';
        overflow := '0';

        if unsigned(sig) = 0 then
            -- Signed zero, no flags
            mag := (others => '0');
        elsif e >= 255 then
            overflow := '1';
        elsif e >= 1 then
            -- Normal range
            kept := unsigned(sig(26 downto 3));
            l_bit := sig(3);
            g_bit := sig(2);
            t_bit := sig(1) or sig(0);
            inc := round_inc(rm, sign, l_bit, g_bit, t_bit);
            r := resize(kept, 25);
            if inc = '1' then
                r := r + 1;
            end if;
            nx := g_bit or t_bit;
            if r(24) = '1' then
                if e = 254 then
                    overflow := '1';
                else
                    exp_field := to_unsigned(e + 1, 8);
                    mag := std_logic_vector(exp_field) & "00000000000000000000000";
                end if;
            else
                exp_field := to_unsigned(e, 8);
                mag := std_logic_vector(exp_field) & std_logic_vector(r(22 downto 0));
            end if;
        else
            -- Subnormal range: denormalize by d = 1 - exp places
            d := 1 - e;
            if d > 26 then
                d := 26;
            end if;
            ext := unsigned(sig) & to_unsigned(0, 27);
            shifted := shift_right(ext, d);
            kept := shifted(53 downto 30);
            l_bit := shifted(30);
            g_bit := shifted(29);
            if shifted(28 downto 0) /= 0 then
                t_bit := '1';
            else
                t_bit := '0';
            end if;
            inc := round_inc(rm, sign, l_bit, g_bit, t_bit);
            r := resize(kept, 25);
            if inc = '1' then
                r := r + 1;
            end if;
            nx := g_bit or t_bit;
            mag := std_logic_vector(resize(r, 31));

            -- Tininess after rounding
            tiny := '1';
            if e = 0 then
                if sig(26 downto 3) = "111111111111111111111111" then
                    all_ones := '1';
                else
                    all_ones := '0';
                end if;
                inc_norm := round_inc(rm, sign, sig(3), sig(2), sig(1) or sig(0));
                if all_ones = '1' and inc_norm = '1' then
                    tiny := '0';
                end if;
            end if;
            uf := nx and tiny;
        end if;

        if overflow = '1' then
            case rm is
                when "001" =>
                    to_inf := '0';
                when "010" =>
                    to_inf := sign;
                when "011" =>
                    to_inf := not sign;
                when others =>
                    to_inf := '1';
            end case;
            if to_inf = '1' then
                mag := "1111111100000000000000000000000";
            else
                mag := "1111111011111111111111111111111";
            end if;
            result <= sign & mag;
            flags <= "00101";
        else
            result <= sign & mag;
            flags <= "000" & uf & nx;
        end if;
    end process;

end rtl;
