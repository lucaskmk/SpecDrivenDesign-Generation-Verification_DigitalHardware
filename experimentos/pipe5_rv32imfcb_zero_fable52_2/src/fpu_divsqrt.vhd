library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_divsqrt is
    port(
        clk : in std_logic;
        rst : in std_logic;
        flush : in std_logic;
        start : in std_logic;
        is_sqrt : in std_logic;
        rm : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_divsqrt;

architecture rtl of fpu_divsqrt is

    component fp_round is
        port(
            sign : in std_logic;
            exp : in signed(11 downto 0);
            sig : in std_logic_vector(26 downto 0);
            rm : in std_logic_vector(2 downto 0);
            result : out std_logic_vector(31 downto 0);
            flags : out std_logic_vector(4 downto 0)
        );
    end component;

    type state_t is (S_IDLE, S_PREP, S_ITER, S_DONE);
    signal state : state_t;

    signal a_r : std_logic_vector(31 downto 0);
    signal b_r : std_logic_vector(31 downto 0);
    signal rm_r : std_logic_vector(2 downto 0);
    signal sqrt_r : std_logic;
    signal sign_r : std_logic;
    signal exp_r : signed(11 downto 0);
    signal rem_r : unsigned(29 downto 0);
    signal q_r : unsigned(25 downto 0);
    signal d_r : unsigned(23 downto 0);
    signal x_r : unsigned(51 downto 0);
    signal cnt_r : unsigned(4 downto 0);

    signal spec_r : std_logic;
    signal spec_res_r : std_logic_vector(31 downto 0);
    signal spec_flags_r : std_logic_vector(4 downto 0);

    signal rnd_sig : std_logic_vector(26 downto 0);
    signal rnd_result : std_logic_vector(31 downto 0);
    signal rnd_flags : std_logic_vector(4 downto 0);
    signal sticky : std_logic;

    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";

    -- Unpack a finite nonzero operand into a normalized 24-bit significand
    -- and its effective biased exponent (may be <= 0 for subnormals).
    procedure normalize(
        x : in std_logic_vector(31 downto 0);
        m : out unsigned(23 downto 0);
        e : out signed(11 downto 0)
    ) is
        variable mv : unsigned(23 downto 0);
        variable lz : integer range 0 to 24;
    begin
        if x(30 downto 23) = "00000000" then
            mv := unsigned('0' & x(22 downto 0));
            lz := 24;
            for i in 23 downto 0 loop
                if mv(i) = '1' then
                    lz := 23 - i;
                    exit;
                end if;
            end loop;
            if lz = 24 then
                m := (others => '0');
                e := to_signed(1, 12);
            else
                m := shift_left(mv, lz);
                e := to_signed(1 - lz, 12);
            end if;
        else
            m := unsigned('1' & x(22 downto 0));
            e := signed(resize(unsigned(x(30 downto 23)), 12));
        end if;
    end procedure;

begin

    u_round : fp_round
        port map(
            sign => sign_r,
            exp => exp_r,
            sig => rnd_sig,
            rm => rm_r,
            result => rnd_result,
            flags => rnd_flags
        );

    sticky <= '0' when rem_r = to_unsigned(0, 30) else '1';
    rnd_sig <= std_logic_vector(q_r) & sticky;

    busy <= '1' when (state = S_PREP or state = S_ITER) else '0';
    done <= '1' when state = S_DONE else '0';

    result <= spec_res_r when spec_r = '1' else rnd_result;
    flags <= spec_flags_r when spec_r = '1' else rnd_flags;

    process(clk, rst)
        variable a_exp_ones, b_exp_ones : boolean;
        variable a_exp_zero, b_exp_zero : boolean;
        variable a_frac_zero, b_frac_zero : boolean;
        variable a_nan, b_nan, a_snan, b_snan : boolean;
        variable a_inf, b_inf, a_zero, b_zero : boolean;
        variable s : std_logic;
        variable special : boolean;
        variable sres : std_logic_vector(31 downto 0);
        variable sflg : std_logic_vector(4 downto 0);
        variable ma, mb : unsigned(23 downto 0);
        variable ea, eb : signed(11 downto 0);
        variable mrad : unsigned(24 downto 0);
        variable rv : unsigned(29 downto 0);
        variable trial : unsigned(29 downto 0);
        variable qv : unsigned(25 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            a_r <= (others => '0');
            b_r <= (others => '0');
            rm_r <= (others => '0');
            sqrt_r <= '0';
            sign_r <= '0';
            exp_r <= (others => '0');
            rem_r <= (others => '0');
            q_r <= (others => '0');
            d_r <= (others => '0');
            x_r <= (others => '0');
            cnt_r <= (others => '0');
            spec_r <= '0';
            spec_res_r <= (others => '0');
            spec_flags_r <= (others => '0');
        elsif rising_edge(clk) then
            if flush = '1' then
                state <= S_IDLE;
            else
                case state is
                    when S_IDLE =>
                        if start = '1' then
                            a_exp_ones := a(30 downto 23) = "11111111";
                            b_exp_ones := b(30 downto 23) = "11111111";
                            a_exp_zero := a(30 downto 23) = "00000000";
                            b_exp_zero := b(30 downto 23) = "00000000";
                            a_frac_zero := unsigned(a(22 downto 0)) = 0;
                            b_frac_zero := unsigned(b(22 downto 0)) = 0;
                            a_nan := a_exp_ones and not a_frac_zero;
                            b_nan := b_exp_ones and not b_frac_zero;
                            a_snan := a_nan and a(22) = '0';
                            b_snan := b_nan and b(22) = '0';
                            a_inf := a_exp_ones and a_frac_zero;
                            b_inf := b_exp_ones and b_frac_zero;
                            a_zero := a_exp_zero and a_frac_zero;
                            b_zero := b_exp_zero and b_frac_zero;
                            s := a(31) xor b(31);

                            special := true;
                            sres := QNAN;
                            sflg := "00000";

                            if is_sqrt = '1' then
                                if a_nan then
                                    sres := QNAN;
                                    if a_snan then
                                        sflg := "10000";
                                    end if;
                                elsif a_zero then
                                    sres := a;
                                elsif a(31) = '1' then
                                    sres := QNAN;
                                    sflg := "10000";
                                elsif a_inf then
                                    sres := x"7F800000";
                                else
                                    special := false;
                                end if;
                            else
                                if a_nan or b_nan then
                                    sres := QNAN;
                                    if a_snan or b_snan then
                                        sflg := "10000";
                                    end if;
                                elsif (a_inf and b_inf) or (a_zero and b_zero) then
                                    sres := QNAN;
                                    sflg := "10000";
                                elsif a_inf then
                                    sres := s & "1111111100000000000000000000000";
                                elsif b_inf then
                                    sres := s & "0000000000000000000000000000000";
                                elsif b_zero then
                                    sres := s & "1111111100000000000000000000000";
                                    sflg := "01000";
                                elsif a_zero then
                                    sres := s & "0000000000000000000000000000000";
                                else
                                    special := false;
                                end if;
                            end if;

                            a_r <= a;
                            b_r <= b;
                            rm_r <= rm;
                            sqrt_r <= is_sqrt;
                            spec_res_r <= sres;
                            spec_flags_r <= sflg;
                            if is_sqrt = '1' then
                                sign_r <= '0';
                            else
                                sign_r <= s;
                            end if;
                            if special then
                                spec_r <= '1';
                                state <= S_DONE;
                            else
                                spec_r <= '0';
                                state <= S_PREP;
                            end if;
                        end if;

                    when S_PREP =>
                        normalize(a_r, ma, ea);
                        normalize(b_r, mb, eb);
                        q_r <= (others => '0');
                        cnt_r <= (others => '0');
                        if sqrt_r = '1' then
                            if ea(0) = '0' then
                                mrad := ma & '0';
                                exp_r <= shift_right(ea, 1) + to_signed(63, 12);
                            else
                                mrad := '0' & ma;
                                exp_r <= shift_right(ea, 1) + to_signed(64, 12);
                            end if;
                            x_r <= mrad & to_unsigned(0, 27);
                            rem_r <= (others => '0');
                            d_r <= (others => '0');
                        else
                            d_r <= mb;
                            x_r <= (others => '0');
                            if ma < mb then
                                rem_r <= resize(ma & '0', 30);
                                exp_r <= ea - eb + to_signed(126, 12);
                            else
                                rem_r <= resize(ma, 30);
                                exp_r <= ea - eb + to_signed(127, 12);
                            end if;
                        end if;
                        state <= S_ITER;

                    when S_ITER =>
                        if sqrt_r = '1' then
                            rv := rem_r(27 downto 0) & x_r(51 downto 50);
                            trial := resize(q_r & "01", 30);
                            if rv >= trial then
                                rv := rv - trial;
                                qv := q_r(24 downto 0) & '1';
                            else
                                qv := q_r(24 downto 0) & '0';
                            end if;
                            x_r <= x_r(49 downto 0) & "00";
                        else
                            rv := rem_r;
                            if rv >= resize(d_r, 30) then
                                rv := rv - resize(d_r, 30);
                                qv := q_r(24 downto 0) & '1';
                            else
                                qv := q_r(24 downto 0) & '0';
                            end if;
                            rv := rv(28 downto 0) & '0';
                        end if;
                        rem_r <= rv;
                        q_r <= qv;
                        if cnt_r = to_unsigned(25, 5) then
                            state <= S_DONE;
                        else
                            cnt_r <= cnt_r + 1;
                        end if;

                    when S_DONE =>
                        state <= S_IDLE;
                end case;
            end if;
        end if;
    end process;

end rtl;
