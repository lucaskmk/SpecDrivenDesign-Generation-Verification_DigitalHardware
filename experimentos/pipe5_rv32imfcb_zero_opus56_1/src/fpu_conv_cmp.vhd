library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_conv_cmp is
    port(
        fp_op : in std_logic_vector(3 downto 0);
        rm : in std_logic_vector(2 downto 0);
        fs1 : in std_logic_vector(31 downto 0);
        fs2 : in std_logic_vector(31 downto 0);
        int_rs1 : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_conv_cmp;

architecture rtl of fpu_conv_cmp is

    constant CANONICAL_NAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FLAGS_NONE : std_logic_vector(4 downto 0) := "00000";
    constant FLAGS_NV : std_logic_vector(4 downto 0) := "10000";
    constant FLAGS_NX : std_logic_vector(4 downto 0) := "00001";
    constant ZERO_FRAC : std_logic_vector(22 downto 0) := (others => '0');
    constant ZERO_MAG : std_logic_vector(30 downto 0) := (others => '0');

    -- Operand classification
    signal nan1, nan2 : std_logic;
    signal snan1, snan2 : std_logic;
    signal class_mask : std_logic_vector(31 downto 0);

    -- Ordering: total_less places -0 below +0
    signal total_less : std_logic;
    signal both_zero : std_logic;
    signal bits_equal : std_logic;

    -- Integer to float
    signal i2f_sign : std_logic;
    signal i2f_exp : signed(11 downto 0);
    signal i2f_sig : std_logic_vector(26 downto 0);
    signal i2f_result : std_logic_vector(31 downto 0);
    signal i2f_flags : std_logic_vector(4 downto 0);

    -- Float to integer
    signal f2i_result : std_logic_vector(31 downto 0);
    signal f2i_flags : std_logic_vector(4 downto 0);

begin

    u_round : entity work.fp_round
        port map(
            sign => i2f_sign,
            exp => i2f_exp,
            sig => i2f_sig,
            rm => rm,
            result => i2f_result,
            flags => i2f_flags
        );

    classify : process(all)
        variable mask : std_logic_vector(31 downto 0);
        variable is_nan1, is_nan2 : std_logic;
    begin
        is_nan1 := '0';
        is_nan2 := '0';
        if fs1(30 downto 23) = "11111111" and fs1(22 downto 0) /= ZERO_FRAC then
            is_nan1 := '1';
        end if;
        if fs2(30 downto 23) = "11111111" and fs2(22 downto 0) /= ZERO_FRAC then
            is_nan2 := '1';
        end if;
        nan1 <= is_nan1;
        nan2 <= is_nan2;
        snan1 <= is_nan1 and not fs1(22);
        snan2 <= is_nan2 and not fs2(22);

        mask := (others => '0');
        if is_nan1 = '1' then
            if fs1(22) = '1' then
                mask(9) := '1';
            else
                mask(8) := '1';
            end if;
        elsif fs1(30 downto 23) = "11111111" then
            if fs1(31) = '1' then
                mask(0) := '1';
            else
                mask(7) := '1';
            end if;
        elsif fs1(30 downto 23) = "00000000" then
            if fs1(22 downto 0) = ZERO_FRAC then
                if fs1(31) = '1' then
                    mask(3) := '1';
                else
                    mask(4) := '1';
                end if;
            else
                if fs1(31) = '1' then
                    mask(2) := '1';
                else
                    mask(5) := '1';
                end if;
            end if;
        else
            if fs1(31) = '1' then
                mask(1) := '1';
            else
                mask(6) := '1';
            end if;
        end if;
        class_mask <= mask;
    end process;

    ordering : process(all)
    begin
        total_less <= '0';
        both_zero <= '0';
        bits_equal <= '0';

        if fs1(31) /= fs2(31) then
            total_less <= fs1(31);
        elsif fs1(31) = '0' then
            if unsigned(fs1(30 downto 0)) < unsigned(fs2(30 downto 0)) then
                total_less <= '1';
            end if;
        else
            if unsigned(fs1(30 downto 0)) > unsigned(fs2(30 downto 0)) then
                total_less <= '1';
            end if;
        end if;

        if fs1(30 downto 0) = ZERO_MAG and fs2(30 downto 0) = ZERO_MAG then
            both_zero <= '1';
        end if;
        if fs1 = fs2 then
            bits_equal <= '1';
        end if;
    end process;

    int_to_float : process(all)
        variable neg : std_logic;
        variable mag : unsigned(31 downto 0);
        variable norm : std_logic_vector(31 downto 0);
        variable lead : natural range 0 to 31;
        variable sticky : std_logic;
    begin
        neg := '0';
        if fp_op = "1010" then
            neg := int_rs1(31);
        end if;

        mag := unsigned(int_rs1);
        if neg = '1' then
            mag := to_unsigned(0, 32) - unsigned(int_rs1);
        end if;

        -- The last match is the most significant set bit
        lead := 0;
        for i in 0 to 31 loop
            if mag(i) = '1' then
                lead := i;
            end if;
        end loop;

        norm := std_logic_vector(shift_left(mag, 31 - lead));
        sticky := '0';
        if norm(5 downto 0) /= "000000" then
            sticky := '1';
        end if;

        i2f_sign <= neg;
        i2f_exp <= to_signed(127 + lead, 12);
        i2f_sig <= norm(31 downto 6) & sticky;
    end process;

    float_to_int : process(all)
        variable is_uns : boolean;
        variable e : natural range 0 to 255;
        variable shamt : natural range 0 to 34;
        variable hidden : std_logic;
        variable fixed : unsigned(65 downto 0);
        variable guard : std_logic;
        variable sticky : std_logic;
        variable inc : std_logic;
        variable rounded : unsigned(32 downto 0);
        variable too_big : boolean;
        variable saturate : boolean;
        variable sat_neg : boolean;
    begin
        is_uns := fp_op = "1001";
        e := to_integer(unsigned(fs1(30 downto 23)));

        hidden := '1';
        if fs1(30 downto 23) = "00000000" then
            hidden := '0';
        end if;

        -- Exponent 158 places the leading one at integer bit 31.
        -- A shift of 34 already leaves the value below one half with no
        -- significand bit lost, so larger distances are clamped to it.
        too_big := e > 158;
        shamt := 0;
        if e <= 124 then
            shamt := 34;
        elsif e <= 158 then
            shamt := 158 - e;
        end if;

        -- Bits 65..34 are the integer part, bits 33..0 the fraction
        fixed := (others => '0');
        fixed(65) := hidden;
        fixed(64 downto 42) := unsigned(fs1(22 downto 0));
        fixed := shift_right(fixed, shamt);

        guard := fixed(33);
        sticky := '0';
        for i in 0 to 32 loop
            sticky := sticky or fixed(i);
        end loop;

        case rm is
            when "001" =>
                inc := '0';
            when "010" =>
                inc := fs1(31) and (guard or sticky);
            when "011" =>
                inc := (not fs1(31)) and (guard or sticky);
            when "100" =>
                inc := guard;
            when others =>
                inc := guard and (sticky or fixed(34));
        end case;

        rounded := resize(fixed(65 downto 34), 33);
        if inc = '1' then
            rounded := rounded + 1;
        end if;

        sat_neg := fs1(31) = '1' and nan1 = '0';
        saturate := false;
        if too_big then
            -- Also covers infinities and NaNs
            saturate := true;
        elsif is_uns then
            if fs1(31) = '1' then
                saturate := rounded /= 0;
            else
                saturate := rounded(32) = '1';
            end if;
        else
            if fs1(31) = '1' then
                saturate := rounded(32) = '1' or
                            (rounded(31) = '1' and rounded(30 downto 0) /= 0);
            else
                saturate := rounded(32) = '1' or rounded(31) = '1';
            end if;
        end if;

        f2i_flags <= FLAGS_NONE;
        if saturate then
            f2i_flags <= FLAGS_NV;
            if is_uns then
                if sat_neg then
                    f2i_result <= x"00000000";
                else
                    f2i_result <= x"FFFFFFFF";
                end if;
            else
                if sat_neg then
                    f2i_result <= x"80000000";
                else
                    f2i_result <= x"7FFFFFFF";
                end if;
            end if;
        else
            if fs1(31) = '1' then
                f2i_result <= std_logic_vector(to_unsigned(0, 32) - rounded(31 downto 0));
            else
                f2i_result <= std_logic_vector(rounded(31 downto 0));
            end if;
            if guard = '1' or sticky = '1' then
                f2i_flags <= FLAGS_NX;
            end if;
        end if;
    end process;

    select_output : process(all)
        variable any_nan : std_logic;
        variable any_snan : std_logic;
    begin
        any_nan := nan1 or nan2;
        any_snan := snan1 or snan2;

        result <= (others => '0');
        flags <= FLAGS_NONE;

        case fp_op is
            when "0000" => -- FSGNJ.S
                result <= fs2(31) & fs1(30 downto 0);

            when "0001" => -- FSGNJN.S
                result <= (not fs2(31)) & fs1(30 downto 0);

            when "0010" => -- FSGNJX.S
                result <= (fs1(31) xor fs2(31)) & fs1(30 downto 0);

            when "0011" | "0100" => -- FMIN.S, FMAX.S
                if nan1 = '1' and nan2 = '1' then
                    result <= CANONICAL_NAN;
                elsif nan1 = '1' then
                    result <= fs2;
                elsif nan2 = '1' then
                    result <= fs1;
                elsif (fp_op = "0011") = (total_less = '1') then
                    result <= fs1;
                else
                    result <= fs2;
                end if;
                flags(4) <= any_snan;

            when "0101" => -- FEQ.S
                result(0) <= (not any_nan) and (bits_equal or both_zero);
                flags(4) <= any_snan;

            when "0110" => -- FLT.S
                result(0) <= (not any_nan) and total_less and (not both_zero);
                flags(4) <= any_nan;

            when "0111" => -- FLE.S
                result(0) <= (not any_nan) and (total_less or bits_equal or both_zero);
                flags(4) <= any_nan;

            when "1000" | "1001" => -- FCVT.W.S, FCVT.WU.S
                result <= f2i_result;
                flags <= f2i_flags;

            when "1010" | "1011" => -- FCVT.S.W, FCVT.S.WU
                result <= i2f_result;
                flags <= i2f_flags;

            when "1100" => -- FMV.X.W
                result <= fs1;

            when "1101" => -- FMV.W.X
                result <= int_rs1;

            when "1110" => -- FCLASS.S
                result <= class_mask;

            when others =>
                result <= (others => '0');
                flags <= FLAGS_NONE;
        end case;
    end process;

end rtl;
