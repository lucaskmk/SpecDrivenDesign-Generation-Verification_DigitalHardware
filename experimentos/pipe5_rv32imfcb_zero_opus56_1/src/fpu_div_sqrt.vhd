library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Iterative binary32 divide and square root unit.
-- One quotient or root bit is produced per cycle (26 bits: leading one,
-- 23 fraction bits, guard and round); sticky comes from the remainder.
entity fpu_div_sqrt is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        kill : in std_logic;
        fp_op : in std_logic_vector(3 downto 0);
        rm : in std_logic_vector(2 downto 0);
        fs1 : in std_logic_vector(31 downto 0);
        fs2 : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_div_sqrt;

architecture rtl of fpu_div_sqrt is

    type state_t is (S_IDLE, S_PREP, S_SETUP, S_ITER, S_ROUND, S_DONE);

    constant CANON_NAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant INF_MAG : std_logic_vector(30 downto 0) := "1111111100000000000000000000000";
    constant ZERO_MAG : std_logic_vector(30 downto 0) := (others => '0');
    constant FLAGS_NONE : std_logic_vector(4 downto 0) := "00000";
    constant FLAGS_NV : std_logic_vector(4 downto 0) := "10000";
    constant FLAGS_DZ : std_logic_vector(4 downto 0) := "01000";
    constant LAST_ITER : unsigned(4 downto 0) := to_unsigned(25, 5);

    signal state : state_t;

    -- Captured request
    signal a_reg : std_logic_vector(31 downto 0);
    signal b_reg : std_logic_vector(31 downto 0);
    signal rm_reg : std_logic_vector(2 downto 0);
    signal is_sqrt : std_logic;

    -- Normalized operands
    signal man_a : unsigned(23 downto 0);
    signal man_b : unsigned(23 downto 0);
    signal exp_a : signed(11 downto 0);
    signal exp_b : signed(11 downto 0);

    -- Iteration datapath
    signal remainder : unsigned(29 downto 0);
    signal radicand : unsigned(51 downto 0);
    signal quotient : unsigned(25 downto 0);
    signal count : unsigned(4 downto 0);
    signal res_sign : std_logic;
    signal res_exp : signed(11 downto 0);

    -- Rounding instance
    signal round_sig : std_logic_vector(26 downto 0);
    signal round_result : std_logic_vector(31 downto 0);
    signal round_flags : std_logic_vector(4 downto 0);

    signal result_reg : std_logic_vector(31 downto 0);
    signal flags_reg : std_logic_vector(4 downto 0);

    -- Significand with the hidden bit, before normalization
    function raw_mantissa(f : std_logic_vector(31 downto 0)) return unsigned is
        variable m : unsigned(23 downto 0);
    begin
        m := '0' & unsigned(f(22 downto 0));
        if f(30 downto 23) /= "00000000" then
            m(23) := '1';
        end if;
        return m;
    end function;

    function leading_zeros(m : unsigned(23 downto 0)) return natural is
        variable n : natural range 0 to 24;
    begin
        n := 24;
        for i in 0 to 23 loop
            if m(i) = '1' then
                n := 23 - i;
            end if;
        end loop;
        return n;
    end function;

    -- Biased exponent after normalization by lz positions
    function norm_exponent(
        f : std_logic_vector(31 downto 0);
        lz : natural
    ) return signed is
        variable e : signed(11 downto 0);
    begin
        if f(30 downto 23) = "00000000" then
            e := to_signed(1, 12);
        else
            e := signed(resize(unsigned(f(30 downto 23)), 12));
        end if;
        return e - to_signed(lz, 12);
    end function;

begin

    busy <= '1' when state = S_PREP or state = S_SETUP or
                     state = S_ITER or state = S_ROUND else '0';
    done <= '1' when state = S_DONE else '0';
    result <= result_reg;
    flags <= flags_reg;

    -- Present a legal zero significand whenever no value is being rounded.
    round_input : process(state, quotient, remainder)
    begin
        round_sig <= (others => '0');
        if state = S_ROUND then
            round_sig(26 downto 1) <= std_logic_vector(quotient);
            if remainder /= 0 then
                round_sig(0) <= '1';
            end if;
        end if;
    end process;

    u_round : entity work.fp_round
        port map(
            sign => res_sign,
            exp => res_exp,
            sig => round_sig,
            rm => rm_reg,
            result => round_result,
            flags => round_flags
        );

    main : process(clk, rst)
        variable a_max, b_max : boolean;
        variable a_frac_zero, b_frac_zero : boolean;
        variable a_nan, b_nan : boolean;
        variable a_snan, b_snan : boolean;
        variable a_inf, b_inf : boolean;
        variable a_zero, b_zero : boolean;
        variable sign_v : std_logic;
        variable special : boolean;
        variable raw_a, raw_b : unsigned(23 downto 0);
        variable lz_a, lz_b : natural range 0 to 24;
        variable partial : unsigned(29 downto 0);
        variable trial : unsigned(29 downto 0);
        variable exp_sum : signed(11 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            a_reg <= (others => '0');
            b_reg <= (others => '0');
            rm_reg <= (others => '0');
            is_sqrt <= '0';
            man_a <= (others => '0');
            man_b <= (others => '0');
            exp_a <= (others => '0');
            exp_b <= (others => '0');
            remainder <= (others => '0');
            radicand <= (others => '0');
            quotient <= (others => '0');
            count <= (others => '0');
            res_sign <= '0';
            res_exp <= (others => '0');
            result_reg <= (others => '0');
            flags_reg <= (others => '0');
        elsif rising_edge(clk) then
            if kill = '1' then
                state <= S_IDLE;
            else
                case state is
                    when S_IDLE =>
                        if start = '1' then
                            a_reg <= fs1;
                            b_reg <= fs2;
                            rm_reg <= rm;
                            if fp_op = "0001" then
                                is_sqrt <= '1';
                            else
                                is_sqrt <= '0';
                            end if;
                            state <= S_PREP;
                        end if;

                    when S_PREP =>
                        a_max := a_reg(30 downto 23) = "11111111";
                        b_max := b_reg(30 downto 23) = "11111111";
                        a_frac_zero := unsigned(a_reg(22 downto 0)) = 0;
                        b_frac_zero := unsigned(b_reg(22 downto 0)) = 0;
                        a_nan := a_max and not a_frac_zero;
                        b_nan := b_max and not b_frac_zero;
                        a_snan := a_nan and a_reg(22) = '0';
                        b_snan := b_nan and b_reg(22) = '0';
                        a_inf := a_max and a_frac_zero;
                        b_inf := b_max and b_frac_zero;
                        a_zero := unsigned(a_reg(30 downto 0)) = 0;
                        b_zero := unsigned(b_reg(30 downto 0)) = 0;

                        special := true;
                        result_reg <= CANON_NAN;
                        flags_reg <= FLAGS_NONE;

                        if is_sqrt = '1' then
                            sign_v := '0';
                            if a_snan then
                                flags_reg <= FLAGS_NV;
                            elsif a_nan then
                                flags_reg <= FLAGS_NONE;
                            elsif a_zero then
                                result_reg <= a_reg;
                            elsif a_reg(31) = '1' then
                                flags_reg <= FLAGS_NV;
                            elsif a_inf then
                                result_reg <= '0' & INF_MAG;
                            else
                                special := false;
                            end if;
                        else
                            sign_v := a_reg(31) xor b_reg(31);
                            if a_snan or b_snan then
                                flags_reg <= FLAGS_NV;
                            elsif a_nan or b_nan then
                                flags_reg <= FLAGS_NONE;
                            elsif (a_inf and b_inf) or (a_zero and b_zero) then
                                flags_reg <= FLAGS_NV;
                            elsif a_inf then
                                result_reg <= sign_v & INF_MAG;
                            elsif b_zero then
                                result_reg <= sign_v & INF_MAG;
                                flags_reg <= FLAGS_DZ;
                            elsif b_inf or a_zero then
                                result_reg <= sign_v & ZERO_MAG;
                            else
                                special := false;
                            end if;
                        end if;

                        res_sign <= sign_v;

                        raw_a := raw_mantissa(a_reg);
                        raw_b := raw_mantissa(b_reg);
                        lz_a := leading_zeros(raw_a);
                        lz_b := leading_zeros(raw_b);
                        man_a <= shift_left(raw_a, lz_a);
                        man_b <= shift_left(raw_b, lz_b);
                        exp_a <= norm_exponent(a_reg, lz_a);
                        exp_b <= norm_exponent(b_reg, lz_b);

                        if special then
                            state <= S_DONE;
                        else
                            state <= S_SETUP;
                        end if;

                    when S_SETUP =>
                        quotient <= (others => '0');
                        count <= (others => '0');
                        radicand <= (others => '0');
                        if is_sqrt = '1' then
                            remainder <= (others => '0');
                            -- An odd biased exponent is an even true exponent.
                            if exp_a(0) = '1' then
                                radicand(50 downto 27) <= man_a;
                            else
                                radicand(51 downto 28) <= man_a;
                            end if;
                            exp_sum := exp_a + to_signed(127, 12);
                            res_exp <= shift_right(exp_sum, 1);
                        else
                            -- Pre-scale so that the quotient lies in [1, 2).
                            if man_a < man_b then
                                remainder <= shift_left(resize(man_a, 30), 1);
                                res_exp <= exp_a - exp_b + to_signed(126, 12);
                            else
                                remainder <= resize(man_a, 30);
                                res_exp <= exp_a - exp_b + to_signed(127, 12);
                            end if;
                        end if;
                        state <= S_ITER;

                    when S_ITER =>
                        if is_sqrt = '1' then
                            partial := remainder(27 downto 0) & radicand(51 downto 50);
                            trial := "00" & quotient & "01";
                            radicand <= shift_left(radicand, 2);
                            if partial >= trial then
                                remainder <= partial - trial;
                                quotient <= quotient(24 downto 0) & '1';
                            else
                                remainder <= partial;
                                quotient <= quotient(24 downto 0) & '0';
                            end if;
                        else
                            partial := remainder;
                            trial := resize(man_b, 30);
                            if partial >= trial then
                                partial := partial - trial;
                                quotient <= quotient(24 downto 0) & '1';
                            else
                                quotient <= quotient(24 downto 0) & '0';
                            end if;
                            remainder <= shift_left(partial, 1);
                        end if;

                        if count = LAST_ITER then
                            state <= S_ROUND;
                        else
                            count <= count + 1;
                        end if;

                    when S_ROUND =>
                        result_reg <= round_result;
                        flags_reg <= round_flags;
                        state <= S_DONE;

                    when S_DONE =>
                        state <= S_IDLE;
                end case;
            end if;
        end if;
    end process;

end rtl;
