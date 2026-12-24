-- =====================================================================
-- Floating point helper package (binary32, RISC-V semantics)
-- =====================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package fpu_pkg is
    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";

    type fp_t is record
        sign : std_logic;
        nan  : boolean;
        snan : boolean;
        inf  : boolean;
        zero : boolean;
        exp  : integer range -512 to 511;
        sig  : unsigned(23 downto 0);
    end record;

    function unpack(x : std_logic_vector(31 downto 0)) return fp_t;
    -- returns flags(4:0) & result(31:0)
    function fp_round(s : std_logic; m : unsigned(51 downto 0); e : integer;
                      sticky : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector;
    function fp_to_int(x : std_logic_vector(31 downto 0); is_uns : std_logic;
                       rm : std_logic_vector(2 downto 0)) return std_logic_vector;
end package;

package body fpu_pkg is

    function unpack(x : std_logic_vector(31 downto 0)) return fp_t is
        variable r    : fp_t;
        variable e    : integer range 0 to 255;
        variable frac : unsigned(22 downto 0);
        variable p    : integer range 0 to 22;
    begin
        e := to_integer(unsigned(x(30 downto 23)));
        frac := unsigned(x(22 downto 0));
        r.sign := x(31);
        r.nan  := e = 255 and frac /= 0;
        r.snan := e = 255 and frac /= 0 and x(22) = '0';
        r.inf  := e = 255 and frac = 0;
        r.zero := e = 0 and frac = 0;
        if e = 0 then
            p := 0;
            for i in 0 to 22 loop
                if frac(i) = '1' then
                    p := i;
                end if;
            end loop;
            r.sig := shift_left(resize(frac, 24), 23 - p);
            r.exp := -126 - (23 - p);
        else
            r.sig := '1' & frac;
            r.exp := e - 127;
        end if;
        return r;
    end function;

    function round_up(rm : std_logic_vector(2 downto 0); s, l, g, st : std_logic)
        return std_logic is
    begin
        case rm is
            when "000" => return g and (st or l);
            when "001" => return '0';
            when "010" => return s and (g or st);
            when "011" => return (not s) and (g or st);
            when others => return g;
        end case;
    end function;

    procedure split(m : in unsigned(51 downto 0); lsb : in integer; sticky : in std_logic;
                    mant : out unsigned(51 downto 0); g : out std_logic; st : out std_logic) is
    begin
        g := '0';
        st := sticky;
        if lsb <= 0 then
            mant := shift_left(m, -lsb);
        elsif lsb > 52 then
            mant := (others => '0');
            if m /= 0 then
                st := '1';
            end if;
        else
            mant := shift_right(m, lsb);
            g := m(lsb - 1);
            if lsb >= 2 then
                if shift_left(m, 53 - lsb) /= 0 then
                    st := '1';
                end if;
            end if;
        end if;
    end procedure;

    function fp_round(s : std_logic; m : unsigned(51 downto 0); e : integer;
                      sticky : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector is
        variable p       : integer range 0 to 51;
        variable msb_exp : integer;
        variable lsb     : integer;
        variable mant    : unsigned(51 downto 0);
        variable g, st   : std_logic;
        variable inc     : std_logic;
        variable tiny    : boolean;
        variable over    : boolean;
        variable bits    : unsigned(31 downto 0);
        variable res     : std_logic_vector(31 downto 0);
        variable flags   : std_logic_vector(4 downto 0);
    begin
        flags := "00000";
        if m = 0 and sticky = '0' then
            res := (others => '0');
            res(31) := s;
            return flags & res;
        end if;
        p := 0;
        for i in 0 to 51 loop
            if m(i) = '1' then
                p := i;
            end if;
        end loop;
        msb_exp := e + p;

        -- tininess after rounding (unbounded exponent)
        tiny := msb_exp < -126;
        if msb_exp = -127 then
            split(m, p - 23, sticky, mant, g, st);
            if mant(23 downto 0) = x"FFFFFF" and round_up(rm, s, mant(0), g, st) = '1' then
                tiny := false;
            end if;
        end if;

        if msb_exp >= -126 then
            lsb := p - 23;
        else
            lsb := -149 - e;
        end if;
        split(m, lsb, sticky, mant, g, st);
        inc := round_up(rm, s, mant(0), g, st);

        over := msb_exp > 127;
        bits := (others => '0');
        if not over then
            if msb_exp >= -126 then
                bits := shift_left(to_unsigned(msb_exp + 126, 32), 23);
            end if;
            bits := bits + resize(mant(31 downto 0), 32);
            if inc = '1' then
                bits := bits + 1;
            end if;
            over := bits >= x"7F800000";
        end if;

        if over then
            flags := "00101";
            if rm = "000" or rm = "100" or (rm = "011" and s = '0') or (rm = "010" and s = '1') then
                res := s & "1111111100000000000000000000000";
            else
                res := s & "1111111011111111111111111111111";
            end if;
        else
            res := std_logic_vector(bits);
            res(31) := s;
            flags(0) := g or st;
            if tiny then
                flags(1) := g or st;
            end if;
        end if;
        return flags & res;
    end function;

    function fp_to_int(x : std_logic_vector(31 downto 0); is_uns : std_logic;
                       rm : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable e     : integer range 0 to 255;
        variable sig   : unsigned(23 downto 0);
        variable fix   : unsigned(63 downto 0);
        variable mag   : unsigned(32 downto 0);
        variable g, st : std_logic;
        variable s     : std_logic;
        variable bad   : boolean;
        variable neg   : boolean;
        variable res   : std_logic_vector(31 downto 0);
        variable flags : std_logic_vector(4 downto 0);
    begin
        s := x(31);
        e := to_integer(unsigned(x(30 downto 23)));
        if e = 0 then
            sig := '0' & unsigned(x(22 downto 0));
            e := 1;
        else
            sig := '1' & unsigned(x(22 downto 0));
        end if;
        mag := (others => '0');
        g := '0';
        st := '0';
        bad := false;
        neg := s = '1';
        flags := "00000";
        if e = 255 and x(22 downto 0) /= "00000000000000000000000" then
            bad := true;
            neg := false;
        elsif e > 158 then
            bad := true;
        else
            if e < 118 then
                if sig /= 0 then
                    st := '1';
                end if;
            else
                fix := shift_left(resize(sig, 64), e - 118);
                mag := '0' & fix(63 downto 32);
                g := fix(31);
                if fix(30 downto 0) /= 0 then
                    st := '1';
                end if;
            end if;
            if round_up(rm, s, mag(0), g, st) = '1' then
                mag := mag + 1;
            end if;
            if is_uns = '1' then
                bad := (neg and mag /= 0) or mag(32) = '1';
            elsif neg then
                bad := mag > "010000000000000000000000000000000";
            else
                bad := mag > "001111111111111111111111111111111";
            end if;
        end if;

        if bad then
            flags := "10000";
            if is_uns = '1' then
                if neg then
                    res := x"00000000";
                else
                    res := x"FFFFFFFF";
                end if;
            else
                if neg then
                    res := x"80000000";
                else
                    res := x"7FFFFFFF";
                end if;
            end if;
        else
            flags(0) := g or st;
            if neg then
                res := std_logic_vector(0 - mag(31 downto 0));
            else
                res := std_logic_vector(mag(31 downto 0));
            end if;
        end if;
        return flags & res;
    end function;

end package body;

-- =====================================================================
-- Multicycle FPU: FMA path, divide, square root, int to float
-- =====================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fpu_pkg.all;

entity fpu_unit is
    port(
        clk      : in std_logic;
        rst      : in std_logic;
        start    : in std_logic;
        kind     : in std_logic_vector(1 downto 0); -- 00 fma, 01 div, 10 sqrt, 11 int to fp
        a        : in std_logic_vector(31 downto 0);
        b        : in std_logic_vector(31 downto 0);
        c        : in std_logic_vector(31 downto 0);
        no_add   : in std_logic;
        int_uns  : in std_logic;
        rm       : in std_logic_vector(2 downto 0);
        done     : out std_logic;
        result   : out std_logic_vector(31 downto 0);
        flags    : out std_logic_vector(4 downto 0)
    );
end fpu_unit;

architecture rtl of fpu_unit is
    type state_t is (S_IDLE, S_DECODE, S_ADD, S_DIV, S_SQRT, S_ROUND, S_DONE);
    signal state : state_t;
    signal a_r, b_r, c_r : std_logic_vector(31 downto 0);
    signal kind_r : std_logic_vector(1 downto 0);
    signal rm_r : std_logic_vector(2 downto 0);
    signal noadd_r, uns_r : std_logic;
    signal res_r : std_logic_vector(31 downto 0);
    signal flags_r : std_logic_vector(4 downto 0);
    signal m_r, mp_r, mc_r : unsigned(51 downto 0);
    signal e_r, xp_r, xc_r : integer range -2048 to 2047;
    signal s_r, sp_r, sc_r, st_r : std_logic;
    signal cnt : integer range 0 to 31;
    signal drem, dsor : unsigned(25 downto 0);
    signal quo : unsigned(27 downto 0);
    signal rad : unsigned(53 downto 0);
    signal root : unsigned(26 downto 0);
    signal srem : unsigned(29 downto 0);
begin
    done <= '1' when state = S_DONE else '0';
    result <= res_r;
    flags <= flags_r;

    process(clk, rst)
        variable ua, ub, uc : fp_t;
        variable cv : std_logic_vector(31 downto 0);
        variable sp, sc : std_logic;
        variable prod : unsigned(47 downto 0);
        variable mp, mc, big, small, shifted, sum : unsigned(51 downto 0);
        variable d : integer range -4096 to 4095;
        variable sbig, ssmall, ssum : std_logic;
        variable rnd : std_logic_vector(36 downto 0);
        variable rv : unsigned(25 downto 0);
        variable qv : unsigned(27 downto 0);
        variable rs, trial : unsigned(29 downto 0);
        variable rt : unsigned(26 downto 0);
        variable mag : unsigned(31 downto 0);
        variable k : integer range 29 to 30;

        procedure finish(r : std_logic_vector(31 downto 0); f : std_logic_vector(4 downto 0)) is
        begin
            res_r <= r;
            flags_r <= f;
            state <= S_DONE;
        end procedure;

        procedure invalid_if(nv : boolean) is
        begin
            if nv then
                finish(QNAN, "10000");
            else
                finish(QNAN, "00000");
            end if;
        end procedure;
    begin
        if rst = '1' then
            state <= S_IDLE;
            a_r <= (others => '0');
            b_r <= (others => '0');
            c_r <= (others => '0');
            kind_r <= "00";
            rm_r <= "000";
            noadd_r <= '0';
            uns_r <= '0';
            res_r <= (others => '0');
            flags_r <= (others => '0');
            m_r <= (others => '0');
            mp_r <= (others => '0');
            mc_r <= (others => '0');
            e_r <= 0;
            xp_r <= 0;
            xc_r <= 0;
            s_r <= '0';
            sp_r <= '0';
            sc_r <= '0';
            st_r <= '0';
            cnt <= 0;
            drem <= (others => '0');
            dsor <= (others => '0');
            quo <= (others => '0');
            rad <= (others => '0');
            root <= (others => '0');
            srem <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        a_r <= a;
                        b_r <= b;
                        c_r <= c;
                        kind_r <= kind;
                        rm_r <= rm;
                        noadd_r <= no_add;
                        uns_r <= int_uns;
                        state <= S_DECODE;
                    end if;

                when S_DECODE =>
                    ua := unpack(a_r);
                    ub := unpack(b_r);
                    sp := ua.sign xor ub.sign;
                    cv := c_r;
                    if noadd_r = '1' then
                        cv := (others => '0');
                        cv(31) := sp;
                    end if;
                    uc := unpack(cv);
                    sc := uc.sign;
                    case kind_r is
                        when "00" =>
                            if ua.nan or ub.nan or uc.nan or (ua.inf and ub.zero) or (ua.zero and ub.inf) then
                                invalid_if(ua.snan or ub.snan or uc.snan or
                                           (ua.inf and ub.zero) or (ua.zero and ub.inf));
                            elsif ua.inf or ub.inf then
                                if uc.inf and sc /= sp then
                                    finish(QNAN, "10000");
                                else
                                    finish(sp & "1111111100000000000000000000000", "00000");
                                end if;
                            elsif uc.inf then
                                finish(cv, "00000");
                            elsif ua.zero or ub.zero then
                                if uc.zero then
                                    if sp = sc then
                                        finish(sp & "0000000000000000000000000000000", "00000");
                                    elsif rm_r = "010" then
                                        finish(x"80000000", "00000");
                                    else
                                        finish(x"00000000", "00000");
                                    end if;
                                else
                                    finish(cv, "00000");
                                end if;
                            else
                                prod := ua.sig * ub.sig;
                                mp := shift_left(resize(prod, 52), 3);
                                mp_r <= mp;
                                mc_r <= shift_left(resize(uc.sig, 52), 26);
                                xp_r <= ua.exp + ub.exp;
                                xc_r <= uc.exp;
                                sp_r <= sp;
                                sc_r <= sc;
                                if uc.zero then
                                    m_r <= mp;
                                    e_r <= ua.exp + ub.exp - 49;
                                    s_r <= sp;
                                    st_r <= '0';
                                    state <= S_ROUND;
                                else
                                    state <= S_ADD;
                                end if;
                            end if;
                        when "01" =>
                            if ua.nan or ub.nan then
                                invalid_if(ua.snan or ub.snan);
                            elsif (ua.inf and ub.inf) or (ua.zero and ub.zero) then
                                finish(QNAN, "10000");
                            elsif ua.inf then
                                finish(sp & "1111111100000000000000000000000", "00000");
                            elsif ub.inf or ua.zero then
                                finish(sp & "0000000000000000000000000000000", "00000");
                            elsif ub.zero then
                                finish(sp & "1111111100000000000000000000000", "01000");
                            else
                                drem <= resize(ua.sig, 26);
                                dsor <= resize(ub.sig, 26);
                                quo <= (others => '0');
                                e_r <= ua.exp - ub.exp - 27;
                                s_r <= sp;
                                cnt <= 27;
                                state <= S_DIV;
                            end if;
                        when "10" =>
                            if ua.nan then
                                invalid_if(ua.snan);
                            elsif ua.zero then
                                finish(a_r, "00000");
                            elsif ua.sign = '1' then
                                finish(QNAN, "10000");
                            elsif ua.inf then
                                finish(a_r, "00000");
                            else
                                if (ua.exp mod 2) = 0 then
                                    k := 29;
                                else
                                    k := 30;
                                end if;
                                rad <= shift_left(resize(ua.sig, 54), k);
                                e_r <= (ua.exp - 23 - k) / 2;
                                root <= (others => '0');
                                srem <= (others => '0');
                                s_r <= '0';
                                cnt <= 26;
                                state <= S_SQRT;
                            end if;
                        when others =>
                            mag := unsigned(a_r);
                            s_r <= '0';
                            if uns_r = '0' and a_r(31) = '1' then
                                mag := 0 - unsigned(a_r);
                                s_r <= '1';
                            end if;
                            m_r <= resize(mag, 52);
                            e_r <= 0;
                            st_r <= '0';
                            state <= S_ROUND;
                    end case;

                when S_ADD =>
                    d := xp_r - xc_r;
                    if d >= 0 then
                        big := mp_r;
                        small := mc_r;
                        sbig := sp_r;
                        ssmall := sc_r;
                        e_r <= xp_r - 49;
                    else
                        big := mc_r;
                        small := mp_r;
                        sbig := sc_r;
                        ssmall := sp_r;
                        e_r <= xc_r - 49;
                        d := -d;
                    end if;
                    if d > 60 then
                        d := 60;
                    end if;
                    shifted := shift_right(small, d);
                    if shift_left(shifted, d) /= small then
                        shifted(0) := '1';
                    end if;
                    if sbig = ssmall then
                        sum := big + shifted;
                        ssum := sbig;
                    elsif big >= shifted then
                        sum := big - shifted;
                        ssum := sbig;
                    else
                        sum := shifted - big;
                        ssum := ssmall;
                    end if;
                    if sum = 0 then
                        if rm_r = "010" then
                            ssum := '1';
                        else
                            ssum := '0';
                        end if;
                    end if;
                    m_r <= sum;
                    s_r <= ssum;
                    st_r <= '0';
                    state <= S_ROUND;

                when S_DIV =>
                    rv := drem;
                    qv := shift_left(quo, 1);
                    if rv >= dsor then
                        rv := rv - dsor;
                        qv(0) := '1';
                    end if;
                    rv := shift_left(rv, 1);
                    drem <= rv;
                    quo <= qv;
                    if cnt = 0 then
                        m_r <= resize(qv, 52);
                        if rv /= 0 then
                            st_r <= '1';
                        else
                            st_r <= '0';
                        end if;
                        state <= S_ROUND;
                    else
                        cnt <= cnt - 1;
                    end if;

                when S_SQRT =>
                    rs := srem(27 downto 0) & rad(53 downto 52);
                    trial := resize(root & "01", 30);
                    rt := shift_left(root, 1);
                    if rs >= trial then
                        rs := rs - trial;
                        rt(0) := '1';
                    end if;
                    srem <= rs;
                    root <= rt;
                    rad <= shift_left(rad, 2);
                    if cnt = 0 then
                        m_r <= resize(rt, 52);
                        if rs /= 0 then
                            st_r <= '1';
                        else
                            st_r <= '0';
                        end if;
                        state <= S_ROUND;
                    else
                        cnt <= cnt - 1;
                    end if;

                when S_ROUND =>
                    rnd := fp_round(s_r, m_r, e_r, st_r, rm_r);
                    finish(rnd(31 downto 0), rnd(36 downto 32));

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

-- =====================================================================
-- Iterative integer divider (restoring)
-- =====================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk       : in std_logic;
        rst       : in std_logic;
        start     : in std_logic;
        is_signed : in std_logic;
        a         : in std_logic_vector(31 downto 0);
        b         : in std_logic_vector(31 downto 0);
        done      : out std_logic;
        quotient  : out std_logic_vector(31 downto 0);
        remainder : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state : state_t;
    signal q, dv : unsigned(31 downto 0);
    signal r : unsigned(32 downto 0);
    signal neg_q, neg_r : std_logic;
    signal cnt : integer range 0 to 31;
begin
    done <= '1' when state = S_DONE else '0';
    quotient <= std_logic_vector(0 - q) when neg_q = '1' else std_logic_vector(q);
    remainder <= std_logic_vector(0 - r(31 downto 0)) when neg_r = '1'
                 else std_logic_vector(r(31 downto 0));

    process(clk, rst)
        variable rv : unsigned(32 downto 0);
        variable qv : unsigned(31 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            q <= (others => '0');
            dv <= (others => '0');
            r <= (others => '0');
            neg_q <= '0';
            neg_r <= '0';
            cnt <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        if is_signed = '1' and a(31) = '1' then
                            q <= 0 - unsigned(a);
                        else
                            q <= unsigned(a);
                        end if;
                        if is_signed = '1' and b(31) = '1' then
                            dv <= 0 - unsigned(b);
                        else
                            dv <= unsigned(b);
                        end if;
                        r <= (others => '0');
                        if b /= x"00000000" then
                            neg_q <= is_signed and (a(31) xor b(31));
                        else
                            neg_q <= '0';
                        end if;
                        neg_r <= is_signed and a(31);
                        cnt <= 31;
                        state <= S_RUN;
                    end if;
                when S_RUN =>
                    rv := r(31 downto 0) & q(31);
                    qv := q(30 downto 0) & '0';
                    if rv >= resize(dv, 33) then
                        rv := rv - resize(dv, 33);
                        qv(0) := '1';
                    end if;
                    r <= rv;
                    q <= qv;
                    if cnt = 0 then
                        state <= S_DONE;
                    else
                        cnt <= cnt - 1;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

-- =====================================================================
-- RV32C (Zca + Zcf) expander
-- =====================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_expander is
    port(
        ci    : in std_logic_vector(15 downto 0);
        instr : out std_logic_vector(31 downto 0)
    );
end rvc_expander;

architecture rtl of rvc_expander is
    function enc_i(imm : std_logic_vector(11 downto 0); rs1 : std_logic_vector(4 downto 0);
                   f3 : std_logic_vector(2 downto 0); rd : std_logic_vector(4 downto 0);
                   op : std_logic_vector(6 downto 0)) return std_logic_vector is
    begin
        return imm & rs1 & f3 & rd & op;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0); rs2, rs1 : std_logic_vector(4 downto 0);
                   op : std_logic_vector(6 downto 0)) return std_logic_vector is
    begin
        return imm(11 downto 5) & rs2 & rs1 & "010" & imm(4 downto 0) & op;
    end function;

    function enc_r(f7 : std_logic_vector(6 downto 0); rs2, rs1 : std_logic_vector(4 downto 0);
                   f3 : std_logic_vector(2 downto 0); rd : std_logic_vector(4 downto 0))
        return std_logic_vector is
    begin
        return f7 & rs2 & rs1 & f3 & rd & "0110011";
    end function;

    function enc_j(imm : std_logic_vector(20 downto 0); rd : std_logic_vector(4 downto 0))
        return std_logic_vector is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) & imm(19 downto 12) & rd & "1101111";
    end function;

    function enc_b(imm : std_logic_vector(12 downto 0); rs1 : std_logic_vector(4 downto 0);
                   f3 : std_logic_vector(2 downto 0)) return std_logic_vector is
    begin
        return imm(12) & imm(10 downto 5) & "00000" & rs1 & f3 & imm(4 downto 1) & imm(11) & "1100011";
    end function;
begin
    process(all)
        variable o : std_logic_vector(31 downto 0);
        variable rd, rs2, rdp, rs1p : std_logic_vector(4 downto 0);
        variable imm6, immw, immsp, immss : std_logic_vector(11 downto 0);
        variable j12 : std_logic_vector(11 downto 0);
        variable b9 : std_logic_vector(8 downto 0);
        variable i10 : std_logic_vector(9 downto 0);
        variable lui20 : std_logic_vector(19 downto 0);
    begin
        o := (others => '0');
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        imm6 := std_logic_vector(resize(signed(std_logic_vector'(ci(12) & ci(6 downto 2))), 12));
        immw := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        immsp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        immss := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
        j12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        b9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';

        case ci(1 downto 0) is
            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>
                        i10 := ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        if ci(12 downto 5) /= "00000000" then
                            o := enc_i("00" & i10, "00010", "000", rdp, "0010011");
                        end if;
                    when "010" => o := enc_i(immw, rs1p, "010", rdp, "0000011");
                    when "011" => o := enc_i(immw, rs1p, "010", rdp, "0000111");
                    when "110" => o := enc_s(immw, rdp, rs1p, "0100011");
                    when "111" => o := enc_s(immw, rdp, rs1p, "0100111");
                    when others => null;
                end case;
            when "01" =>
                case ci(15 downto 13) is
                    when "000" => o := enc_i(imm6, rd, "000", rd, "0010011");
                    when "001" => o := enc_j(std_logic_vector(resize(signed(j12), 21)), "00001");
                    when "010" => o := enc_i(imm6, "00000", "000", rd, "0010011");
                    when "011" =>
                        if ci(12) = '1' or ci(6 downto 2) /= "00000" then
                            if rd = "00010" then
                                i10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                                o := enc_i(std_logic_vector(resize(signed(i10), 12)),
                                           "00010", "000", "00010", "0010011");
                            else
                                lui20 := std_logic_vector(resize(signed(imm6), 20));
                                o := lui20 & rd & "0110111";
                            end if;
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    o := enc_i("0000000" & rs2, rs1p, "101", rs1p, "0010011");
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    o := enc_i("0100000" & rs2, rs1p, "101", rs1p, "0010011");
                                end if;
                            when "10" => o := enc_i(imm6, rs1p, "111", rs1p, "0010011");
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => o := enc_r("0100000", rdp, rs1p, "000", rs1p);
                                        when "01" => o := enc_r("0000000", rdp, rs1p, "100", rs1p);
                                        when "10" => o := enc_r("0000000", rdp, rs1p, "110", rs1p);
                                        when others => o := enc_r("0000000", rdp, rs1p, "111", rs1p);
                                    end case;
                                end if;
                        end case;
                    when "101" => o := enc_j(std_logic_vector(resize(signed(j12), 21)), "00000");
                    when "110" => o := enc_b(std_logic_vector(resize(signed(b9), 13)), rs1p, "000");
                    when "111" => o := enc_b(std_logic_vector(resize(signed(b9), 13)), rs1p, "001");
                    when others => null;
                end case;
            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>
                        if ci(12) = '0' then
                            o := enc_i("0000000" & rs2, rd, "001", rd, "0010011");
                        end if;
                    when "010" =>
                        if rd /= "00000" then
                            o := enc_i(immsp, "00010", "010", rd, "0000011");
                        end if;
                    when "011" => o := enc_i(immsp, "00010", "010", rd, "0000111");
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then
                                    o := enc_i(x"000", rd, "000", "00000", "1100111");
                                end if;
                            else
                                o := enc_r("0000000", rs2, "00000", "000", rd);
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    o := x"00100073";
                                else
                                    o := enc_i(x"000", rd, "000", "00001", "1100111");
                                end if;
                            else
                                o := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        end if;
                    when "110" => o := enc_s(immss, rs2, "00010", "0100011");
                    when "111" => o := enc_s(immss, rs2, "00010", "0100111");
                    when others => null;
                end case;
            when others => null;
        end case;
        instr <= o;
    end process;
end rtl;

-- =====================================================================
-- CPU top level
-- =====================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fpu_pkg.all;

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
    subtype word is std_logic_vector(31 downto 0);
    subtype regidx is std_logic_vector(4 downto 0);
    type regfile_t is array (0 to 31) of word;

    type ifid_t is record
        valid : std_logic;
        pc    : word;
        instr : word;
        raw   : word;
        is_c  : std_logic;
    end record;

    type idex_t is record
        valid  : std_logic;
        pc     : word;
        instr  : word;
        raw    : word;
        is_c   : std_logic;
        a      : word;
        b      : word;
        c      : word;
        rs1_fp : std_logic;
        rs2_fp : std_logic;
    end record;

    type exmem_t is record
        valid  : std_logic;
        wr_int : std_logic;
        wr_fp  : std_logic;
        rd     : regidx;
        result : word;
        load   : std_logic;
        store  : std_logic;
        f3     : std_logic_vector(2 downto 0);
        addr   : word;
        sdata  : word;
    end record;

    type memwb_t is record
        valid  : std_logic;
        wr_int : std_logic;
        wr_fp  : std_logic;
        rd     : regidx;
        data   : word;
    end record;

    constant ZERO32 : word := (others => '0');
    constant IFID_NOP : ifid_t := ('0', ZERO32, ZERO32, ZERO32, '0');
    constant IDEX_NOP : idex_t := ('0', ZERO32, ZERO32, ZERO32, '0', ZERO32, ZERO32, ZERO32, '0', '0');
    constant EXMEM_NOP : exmem_t := ('0', '0', '0', "00000", ZERO32, '0', '0', "010", ZERO32, ZERO32);
    constant MEMWB_NOP : memwb_t := ('0', '0', '0', "00000", ZERO32);

    signal pc : word;
    signal ifid : ifid_t;
    signal idex : idex_t;
    signal exmem : exmem_t;
    signal memwb : memwb_t;
    signal regs : regfile_t;
    signal fregs : regfile_t;

    -- IF
    signal exp_instr, f_instr, f_raw : word;
    signal f_is_c : std_logic;
    -- ID
    signal id_a, id_b, id_c : word;
    signal id_rs1_fp, id_rs2_fp, id_stall : std_logic;
    -- EX
    signal op_a, op_b, op_c : word;
    signal ex_result, ex_addr, ex_target, ex_tval, ex_csr_wdata : word;
    signal ex_wr_int, ex_wr_fp, ex_load, ex_store : std_logic;
    signal ex_redirect, ex_trap, ex_mret, ex_csr_we, ex_stall, flush : std_logic;
    signal ex_cause : integer range 0 to 15;
    signal ex_flags : std_logic_vector(4 downto 0);
    signal div_start, div_done, div_signed : std_logic;
    signal div_q, div_r : word;
    signal fpu_start, fpu_done, fpu_noadd, fpu_uns : std_logic;
    signal fpu_kind : std_logic_vector(1 downto 0);
    signal fpu_a, fpu_b, fpu_c, fpu_res : word;
    signal fpu_rm : std_logic_vector(2 downto 0);
    signal fpu_flags : std_logic_vector(4 downto 0);
    -- MEM
    signal load_data : word;
    -- CSRs
    signal mie, mpie : std_logic;
    signal fs : std_logic_vector(1 downto 0);
    signal fflags : std_logic_vector(4 downto 0);
    signal frm : std_logic_vector(2 downto 0);
    signal mtvec, mscratch, mepc, mcause, mtval : word;
    signal mcycle, minstret : unsigned(63 downto 0);

    function hits(wi, wf : std_logic; rd, rs : regidx; fp : std_logic) return boolean is
    begin
        if fp = '1' then
            return wf = '1' and rd = rs;
        end if;
        return wi = '1' and rd = rs and rd /= "00000";
    end function;

    function b2w(c : boolean) return word is
        variable r : word := (others => '0');
    begin
        if c then
            r(0) := '1';
        end if;
        return r;
    end function;

    function count_lz(x : word) return word is
        variable n : integer range 0 to 32 := 32;
    begin
        for i in 0 to 31 loop
            if x(i) = '1' then
                n := 31 - i;
            end if;
        end loop;
        return std_logic_vector(to_unsigned(n, 32));
    end function;

    function count_tz(x : word) return word is
        variable n : integer range 0 to 32 := 32;
    begin
        for i in 31 downto 0 loop
            if x(i) = '1' then
                n := i;
            end if;
        end loop;
        return std_logic_vector(to_unsigned(n, 32));
    end function;

    function popcount(x : word) return word is
        variable n : integer range 0 to 32 := 0;
    begin
        for i in 0 to 31 loop
            if x(i) = '1' then
                n := n + 1;
            end if;
        end loop;
        return std_logic_vector(to_unsigned(n, 32));
    end function;

    -- ordering of two non-NaN values, with -0.0 < +0.0
    function f_less(a, b : word) return boolean is
    begin
        if a(31) /= b(31) then
            return a(31) = '1';
        elsif a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            return unsigned(b(30 downto 0)) < unsigned(a(30 downto 0));
        end if;
    end function;

    function fclass(x : word) return word is
        variable r : word := (others => '0');
        variable u : fp_t;
        variable n : integer range 0 to 9;
        variable subn : boolean;
    begin
        u := unpack(x);
        subn := x(30 downto 23) = "00000000" and not u.zero;
        if u.nan then
            if u.snan then
                n := 8;
            else
                n := 9;
            end if;
        elsif x(31) = '1' then
            if u.inf then
                n := 0;
            elsif u.zero then
                n := 3;
            elsif subn then
                n := 2;
            else
                n := 1;
            end if;
        else
            if u.inf then
                n := 7;
            elsif u.zero then
                n := 4;
            elsif subn then
                n := 5;
            else
                n := 6;
            end if;
        end if;
        r(n) := '1';
        return r;
    end function;

begin
    -- ================================================================
    -- IF
    -- ================================================================
    instr_addr <= pc;

    u_rvc : entity work.rvc_expander
        port map(ci => instr_data(15 downto 0), instr => exp_instr);

    f_is_c <= '0' when instr_data(1 downto 0) = "11" else '1';
    f_instr <= exp_instr when f_is_c = '1' else instr_data;
    f_raw <= x"0000" & instr_data(15 downto 0) when f_is_c = '1' else instr_data;

    -- ================================================================
    -- ID: register read with WB bypass, hazard detection
    -- ================================================================
    process(all)
        variable op : std_logic_vector(6 downto 0);
        variable rs1, rs2, rs3, lrd : regidx;
        variable fma, f1, f2 : std_logic;
        variable a, b, c : word;
        variable stall : std_logic;
    begin
        op := ifid.instr(6 downto 0);
        rs1 := ifid.instr(19 downto 15);
        rs2 := ifid.instr(24 downto 20);
        rs3 := ifid.instr(31 downto 27);
        fma := '0';
        if op(6 downto 4) = "100" and op(1 downto 0) = "11" then
            fma := '1';
        end if;
        f1 := fma;
        f2 := fma;
        if op = "1010011" then
            f2 := '1';
            if ifid.instr(31 downto 28) /= "1101" and ifid.instr(31 downto 28) /= "1111" then
                f1 := '1';
            end if;
        end if;
        if op = "0100111" then
            f2 := '1';
        end if;

        if f1 = '1' then
            a := fregs(to_integer(unsigned(rs1)));
        else
            a := regs(to_integer(unsigned(rs1)));
        end if;
        if f2 = '1' then
            b := fregs(to_integer(unsigned(rs2)));
        else
            b := regs(to_integer(unsigned(rs2)));
        end if;
        c := fregs(to_integer(unsigned(rs3)));

        if hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs1, f1) then
            a := memwb.data;
        end if;
        if hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs2, f2) then
            b := memwb.data;
        end if;
        if hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs3, '1') then
            c := memwb.data;
        end if;

        stall := '0';
        lrd := idex.instr(11 downto 7);
        if ifid.valid = '1' then
            if idex.valid = '1' and (idex.instr(6 downto 0) = "0000011" or idex.instr(6 downto 0) = "0000111") then
                if lrd = rs1 or lrd = rs2 or lrd = rs3 then
                    stall := '1';
                end if;
            end if;
            -- serialize SYSTEM instructions: drain the pipeline first
            if op = "1110011" and (idex.valid = '1' or exmem.valid = '1' or memwb.valid = '1') then
                stall := '1';
            end if;
        end if;

        id_a <= a;
        id_b <= b;
        id_c <= c;
        id_rs1_fp <= f1;
        id_rs2_fp <= f2;
        id_stall <= stall;
    end process;

    -- ================================================================
    -- EX: forwarding
    -- ================================================================
    process(all)
        variable rs1, rs2, rs3 : regidx;
    begin
        rs1 := idex.instr(19 downto 15);
        rs2 := idex.instr(24 downto 20);
        rs3 := idex.instr(31 downto 27);

        if hits(exmem.wr_int, exmem.wr_fp, exmem.rd, rs1, idex.rs1_fp) then
            op_a <= exmem.result;
        elsif hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs1, idex.rs1_fp) then
            op_a <= memwb.data;
        else
            op_a <= idex.a;
        end if;

        if hits(exmem.wr_int, exmem.wr_fp, exmem.rd, rs2, idex.rs2_fp) then
            op_b <= exmem.result;
        elsif hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs2, idex.rs2_fp) then
            op_b <= memwb.data;
        else
            op_b <= idex.b;
        end if;

        if hits(exmem.wr_int, exmem.wr_fp, exmem.rd, rs3, '1') then
            op_c <= exmem.result;
        elsif hits(memwb.wr_int, memwb.wr_fp, memwb.rd, rs3, '1') then
            op_c <= memwb.data;
        else
            op_c <= idex.c;
        end if;
    end process;

    -- ================================================================
    -- EX: decode and execute
    -- ================================================================
    process(all)
        variable ins : word;
        variable op, f7 : std_logic_vector(6 downto 0);
        variable f3, rm : std_logic_vector(2 downto 0);
        variable rs1f, rs2f, rdf : regidx;
        variable imm_i, imm_s, imm_b, imm_u, imm_j : word;
        variable a, b, c, res, addr, target, tval, src2 : word;
        variable ill, wi, wf, ld, st, redir, trap, mret, cwe : std_logic;
        variable cause : integer range 0 to 15;
        variable flags : std_logic_vector(4 downto 0);
        variable sh : integer range 0 to 31;
        variable ma, mb : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable taken : boolean;
        variable csr_a : std_logic_vector(11 downto 0);
        variable csr_old, csr_src, csr_new : word;
        variable csr_ok, csr_wr, rm_ok, is_div, is_fpu : boolean;
        variable ua, ub : fp_t;
        variable cvt : std_logic_vector(36 downto 0);
    begin
        ins := idex.instr;
        op := ins(6 downto 0);
        f7 := ins(31 downto 25);
        f3 := ins(14 downto 12);
        rs1f := ins(19 downto 15);
        rs2f := ins(24 downto 20);
        rdf := ins(11 downto 7);
        a := op_a;
        b := op_b;
        c := op_c;
        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(std_logic_vector'(ins(31 downto 25) & ins(11 downto 7))), 32));
        imm_b := std_logic_vector(resize(signed(std_logic_vector'(
                     ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0')), 32));
        imm_u := ins(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(std_logic_vector'(
                     ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0')), 32));

        res := (others => '0');
        addr := (others => '0');
        target := (others => '0');
        tval := (others => '0');
        ill := '0';
        wi := '0';
        wf := '0';
        ld := '0';
        st := '0';
        redir := '0';
        trap := '0';
        mret := '0';
        cwe := '0';
        cause := 0;
        flags := "00000";
        is_div := false;
        is_fpu := false;
        csr_old := (others => '0');
        csr_new := (others => '0');

        if f3 = "111" then
            rm := frm;
        else
            rm := f3;
        end if;
        rm_ok := rm = "000" or rm = "001" or rm = "010" or rm = "011" or rm = "100";

        fpu_kind <= "00";
        fpu_a <= a;
        fpu_b <= b;
        fpu_c <= c;
        fpu_noadd <= '0';
        fpu_uns <= ins(20);
        fpu_rm <= rm;

        case op is
            when "0110111" =>
                res := imm_u;
                wi := '1';
            when "0010111" =>
                res := std_logic_vector(unsigned(idex.pc) + unsigned(imm_u));
                wi := '1';
            when "1101111" | "1100111" =>
                wi := '1';
                redir := '1';
                if idex.is_c = '1' then
                    res := std_logic_vector(unsigned(idex.pc) + 2);
                else
                    res := std_logic_vector(unsigned(idex.pc) + 4);
                end if;
                if op = "1101111" then
                    target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_j));
                else
                    target := std_logic_vector(unsigned(a) + unsigned(imm_i));
                    target(0) := '0';
                    if f3 /= "000" then
                        ill := '1';
                    end if;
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
                    when others => ill := '1';
                end case;
                if taken then
                    redir := '1';
                end if;
                target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_b));
            when "0000011" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_i));
                ld := '1';
                wi := '1';
                if f3 = "011" or f3 = "110" or f3 = "111" then
                    ill := '1';
                end if;
            when "0100011" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
                st := '1';
                if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                    ill := '1';
                end if;
            when "0010011" =>
                wi := '1';
                src2 := imm_i;
                sh := to_integer(unsigned(rs2f));
                case f3 is
                    when "000" => res := std_logic_vector(unsigned(a) + unsigned(src2));
                    when "010" => res := b2w(signed(a) < signed(src2));
                    when "011" => res := b2w(unsigned(a) < unsigned(src2));
                    when "100" => res := a xor src2;
                    when "110" => res := a or src2;
                    when "111" => res := a and src2;
                    when "001" =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_left(unsigned(a), sh));
                            when "0100100" => res := a; res(sh) := '0';
                            when "0110100" => res := a; res(sh) := not a(sh);
                            when "0010100" => res := a; res(sh) := '1';
                            when "0110000" =>
                                case rs2f is
                                    when "00000" => res := count_lz(a);
                                    when "00001" => res := count_tz(a);
                                    when "00010" => res := popcount(a);
                                    when "00100" => res := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                                    when "00101" => res := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                                    when others => ill := '1';
                                end case;
                            when others => ill := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_right(unsigned(a), sh));
                            when "0100000" => res := std_logic_vector(shift_right(signed(a), sh));
                            when "0110000" => res := std_logic_vector(rotate_right(unsigned(a), sh));
                            when "0100100" => res := b2w(a(sh) = '1');
                            when "0010100" =>
                                if rs2f = "00111" then
                                    for i in 0 to 3 loop
                                        if a(8*i+7 downto 8*i) /= x"00" then
                                            res(8*i+7 downto 8*i) := x"FF";
                                        end if;
                                    end loop;
                                else
                                    ill := '1';
                                end if;
                            when "0110100" =>
                                if rs2f = "11000" then
                                    res := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                                else
                                    ill := '1';
                                end if;
                            when others => ill := '1';
                        end case;
                end case;
            when "0110011" =>
                wi := '1';
                sh := to_integer(unsigned(b(4 downto 0)));
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => res := std_logic_vector(unsigned(a) + unsigned(b));
                            when "001" => res := std_logic_vector(shift_left(unsigned(a), sh));
                            when "010" => res := b2w(signed(a) < signed(b));
                            when "011" => res := b2w(unsigned(a) < unsigned(b));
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
                            when "100" => res := a xnor b;
                            when others => ill := '1';
                        end case;
                    when "0000001" =>
                        if f3(2) = '0' then
                            ma := signed('0' & a);
                            mb := signed('0' & b);
                            if f3 = "001" or f3 = "010" then
                                ma(32) := a(31);
                            end if;
                            if f3 = "001" then
                                mb(32) := b(31);
                            end if;
                            prod := ma * mb;
                            if f3 = "000" then
                                res := std_logic_vector(prod(31 downto 0));
                            else
                                res := std_logic_vector(prod(63 downto 32));
                            end if;
                        else
                            is_div := true;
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
                            when others => ill := '1';
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100" => if signed(a) < signed(b) then res := a; else res := b; end if;
                            when "101" => if unsigned(a) < unsigned(b) then res := a; else res := b; end if;
                            when "110" => if signed(a) < signed(b) then res := b; else res := a; end if;
                            when "111" => if unsigned(a) < unsigned(b) then res := b; else res := a; end if;
                            when others => ill := '1';
                        end case;
                    when "0000100" =>
                        if f3 = "100" and rs2f = "00000" then
                            res := x"0000" & a(15 downto 0);
                        else
                            ill := '1';
                        end if;
                    when "0110000" =>
                        case f3 is
                            when "001" => res := std_logic_vector(rotate_left(unsigned(a), sh));
                            when "101" => res := std_logic_vector(rotate_right(unsigned(a), sh));
                            when others => ill := '1';
                        end case;
                    when "0000111" =>
                        case f3 is
                            when "101" => if b = x"00000000" then res := x"00000000"; else res := a; end if;
                            when "111" => if b /= x"00000000" then res := x"00000000"; else res := a; end if;
                            when others => ill := '1';
                        end case;
                    when "0100100" =>
                        case f3 is
                            when "001" => res := a; res(sh) := '0';
                            when "101" => res := b2w(a(sh) = '1');
                            when others => ill := '1';
                        end case;
                    when "0110100" =>
                        if f3 = "001" then
                            res := a;
                            res(sh) := not a(sh);
                        else
                            ill := '1';
                        end if;
                    when "0010100" =>
                        if f3 = "001" then
                            res := a;
                            res(sh) := '1';
                        else
                            ill := '1';
                        end if;
                    when others => ill := '1';
                end case;
            when "0001111" =>
                if f3 /= "000" then
                    ill := '1';
                end if;
            when "0000111" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_i));
                ld := '1';
                wf := '1';
                if f3 /= "010" or fs = "00" then
                    ill := '1';
                end if;
            when "0100111" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
                st := '1';
                if f3 /= "010" or fs = "00" then
                    ill := '1';
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                wf := '1';
                is_fpu := true;
                res := fpu_res;
                flags := fpu_flags;
                -- op(3 downto 2): 00 fmadd, 01 fmsub, 10 fnmsub, 11 fnmadd
                fpu_a(31) <= a(31) xor op(3);
                fpu_c(31) <= c(31) xor op(2);
                if ins(26 downto 25) /= "00" or not rm_ok or fs = "00" then
                    ill := '1';
                end if;
            when "1010011" =>
                if fs = "00" then
                    ill := '1';
                end if;
                ua := unpack(a);
                ub := unpack(b);
                case f7 is
                    when "0000000" | "0000100" =>
                        wf := '1';
                        is_fpu := true;
                        res := fpu_res;
                        flags := fpu_flags;
                        fpu_b <= x"3F800000";
                        fpu_c <= (b(31) xor f7(2)) & b(30 downto 0);
                        if not rm_ok then
                            ill := '1';
                        end if;
                    when "0001000" =>
                        wf := '1';
                        is_fpu := true;
                        res := fpu_res;
                        flags := fpu_flags;
                        fpu_noadd <= '1';
                        if not rm_ok then
                            ill := '1';
                        end if;
                    when "0001100" =>
                        wf := '1';
                        is_fpu := true;
                        res := fpu_res;
                        flags := fpu_flags;
                        fpu_kind <= "01";
                        if not rm_ok then
                            ill := '1';
                        end if;
                    when "0101100" =>
                        wf := '1';
                        is_fpu := true;
                        res := fpu_res;
                        flags := fpu_flags;
                        fpu_kind <= "10";
                        if not rm_ok or rs2f /= "00000" then
                            ill := '1';
                        end if;
                    when "1101000" =>
                        wf := '1';
                        is_fpu := true;
                        res := fpu_res;
                        flags := fpu_flags;
                        fpu_kind <= "11";
                        if not rm_ok or rs2f(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                    when "0010000" =>
                        wf := '1';
                        res := a;
                        case f3 is
                            when "000" => res(31) := b(31);
                            when "001" => res(31) := not b(31);
                            when "010" => res(31) := a(31) xor b(31);
                            when others => ill := '1';
                        end case;
                    when "0010100" =>
                        wf := '1';
                        if ua.nan and ub.nan then
                            res := QNAN;
                        elsif ua.nan then
                            res := b;
                        elsif ub.nan then
                            res := a;
                        elsif f_less(a, b) = (f3(0) = '0') then
                            res := a;
                        else
                            res := b;
                        end if;
                        if ua.snan or ub.snan then
                            flags := "10000";
                        end if;
                        if f3 /= "000" and f3 /= "001" then
                            ill := '1';
                        end if;
                    when "1010000" =>
                        wi := '1';
                        if ua.nan or ub.nan then
                            if f3 /= "010" or ua.snan or ub.snan then
                                flags := "10000";
                            end if;
                        else
                            taken := a = b or (ua.zero and ub.zero);
                            case f3 is
                                when "010" => res := b2w(taken);
                                when "001" => res := b2w(not taken and f_less(a, b));
                                when others => res := b2w(taken or f_less(a, b));
                            end case;
                        end if;
                        if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                            ill := '1';
                        end if;
                    when "1100000" =>
                        wi := '1';
                        cvt := fp_to_int(a, ins(20), rm);
                        res := cvt(31 downto 0);
                        flags := cvt(36 downto 32);
                        if not rm_ok or rs2f(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                    when "1110000" =>
                        wi := '1';
                        if f3 = "000" then
                            res := a;
                        else
                            res := fclass(a);
                        end if;
                        if rs2f /= "00000" or (f3 /= "000" and f3 /= "001") then
                            ill := '1';
                        end if;
                    when "1111000" =>
                        wf := '1';
                        res := a;
                        if rs2f /= "00000" or f3 /= "000" then
                            ill := '1';
                        end if;
                    when others => ill := '1';
                end case;
            when "1110011" =>
                if f3 = "000" then
                    if ins = x"00000073" then
                        trap := '1';
                        cause := 11;
                    elsif ins = x"00100073" then
                        trap := '1';
                        cause := 3;
                        tval := idex.pc;
                    elsif ins = x"30200073" then
                        mret := '1';
                        redir := '1';
                        target := mepc;
                    else
                        ill := '1';
                    end if;
                elsif f3 = "100" then
                    ill := '1';
                else
                    wi := '1';
                    csr_a := ins(31 downto 20);
                    csr_ok := true;
                    case csr_a is
                        when x"001" => csr_old(4 downto 0) := fflags;
                        when x"002" => csr_old(2 downto 0) := frm;
                        when x"003" => csr_old(7 downto 0) := frm & fflags;
                        when x"300" =>
                            csr_old(14 downto 13) := fs;
                            csr_old(12 downto 11) := "11";
                            csr_old(7) := mpie;
                            csr_old(3) := mie;
                        when x"301" => csr_old := x"40001124";
                        when x"305" => csr_old := mtvec;
                        when x"340" => csr_old := mscratch;
                        when x"341" => csr_old := mepc;
                        when x"342" => csr_old := mcause;
                        when x"343" => csr_old := mtval;
                        when x"B00" | x"C00" => csr_old := std_logic_vector(mcycle(31 downto 0));
                        when x"B80" | x"C80" => csr_old := std_logic_vector(mcycle(63 downto 32));
                        when x"B02" | x"C02" => csr_old := std_logic_vector(minstret(31 downto 0));
                        when x"B82" | x"C82" => csr_old := std_logic_vector(minstret(63 downto 32));
                        when x"304" | x"310" | x"344" | x"F11" | x"F12" | x"F13" | x"F14" | x"F15" =>
                            csr_old := (others => '0');
                        when others => csr_ok := false;
                    end case;
                    if f3(2) = '1' then
                        csr_src := x"000000" & "000" & rs1f;
                    else
                        csr_src := a;
                    end if;
                    case f3(1 downto 0) is
                        when "01" => csr_new := csr_src;
                        when "10" => csr_new := csr_old or csr_src;
                        when others => csr_new := csr_old and not csr_src;
                    end case;
                    csr_wr := f3(1 downto 0) = "01" or rs1f /= "00000";
                    res := csr_old;
                    if not csr_ok then
                        ill := '1';
                    elsif csr_wr and csr_a(11 downto 10) = "11" then
                        ill := '1';
                    elsif (csr_a = x"001" or csr_a = x"002" or csr_a = x"003") and fs = "00" then
                        ill := '1';
                    elsif csr_wr then
                        cwe := '1';
                    end if;
                end if;
            when others => ill := '1';
        end case;

        -- exceptions, by priority
        if ill = '1' then
            trap := '1';
            cause := 2;
            tval := idex.raw;
            is_div := false;
            is_fpu := false;
        elsif ld = '1' or st = '1' then
            if (f3(1 downto 0) = "01" and addr(0) = '1') or
               (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00") then
                trap := '1';
                if st = '1' then
                    cause := 6;
                else
                    cause := 4;
                end if;
                tval := addr;
            end if;
        end if;

        if trap = '1' or idex.valid = '0' then
            wi := '0';
            wf := '0';
            ld := '0';
            st := '0';
            redir := '0';
            mret := '0';
            cwe := '0';
            flags := "00000";
        end if;
        if idex.valid = '0' then
            trap := '0';
            is_div := false;
            is_fpu := false;
        end if;
        if trap = '1' then
            redir := '1';
            target := mtvec(31 downto 2) & "00";
        end if;

        ex_result <= res;
        ex_addr <= addr;
        ex_target <= target;
        ex_tval <= tval;
        ex_cause <= cause;
        ex_wr_int <= wi;
        ex_wr_fp <= wf;
        ex_load <= ld;
        ex_store <= st;
        ex_redirect <= redir;
        ex_trap <= trap;
        ex_mret <= mret;
        ex_csr_we <= cwe;
        ex_csr_wdata <= csr_new;
        ex_flags <= flags;
        if is_div then
            div_start <= '1';
        else
            div_start <= '0';
        end if;
        if is_fpu then
            fpu_start <= '1';
        else
            fpu_start <= '0';
        end if;
        div_signed <= not f3(0);
    end process;

    u_div : entity work.int_divider
        port map(clk => clk, rst => rst, start => div_start, is_signed => div_signed,
                 a => op_a, b => op_b, done => div_done, quotient => div_q, remainder => div_r);

    u_fpu : entity work.fpu_unit
        port map(clk => clk, rst => rst, start => fpu_start, kind => fpu_kind,
                 a => fpu_a, b => fpu_b, c => fpu_c, no_add => fpu_noadd, int_uns => fpu_uns,
                 rm => fpu_rm, done => fpu_done, result => fpu_res, flags => fpu_flags);

    ex_stall <= (div_start and not div_done) or (fpu_start and not fpu_done);
    flush <= ex_redirect and not ex_stall;

    -- ================================================================
    -- MEM
    -- ================================================================
    data_addr <= exmem.addr;
    data_write <= exmem.store and exmem.valid and not rst;
    data_width <= exmem.f3(1 downto 0);
    data_write_data <= exmem.sdata;

    process(all)
        variable v : word;
    begin
        case exmem.addr(1 downto 0) is
            when "01" => v := x"00" & data_read_data(31 downto 8);
            when "10" => v := x"0000" & data_read_data(31 downto 16);
            when "11" => v := x"000000" & data_read_data(31 downto 24);
            when others => v := data_read_data;
        end case;
        case exmem.f3 is
            when "000" => load_data <= std_logic_vector(resize(signed(v(7 downto 0)), 32));
            when "001" => load_data <= std_logic_vector(resize(signed(v(15 downto 0)), 32));
            when "100" => load_data <= x"000000" & v(7 downto 0);
            when "101" => load_data <= x"0000" & v(15 downto 0);
            when others => load_data <= v;
        end case;
    end process;

    -- ================================================================
    -- Sequential: PC, pipeline registers, register files
    -- ================================================================
    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid <= IFID_NOP;
            idex <= IDEX_NOP;
            exmem <= EXMEM_NOP;
            memwb <= MEMWB_NOP;
            regs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            -- PC and IF/ID
            if flush = '1' then
                pc <= ex_target;
                ifid <= IFID_NOP;
            elsif ex_stall = '0' and id_stall = '0' then
                if f_is_c = '1' then
                    pc <= std_logic_vector(unsigned(pc) + 2);
                else
                    pc <= std_logic_vector(unsigned(pc) + 4);
                end if;
                ifid <= ('1', pc, f_instr, f_raw, f_is_c);
            end if;

            -- ID/EX
            if flush = '1' then
                idex <= IDEX_NOP;
            elsif ex_stall = '1' then
                -- keep forwarded operands while the producers leave the pipeline
                idex.a <= op_a;
                idex.b <= op_b;
                idex.c <= op_c;
            elsif id_stall = '1' or ifid.valid = '0' then
                idex <= IDEX_NOP;
            else
                idex <= ('1', ifid.pc, ifid.instr, ifid.raw, ifid.is_c,
                         id_a, id_b, id_c, id_rs1_fp, id_rs2_fp);
            end if;

            -- EX/MEM
            if idex.valid = '0' or ex_stall = '1' or ex_trap = '1' then
                exmem <= EXMEM_NOP;
            else
                exmem.valid <= '1';
                exmem.wr_int <= ex_wr_int;
                exmem.wr_fp <= ex_wr_fp;
                exmem.rd <= idex.instr(11 downto 7);
                exmem.result <= ex_result;
                exmem.load <= ex_load;
                exmem.store <= ex_store;
                if ex_load = '1' or ex_store = '1' then
                    exmem.f3 <= idex.instr(14 downto 12);
                else
                    exmem.f3 <= "010";
                end if;
                exmem.addr <= ex_addr;
                exmem.sdata <= op_b;
            end if;

            -- MEM/WB
            memwb.valid <= exmem.valid;
            memwb.wr_int <= exmem.wr_int;
            memwb.wr_fp <= exmem.wr_fp;
            memwb.rd <= exmem.rd;
            if exmem.load = '1' then
                memwb.data <= load_data;
            else
                memwb.data <= exmem.result;
            end if;

            -- WB
            if memwb.wr_int = '1' and memwb.rd /= "00000" then
                regs(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
            if memwb.wr_fp = '1' then
                fregs(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
        end if;
    end process;

    -- ================================================================
    -- CSRs and traps (committed in EX)
    -- ================================================================
    process(clk, rst)
        variable csr_a : std_logic_vector(11 downto 0);
    begin
        if rst = '1' then
            mie <= '0';
            mpie <= '0';
            fs <= "01";
            fflags <= "00000";
            frm <= "000";
            mtvec <= (others => '0');
            mscratch <= (others => '0');
            mepc <= (others => '0');
            mcause <= (others => '0');
            mtval <= (others => '0');
            mcycle <= (others => '0');
            minstret <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            if idex.valid = '1' and ex_stall = '0' then
                if ex_trap = '1' then
                    mepc <= idex.pc(31 downto 1) & '0';
                    mcause <= std_logic_vector(to_unsigned(ex_cause, 32));
                    mtval <= ex_tval;
                    mpie <= mie;
                    mie <= '0';
                else
                    minstret <= minstret + 1;
                    if ex_mret = '1' then
                        mie <= mpie;
                        mpie <= '1';
                    end if;
                    if ex_wr_fp = '1' and fs /= "00" then
                        fs <= "11";
                    end if;
                    if (ex_flags and not fflags) /= "00000" then
                        fflags <= fflags or ex_flags;
                        fs <= "11";
                    end if;
                    if ex_csr_we = '1' then
                        csr_a := idex.instr(31 downto 20);
                        case csr_a is
                            when x"001" =>
                                fflags <= ex_csr_wdata(4 downto 0);
                                fs <= "11";
                            when x"002" =>
                                frm <= ex_csr_wdata(2 downto 0);
                                fs <= "11";
                            when x"003" =>
                                frm <= ex_csr_wdata(7 downto 5);
                                fflags <= ex_csr_wdata(4 downto 0);
                                fs <= "11";
                            when x"300" =>
                                fs <= ex_csr_wdata(14 downto 13);
                                mpie <= ex_csr_wdata(7);
                                mie <= ex_csr_wdata(3);
                            when x"305" => mtvec <= ex_csr_wdata;
                            when x"340" => mscratch <= ex_csr_wdata;
                            when x"341" => mepc <= ex_csr_wdata(31 downto 1) & '0';
                            when x"342" => mcause <= ex_csr_wdata;
                            when x"343" => mtval <= ex_csr_wdata;
                            when x"B00" => mcycle <= mcycle(63 downto 32) & unsigned(ex_csr_wdata);
                            when x"B80" => mcycle <= unsigned(ex_csr_wdata) & mcycle(31 downto 0);
                            when x"B02" => minstret <= minstret(63 downto 32) & unsigned(ex_csr_wdata);
                            when x"B82" => minstret <= unsigned(ex_csr_wdata) & minstret(31 downto 0);
                            when others => null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;
end rtl;
