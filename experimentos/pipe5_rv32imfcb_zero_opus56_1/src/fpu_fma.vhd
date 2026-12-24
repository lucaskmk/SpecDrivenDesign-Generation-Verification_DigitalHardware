library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_fma is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        kill : in std_logic;
        fp_op : in std_logic_vector(3 downto 0);
        rm : in std_logic_vector(2 downto 0);
        fs1 : in std_logic_vector(31 downto 0);
        fs2 : in std_logic_vector(31 downto 0);
        fs3 : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_fma;

architecture rtl of fpu_fma is

    type state_t is (S_IDLE, S_UNPACK, S_MUL, S_PNORM, S_ALIGN, S_ADD, S_NORM, S_ROUND, S_DONE);

    constant OP_ADD    : std_logic_vector(3 downto 0) := "0000";
    constant OP_SUB    : std_logic_vector(3 downto 0) := "0001";
    constant OP_MUL    : std_logic_vector(3 downto 0) := "0010";
    constant OP_FMSUB  : std_logic_vector(3 downto 0) := "0100";
    constant OP_FNMSUB : std_logic_vector(3 downto 0) := "0101";
    constant OP_FNMADD : std_logic_vector(3 downto 0) := "0110";
    constant CANON_NAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FP_ONE    : std_logic_vector(31 downto 0) := x"3F800000";

    type unpacked_t is record
        is_zero : std_logic;
        is_inf  : std_logic;
        is_qnan : std_logic;
        is_snan : std_logic;
        ex      : signed(11 downto 0);
        man     : unsigned(23 downto 0);
    end record;

    -- Number of leading zeros; returns the vector length for zero.
    function count_lz(v : unsigned) return natural is
        alias a : unsigned(v'length - 1 downto 0) is v;
        variable n : natural range 0 to v'length;
    begin
        n := v'length;
        for i in 0 to v'length - 1 loop
            if a(i) = '1' then
                n := v'length - 1 - i;
            end if;
        end loop;
        return n;
    end function;

    -- Classify an operand and normalize its significand (leading one at bit 23).
    function unpack(v : std_logic_vector(31 downto 0)) return unpacked_t is
        variable r  : unpacked_t;
        variable m  : unsigned(23 downto 0);
        variable lz : natural range 0 to 24;
    begin
        r.is_zero := '0';
        r.is_inf  := '0';
        r.is_qnan := '0';
        r.is_snan := '0';
        if v(30 downto 23) = "11111111" then
            if unsigned(v(22 downto 0)) = 0 then
                r.is_inf := '1';
            elsif v(22) = '1' then
                r.is_qnan := '1';
            else
                r.is_snan := '1';
            end if;
        end if;
        if unsigned(v(30 downto 0)) = 0 then
            r.is_zero := '1';
        end if;
        if v(30 downto 23) = "00000000" then
            m := unsigned('0' & v(22 downto 0));
            lz := count_lz(m);
            r.man := shift_left(m, lz);
            r.ex := to_signed(1 - lz, 12);
        else
            r.man := unsigned('1' & v(22 downto 0));
            r.ex := signed("0000" & v(30 downto 23));
        end if;
        return r;
    end function;

    -- Right shift, collecting every discarded one into bit 0.
    function shift_right_jam(v : unsigned(50 downto 0); d : unsigned(11 downto 0))
        return unsigned is
        variable t      : unsigned(50 downto 0);
        variable sticky : std_logic;
    begin
        t := v;
        sticky := '0';
        if d(11 downto 6) /= "000000" then
            if v /= 0 then
                sticky := '1';
            end if;
            t := (others => '0');
        else
            for i in 0 to 5 loop
                if d(i) = '1' then
                    if t(2**i - 1 downto 0) /= 0 then
                        sticky := '1';
                    end if;
                    t := shift_right(t, 2**i);
                end if;
            end loop;
        end if;
        t(0) := t(0) or sticky;
        return t;
    end function;

    signal state : state_t;

    -- Captured request
    signal op_r : std_logic_vector(3 downto 0);
    signal rm_r : std_logic_vector(2 downto 0);
    signal a_r  : std_logic_vector(31 downto 0);
    signal b_r  : std_logic_vector(31 downto 0);
    signal c_r  : std_logic_vector(31 downto 0);

    -- Unpacked terms
    signal ma, mb, mc     : unsigned(23 downto 0);
    signal exp_p, exp_c   : signed(11 downto 0);
    signal sign_p, sign_c : std_logic;
    signal zero_p, zero_c : std_logic;

    -- Product: leading one at bit 47 after S_PNORM
    signal prod : unsigned(47 downto 0);

    -- Aligned terms and sum
    signal big_m, small_m : unsigned(50 downto 0);
    signal exp_r          : signed(11 downto 0);
    signal sign_r         : std_logic;
    signal subtract_r     : std_logic;
    signal sum_r          : unsigned(51 downto 0);

    -- Rounding stage
    signal rnd_sign   : std_logic;
    signal rnd_exp    : signed(11 downto 0);
    signal rnd_sig    : std_logic_vector(26 downto 0);
    signal rnd_result : std_logic_vector(31 downto 0);
    signal rnd_flags  : std_logic_vector(4 downto 0);

    signal result_r : std_logic_vector(31 downto 0);
    signal flags_r  : std_logic_vector(4 downto 0);

begin

    busy   <= '0' when (state = S_IDLE or state = S_DONE) else '1';
    done   <= '1' when state = S_DONE else '0';
    result <= result_r;
    flags  <= flags_r;

    u_round : entity work.fp_round
        port map(
            sign   => rnd_sign,
            exp    => rnd_exp,
            sig    => rnd_sig,
            rm     => rm_r,
            result => rnd_result,
            flags  => rnd_flags
        );

    process(clk, rst)
        variable ua, ub, uc : unpacked_t;
        variable sp, sc     : std_logic;
        variable rdn        : std_logic;
        variable c_ext      : unsigned(47 downto 0);
        variable p_big      : boolean;
        variable diff       : signed(11 downto 0);
        variable lz         : natural range 0 to 52;
        variable norm       : unsigned(51 downto 0);
        variable sticky     : std_logic;
    begin
        if rst = '1' then
            state      <= S_IDLE;
            op_r       <= (others => '0');
            rm_r       <= (others => '0');
            a_r        <= (others => '0');
            b_r        <= (others => '0');
            c_r        <= (others => '0');
            ma         <= (others => '0');
            mb         <= (others => '0');
            mc         <= (others => '0');
            exp_p      <= (others => '0');
            exp_c      <= (others => '0');
            sign_p     <= '0';
            sign_c     <= '0';
            zero_p     <= '0';
            zero_c     <= '0';
            prod       <= (others => '0');
            big_m      <= (others => '0');
            small_m    <= (others => '0');
            exp_r      <= (others => '0');
            sign_r     <= '0';
            subtract_r <= '0';
            sum_r      <= (others => '0');
            rnd_sign   <= '0';
            rnd_exp    <= (others => '0');
            rnd_sig    <= (others => '0');
            result_r   <= (others => '0');
            flags_r    <= (others => '0');
        elsif rising_edge(clk) then
            if rm_r = "010" then
                rdn := '1';
            else
                rdn := '0';
            end if;

            if kill = '1' then
                state <= S_IDLE;
            else
                case state is
                    when S_IDLE =>
                        if start = '1' and unsigned(fp_op) <= 6 then
                            op_r <= fp_op;
                            rm_r <= rm;
                            a_r  <= fs1;
                            if fp_op = OP_ADD or fp_op = OP_SUB then
                                b_r <= FP_ONE;
                                c_r <= fs2;
                            elsif fp_op = OP_MUL then
                                b_r <= fs2;
                                c_r <= (others => '0');
                            else
                                b_r <= fs2;
                                c_r <= fs3;
                            end if;
                            state <= S_UNPACK;
                        end if;

                    when S_UNPACK =>
                        ua := unpack(a_r);
                        ub := unpack(b_r);
                        uc := unpack(c_r);
                        sp := a_r(31) xor b_r(31);
                        if op_r = OP_FNMSUB or op_r = OP_FNMADD then
                            sp := not sp;
                        end if;
                        sc := c_r(31);
                        if op_r = OP_SUB or op_r = OP_FMSUB or op_r = OP_FNMADD then
                            sc := not sc;
                        end if;

                        ma     <= ua.man;
                        mb     <= ub.man;
                        mc     <= uc.man;
                        exp_p  <= ua.ex + ub.ex - 127;
                        exp_c  <= uc.ex;
                        sign_p <= sp;
                        sign_c <= sc;
                        zero_p <= ua.is_zero or ub.is_zero;
                        zero_c <= uc.is_zero;

                        -- Special results complete early; priority order matters.
                        if (ua.is_snan or ub.is_snan or uc.is_snan) = '1' then
                            result_r <= CANON_NAN;
                            flags_r  <= "10000";
                            state    <= S_DONE;
                        elsif ((ua.is_zero and ub.is_inf) or (ua.is_inf and ub.is_zero)) = '1' then
                            result_r <= CANON_NAN;
                            flags_r  <= "10000";
                            state    <= S_DONE;
                        elsif (ua.is_qnan or ub.is_qnan or uc.is_qnan) = '1' then
                            result_r <= CANON_NAN;
                            flags_r  <= "00000";
                            state    <= S_DONE;
                        elsif (ua.is_inf or ub.is_inf) = '1' then
                            if uc.is_inf = '1' and sp /= sc then
                                result_r <= CANON_NAN;
                                flags_r  <= "10000";
                            else
                                result_r <= sp & "111" & x"F800000";
                                flags_r  <= "00000";
                            end if;
                            state <= S_DONE;
                        elsif uc.is_inf = '1' then
                            result_r <= sc & "111" & x"F800000";
                            flags_r  <= "00000";
                            state    <= S_DONE;
                        elsif (ua.is_zero or ub.is_zero) = '1' and uc.is_zero = '1' then
                            result_r <= (others => '0');
                            if op_r = OP_MUL or sp = sc then
                                result_r(31) <= sp;
                            else
                                result_r(31) <= rdn;
                            end if;
                            flags_r <= "00000";
                            state   <= S_DONE;
                        else
                            state <= S_MUL;
                        end if;

                    when S_MUL =>
                        prod  <= ma * mb;
                        state <= S_PNORM;

                    when S_PNORM =>
                        -- exp_p becomes the biased exponent of prod(47).
                        if prod(47) = '1' then
                            exp_p <= exp_p + 1;
                        else
                            prod <= shift_left(prod, 1);
                        end if;
                        state <= S_ALIGN;

                    when S_ALIGN =>
                        c_ext := mc & to_unsigned(0, 24);
                        if zero_c = '1' then
                            p_big := true;
                        elsif zero_p = '1' then
                            p_big := false;
                        elsif exp_p /= exp_c then
                            p_big := exp_p > exp_c;
                        else
                            p_big := prod >= c_ext;
                        end if;

                        if p_big then
                            diff   := exp_p - exp_c;
                            big_m  <= prod & "000";
                            exp_r  <= exp_p;
                            sign_r <= sign_p;
                            if zero_c = '1' then
                                small_m <= (others => '0');
                            else
                                small_m <= shift_right_jam(c_ext & "000", unsigned(diff));
                            end if;
                        else
                            diff   := exp_c - exp_p;
                            big_m  <= c_ext & "000";
                            exp_r  <= exp_c;
                            sign_r <= sign_c;
                            if zero_p = '1' then
                                small_m <= (others => '0');
                            else
                                small_m <= shift_right_jam(prod & "000", unsigned(diff));
                            end if;
                        end if;
                        subtract_r <= sign_p xor sign_c;
                        state <= S_ADD;

                    when S_ADD =>
                        -- big_m >= small_m, so the difference is never negative.
                        if subtract_r = '1' then
                            sum_r <= resize(big_m, 52) - resize(small_m, 52);
                        else
                            sum_r <= resize(big_m, 52) + resize(small_m, 52);
                        end if;
                        state <= S_NORM;

                    when S_NORM =>
                        lz   := count_lz(sum_r);
                        norm := shift_left(sum_r, lz);
                        if norm(25 downto 0) /= 0 then
                            sticky := '1';
                        else
                            sticky := '0';
                        end if;
                        rnd_sig <= std_logic_vector(norm(51 downto 26)) & sticky;
                        rnd_exp <= exp_r + 1 - to_signed(lz, 12);
                        if sum_r = 0 then
                            rnd_sign <= rdn;
                        else
                            rnd_sign <= sign_r;
                        end if;
                        state <= S_ROUND;

                    when S_ROUND =>
                        result_r <= rnd_result;
                        flags_r  <= rnd_flags;
                        state    <= S_DONE;

                    when S_DONE =>
                        state <= S_IDLE;
                end case;
            end if;
        end if;
    end process;

end rtl;
