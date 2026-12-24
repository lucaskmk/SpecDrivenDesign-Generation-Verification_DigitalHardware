library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_round is
    port(
        sign : in std_logic;
        exp : in signed(11 downto 0);
        mant : in std_logic_vector(26 downto 0);
        rm : in std_logic_vector(2 downto 0);
        special : in std_logic;
        special_result : in std_logic_vector(31 downto 0);
        special_flags : in std_logic_vector(4 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fp_round;

architecture rtl of fp_round is

    -- Returns '1' when the retained significand must be incremented.
    function round_inc(
        mode : std_logic_vector(2 downto 0);
        neg : std_logic;
        lsb : std_logic;
        grs : std_logic_vector(2 downto 0)
    ) return std_logic is
        variable inexact : std_logic;
    begin
        inexact := grs(2) or grs(1) or grs(0);
        case mode is
            when "000" => return grs(2) and (grs(1) or grs(0) or lsb); -- RNE
            when "010" => return neg and inexact;                      -- RDN
            when "011" => return (not neg) and inexact;                -- RUP
            when "100" => return grs(2);                               -- RMM
            when others => return '0';                                 -- RTZ and reserved
        end case;
    end function;

begin

    process(all)
        variable e : integer range -2048 to 2047;
        variable amount : integer range 0 to 27;
        variable value : unsigned(26 downto 0);
        variable shifted : unsigned(26 downto 0);
        variable base : unsigned(31 downto 0);
        variable significand : unsigned(31 downto 0);
        variable packed : unsigned(31 downto 0);
        variable inc : std_logic;
        variable nx : std_logic;
        variable uf : std_logic;
        variable tiny : boolean;
        variable overflow : boolean;
        variable to_inf : boolean;
    begin
        e := to_integer(exp);
        value := unsigned(mant);
        shifted := value;
        amount := 0;
        base := (others => '0');

        -- Denormalize tiny values, collecting every lost bit into sticky.
        if e <= 0 then
            if e < -26 then
                amount := 27;
            else
                amount := 1 - e;
            end if;
            shifted := shift_right(value, amount);
            if shift_left(shifted, amount) /= value then
                shifted(0) := '1';
            end if;
        elsif e <= 255 then
            base := shift_left(to_unsigned(e - 1, 32), 23);
        end if;

        inc := round_inc(rm, sign, shifted(3), std_logic_vector(shifted(2 downto 0)));
        nx := shifted(2) or shifted(1) or shifted(0);

        -- Adding the significand (with its integer bit) propagates any carry
        -- into the exponent field.
        significand := resize(shifted(26 downto 3), 32);
        if inc = '1' then
            significand := significand + 1;
        end if;
        packed := base + significand;

        overflow := e >= 256 or packed >= x"7F800000";

        -- Tininess after rounding at 24-bit precision with unbounded exponent.
        tiny := e < 0;
        if e = 0 then
            tiny := not (mant(26 downto 3) = x"FFFFFF" and
                         round_inc(rm, sign, mant(3), mant(2 downto 0)) = '1');
        end if;
        uf := '0';
        if tiny then
            uf := nx;
        end if;

        to_inf := rm = "000" or rm = "100" or
                  (rm = "010" and sign = '1') or
                  (rm = "011" and sign = '0');

        if special = '1' then
            result <= special_result;
            flags <= special_flags;
        elsif overflow then
            if to_inf then
                result <= sign & "1111111100000000000000000000000";
            else
                result <= sign & "1111111011111111111111111111111";
            end if;
            flags <= "00101";
        else
            result <= sign & std_logic_vector(packed(30 downto 0));
            flags <= "000" & uf & nx;
        end if;
    end process;

end rtl;
