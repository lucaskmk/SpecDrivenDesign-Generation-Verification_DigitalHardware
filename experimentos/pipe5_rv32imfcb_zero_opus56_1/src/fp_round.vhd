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

    -- Rounding decision from mode, sign, quotient parity and G/R/S bits.
    function round_up(
        mode : std_logic_vector(2 downto 0);
        sgn : std_logic;
        lsb : std_logic;
        grs : std_logic_vector(2 downto 0)
    ) return std_logic is
        variable inexact : std_logic;
        variable inc : std_logic;
    begin
        inexact := grs(2) or grs(1) or grs(0);
        case mode is
            when "001" =>
                inc := '0';
            when "010" =>
                inc := inexact and sgn;
            when "011" =>
                inc := inexact and (not sgn);
            when "100" =>
                inc := grs(2);
            when others =>
                inc := grs(2) and (grs(1) or grs(0) or lsb);
        end case;
        return inc;
    end function;

begin

    process(sign, exp, sig, rm)
        variable e : integer range -2048 to 2048;
        variable dist : integer range 0 to 27;
        variable shifted : unsigned(26 downto 0);
        variable sticky : std_logic;
        variable grs : std_logic_vector(2 downto 0);
        variable inc : std_logic;
        variable inexact : std_logic;
        variable tiny : std_logic;
        variable rounded : unsigned(24 downto 0);
        variable max_finite : std_logic;
    begin
        result <= sign & "0000000000000000000000000000000";
        flags <= "00000";

        e := to_integer(exp);

        -- Subnormal alignment distance, saturated once all bits are sticky.
        if e >= 1 then
            dist := 0;
        elsif e < -26 then
            dist := 27;
        else
            dist := 1 - e;
        end if;

        shifted := shift_right(unsigned(sig), dist);
        sticky := '0';
        for i in 0 to 26 loop
            if i < dist then
                sticky := sticky or sig(i);
            end if;
        end loop;

        grs := shifted(2) & shifted(1) & (shifted(0) or sticky);
        inexact := grs(2) or grs(1) or grs(0);
        inc := round_up(rm, sign, shifted(3), grs);

        rounded := resize(shifted(26 downto 3), 25);
        if inc = '1' then
            rounded := rounded + 1;
        end if;

        -- Tininess after rounding, with an unbounded exponent.
        tiny := '0';
        if e < 0 then
            tiny := '1';
        elsif e = 0 then
            tiny := '1';
            if sig(26 downto 3) = x"FFFFFF"
               and round_up(rm, sign, sig(3), sig(2 downto 0)) = '1' then
                tiny := '0';
            end if;
        end if;

        -- Overflow delivers the largest finite value in these cases.
        max_finite := '0';
        if rm = "001"
           or (rm = "010" and sign = '0')
           or (rm = "011" and sign = '1') then
            max_finite := '1';
        end if;

        if unsigned(sig) /= 0 then
            if e <= 0 then
                -- A carry into bit 23 naturally yields the smallest normal.
                result <= sign & "0000000" & std_logic_vector(rounded(23 downto 0));
                flags <= "000" & (tiny and inexact) & inexact;
            else
                if rounded(24) = '1' then
                    e := e + 1;
                end if;

                if e >= 255 then
                    if max_finite = '1' then
                        result <= sign & "1111111011111111111111111111111";
                    else
                        result <= sign & "1111111100000000000000000000000";
                    end if;
                    flags <= "00101";
                else
                    -- On carry the low 23 bits are already zero.
                    result <= sign
                              & std_logic_vector(to_unsigned(e, 8))
                              & std_logic_vector(rounded(22 downto 0));
                    flags <= "0000" & inexact;
                end if;
            end if;
        end if;
    end process;

end rtl;
