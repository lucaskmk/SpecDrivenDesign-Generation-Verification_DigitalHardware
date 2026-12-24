-- RV32IMFCB_Zicond_Zicsr, M-mode only, 5-stage pipeline (IF/ID/EX/MEM/WB).
-- EX is the commit point: traps, CSR accesses, FP flags and minstret are all
-- resolved there, so exceptions are precise and no CSR draining is required.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package cpu_pkg is
    subtype word is std_logic_vector(31 downto 0);

    constant QNAN : word := x"7FC00000";

    constant FOP_FMA  : std_logic_vector(1 downto 0) := "00";
    constant FOP_DIV  : std_logic_vector(1 downto 0) := "01";
    constant FOP_SQRT : std_logic_vector(1 downto 0) := "10";
    constant FOP_ITOF : std_logic_vector(1 downto 0) := "11";

    type fp_t is record
        s       : std_logic;
        m       : unsigned(23 downto 0);
        e       : integer;
        is_zero : boolean;
        is_inf  : boolean;
        is_nan  : boolean;
        is_snan : boolean;
    end record;

    function lzc(v : unsigned) return natural;
    function unpack(x : word; normalize : boolean) return fp_t;
    function round_up(rm : std_logic_vector(2 downto 0); s, lsb, g, st : std_logic) return std_logic;
    -- The three functions below return flags(4:0) & value(31:0)
    function fp_to_int(a : word; is_uns : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector;
    function fp_compare(a, b : word; f3 : std_logic_vector(2 downto 0)) return std_logic_vector;
    function fp_minmax(a, b : word; is_max : std_logic) return std_logic_vector;
    function fp_class(a : word) return word;
end package;

package body cpu_pkg is
    function lzc(v : unsigned) return natural is
        variable n : natural := 0;
    begin
        for i in v'range loop
            if v(i) = '1' then
                return n;
            end if;
            n := n + 1;
        end loop;
        return n;
    end function;

    function unpack(x : word; normalize : boolean) return fp_t is
        variable r        : fp_t;
        variable ex       : natural;
        variable frac     : unsigned(22 downto 0);
        variable k        : natural;
    begin
        r.s := x(31);
        ex := to_integer(unsigned(x(30 downto 23)));
        frac := unsigned(x(22 downto 0));
        r.is_zero := ex = 0 and frac = 0;
        r.is_inf := ex = 255 and frac = 0;
        r.is_nan := ex = 255 and frac /= 0;
        r.is_snan := ex = 255 and frac /= 0 and x(22) = '0';
        if ex = 0 then
            r.m := '0' & frac;
            r.e := -149;
            if normalize and frac /= 0 then
                k := lzc(r.m);
                r.m := shift_left(r.m, k);
                r.e := -149 - k;
            end if;
        else
            r.m := '1' & frac;
            r.e := ex - 150;
        end if;
        return r;
    end function;

    function round_up(rm : std_logic_vector(2 downto 0); s, lsb, g, st : std_logic) return std_logic is
    begin
        case rm is
            when "000"  => return g and (st or lsb);
            when "010"  => return s and (g or st);
            when "011"  => return (not s) and (g or st);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    function fp_to_int(a : word; is_uns : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector is
        variable x      : fp_t;
        variable v      : unsigned(64 downto 0);
        variable mag    : unsigned(33 downto 0);
        variable g, st  : std_logic;
        variable big    : boolean;
        variable bad    : boolean;
        variable negsat : boolean;
        variable res    : word;
        variable flags  : std_logic_vector(4 downto 0);
    begin
        x := unpack(a, false);
        v := (others => '0');
        g := '0';
        st := '0';
        flags := "00000";
        big := x.is_nan or x.is_inf or (x.e > 8 and not x.is_zero);
        bad := big;
        negsat := x.s = '1' and not x.is_nan;
        res := (others => '0');
        if not big then
            if x.e >= -32 then
                if x.e <= 8 then
                    v := shift_left(resize(x.m, 65), x.e + 32);
                end if;
            elsif x.m /= 0 then
                st := '1';
            end if;
            g := v(31);
            if v(30 downto 0) /= 0 then
                st := '1';
            end if;
            mag := resize(v(64 downto 32), 34);
            if round_up(rm, x.s, mag(0), g, st) = '1' then
                mag := mag + 1;
            end if;
            if is_uns = '1' then
                if x.s = '1' then
                    bad := mag /= 0;
                else
                    bad := mag(33 downto 32) /= "00";
                end if;
                res := std_logic_vector(mag(31 downto 0));
            else
                if x.s = '1' then
                    bad := mag > resize(unsigned'(x"80000000"), 34);
                    res := std_logic_vector(0 - mag(31 downto 0));
                else
                    bad := mag > resize(unsigned'(x"7FFFFFFF"), 34);
                    res := std_logic_vector(mag(31 downto 0));
                end if;
            end if;
        end if;
        if bad then
            flags(4) := '1';
            if is_uns = '1' then
                if negsat then
                    res := x"00000000";
                else
                    res := x"FFFFFFFF";
                end if;
            else
                if negsat then
                    res := x"80000000";
                else
                    res := x"7FFFFFFF";
                end if;
            end if;
        else
            flags(0) := g or st;
        end if;
        return flags & res;
    end function;

    function fp_compare(a, b : word; f3 : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable x, y   : fp_t;
        variable eq, lt : boolean;
        variable r      : boolean;
        variable res    : word;
        variable flags  : std_logic_vector(4 downto 0);
    begin
        x := unpack(a, false);
        y := unpack(b, false);
        flags := "00000";
        res := (others => '0');
        eq := a = b or (x.is_zero and y.is_zero);
        if x.is_zero and y.is_zero then
            lt := false;
        elsif a(31) /= b(31) then
            lt := a(31) = '1';
        elsif a(31) = '0' then
            lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
        case f3 is
            when "010"  => r := eq;
            when "001"  => r := lt;
            when others => r := lt or eq;
        end case;
        if x.is_nan or y.is_nan then
            r := false;
            if f3 /= "010" or x.is_snan or y.is_snan then
                flags(4) := '1';
            end if;
        end if;
        if r then
            res(0) := '1';
        end if;
        return flags & res;
    end function;

    function fp_minmax(a, b : word; is_max : std_logic) return std_logic_vector is
        variable x, y   : fp_t;
        variable a_less : boolean;
        variable res    : word;
        variable flags  : std_logic_vector(4 downto 0);
    begin
        x := unpack(a, false);
        y := unpack(b, false);
        flags := "00000";
        if x.is_snan or y.is_snan then
            flags(4) := '1';
        end if;
        if a(31) /= b(31) then
            a_less := a(31) = '1';
        elsif a(31) = '0' then
            a_less := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            a_less := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
        if x.is_nan and y.is_nan then
            res := QNAN;
        elsif x.is_nan then
            res := b;
        elsif y.is_nan then
            res := a;
        elsif a_less = (is_max = '0') then
            res := a;
        else
            res := b;
        end if;
        return flags & res;
    end function;

    function fp_class(a : word) return word is
        variable x   : fp_t;
        variable res : word := (others => '0');
        variable sub : boolean;
    begin
        x := unpack(a, false);
        sub := a(30 downto 23) = "00000000" and not x.is_zero;
        if x.is_nan then
            if x.is_snan then
                res(8) := '1';
            else
                res(9) := '1';
            end if;
        elsif x.is_inf then
            if x.s = '1' then res(0) := '1'; else res(7) := '1'; end if;
        elsif x.is_zero then
            if x.s = '1' then res(3) := '1'; else res(4) := '1'; end if;
        elsif sub then
            if x.s = '1' then res(2) := '1'; else res(5) := '1'; end if;
        else
            if x.s = '1' then res(1) := '1'; else res(6) := '1'; end if;
        end if;
        return res;
    end function;
end package body;

-- ---------------------------------------------------------------------------
-- Iterative integer divider
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity int_divider is
    port(
        clk       : in std_logic;
        rst       : in std_logic;
        start     : in std_logic;
        is_signed : in std_logic;
        dividend  : in word;
        divisor   : in word;
        done      : out std_logic;
        quotient  : out word;
        remainder : out word
    );
end entity;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state          : state_t;
    signal q, r, d        : unsigned(31 downto 0);
    signal neg_q, neg_r   : std_logic;
    signal count          : integer range 0 to 31;
begin
    process(clk, rst)
        variable t    : unsigned(32 downto 0);
        variable diff : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            q <= (others => '0');
            r <= (others => '0');
            d <= (others => '0');
            neg_q <= '0';
            neg_r <= '0';
            count <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        if is_signed = '1' and dividend(31) = '1' then
                            q <= 0 - unsigned(dividend);
                        else
                            q <= unsigned(dividend);
                        end if;
                        if is_signed = '1' and divisor(31) = '1' then
                            d <= 0 - unsigned(divisor);
                        else
                            d <= unsigned(divisor);
                        end if;
                        if unsigned(divisor) /= 0 then
                            neg_q <= is_signed and (dividend(31) xor divisor(31));
                        else
                            neg_q <= '0';
                        end if;
                        neg_r <= is_signed and dividend(31);
                        r <= (others => '0');
                        count <= 31;
                        state <= S_RUN;
                    end if;
                when S_RUN =>
                    t := r & q(31);
                    diff := t - resize(d, 33);
                    if t >= resize(d, 33) then
                        r <= diff(31 downto 0);
                        q <= q(30 downto 0) & '1';
                    else
                        r <= t(31 downto 0);
                        q <= q(30 downto 0) & '0';
                    end if;
                    if count = 0 then
                        state <= S_DONE;
                    else
                        count <= count - 1;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    done <= '1' when state = S_DONE else '0';
    quotient <= std_logic_vector(0 - q) when neg_q = '1' else std_logic_vector(q);
    remainder <= std_logic_vector(0 - r) when neg_r = '1' else std_logic_vector(r);
end architecture;

-- ---------------------------------------------------------------------------
-- Multicycle FPU: fused multiply-add, divide, square root, int-to-float
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity fpu_unit is
    port(
        clk        : in std_logic;
        rst        : in std_logic;
        start      : in std_logic;
        op         : in std_logic_vector(1 downto 0);
        a, b, c    : in word;
        int_in     : in word;
        int_signed : in std_logic;
        rm         : in std_logic_vector(2 downto 0);
        done       : out std_logic;
        result     : out word;
        flags      : out std_logic_vector(4 downto 0)
    );
end entity;

architecture rtl of fpu_unit is
    type state_t is (S_IDLE, S_SETUP, S_ALIGN, S_ADD, S_ITER, S_NORM, S_ROUND, S_DONE);
    signal state : state_t;

    signal op_r            : std_logic_vector(1 downto 0);
    signal a_r, b_r, c_r   : word;
    signal i_r             : word;
    signal isg_r           : std_logic;
    signal rm_r            : std_logic_vector(2 downto 0);

    signal x_r, y_r        : unsigned(51 downto 0);
    signal ex_r, ey_r      : integer;
    signal xs_r, ys_r      : std_logic;

    signal m_r             : unsigned(51 downto 0);
    signal e_r             : integer;
    signal s_r             : std_logic;
    signal st_r            : std_logic;
    signal p_r, sh_r       : integer;

    signal q_r             : unsigned(27 downto 0);
    signal drem_r          : unsigned(25 downto 0);
    signal dsor_r          : unsigned(25 downto 0);
    signal rad_r           : unsigned(55 downto 0);
    signal srem_r          : unsigned(31 downto 0);
    signal count           : integer range 0 to 27;

    signal res_r           : word;
    signal flg_r           : std_logic_vector(4 downto 0);
begin
    process(clk, rst)
        variable fa, fb, fc : fp_t;
        variable sp, nv     : std_logic;
        variable pm         : unsigned(47 downto 0);
        variable pz         : boolean;
        variable mag        : unsigned(31 downto 0);
        variable m25        : unsigned(24 downto 0);
        variable ev         : integer;
        variable big_v      : unsigned(51 downto 0);
        variable small_v    : unsigned(51 downto 0);
        variable shf        : unsigned(51 downto 0);
        variable d          : integer;
        variable sum        : unsigned(51 downto 0);
        variable sgn        : std_logic;
        variable qv         : unsigned(27 downto 0);
        variable rv         : unsigned(25 downto 0);
        variable sr, trial  : unsigned(31 downto 0);
        variable p, sh, le  : integer;
        variable kept       : unsigned(24 downto 0);
        variable g, st      : std_logic;
        variable inx, tiny  : std_logic;
        variable t2         : unsigned(51 downto 0);
        variable st2        : std_logic;
        variable ovf_inf    : boolean;
    begin
        if rst = '1' then
            state <= S_IDLE;
            op_r <= "00";
            a_r <= (others => '0');
            b_r <= (others => '0');
            c_r <= (others => '0');
            i_r <= (others => '0');
            isg_r <= '0';
            rm_r <= "000";
            x_r <= (others => '0');
            y_r <= (others => '0');
            ex_r <= 0;
            ey_r <= 0;
            xs_r <= '0';
            ys_r <= '0';
            m_r <= (others => '0');
            e_r <= 0;
            s_r <= '0';
            st_r <= '0';
            p_r <= 0;
            sh_r <= 0;
            q_r <= (others => '0');
            drem_r <= (others => '0');
            dsor_r <= (others => '0');
            rad_r <= (others => '0');
            srem_r <= (others => '0');
            count <= 0;
            res_r <= (others => '0');
            flg_r <= "00000";
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        op_r <= op;
                        a_r <= a;
                        b_r <= b;
                        c_r <= c;
                        i_r <= int_in;
                        isg_r <= int_signed;
                        rm_r <= rm;
                        state <= S_SETUP;
                    end if;

                when S_SETUP =>
                    fa := unpack(a_r, true);
                    fb := unpack(b_r, true);
                    fc := unpack(c_r, true);
                    flg_r <= "00000";
                    st_r <= '0';
                    case op_r is
                        when FOP_FMA =>
                            sp := fa.s xor fb.s;
                            pz := fa.is_zero or fb.is_zero;
                            pm := fa.m * fb.m;
                            state <= S_DONE;
                            if fa.is_nan or fb.is_nan or fc.is_nan
                               or (fa.is_inf and fb.is_zero) or (fa.is_zero and fb.is_inf) then
                                nv := '0';
                                if fa.is_snan or fb.is_snan or fc.is_snan
                                   or (fa.is_inf and fb.is_zero) or (fa.is_zero and fb.is_inf) then
                                    nv := '1';
                                end if;
                                res_r <= QNAN;
                                flg_r <= nv & "0000";
                            elsif fa.is_inf or fb.is_inf then
                                if fc.is_inf and fc.s /= sp then
                                    res_r <= QNAN;
                                    flg_r <= "10000";
                                else
                                    res_r <= sp & x"FF" & "00000000000000000000000";
                                end if;
                            elsif fc.is_inf then
                                res_r <= fc.s & x"FF" & "00000000000000000000000";
                            elsif pz and fc.is_zero then
                                if sp = fc.s then
                                    sgn := sp;
                                elsif rm_r = "010" then
                                    sgn := '1';
                                else
                                    sgn := '0';
                                end if;
                                res_r <= sgn & "0000000000000000000000000000000";
                            elsif pz then
                                m_r <= resize(fc.m, 52);
                                e_r <= fc.e;
                                s_r <= fc.s;
                                state <= S_NORM;
                            elsif fc.is_zero then
                                m_r <= resize(pm, 52);
                                e_r <= fa.e + fb.e;
                                s_r <= sp;
                                state <= S_NORM;
                            else
                                x_r <= shift_left(resize(pm, 52), 3);
                                ex_r <= fa.e + fb.e;
                                xs_r <= sp;
                                y_r <= shift_left(resize(fc.m, 52), 26);
                                ey_r <= fc.e - 23;
                                ys_r <= fc.s;
                                state <= S_ALIGN;
                            end if;

                        when FOP_DIV =>
                            sp := fa.s xor fb.s;
                            state <= S_DONE;
                            if fa.is_nan or fb.is_nan then
                                nv := '0';
                                if fa.is_snan or fb.is_snan then
                                    nv := '1';
                                end if;
                                res_r <= QNAN;
                                flg_r <= nv & "0000";
                            elsif (fa.is_inf and fb.is_inf) or (fa.is_zero and fb.is_zero) then
                                res_r <= QNAN;
                                flg_r <= "10000";
                            elsif fa.is_inf then
                                res_r <= sp & x"FF" & "00000000000000000000000";
                            elsif fb.is_inf or fa.is_zero then
                                res_r <= sp & "0000000000000000000000000000000";
                            elsif fb.is_zero then
                                res_r <= sp & x"FF" & "00000000000000000000000";
                                flg_r <= "01000";
                            else
                                drem_r <= resize(fa.m, 26);
                                dsor_r <= resize(fb.m, 26);
                                q_r <= (others => '0');
                                e_r <= fa.e - fb.e - 27;
                                s_r <= sp;
                                count <= 27;
                                state <= S_ITER;
                            end if;

                        when FOP_SQRT =>
                            state <= S_DONE;
                            if fa.is_nan then
                                nv := '0';
                                if fa.is_snan then
                                    nv := '1';
                                end if;
                                res_r <= QNAN;
                                flg_r <= nv & "0000";
                            elsif fa.is_zero then
                                res_r <= a_r;
                            elsif fa.s = '1' then
                                res_r <= QNAN;
                                flg_r <= "10000";
                            elsif fa.is_inf then
                                res_r <= a_r;
                            else
                                if (fa.e mod 2) /= 0 then
                                    m25 := fa.m & '0';
                                    ev := fa.e - 1;
                                else
                                    m25 := '0' & fa.m;
                                    ev := fa.e;
                                end if;
                                rad_r <= shift_left(resize(m25, 56), 30);
                                srem_r <= (others => '0');
                                q_r <= (others => '0');
                                e_r <= ev / 2 - 15;
                                s_r <= '0';
                                count <= 27;
                                state <= S_ITER;
                            end if;

                        when others =>
                            sgn := isg_r and i_r(31);
                            if sgn = '1' then
                                mag := 0 - unsigned(i_r);
                            else
                                mag := unsigned(i_r);
                            end if;
                            if mag = 0 then
                                res_r <= (others => '0');
                                state <= S_DONE;
                            else
                                m_r <= resize(mag, 52);
                                e_r <= 0;
                                s_r <= sgn;
                                state <= S_NORM;
                            end if;
                    end case;

                when S_ALIGN =>
                    if ex_r >= ey_r then
                        big_v := x_r;
                        small_v := y_r;
                        d := ex_r - ey_r;
                        e_r <= ex_r - 3;
                    else
                        big_v := y_r;
                        small_v := x_r;
                        d := ey_r - ex_r;
                        e_r <= ey_r - 3;
                    end if;
                    if d > 51 then
                        shf := (others => '0');
                        shf(0) := '1';
                    else
                        shf := shift_right(small_v, d);
                        if shift_left(shf, d) /= small_v then
                            shf(0) := '1';
                        end if;
                    end if;
                    -- x_r holds the larger-exponent operand from here on
                    x_r <= big_v;
                    y_r <= shf;
                    if ex_r < ey_r then
                        xs_r <= ys_r;
                        ys_r <= xs_r;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if xs_r = ys_r then
                        sum := x_r + y_r;
                        sgn := xs_r;
                    elsif x_r >= y_r then
                        sum := x_r - y_r;
                        sgn := xs_r;
                    else
                        sum := y_r - x_r;
                        sgn := ys_r;
                    end if;
                    if sum = 0 then
                        if rm_r = "010" then
                            res_r <= x"80000000";
                        else
                            res_r <= x"00000000";
                        end if;
                        state <= S_DONE;
                    else
                        m_r <= sum;
                        s_r <= sgn;
                        state <= S_NORM;
                    end if;

                when S_ITER =>
                    if op_r = FOP_DIV then
                        rv := drem_r;
                        if rv >= dsor_r then
                            rv := rv - dsor_r;
                            qv := q_r(26 downto 0) & '1';
                        else
                            qv := q_r(26 downto 0) & '0';
                        end if;
                        rv := shift_left(rv, 1);
                        drem_r <= rv;
                        st := '0';
                        if rv /= 0 then
                            st := '1';
                        end if;
                    else
                        sr := srem_r(29 downto 0) & rad_r(55 downto 54);
                        trial := "00" & q_r & "01";
                        if sr >= trial then
                            sr := sr - trial;
                            qv := q_r(26 downto 0) & '1';
                        else
                            qv := q_r(26 downto 0) & '0';
                        end if;
                        srem_r <= sr;
                        rad_r <= shift_left(rad_r, 2);
                        st := '0';
                        if sr /= 0 then
                            st := '1';
                        end if;
                    end if;
                    q_r <= qv;
                    if count = 0 then
                        m_r <= resize(qv, 52);
                        st_r <= st;
                        state <= S_NORM;
                    else
                        count <= count - 1;
                    end if;

                when S_NORM =>
                    p := 51 - lzc(m_r);
                    sh := p - 23;
                    if -149 - e_r > sh then
                        sh := -149 - e_r;
                    end if;
                    p_r <= p;
                    sh_r <= sh;
                    state <= S_ROUND;

                when S_ROUND =>
                    g := '0';
                    st := st_r;
                    if sh_r <= 0 then
                        kept := resize(shift_left(m_r, -sh_r), 25);
                    elsif sh_r > 53 then
                        kept := (others => '0');
                        st := '1';
                    else
                        shf := shift_right(m_r, sh_r - 1);
                        g := shf(0);
                        kept := resize(shift_right(shf, 1), 25);
                        if shift_left(shf, sh_r - 1) /= m_r then
                            st := '1';
                        end if;
                    end if;
                    inx := g or st;
                    if round_up(rm_r, s_r, kept(0), g, st) = '1' then
                        kept := kept + 1;
                    end if;
                    le := e_r + sh_r;
                    if kept(24) = '1' then
                        kept := shift_right(kept, 1);
                        le := le + 1;
                    end if;
                    -- tininess is detected after rounding
                    tiny := '0';
                    if p_r + e_r < -127 then
                        tiny := '1';
                    elsif p_r + e_r = -127 then
                        tiny := '1';
                        if p_r > 23 then
                            t2 := shift_right(m_r, p_r - 24);
                            st2 := st_r;
                            if shift_left(t2, p_r - 24) /= m_r then
                                st2 := '1';
                            end if;
                            if t2(24 downto 1) = x"FFFFFF"
                               and round_up(rm_r, s_r, t2(1), t2(0), st2) = '1' then
                                tiny := '0';
                            end if;
                        end if;
                    end if;
                    if kept(23) = '1' and le + 150 >= 255 then
                        ovf_inf := rm_r = "000" or rm_r = "100"
                                   or (rm_r = "010" and s_r = '1')
                                   or (rm_r = "011" and s_r = '0');
                        if ovf_inf then
                            res_r <= s_r & x"FF" & "00000000000000000000000";
                        else
                            res_r <= s_r & x"FE" & "11111111111111111111111";
                        end if;
                        flg_r <= "00101";
                    else
                        if kept(23) = '1' then
                            res_r <= s_r & std_logic_vector(to_unsigned(le + 150, 8))
                                     & std_logic_vector(kept(22 downto 0));
                        else
                            res_r <= s_r & x"00" & std_logic_vector(kept(22 downto 0));
                        end if;
                        flg_r <= "000" & (tiny and inx) & inx;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    done <= '1' when state = S_DONE else '0';
    result <= res_r;
    flags <= flg_r;
end architecture;

-- ---------------------------------------------------------------------------
-- RV32C (Zca + Zcf) decompressor. Illegal encodings expand to all zeros.
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity decompressor is
    port(
        ci    : in std_logic_vector(15 downto 0);
        instr : out word
    );
end entity;

architecture rtl of decompressor is
    function enc_i(imm : std_logic_vector(11 downto 0); rs1 : std_logic_vector(4 downto 0);
                   f3 : std_logic_vector(2 downto 0); rd : std_logic_vector(4 downto 0);
                   opc : std_logic_vector(6 downto 0)) return word is
    begin
        return imm & rs1 & f3 & rd & opc;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0); rs2, rs1 : std_logic_vector(4 downto 0);
                   opc : std_logic_vector(6 downto 0)) return word is
    begin
        return imm(11 downto 5) & rs2 & rs1 & "010" & imm(4 downto 0) & opc;
    end function;

    function enc_r(f7 : std_logic_vector(6 downto 0); rs2, rs1 : std_logic_vector(4 downto 0);
                   f3 : std_logic_vector(2 downto 0); rd : std_logic_vector(4 downto 0)) return word is
    begin
        return f7 & rs2 & rs1 & f3 & rd & "0110011";
    end function;
begin
    process(all)
        variable r                  : word;
        variable rd, rs2, rdp, rsp  : std_logic_vector(4 downto 0);
        variable imm6               : std_logic_vector(11 downto 0);
        variable uw, usp, ussp      : std_logic_vector(11 downto 0);
        variable imm12              : std_logic_vector(11 downto 0);
        variable j21                : std_logic_vector(20 downto 0);
        variable b13                : std_logic_vector(12 downto 0);
        variable lui20              : std_logic_vector(19 downto 0);
    begin
        r := (others => '0');
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rsp := "01" & ci(9 downto 7);
        imm6 := std_logic_vector(resize(signed(std_logic_vector'(ci(12) & ci(6 downto 2))), 12));
        uw := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        usp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        ussp := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
        j21 := std_logic_vector(resize(signed(std_logic_vector'(
                   ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11)
                   & ci(5 downto 3) & '0')), 21));
        b13 := std_logic_vector(resize(signed(std_logic_vector'(
                   ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0')), 13));
        lui20 := std_logic_vector(resize(signed(std_logic_vector'(ci(12) & ci(6 downto 2))), 20));
        imm12 := (others => '0');

        case ci(1 downto 0) is
            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>
                        if ci(12 downto 5) /= "00000000" then
                            imm12 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                            r := enc_i(imm12, "00010", "000", rdp, "0010011");
                        end if;
                    when "010" => r := enc_i(uw, rsp, "010", rdp, "0000011");
                    when "011" => r := enc_i(uw, rsp, "010", rdp, "0000111");
                    when "110" => r := enc_s(uw, rdp, rsp, "0100011");
                    when "111" => r := enc_s(uw, rdp, rsp, "0100111");
                    when others => null;
                end case;
            when "01" =>
                case ci(15 downto 13) is
                    when "000" => r := enc_i(imm6, rd, "000", rd, "0010011");
                    when "001" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12)
                             & "00001" & "1101111";
                    when "010" => r := enc_i(imm6, "00000", "000", rd, "0010011");
                    when "011" =>
                        if ci(12) = '0' and ci(6 downto 2) = "00000" then
                            null;
                        elsif rd = "00010" then
                            imm12 := std_logic_vector(resize(signed(std_logic_vector'(
                                         ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000")), 12));
                            r := enc_i(imm12, "00010", "000", "00010", "0010011");
                        else
                            r := lui20 & rd & "0110111";
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    r := enc_i("0000000" & rs2, rsp, "101", rsp, "0010011");
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    r := enc_i("0100000" & rs2, rsp, "101", rsp, "0010011");
                                end if;
                            when "10" => r := enc_i(imm6, rsp, "111", rsp, "0010011");
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => r := enc_r("0100000", rdp, rsp, "000", rsp);
                                        when "01" => r := enc_r("0000000", rdp, rsp, "100", rsp);
                                        when "10" => r := enc_r("0000000", rdp, rsp, "110", rsp);
                                        when others => r := enc_r("0000000", rdp, rsp, "111", rsp);
                                    end case;
                                end if;
                        end case;
                    when "101" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12)
                             & "00000" & "1101111";
                    when "110" =>
                        r := b13(12) & b13(10 downto 5) & "00000" & rsp & "000"
                             & b13(4 downto 1) & b13(11) & "1100011";
                    when others =>
                        r := b13(12) & b13(10 downto 5) & "00000" & rsp & "001"
                             & b13(4 downto 1) & b13(11) & "1100011";
                end case;
            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>
                        if ci(12) = '0' then
                            r := enc_i("0000000" & rs2, rd, "001", rd, "0010011");
                        end if;
                    when "010" =>
                        if rd /= "00000" then
                            r := enc_i(usp, "00010", "010", rd, "0000011");
                        end if;
                    when "011" => r := enc_i(usp, "00010", "010", rd, "0000111");
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then
                                    r := enc_i(x"000", rd, "000", "00000", "1100111");
                                end if;
                            else
                                r := enc_r("0000000", rs2, "00000", "000", rd);
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    r := x"00100073";
                                else
                                    r := enc_i(x"000", rd, "000", "00001", "1100111");
                                end if;
                            else
                                r := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        end if;
                    when "110" => r := enc_s(ussp, rs2, "00010", "0100011");
                    when "111" => r := enc_s(ussp, rs2, "00010", "0100111");
                    when others => null;
                end case;
            when others => null;
        end case;
        instr <= r;
    end process;
end architecture;

-- ---------------------------------------------------------------------------
-- CPU top level
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is
    type regs_t is array (0 to 31) of word;
    signal xregs : regs_t;
    signal fregs : regs_t;

    type ifid_t is record
        valid : std_logic;
        pc    : word;
        instr : word;
        raw   : word;
        isc   : std_logic;
    end record;

    type idex_t is record
        valid      : std_logic;
        pc         : word;
        instr      : word;
        raw        : word;
        isc        : std_logic;
        x1, x2     : word;
        f1, f2, f3 : word;
    end record;

    type exmem_t is record
        valid     : std_logic;
        we_x      : std_logic;
        we_f      : std_logic;
        rd        : std_logic_vector(4 downto 0);
        result    : word;
        mem_read  : std_logic;
        mem_write : std_logic;
        funct3    : std_logic_vector(2 downto 0);
        addr      : word;
        store     : word;
    end record;

    type memwb_t is record
        we_x : std_logic;
        we_f : std_logic;
        rd   : std_logic_vector(4 downto 0);
        data : word;
    end record;

    constant IFID_BUBBLE : ifid_t := (
        valid => '0', pc => (others => '0'), instr => x"00000013",
        raw => (others => '0'), isc => '0');
    constant IDEX_BUBBLE : idex_t := (
        valid => '0', pc => (others => '0'), instr => x"00000013",
        raw => (others => '0'), isc => '0',
        x1 => (others => '0'), x2 => (others => '0'),
        f1 => (others => '0'), f2 => (others => '0'), f3 => (others => '0'));
    constant EXMEM_BUBBLE : exmem_t := (
        valid => '0', we_x => '0', we_f => '0', rd => "00000", result => (others => '0'),
        mem_read => '0', mem_write => '0', funct3 => "010",
        addr => (others => '0'), store => (others => '0'));
    constant MEMWB_BUBBLE : memwb_t := (
        we_x => '0', we_f => '0', rd => "00000", data => (others => '0'));

    signal pc    : word;
    signal ifid  : ifid_t;
    signal idex  : idex_t;
    signal exmem : exmem_t;
    signal memwb : memwb_t;

    signal c_instr : word;

    -- forwarded operands
    signal op_x1, op_x2        : word;
    signal op_f1, op_f2, op_f3 : word;

    -- execute stage outputs
    signal ex_out      : exmem_t;
    signal ex_trap     : std_logic;
    signal ex_cause    : word;
    signal ex_tval     : word;
    signal ex_mret     : std_logic;
    signal ex_jump     : std_logic;
    signal ex_target   : word;
    signal ex_flags    : std_logic_vector(4 downto 0);
    signal ex_csr_we   : std_logic;
    signal ex_csr_data : word;
    signal need_div    : std_logic;
    signal need_fpu    : std_logic;

    signal ex_stall, ex_fire, redirect, lu_stall : std_logic;
    signal redirect_pc : word;

    signal div_done     : std_logic;
    signal div_q, div_r : word;
    signal div_signed   : std_logic;

    signal fpu_done        : std_logic;
    signal fpu_result      : word;
    signal fpu_flags       : std_logic_vector(4 downto 0);
    signal fpu_op          : std_logic_vector(1 downto 0);
    signal fpu_a, fpu_b    : word;
    signal fpu_c           : word;
    signal fpu_rm          : std_logic_vector(2 downto 0);
    signal fpu_int_signed  : std_logic;

    -- CSRs
    signal st_mie, st_mpie  : std_logic;
    signal st_fs            : std_logic_vector(1 downto 0);
    signal csr_fflags       : std_logic_vector(4 downto 0);
    signal csr_frm          : std_logic_vector(2 downto 0);
    signal csr_mtvec        : word;
    signal csr_mscratch     : word;
    signal csr_mepc         : word;
    signal csr_mcause       : word;
    signal csr_mtval        : word;
    signal csr_mcycle       : unsigned(63 downto 0);
    signal csr_minstret     : unsigned(63 downto 0);
begin
    -- =====================================================================
    -- IF
    -- =====================================================================
    instr_addr <= pc;

    u_decomp : entity work.decompressor
        port map(ci => instr_data(15 downto 0), instr => c_instr);

    -- =====================================================================
    -- Forwarding
    -- =====================================================================
    process(all)
        variable rs1, rs2, rs3 : std_logic_vector(4 downto 0);
    begin
        rs1 := idex.instr(19 downto 15);
        rs2 := idex.instr(24 downto 20);
        rs3 := idex.instr(31 downto 27);

        op_x1 <= idex.x1;
        if rs1 /= "00000" then
            if exmem.we_x = '1' and exmem.rd = rs1 then
                op_x1 <= exmem.result;
            elsif memwb.we_x = '1' and memwb.rd = rs1 then
                op_x1 <= memwb.data;
            end if;
        end if;

        op_x2 <= idex.x2;
        if rs2 /= "00000" then
            if exmem.we_x = '1' and exmem.rd = rs2 then
                op_x2 <= exmem.result;
            elsif memwb.we_x = '1' and memwb.rd = rs2 then
                op_x2 <= memwb.data;
            end if;
        end if;

        op_f1 <= idex.f1;
        if exmem.we_f = '1' and exmem.rd = rs1 then
            op_f1 <= exmem.result;
        elsif memwb.we_f = '1' and memwb.rd = rs1 then
            op_f1 <= memwb.data;
        end if;

        op_f2 <= idex.f2;
        if exmem.we_f = '1' and exmem.rd = rs2 then
            op_f2 <= exmem.result;
        elsif memwb.we_f = '1' and memwb.rd = rs2 then
            op_f2 <= memwb.data;
        end if;

        op_f3 <= idex.f3;
        if exmem.we_f = '1' and exmem.rd = rs3 then
            op_f3 <= exmem.result;
        elsif memwb.we_f = '1' and memwb.rd = rs3 then
            op_f3 <= memwb.data;
        end if;
    end process;

    -- =====================================================================
    -- EX: decode and execute
    -- =====================================================================
    process(all)
        variable ins              : word;
        variable opc, f7          : std_logic_vector(6 downto 0);
        variable f3, rm           : std_logic_vector(2 downto 0);
        variable rd, rs1f, rs2f   : std_logic_vector(4 downto 0);
        variable a, b             : word;
        variable imm_i, imm_s     : word;
        variable imm_b, imm_u     : word;
        variable imm_j            : word;
        variable res, link        : word;
        variable wx, wf           : std_logic;
        variable mrd, mwr         : std_logic;
        variable addr             : unsigned(31 downto 0);
        variable target           : word;
        variable jump, mret       : std_logic;
        variable illegal          : boolean;
        variable ecall, ebreak    : boolean;
        variable ndiv, nfpu       : std_logic;
        variable flags            : std_logic_vector(4 downto 0);
        variable sh               : natural;
        variable bitm             : word;
        variable rev              : unsigned(31 downto 0);
        variable cnt              : natural;
        variable ma, mb           : signed(32 downto 0);
        variable prod             : signed(65 downto 0);
        variable taken            : boolean;
        variable rm_ok            : boolean;
        variable fr               : std_logic_vector(36 downto 0);
        variable csra             : std_logic_vector(11 downto 0);
        variable cold, csrc, cnew : word;
        variable cexists, cwrite  : boolean;
        variable csr_we           : std_logic;
        variable trap             : std_logic;
        variable cause, tval      : word;
    begin
        ins := idex.instr;
        opc := ins(6 downto 0);
        rd := ins(11 downto 7);
        f3 := ins(14 downto 12);
        rs1f := ins(19 downto 15);
        rs2f := ins(24 downto 20);
        f7 := ins(31 downto 25);
        a := op_x1;
        b := op_x2;

        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(std_logic_vector'(
                     ins(31 downto 25) & ins(11 downto 7))), 32));
        imm_b := std_logic_vector(resize(signed(std_logic_vector'(
                     ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0')), 32));
        imm_u := ins(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(std_logic_vector'(
                     ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0')), 32));

        if idex.isc = '1' then
            link := std_logic_vector(unsigned(idex.pc) + 2);
        else
            link := std_logic_vector(unsigned(idex.pc) + 4);
        end if;

        res := (others => '0');
        wx := '0';
        wf := '0';
        mrd := '0';
        mwr := '0';
        addr := (others => '0');
        target := (others => '0');
        jump := '0';
        mret := '0';
        illegal := false;
        ecall := false;
        ebreak := false;
        ndiv := '0';
        nfpu := '0';
        flags := "00000";
        csr_we := '0';
        cnew := (others => '0');

        if f3 = "111" then
            rm := csr_frm;
        else
            rm := f3;
        end if;
        rm_ok := rm = "000" or rm = "001" or rm = "010" or rm = "011" or rm = "100";

        fpu_op <= FOP_FMA;
        fpu_a <= op_f1;
        fpu_b <= op_f2;
        fpu_c <= op_f3;
        fpu_rm <= rm;
        fpu_int_signed <= not ins(20);
        div_signed <= not ins(12);

        -- second operand and shift amount shared by OP and OP-IMM
        if opc = "0010011" then
            sh := to_integer(unsigned(rs2f));
        else
            sh := to_integer(unsigned(b(4 downto 0)));
        end if;
        bitm := std_logic_vector(shift_left(to_unsigned(1, 32), sh));

        case opc is
            when "0110111" =>
                res := imm_u;
                wx := '1';

            when "0010111" =>
                res := std_logic_vector(unsigned(idex.pc) + unsigned(imm_u));
                wx := '1';

            when "1101111" =>
                res := link;
                wx := '1';
                jump := '1';
                target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_j));

            when "1100111" =>
                if f3 = "000" then
                    res := link;
                    wx := '1';
                    jump := '1';
                    target := std_logic_vector(unsigned(a) + unsigned(imm_i));
                    target(0) := '0';
                else
                    illegal := true;
                end if;

            when "1100011" =>
                taken := false;
                case f3 is
                    when "000" => taken := a = b;
                    when "001" => taken := a /= b;
                    when "100" => taken := signed(a) < signed(b);
                    when "101" => taken := signed(a) >= signed(b);
                    when "110" => taken := unsigned(a) < unsigned(b);
                    when "111" => taken := unsigned(a) >= unsigned(b);
                    when others => illegal := true;
                end case;
                if taken then
                    jump := '1';
                end if;
                target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_b));

            when "0000011" =>
                addr := unsigned(a) + unsigned(imm_i);
                wx := '1';
                mrd := '1';
                if f3 = "011" or f3 = "110" or f3 = "111" then
                    illegal := true;
                end if;

            when "0100011" =>
                addr := unsigned(a) + unsigned(imm_s);
                mwr := '1';
                res := b;
                if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                    illegal := true;
                end if;

            when "0000111" =>
                addr := unsigned(a) + unsigned(imm_i);
                wf := '1';
                mrd := '1';
                if f3 /= "010" or st_fs = "00" then
                    illegal := true;
                end if;

            when "0100111" =>
                addr := unsigned(a) + unsigned(imm_s);
                mwr := '1';
                res := op_f2;
                if f3 /= "010" or st_fs = "00" then
                    illegal := true;
                end if;

            when "0001111" =>
                if f3 /= "000" then
                    illegal := true;
                end if;

            when "0010011" =>
                wx := '1';
                case f3 is
                    when "000" => res := std_logic_vector(unsigned(a) + unsigned(imm_i));
                    when "010" =>
                        if signed(a) < signed(imm_i) then res(0) := '1'; end if;
                    when "011" =>
                        if unsigned(a) < unsigned(imm_i) then res(0) := '1'; end if;
                    when "100" => res := a xor imm_i;
                    when "110" => res := a or imm_i;
                    when "111" => res := a and imm_i;
                    when "001" =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_left(unsigned(a), sh));
                            when "0100100" => res := a and not bitm;
                            when "0110100" => res := a xor bitm;
                            when "0010100" => res := a or bitm;
                            when "0110000" =>
                                case rs2f is
                                    when "00000" =>
                                        cnt := lzc(unsigned(a));
                                        res := std_logic_vector(to_unsigned(cnt, 32));
                                    when "00001" =>
                                        for i in 0 to 31 loop
                                            rev(i) := a(31 - i);
                                        end loop;
                                        cnt := lzc(rev);
                                        res := std_logic_vector(to_unsigned(cnt, 32));
                                    when "00010" =>
                                        cnt := 0;
                                        for i in 0 to 31 loop
                                            if a(i) = '1' then cnt := cnt + 1; end if;
                                        end loop;
                                        res := std_logic_vector(to_unsigned(cnt, 32));
                                    when "00100" =>
                                        res := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                                    when "00101" =>
                                        res := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                                    when others => illegal := true;
                                end case;
                            when others => illegal := true;
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_right(unsigned(a), sh));
                            when "0100000" => res := std_logic_vector(shift_right(signed(a), sh));
                            when "0110000" => res := std_logic_vector(rotate_right(unsigned(a), sh));
                            when "0100100" => res(0) := a(sh);
                            when "0010100" =>
                                if rs2f = "00111" then
                                    for i in 0 to 3 loop
                                        if a(8 * i + 7 downto 8 * i) /= x"00" then
                                            res(8 * i + 7 downto 8 * i) := x"FF";
                                        end if;
                                    end loop;
                                else
                                    illegal := true;
                                end if;
                            when "0110100" =>
                                if rs2f = "11000" then
                                    res := a(7 downto 0) & a(15 downto 8)
                                           & a(23 downto 16) & a(31 downto 24);
                                else
                                    illegal := true;
                                end if;
                            when others => illegal := true;
                        end case;
                end case;

            when "0110011" =>
                wx := '1';
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => res := std_logic_vector(unsigned(a) + unsigned(b));
                            when "001" => res := std_logic_vector(shift_left(unsigned(a), sh));
                            when "010" =>
                                if signed(a) < signed(b) then res(0) := '1'; end if;
                            when "011" =>
                                if unsigned(a) < unsigned(b) then res(0) := '1'; end if;
                            when "100" => res := a xor b;
                            when "101" => res := std_logic_vector(shift_right(unsigned(a), sh));
                            when "110" => res := a or b;
                            when others => res := a and b;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000" => res := std_logic_vector(unsigned(a) - unsigned(b));
                            when "101" => res := std_logic_vector(shift_right(signed(a), sh));
                            when "111" => res := a and not b;
                            when "110" => res := a or not b;
                            when "100" => res := not (a xor b);
                            when others => illegal := true;
                        end case;
                    when "0000001" =>
                        if f3(2) = '0' then
                            if f3 = "001" or f3 = "010" then
                                ma := signed(a(31) & a);
                            else
                                ma := signed('0' & a);
                            end if;
                            if f3 = "001" then
                                mb := signed(b(31) & b);
                            else
                                mb := signed('0' & b);
                            end if;
                            prod := ma * mb;
                            if f3 = "000" then
                                res := std_logic_vector(prod(31 downto 0));
                            else
                                res := std_logic_vector(prod(63 downto 32));
                            end if;
                        else
                            ndiv := '1';
                            if f3(1) = '0' then
                                res := div_q;
                            else
                                res := div_r;
                            end if;
                        end if;
                    when "0010000" =>
                        case f3 is
                            when "010" => res := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                            when "100" => res := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                            when "110" => res := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                            when others => illegal := true;
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100" =>
                                if signed(a) < signed(b) then res := a; else res := b; end if;
                            when "101" =>
                                if unsigned(a) < unsigned(b) then res := a; else res := b; end if;
                            when "110" =>
                                if signed(a) > signed(b) then res := a; else res := b; end if;
                            when "111" =>
                                if unsigned(a) > unsigned(b) then res := a; else res := b; end if;
                            when others => illegal := true;
                        end case;
                    when "0000100" =>
                        if f3 = "100" and rs2f = "00000" then
                            res := x"0000" & a(15 downto 0);
                        else
                            illegal := true;
                        end if;
                    when "0110000" =>
                        case f3 is
                            when "001" => res := std_logic_vector(rotate_left(unsigned(a), sh));
                            when "101" => res := std_logic_vector(rotate_right(unsigned(a), sh));
                            when others => illegal := true;
                        end case;
                    when "0100100" =>
                        case f3 is
                            when "001" => res := a and not bitm;
                            when "101" => res(0) := a(sh);
                            when others => illegal := true;
                        end case;
                    when "0110100" =>
                        if f3 = "001" then res := a xor bitm; else illegal := true; end if;
                    when "0010100" =>
                        if f3 = "001" then res := a or bitm; else illegal := true; end if;
                    when "0000111" =>
                        case f3 is
                            when "101" =>
                                if b /= x"00000000" then res := a; end if;
                            when "111" =>
                                if b = x"00000000" then res := a; end if;
                            when others => illegal := true;
                        end case;
                    when others => illegal := true;
                end case;

            when "1000011" | "1000111" | "1001011" | "1001111" =>
                wf := '1';
                nfpu := '1';
                res := fpu_result;
                flags := fpu_flags;
                if ins(26 downto 25) /= "00" or not rm_ok or st_fs = "00" then
                    illegal := true;
                end if;
                -- opcode bit 3 negates the product; FMSUB/FNMADD negate the addend
                if opc = "1001011" or opc = "1001111" then
                    fpu_a(31) <= not op_f1(31);
                end if;
                if opc = "1000111" or opc = "1001111" then
                    fpu_c(31) <= not op_f3(31);
                end if;

            when "1010011" =>
                if st_fs = "00" then
                    illegal := true;
                end if;
                case f7 is
                    when "0000000" | "0000100" =>
                        wf := '1';
                        nfpu := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                        fpu_b <= x"3F800000";
                        fpu_c <= op_f2;
                        if f7(2) = '1' then
                            fpu_c(31) <= not op_f2(31);
                        end if;
                        if not rm_ok then illegal := true; end if;
                    when "0001000" =>
                        wf := '1';
                        nfpu := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                        fpu_c <= (others => '0');
                        fpu_c(31) <= op_f1(31) xor op_f2(31);
                        if not rm_ok then illegal := true; end if;
                    when "0001100" =>
                        wf := '1';
                        nfpu := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                        fpu_op <= FOP_DIV;
                        if not rm_ok then illegal := true; end if;
                    when "0101100" =>
                        wf := '1';
                        nfpu := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                        fpu_op <= FOP_SQRT;
                        if not rm_ok or rs2f /= "00000" then illegal := true; end if;
                    when "0010000" =>
                        wf := '1';
                        res := op_f1;
                        case f3 is
                            when "000" => res(31) := op_f2(31);
                            when "001" => res(31) := not op_f2(31);
                            when "010" => res(31) := op_f1(31) xor op_f2(31);
                            when others => illegal := true;
                        end case;
                    when "0010100" =>
                        wf := '1';
                        fr := fp_minmax(op_f1, op_f2, f3(0));
                        res := fr(31 downto 0);
                        flags := fr(36 downto 32);
                        if f3 /= "000" and f3 /= "001" then illegal := true; end if;
                    when "1010000" =>
                        wx := '1';
                        fr := fp_compare(op_f1, op_f2, f3);
                        res := fr(31 downto 0);
                        flags := fr(36 downto 32);
                        if f3 /= "000" and f3 /= "001" and f3 /= "010" then illegal := true; end if;
                    when "1100000" =>
                        wx := '1';
                        fr := fp_to_int(op_f1, ins(20), rm);
                        res := fr(31 downto 0);
                        flags := fr(36 downto 32);
                        if not rm_ok or ins(24 downto 21) /= "0000" then illegal := true; end if;
                    when "1101000" =>
                        wf := '1';
                        nfpu := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                        fpu_op <= FOP_ITOF;
                        if not rm_ok or ins(24 downto 21) /= "0000" then illegal := true; end if;
                    when "1110000" =>
                        wx := '1';
                        if rs2f = "00000" and f3 = "000" then
                            res := op_f1;
                        elsif rs2f = "00000" and f3 = "001" then
                            res := fp_class(op_f1);
                        else
                            illegal := true;
                        end if;
                    when "1111000" =>
                        wf := '1';
                        res := a;
                        if rs2f /= "00000" or f3 /= "000" then illegal := true; end if;
                    when others => illegal := true;
                end case;

            when "1110011" =>
                if f3 = "000" then
                    if ins = x"00000073" then
                        ecall := true;
                    elsif ins = x"00100073" then
                        ebreak := true;
                    elsif ins = x"30200073" then
                        mret := '1';
                    elsif ins /= x"10500073" then -- WFI behaves as NOP
                        illegal := true;
                    end if;
                elsif f3 = "100" then
                    illegal := true;
                else
                    wx := '1';
                end if;

            when others => illegal := true;
        end case;

        -- CSR access
        csra := ins(31 downto 20);
        cold := (others => '0');
        cexists := true;
        case csra is
            when x"001" => cold(4 downto 0) := csr_fflags;
            when x"002" => cold(2 downto 0) := csr_frm;
            when x"003" => cold(7 downto 0) := csr_frm & csr_fflags;
            when x"300" =>
                cold(14 downto 13) := st_fs;
                cold(12 downto 11) := "11";
                cold(7) := st_mpie;
                cold(3) := st_mie;
            when x"301" => cold := x"40001126";
            when x"305" => cold := csr_mtvec;
            when x"340" => cold := csr_mscratch;
            when x"341" => cold := csr_mepc;
            when x"342" => cold := csr_mcause;
            when x"343" => cold := csr_mtval;
            when x"B00" | x"C00" => cold := std_logic_vector(csr_mcycle(31 downto 0));
            when x"B80" | x"C80" => cold := std_logic_vector(csr_mcycle(63 downto 32));
            when x"B02" | x"C02" => cold := std_logic_vector(csr_minstret(31 downto 0));
            when x"B82" | x"C82" => cold := std_logic_vector(csr_minstret(63 downto 32));
            when x"F14" => cold := (others => '0');
            when others => cexists := false;
        end case;

        if opc = "1110011" and f3 /= "000" and f3 /= "100" then
            if f3(2) = '1' then
                csrc := (others => '0');
                csrc(4 downto 0) := rs1f;
            else
                csrc := a;
            end if;
            cwrite := f3(1 downto 0) = "01" or rs1f /= "00000";
            case f3(1 downto 0) is
                when "01" => cnew := csrc;
                when "10" => cnew := cold or csrc;
                when others => cnew := cold and not csrc;
            end case;
            res := cold;
            if not cexists
               or (cwrite and csra(11 downto 10) = "11")
               or ((csra = x"001" or csra = x"002" or csra = x"003") and st_fs = "00") then
                illegal := true;
            elsif cwrite then
                csr_we := '1';
            end if;
        end if;

        -- exceptions
        trap := '0';
        cause := (others => '0');
        tval := (others => '0');
        if illegal then
            trap := '1';
            cause := x"00000002";
            tval := idex.raw;
        elsif ecall then
            trap := '1';
            cause := x"0000000B";
        elsif ebreak then
            trap := '1';
            cause := x"00000003";
            tval := idex.pc;
        elsif (mrd = '1' or mwr = '1')
              and ((f3(1 downto 0) = "01" and addr(0) = '1')
                   or (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00")) then
            trap := '1';
            if mwr = '1' then
                cause := x"00000006";
            else
                cause := x"00000004";
            end if;
            tval := std_logic_vector(addr);
        end if;

        if idex.valid = '0' then
            trap := '0';
            ndiv := '0';
            nfpu := '0';
            jump := '0';
            mret := '0';
            csr_we := '0';
        end if;
        if illegal then
            ndiv := '0';
            nfpu := '0';
        end if;

        ex_out <= EXMEM_BUBBLE;
        if idex.valid = '1' and trap = '0' then
            ex_out.valid <= '1';
            if rd /= "00000" then
                ex_out.we_x <= wx;
            end if;
            ex_out.we_f <= wf;
            ex_out.rd <= rd;
            ex_out.result <= res;
            ex_out.mem_read <= mrd;
            ex_out.mem_write <= mwr;
            if mrd = '1' or mwr = '1' then
                ex_out.funct3 <= f3;
                ex_out.addr <= std_logic_vector(addr);
                ex_out.store <= res;
            end if;
        end if;

        ex_trap <= trap;
        ex_cause <= cause;
        ex_tval <= tval;
        ex_mret <= mret and not trap;
        ex_jump <= jump and not trap;
        ex_target <= target;
        ex_flags <= flags;
        ex_csr_we <= csr_we and not trap;
        ex_csr_data <= cnew;
        need_div <= ndiv;
        need_fpu <= nfpu;
    end process;

    u_div : entity work.int_divider
        port map(clk => clk, rst => rst, start => need_div, is_signed => div_signed,
                 dividend => op_x1, divisor => op_x2, done => div_done,
                 quotient => div_q, remainder => div_r);

    u_fpu : entity work.fpu_unit
        port map(clk => clk, rst => rst, start => need_fpu, op => fpu_op,
                 a => fpu_a, b => fpu_b, c => fpu_c, int_in => op_x1,
                 int_signed => fpu_int_signed, rm => fpu_rm, done => fpu_done,
                 result => fpu_result, flags => fpu_flags);

    -- =====================================================================
    -- Pipeline control
    -- =====================================================================
    ex_stall <= (need_div and not div_done) or (need_fpu and not fpu_done);
    ex_fire <= idex.valid and not ex_stall;
    redirect <= ex_fire and (ex_trap or ex_mret or ex_jump);
    redirect_pc <= csr_mtvec(31 downto 2) & "00" when ex_trap = '1' else
                   csr_mepc when ex_mret = '1' else
                   ex_target;

    -- conservative load-use detection
    lu_stall <= '1' when idex.valid = '1' and ifid.valid = '1'
                         and (idex.instr(6 downto 0) = "0000011" or idex.instr(6 downto 0) = "0000111")
                         and (idex.instr(11 downto 7) = ifid.instr(19 downto 15)
                              or idex.instr(11 downto 7) = ifid.instr(24 downto 20)
                              or idex.instr(11 downto 7) = ifid.instr(31 downto 27))
                else '0';

    -- =====================================================================
    -- Pipeline registers
    -- =====================================================================
    process(clk, rst)
        variable r1, r2, r3 : natural range 0 to 31;
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid <= IFID_BUBBLE;
            idex <= IDEX_BUBBLE;
            exmem <= EXMEM_BUBBLE;
        elsif rising_edge(clk) then
            if ex_stall = '1' then
                exmem <= EXMEM_BUBBLE;
                -- keep forwarded operands while the producers drain
                idex.x1 <= op_x1;
                idex.x2 <= op_x2;
                idex.f1 <= op_f1;
                idex.f2 <= op_f2;
                idex.f3 <= op_f3;
            else
                exmem <= ex_out;
                if redirect = '1' then
                    pc <= redirect_pc;
                    ifid <= IFID_BUBBLE;
                    idex <= IDEX_BUBBLE;
                elsif lu_stall = '1' then
                    idex <= IDEX_BUBBLE;
                else
                    -- ID: register read with WB bypass
                    r1 := to_integer(unsigned(ifid.instr(19 downto 15)));
                    r2 := to_integer(unsigned(ifid.instr(24 downto 20)));
                    r3 := to_integer(unsigned(ifid.instr(31 downto 27)));
                    idex.valid <= ifid.valid;
                    idex.pc <= ifid.pc;
                    idex.instr <= ifid.instr;
                    idex.raw <= ifid.raw;
                    idex.isc <= ifid.isc;
                    if memwb.we_x = '1' and memwb.rd = ifid.instr(19 downto 15) then
                        idex.x1 <= memwb.data;
                    else
                        idex.x1 <= xregs(r1);
                    end if;
                    if memwb.we_x = '1' and memwb.rd = ifid.instr(24 downto 20) then
                        idex.x2 <= memwb.data;
                    else
                        idex.x2 <= xregs(r2);
                    end if;
                    if memwb.we_f = '1' and memwb.rd = ifid.instr(19 downto 15) then
                        idex.f1 <= memwb.data;
                    else
                        idex.f1 <= fregs(r1);
                    end if;
                    if memwb.we_f = '1' and memwb.rd = ifid.instr(24 downto 20) then
                        idex.f2 <= memwb.data;
                    else
                        idex.f2 <= fregs(r2);
                    end if;
                    if memwb.we_f = '1' and memwb.rd = ifid.instr(31 downto 27) then
                        idex.f3 <= memwb.data;
                    else
                        idex.f3 <= fregs(r3);
                    end if;

                    -- IF
                    ifid.valid <= '1';
                    ifid.pc <= pc;
                    if instr_data(1 downto 0) = "11" then
                        ifid.instr <= instr_data;
                        ifid.raw <= instr_data;
                        ifid.isc <= '0';
                        pc <= std_logic_vector(unsigned(pc) + 4);
                    else
                        ifid.instr <= c_instr;
                        ifid.raw <= x"0000" & instr_data(15 downto 0);
                        ifid.isc <= '1';
                        pc <= std_logic_vector(unsigned(pc) + 2);
                    end if;
                end if;
            end if;
        end if;
    end process;

    -- =====================================================================
    -- CSRs and traps
    -- =====================================================================
    process(clk, rst)
    begin
        if rst = '1' then
            st_mie <= '0';
            st_mpie <= '0';
            st_fs <= "01";
            csr_fflags <= "00000";
            csr_frm <= "000";
            csr_mtvec <= (others => '0');
            csr_mscratch <= (others => '0');
            csr_mepc <= (others => '0');
            csr_mcause <= (others => '0');
            csr_mtval <= (others => '0');
            csr_mcycle <= (others => '0');
            csr_minstret <= (others => '0');
        elsif rising_edge(clk) then
            csr_mcycle <= csr_mcycle + 1;
            if ex_fire = '1' then
                if ex_trap = '1' then
                    csr_mepc <= idex.pc(31 downto 1) & '0';
                    csr_mcause <= ex_cause;
                    csr_mtval <= ex_tval;
                    st_mpie <= st_mie;
                    st_mie <= '0';
                else
                    csr_minstret <= csr_minstret + 1;
                    if ex_mret = '1' then
                        st_mie <= st_mpie;
                        st_mpie <= '1';
                    end if;
                    csr_fflags <= csr_fflags or ex_flags;
                    if st_fs /= "00" and (ex_out.we_f = '1' or ex_flags /= "00000") then
                        st_fs <= "11";
                    end if;
                    if ex_csr_we = '1' then
                        case idex.instr(31 downto 20) is
                            when x"001" =>
                                csr_fflags <= ex_csr_data(4 downto 0);
                                st_fs <= "11";
                            when x"002" =>
                                csr_frm <= ex_csr_data(2 downto 0);
                                st_fs <= "11";
                            when x"003" =>
                                csr_frm <= ex_csr_data(7 downto 5);
                                csr_fflags <= ex_csr_data(4 downto 0);
                                st_fs <= "11";
                            when x"300" =>
                                st_mie <= ex_csr_data(3);
                                st_mpie <= ex_csr_data(7);
                                st_fs <= ex_csr_data(14 downto 13);
                            when x"305" => csr_mtvec <= ex_csr_data;
                            when x"340" => csr_mscratch <= ex_csr_data;
                            when x"341" => csr_mepc <= ex_csr_data(31 downto 1) & '0';
                            when x"342" => csr_mcause <= ex_csr_data;
                            when x"343" => csr_mtval <= ex_csr_data;
                            when x"B00" =>
                                csr_mcycle <= csr_mcycle(63 downto 32) & unsigned(ex_csr_data);
                            when x"B80" =>
                                csr_mcycle <= unsigned(ex_csr_data) & csr_mcycle(31 downto 0);
                            when x"B02" =>
                                csr_minstret <= csr_minstret(63 downto 32) & unsigned(ex_csr_data);
                            when x"B82" =>
                                csr_minstret <= unsigned(ex_csr_data) & csr_minstret(31 downto 0);
                            when others => null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;

    -- =====================================================================
    -- MEM
    -- =====================================================================
    data_addr <= exmem.addr;
    data_write <= exmem.valid and exmem.mem_write and not rst;
    data_width <= exmem.funct3(1 downto 0);
    data_write_data <= exmem.store;

    process(clk, rst)
        variable shifted : unsigned(31 downto 0);
        variable load    : word;
    begin
        if rst = '1' then
            memwb <= MEMWB_BUBBLE;
        elsif rising_edge(clk) then
            shifted := shift_right(unsigned(data_read_data),
                                   8 * to_integer(unsigned(exmem.addr(1 downto 0))));
            case exmem.funct3 is
                when "000" => load := std_logic_vector(resize(signed(shifted(7 downto 0)), 32));
                when "001" => load := std_logic_vector(resize(signed(shifted(15 downto 0)), 32));
                when "100" => load := x"000000" & std_logic_vector(shifted(7 downto 0));
                when "101" => load := x"0000" & std_logic_vector(shifted(15 downto 0));
                when others => load := data_read_data;
            end case;
            memwb.we_x <= exmem.we_x;
            memwb.we_f <= exmem.we_f;
            memwb.rd <= exmem.rd;
            if exmem.mem_read = '1' then
                memwb.data <= load;
            else
                memwb.data <= exmem.result;
            end if;
        end if;
    end process;

    -- =====================================================================
    -- WB: register files
    -- =====================================================================
    process(clk, rst)
    begin
        if rst = '1' then
            xregs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if memwb.we_x = '1' and memwb.rd /= "00000" then
                xregs(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
            if memwb.we_f = '1' then
                fregs(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
        end if;
    end process;
end architecture;
