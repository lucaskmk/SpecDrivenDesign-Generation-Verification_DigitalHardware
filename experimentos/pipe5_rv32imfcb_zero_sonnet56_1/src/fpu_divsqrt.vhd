library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Iterative FDIV.S / FSQRT.S unit (restoring algorithms, one result bit per cycle).
-- Produces an unrounded result in the fp_round input format.
entity fpu_divsqrt is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        fp_op : in std_logic_vector(4 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        sign : out std_logic;
        exp : out signed(11 downto 0);
        mant : out std_logic_vector(26 downto 0);
        special : out std_logic;
        special_result : out std_logic_vector(31 downto 0);
        special_flags : out std_logic_vector(4 downto 0)
    );
end fpu_divsqrt;

architecture rtl of fpu_divsqrt is

    constant OP_DIV  : std_logic_vector(4 downto 0) := "00111";
    constant OP_SQRT : std_logic_vector(4 downto 0) := "01000";

    constant CANON_NAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FLAG_NONE : std_logic_vector(4 downto 0) := "00000";
    constant FLAG_NV   : std_logic_vector(4 downto 0) := "10000";
    constant FLAG_DZ   : std_logic_vector(4 downto 0) := "01000";

    constant LAST_STEP : natural := 25;

    type state_t is (S_IDLE, S_SPECIAL, S_ITER, S_PACK, S_DONE);

    signal state : state_t;
    signal is_sqrt_r : std_logic;
    signal step_r : natural range 0 to LAST_STEP;
    signal sign_r : std_logic;
    signal exp_work_r : signed(11 downto 0);
    signal divisor_r : unsigned(29 downto 0);
    signal remainder_r : unsigned(29 downto 0);
    signal radicand_r : unsigned(51 downto 0);
    signal quotient_r : unsigned(25 downto 0);

    -- Number of leading zeros of a 24-bit significand.
    function lead_zeros(v : unsigned(23 downto 0)) return natural is
        variable count : natural range 0 to 24 := 24;
    begin
        for i in 0 to 23 loop
            if v(i) = '1' then
                count := 23 - i;
            end if;
        end loop;
        return count;
    end function;

    -- Significand with the leading one at bit 23 (subnormals pre-normalized).
    function norm_mant(x : std_logic_vector(31 downto 0)) return unsigned is
        variable raw : unsigned(23 downto 0);
    begin
        if x(30 downto 23) = x"00" then
            raw := unsigned('0' & x(22 downto 0));
            return shift_left(raw, lead_zeros(raw));
        end if;
        raw := unsigned('1' & x(22 downto 0));
        return raw;
    end function;

    -- Biased exponent matching norm_mant; may be zero or negative.
    function norm_exp(x : std_logic_vector(31 downto 0)) return signed is
        variable raw : unsigned(23 downto 0);
    begin
        if x(30 downto 23) = x"00" then
            raw := unsigned('0' & x(22 downto 0));
            return to_signed(1 - lead_zeros(raw), 12);
        end if;
        return signed(resize(unsigned(x(30 downto 23)), 12));
    end function;

begin

    busy <= '1' when state = S_SPECIAL or state = S_ITER or state = S_PACK else '0';
    done <= '1' when state = S_DONE else '0';

    process(clk, rst)
        variable a_exp_max, b_exp_max : boolean;
        variable a_nan, b_nan : boolean;
        variable a_snan, b_snan : boolean;
        variable a_inf, b_inf : boolean;
        variable a_zero, b_zero : boolean;
        variable res_sign : std_logic;
        variable is_special : boolean;
        variable spec_value : std_logic_vector(31 downto 0);
        variable spec_flags : std_logic_vector(4 downto 0);
        variable ma, mb : unsigned(23 downto 0);
        variable ea, eb : signed(11 downto 0);
        variable unbiased : signed(11 downto 0);
        variable sqrt_in : unsigned(24 downto 0);
        variable partial : unsigned(29 downto 0);
        variable trial : unsigned(29 downto 0);
        variable sticky : std_logic;
    begin
        if rst = '1' then
            state <= S_IDLE;
            is_sqrt_r <= '0';
            step_r <= 0;
            sign_r <= '0';
            exp_work_r <= (others => '0');
            divisor_r <= (others => '0');
            remainder_r <= (others => '0');
            radicand_r <= (others => '0');
            quotient_r <= (others => '0');
            sign <= '0';
            exp <= (others => '0');
            mant <= (others => '0');
            special <= '0';
            special_result <= (others => '0');
            special_flags <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' and (fp_op = OP_DIV or fp_op = OP_SQRT) then
                        a_exp_max := a(30 downto 23) = x"FF";
                        b_exp_max := b(30 downto 23) = x"FF";
                        a_nan := a_exp_max and unsigned(a(22 downto 0)) /= 0;
                        b_nan := b_exp_max and unsigned(b(22 downto 0)) /= 0;
                        a_snan := a_nan and a(22) = '0';
                        b_snan := b_nan and b(22) = '0';
                        a_inf := a_exp_max and unsigned(a(22 downto 0)) = 0;
                        b_inf := b_exp_max and unsigned(b(22 downto 0)) = 0;
                        a_zero := unsigned(a(30 downto 0)) = 0;
                        b_zero := unsigned(b(30 downto 0)) = 0;

                        ma := norm_mant(a);
                        mb := norm_mant(b);
                        ea := norm_exp(a);
                        eb := norm_exp(b);

                        is_special := true;
                        spec_value := CANON_NAN;
                        spec_flags := FLAG_NONE;

                        if fp_op = OP_DIV then
                            res_sign := a(31) xor b(31);
                            if a_snan or b_snan then
                                spec_flags := FLAG_NV;
                            elsif a_nan or b_nan then
                                spec_flags := FLAG_NONE;
                            elsif (a_zero and b_zero) or (a_inf and b_inf) then
                                spec_flags := FLAG_NV;
                            elsif a_inf then
                                spec_value := res_sign & x"FF" & "00000000000000000000000";
                            elsif b_inf then
                                spec_value := res_sign & "0000000000000000000000000000000";
                            elsif b_zero then
                                spec_value := res_sign & x"FF" & "00000000000000000000000";
                                spec_flags := FLAG_DZ;
                            elsif a_zero then
                                spec_value := res_sign & "0000000000000000000000000000000";
                            else
                                is_special := false;
                            end if;

                            is_sqrt_r <= '0';
                            sign_r <= res_sign;
                            divisor_r <= resize(mb, 30);
                            -- Keep the quotient in [1, 2).
                            if ma < mb then
                                remainder_r <= resize(ma & '0', 30);
                                exp_work_r <= ea - eb + to_signed(126, 12);
                            else
                                remainder_r <= resize(ma, 30);
                                exp_work_r <= ea - eb + to_signed(127, 12);
                            end if;
                        else
                            if a_snan then
                                spec_flags := FLAG_NV;
                            elsif a_nan then
                                spec_flags := FLAG_NONE;
                            elsif a_zero then
                                spec_value := a;
                            elsif a(31) = '1' then
                                spec_flags := FLAG_NV;
                            elsif a_inf then
                                spec_value := x"7F800000";
                            else
                                is_special := false;
                            end if;

                            is_sqrt_r <= '1';
                            sign_r <= '0';
                            -- Make the unbiased exponent even, then halve it.
                            unbiased := ea - to_signed(127, 12);
                            if unbiased(0) = '1' then
                                sqrt_in := ma & '0';
                            else
                                sqrt_in := '0' & ma;
                            end if;
                            exp_work_r <= shift_right(unbiased, 1) + to_signed(127, 12);
                            radicand_r <= sqrt_in & to_unsigned(0, 27);
                            remainder_r <= (others => '0');
                        end if;

                        quotient_r <= (others => '0');
                        step_r <= 0;

                        if is_special then
                            sign <= '0';
                            exp <= (others => '0');
                            mant <= (others => '0');
                            special <= '1';
                            special_result <= spec_value;
                            special_flags <= spec_flags;
                            state <= S_SPECIAL;
                        else
                            state <= S_ITER;
                        end if;
                    end if;

                when S_SPECIAL =>
                    state <= S_DONE;

                when S_ITER =>
                    if is_sqrt_r = '1' then
                        -- Bring down two radicand bits and try to set the next root bit.
                        partial := remainder_r(27 downto 0) & radicand_r(51 downto 50);
                        trial := resize(quotient_r & "01", 30);
                        if partial >= trial then
                            remainder_r <= partial - trial;
                            quotient_r <= quotient_r(24 downto 0) & '1';
                        else
                            remainder_r <= partial;
                            quotient_r <= quotient_r(24 downto 0) & '0';
                        end if;
                        radicand_r <= radicand_r(49 downto 0) & "00";
                    else
                        if remainder_r >= divisor_r then
                            partial := remainder_r - divisor_r;
                            quotient_r <= quotient_r(24 downto 0) & '1';
                        else
                            partial := remainder_r;
                            quotient_r <= quotient_r(24 downto 0) & '0';
                        end if;
                        remainder_r <= partial(28 downto 0) & '0';
                    end if;

                    if step_r = LAST_STEP then
                        state <= S_PACK;
                    else
                        step_r <= step_r + 1;
                    end if;

                when S_PACK =>
                    if remainder_r = 0 then
                        sticky := '0';
                    else
                        sticky := '1';
                    end if;
                    sign <= sign_r;
                    exp <= exp_work_r;
                    mant <= std_logic_vector(quotient_r) & sticky;
                    special <= '0';
                    special_result <= (others => '0');
                    special_flags <= (others => '0');
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

end rtl;
