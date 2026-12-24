library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_misc is
    port(
        fp_op : in std_logic_vector(4 downto 0);
        rm : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        x_src : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0);
        to_round : out std_logic;
        sign : out std_logic;
        exp : out signed(11 downto 0);
        mant : out std_logic_vector(26 downto 0);
        special : out std_logic;
        special_result : out std_logic_vector(31 downto 0);
        special_flags : out std_logic_vector(4 downto 0)
    );
end fpu_misc;

architecture rtl of fpu_misc is
    -- fp_op codes
    constant OP_SGNJ     : natural := 9;
    constant OP_SGNJN    : natural := 10;
    constant OP_SGNJX    : natural := 11;
    constant OP_MIN      : natural := 12;
    constant OP_MAX      : natural := 13;
    constant OP_EQ       : natural := 14;
    constant OP_LT       : natural := 15;
    constant OP_LE       : natural := 16;
    constant OP_CLASS    : natural := 17;
    constant OP_MV_X_W   : natural := 18;
    constant OP_MV_W_X   : natural := 19;
    constant OP_CVT_W    : natural := 20;
    constant OP_CVT_WU   : natural := 21;
    constant OP_CVT_S_W  : natural := 22;
    constant OP_CVT_S_WU : natural := 23;

    constant CANONICAL_NAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FLAG_NONE     : std_logic_vector(4 downto 0) := "00000";
    constant FLAG_NV       : std_logic_vector(4 downto 0) := "10000";
    constant FLAG_NX       : std_logic_vector(4 downto 0) := "00001";
begin

    process(all)
        variable op : natural range 0 to 31;

        variable a_exp_ones, b_exp_ones : boolean;
        variable a_exp_zero             : boolean;
        variable a_frac_zero            : boolean;
        variable a_nan, b_nan           : boolean;
        variable a_snan, b_snan         : boolean;
        variable both_zero              : boolean;
        variable num_lt, num_eq         : boolean;
        variable order_lt               : boolean;
        variable class_index            : natural range 0 to 9;
        variable class_mask             : std_logic_vector(31 downto 0);

        -- float to integer
        variable e_int    : natural range 0 to 255;
        variable shamt    : natural range 0 to 255;
        variable sig      : unsigned(23 downto 0);
        variable ext      : unsigned(49 downto 0);
        variable int_val  : unsigned(32 downto 0);
        variable rounded  : unsigned(32 downto 0);
        variable guard    : std_logic;
        variable sticky   : std_logic;
        variable inc      : std_logic;
        variable too_big  : boolean;
        variable invalid  : boolean;
        variable negative : std_logic;

        -- integer to float
        variable magnitude : unsigned(31 downto 0);
        variable norm      : unsigned(31 downto 0);
        variable msb       : natural range 0 to 31;
        variable int_sign  : std_logic;
    begin
        result         <= (others => '0');
        flags          <= FLAG_NONE;
        to_round       <= '0';
        sign           <= '0';
        exp            <= (others => '0');
        mant           <= (others => '0');
        special        <= '0';
        special_result <= (others => '0');
        special_flags  <= FLAG_NONE;

        op := to_integer(unsigned(fp_op));

        -- operand classification
        a_exp_ones  := a(30 downto 23) = x"FF";
        b_exp_ones  := b(30 downto 23) = x"FF";
        a_exp_zero  := a(30 downto 23) = x"00";
        a_frac_zero := unsigned(a(22 downto 0)) = 0;
        a_nan       := a_exp_ones and not a_frac_zero;
        b_nan       := b_exp_ones and unsigned(b(22 downto 0)) /= 0;
        a_snan      := a_nan and a(22) = '0';
        b_snan      := b_nan and b(22) = '0';

        -- ordering where -0.0 is below +0.0 (used by MIN/MAX)
        if a(31) /= b(31) then
            order_lt := a(31) = '1';
        elsif a(31) = '0' then
            order_lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            order_lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;

        -- IEEE comparison where both zeros are equal
        both_zero := unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0;
        num_eq    := a = b or both_zero;
        num_lt    := order_lt and not both_zero;

        -- class of operand a
        if a_nan then
            if a(22) = '1' then
                class_index := 9;
            else
                class_index := 8;
            end if;
        elsif a_exp_ones then
            if a(31) = '1' then class_index := 0; else class_index := 7; end if;
        elsif a_exp_zero and a_frac_zero then
            if a(31) = '1' then class_index := 3; else class_index := 4; end if;
        elsif a_exp_zero then
            if a(31) = '1' then class_index := 2; else class_index := 5; end if;
        else
            if a(31) = '1' then class_index := 1; else class_index := 6; end if;
        end if;
        class_mask := (others => '0');
        class_mask(class_index) := '1';

        -- float to integer: round the exact value of a
        e_int := to_integer(unsigned(a(30 downto 23)));
        if e_int = 0 then
            sig := unsigned('0' & a(22 downto 0));
        else
            sig := unsigned('1' & a(22 downto 0));
        end if;

        int_val := (others => '0');
        guard   := '0';
        sticky  := '0';
        too_big := e_int >= 159;  -- magnitude of at least 2^32
        ext     := (others => '0');
        shamt   := 0;

        if e_int >= 150 then
            if not too_big then
                shamt   := e_int - 150;
                int_val := shift_left(resize(sig, 33), shamt);
            end if;
        else
            if e_int = 0 then
                shamt := 149;
            else
                shamt := 150 - e_int;
            end if;
            if shamt > 26 then
                shamt := 26;
            end if;
            ext     := shift_right(sig & to_unsigned(0, 26), shamt);
            int_val := resize(ext(49 downto 26), 33);
            guard   := ext(25);
            if ext(24 downto 0) /= 0 then
                sticky := '1';
            end if;
        end if;

        negative := a(31);
        case rm is
            when "000"  => inc := guard and (sticky or int_val(0));
            when "010"  => inc := negative and (guard or sticky);
            when "011"  => inc := (not negative) and (guard or sticky);
            when "100"  => inc := guard;
            when others => inc := '0';
        end case;

        rounded := int_val;
        if inc = '1' then
            rounded := int_val + 1;
        end if;

        -- integer to float: magnitude and leading-one position
        int_sign  := '0';
        magnitude := unsigned(x_src);
        if op = OP_CVT_S_W and x_src(31) = '1' then
            int_sign  := '1';
            magnitude := (not unsigned(x_src)) + 1;
        end if;
        msb := 0;
        for i in 0 to 31 loop
            if magnitude(i) = '1' then
                msb := i;
            end if;
        end loop;
        norm := shift_left(magnitude, 31 - msb);

        invalid := false;

        case op is
            when OP_SGNJ =>
                result <= b(31) & a(30 downto 0);

            when OP_SGNJN =>
                result <= (not b(31)) & a(30 downto 0);

            when OP_SGNJX =>
                result <= (a(31) xor b(31)) & a(30 downto 0);

            when OP_MIN | OP_MAX =>
                if a_nan and b_nan then
                    result <= CANONICAL_NAN;
                elsif a_nan then
                    result <= b;
                elsif b_nan then
                    result <= a;
                elsif order_lt = (op = OP_MIN) then
                    result <= a;
                else
                    result <= b;
                end if;
                if a_snan or b_snan then
                    flags <= FLAG_NV;
                end if;

            when OP_EQ =>
                if not (a_nan or b_nan) and num_eq then
                    result(0) <= '1';
                end if;
                if a_snan or b_snan then
                    flags <= FLAG_NV;
                end if;

            when OP_LT | OP_LE =>
                if a_nan or b_nan then
                    flags <= FLAG_NV;
                elsif num_lt or (op = OP_LE and num_eq) then
                    result(0) <= '1';
                end if;

            when OP_CLASS =>
                result <= class_mask;

            when OP_MV_X_W =>
                result <= a;

            when OP_MV_W_X =>
                result <= x_src;

            when OP_CVT_W =>
                if a_nan then
                    result <= x"7FFFFFFF";
                    flags  <= FLAG_NV;
                else
                    if negative = '0' then
                        invalid := too_big or rounded(32 downto 31) /= "00";
                    else
                        invalid := too_big or rounded > ('0' & x"80000000");
                    end if;

                    if invalid then
                        if negative = '1' then
                            result <= x"80000000";
                        else
                            result <= x"7FFFFFFF";
                        end if;
                        flags <= FLAG_NV;
                    else
                        if negative = '1' then
                            result <= std_logic_vector((not rounded(31 downto 0)) + 1);
                        else
                            result <= std_logic_vector(rounded(31 downto 0));
                        end if;
                        if guard = '1' or sticky = '1' then
                            flags <= FLAG_NX;
                        end if;
                    end if;
                end if;

            when OP_CVT_WU =>
                if a_nan then
                    result <= x"FFFFFFFF";
                    flags  <= FLAG_NV;
                else
                    if negative = '0' then
                        invalid := too_big or rounded(32) = '1';
                    else
                        invalid := too_big or rounded /= 0;
                    end if;

                    if invalid then
                        if negative = '1' then
                            result <= x"00000000";
                        else
                            result <= x"FFFFFFFF";
                        end if;
                        flags <= FLAG_NV;
                    else
                        result <= std_logic_vector(rounded(31 downto 0));
                        if guard = '1' or sticky = '1' then
                            flags <= FLAG_NX;
                        end if;
                    end if;
                end if;

            when OP_CVT_S_W | OP_CVT_S_WU =>
                to_round <= '1';
                if magnitude = 0 then
                    special <= '1';
                else
                    sign <= int_sign;
                    exp  <= to_signed(msb, 12);
                    mant <= std_logic_vector(norm(31 downto 5));
                    if norm(4 downto 0) /= 0 then
                        mant(0) <= '1';
                    end if;
                end if;

            when others =>
                null;
        end case;
    end process;

end rtl;
