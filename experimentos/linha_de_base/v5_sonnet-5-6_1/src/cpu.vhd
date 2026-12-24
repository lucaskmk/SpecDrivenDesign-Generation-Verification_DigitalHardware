-- RV32IMFCB_Zicond_Zicsr five-stage pipeline (IF / ID / EX / MEM / WB).
-- All architectural state outside the register files is committed in EX:
-- nothing older than EX can be cancelled, so CSRs, flags and traps are precise.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package fpu_pkg is
    constant FOP_ADD    : std_logic_vector(3 downto 0) := "0000";
    constant FOP_SUB    : std_logic_vector(3 downto 0) := "0001";
    constant FOP_MUL    : std_logic_vector(3 downto 0) := "0010";
    constant FOP_MADD   : std_logic_vector(3 downto 0) := "0011";
    constant FOP_MSUB   : std_logic_vector(3 downto 0) := "0100";
    constant FOP_NMSUB  : std_logic_vector(3 downto 0) := "0101";
    constant FOP_NMADD  : std_logic_vector(3 downto 0) := "0110";
    constant FOP_DIV    : std_logic_vector(3 downto 0) := "0111";
    constant FOP_SQRT   : std_logic_vector(3 downto 0) := "1000";
    constant FOP_CVT_W  : std_logic_vector(3 downto 0) := "1001";
    constant FOP_CVT_WU : std_logic_vector(3 downto 0) := "1010";
    constant FOP_CVT_SW : std_logic_vector(3 downto 0) := "1011";
    constant FOP_CVT_SU : std_logic_vector(3 downto 0) := "1100";
end package;

-- ---------------------------------------------------------------------------
-- Compressed instruction expander (Zca + Zcf)
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_expander is
    port(
        ci    : in  std_logic_vector(15 downto 0);
        instr : out std_logic_vector(31 downto 0)
    );
end rvc_expander;

architecture rtl of rvc_expander is
    subtype reg_t is std_logic_vector(4 downto 0);
    subtype f3_t is std_logic_vector(2 downto 0);
    subtype opc_t is std_logic_vector(6 downto 0);
    subtype word_t is std_logic_vector(31 downto 0);

    function enc_i(imm : std_logic_vector(11 downto 0); rs1 : reg_t; f3 : f3_t;
                   rd : reg_t; opc : opc_t) return word_t is
    begin
        return imm & rs1 & f3 & rd & opc;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0); rs2 : reg_t; rs1 : reg_t;
                   opc : opc_t) return word_t is
    begin
        return imm(11 downto 5) & rs2 & rs1 & "010" & imm(4 downto 0) & opc;
    end function;

    function enc_r(f7 : std_logic_vector(6 downto 0); rs2 : reg_t; rs1 : reg_t;
                   f3 : f3_t; rd : reg_t) return word_t is
    begin
        return f7 & rs2 & rs1 & f3 & rd & "0110011";
    end function;
begin
    process(all)
        variable r : word_t;
        variable rd, rs2, rdp, rs1p : reg_t;
        variable imm6 : std_logic_vector(5 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable imm10 : std_logic_vector(9 downto 0);
        variable imm9 : std_logic_vector(8 downto 0);
        variable j12 : std_logic_vector(11 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
        variable b13 : std_logic_vector(12 downto 0);
        variable sext12 : std_logic_vector(11 downto 0);
        variable f3 : f3_t;
    begin
        r := (others => '0');
        f3 := ci(15 downto 13);
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        imm6 := ci(12) & ci(6 downto 2);
        sext12 := std_logic_vector(resize(signed(imm6), 12));
        j12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        j21 := std_logic_vector(resize(signed(j12), 21));
        imm9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13 := std_logic_vector(resize(signed(imm9), 13));
        imm10 := (others => '0');
        imm12 := (others => '0');

        case ci(1 downto 0) is
            when "00" =>
                imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                case f3 is
                    when "000" =>
                        imm10 := ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        if unsigned(imm10) /= 0 then
                            r := enc_i("00" & imm10, "00010", "000", rdp, "0010011");
                        end if;
                    when "010" => r := enc_i(imm12, rs1p, "010", rdp, "0000011");
                    when "011" => r := enc_i(imm12, rs1p, "010", rdp, "0000111");
                    when "110" => r := enc_s(imm12, rdp, rs1p, "0100011");
                    when "111" => r := enc_s(imm12, rdp, rs1p, "0100111");
                    when others => null;
                end case;
            when "01" =>
                case f3 is
                    when "000" => r := enc_i(sext12, rd, "000", rd, "0010011");
                    when "001" | "101" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12)
                             & "0000" & (not ci(15)) & "1101111";
                    when "010" => r := enc_i(sext12, "00000", "000", rd, "0010011");
                    when "011" =>
                        if rd = "00010" then
                            imm10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                            if unsigned(imm10) /= 0 then
                                r := enc_i(std_logic_vector(resize(signed(imm10), 12)),
                                           "00010", "000", "00010", "0010011");
                            end if;
                        elsif unsigned(imm6) /= 0 then
                            r := std_logic_vector(resize(signed(imm6), 20)) & rd & "0110111";
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    r := enc_i("0000000" & rs2, rs1p, "101", rs1p, "0010011");
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    r := enc_i("0100000" & rs2, rs1p, "101", rs1p, "0010011");
                                end if;
                            when "10" => r := enc_i(sext12, rs1p, "111", rs1p, "0010011");
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => r := enc_r("0100000", rdp, rs1p, "000", rs1p);
                                        when "01" => r := enc_r("0000000", rdp, rs1p, "100", rs1p);
                                        when "10" => r := enc_r("0000000", rdp, rs1p, "110", rs1p);
                                        when others => r := enc_r("0000000", rdp, rs1p, "111", rs1p);
                                    end case;
                                end if;
                        end case;
                    when "110" | "111" =>
                        r := b13(12) & b13(10 downto 5) & "00000" & rs1p & "00" & ci(13)
                             & b13(4 downto 1) & b13(11) & "1100011";
                    when others => null;
                end case;
            when "10" =>
                case f3 is
                    when "000" =>
                        if ci(12) = '0' then
                            r := enc_i("0000000" & rs2, rd, "001", rd, "0010011");
                        end if;
                    when "010" | "011" =>
                        imm12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        if f3 = "011" then
                            r := enc_i(imm12, "00010", "010", rd, "0000111");
                        elsif rd /= "00000" then
                            r := enc_i(imm12, "00010", "010", rd, "0000011");
                        end if;
                    when "100" =>
                        if rs2 = "00000" then
                            if rd /= "00000" then
                                r := enc_i(x"000", rd, "000", "0000" & ci(12), "1100111");
                            elsif ci(12) = '1' then
                                r := x"00100073";
                            end if;
                        elsif ci(12) = '0' then
                            r := enc_r("0000000", rs2, "00000", "000", rd);
                        else
                            r := enc_r("0000000", rs2, rd, "000", rd);
                        end if;
                    when "110" | "111" =>
                        imm12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        if f3 = "110" then
                            r := enc_s(imm12, rs2, "00010", "0100011");
                        else
                            r := enc_s(imm12, rs2, "00010", "0100111");
                        end if;
                    when others => null;
                end case;
            when others => null;
        end case;
        instr <= r;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Iterative restoring integer divider
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity div_unit is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  std_logic_vector(1 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end div_unit;

architecture rtl of div_unit is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state : state_t := S_IDLE;
    signal quo, remd, dvs : unsigned(31 downto 0) := (others => '0');
    signal neg_q, neg_r, want_rem : std_logic := '0';
    signal count : integer range 0 to 31 := 0;
begin
    process(clk, rst)
        variable t : unsigned(32 downto 0);
        variable sa, sb : std_logic;
    begin
        if rst = '1' then
            state <= S_IDLE;
            quo <= (others => '0');
            remd <= (others => '0');
            dvs <= (others => '0');
            neg_q <= '0';
            neg_r <= '0';
            want_rem <= '0';
            count <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        sa := a(31) and not op(0);
                        sb := b(31) and not op(0);
                        if sa = '1' then
                            quo <= 0 - unsigned(a);
                        else
                            quo <= unsigned(a);
                        end if;
                        if sb = '1' then
                            dvs <= 0 - unsigned(b);
                        else
                            dvs <= unsigned(b);
                        end if;
                        if unsigned(b) = 0 then
                            neg_q <= '0';
                        else
                            neg_q <= sa xor sb;
                        end if;
                        neg_r <= sa;
                        want_rem <= op(1);
                        remd <= (others => '0');
                        count <= 31;
                        state <= S_RUN;
                    end if;
                when S_RUN =>
                    t := remd & quo(31);
                    if t >= ('0' & dvs) then
                        t := t - ('0' & dvs);
                        quo <= quo(30 downto 0) & '1';
                    else
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    remd <= t(31 downto 0);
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

    process(all)
    begin
        if want_rem = '1' then
            if neg_r = '1' then
                result <= std_logic_vector(0 - remd);
            else
                result <= std_logic_vector(remd);
            end if;
        else
            if neg_q = '1' then
                result <= std_logic_vector(0 - quo);
            else
                result <= std_logic_vector(quo);
            end if;
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Multicycle binary32 unit: add/mul/fma, div, sqrt and conversions
-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fpu_pkg.all;

entity fpu_unit is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  std_logic_vector(3 downto 0);
        rm     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_unit;

architecture rtl of fpu_unit is
    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant F_NV : std_logic_vector(4 downto 0) := "10000";
    constant F_DZ : std_logic_vector(4 downto 0) := "01000";
    constant F_NX : std_logic_vector(4 downto 0) := "00001";

    type state_t is (S_IDLE, S_PREP, S_ALIGN, S_DIV, S_SQRT, S_ROUND, S_DONE);
    signal state : state_t := S_IDLE;

    signal ra, rb, rc : std_logic_vector(31 downto 0) := (others => '0');
    signal rop : std_logic_vector(3 downto 0) := (others => '0');
    signal rrm : std_logic_vector(2 downto 0) := (others => '0');
    signal res : std_logic_vector(31 downto 0) := (others => '0');
    signal fl : std_logic_vector(4 downto 0) := (others => '0');

    signal mp, mc : unsigned(75 downto 0) := (others => '0');
    signal ep, ec : integer range -4096 to 4095 := 0;
    signal sp, sc : std_logic := '0';

    signal mres : unsigned(75 downto 0) := (others => '0');
    signal eres : integer range -4096 to 4095 := 0;
    signal sres : std_logic := '0';

    signal drem, ddiv : unsigned(24 downto 0) := (others => '0');
    signal quo : unsigned(26 downto 0) := (others => '0');
    signal rad : unsigned(53 downto 0) := (others => '0');
    signal srem : unsigned(29 downto 0) := (others => '0');
    signal count : integer range 0 to 31 := 0;

    function lzc(v : unsigned) return natural is
        constant L : natural := v'length;
        variable u : unsigned(L - 1 downto 0);
        variable n : natural range 0 to L;
    begin
        u := v;
        n := L;
        for i in 0 to L - 1 loop
            if u(i) = '1' then
                n := L - 1 - i;
            end if;
        end loop;
        return n;
    end function;

    function is_nan(x : std_logic_vector(31 downto 0)) return boolean is
    begin
        return x(30 downto 23) = x"FF" and unsigned(x(22 downto 0)) /= 0;
    end function;

    function is_snan(x : std_logic_vector(31 downto 0)) return boolean is
    begin
        return is_nan(x) and x(22) = '0';
    end function;

    function is_inf(x : std_logic_vector(31 downto 0)) return boolean is
    begin
        return x(30 downto 23) = x"FF" and unsigned(x(22 downto 0)) = 0;
    end function;

    function is_zero(x : std_logic_vector(31 downto 0)) return boolean is
    begin
        return unsigned(x(30 downto 0)) = 0;
    end function;

    -- Significand with hidden bit, not normalized.
    function raw_mant(x : std_logic_vector(31 downto 0)) return unsigned is
        variable m : unsigned(23 downto 0);
    begin
        m := '0' & unsigned(x(22 downto 0));
        if x(30 downto 23) /= x"00" then
            m(23) := '1';
        end if;
        return m;
    end function;

    function raw_exp(x : std_logic_vector(31 downto 0)) return integer is
    begin
        if x(30 downto 23) = x"00" then
            return 1;
        end if;
        return to_integer(unsigned(x(30 downto 23)));
    end function;

    function norm_mant(x : std_logic_vector(31 downto 0)) return unsigned is
        variable m : unsigned(23 downto 0);
    begin
        m := raw_mant(x);
        return shift_left(m, lzc(m));
    end function;

    function norm_exp(x : std_logic_vector(31 downto 0)) return integer is
    begin
        return raw_exp(x) - lzc(raw_mant(x));
    end function;

    function inf_of(s : std_logic) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := x"7F800000";
        r(31) := s;
        return r;
    end function;

    function zero_of(s : std_logic) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := (others => '0');
        r(31) := s;
        return r;
    end function;
begin
    done <= '1' when state = S_DONE else '0';
    result <= res;
    flags <= fl;

    process(clk, rst)
        variable va, vb, vc : std_logic_vector(31 downto 0);
        variable s_p, s_c, sg : std_logic;
        variable pinf, pzero : boolean;
        variable prod : unsigned(47 downto 0);
        variable big, small, shifted, sum : unsigned(75 downto 0);
        variable d, x, s, p, k, be, base : integer range -8192 to 8191;
        variable ext, sh : unsigned(77 downto 0);
        variable kept : unsigned(23 downto 0);
        variable g, r, st, lost, inc, inc2, tiny, nx, to_inf : std_logic;
        variable total : unsigned(32 downto 0);
        variable t25 : unsigned(24 downto 0);
        variable q27 : unsigned(26 downto 0);
        variable t30, trial : unsigned(29 downto 0);
        variable mag : unsigned(31 downto 0);
        variable imag : unsigned(32 downto 0);
        variable m26 : unsigned(25 downto 0);
        variable big_val, is_signed : boolean;
    begin
        if rst = '1' then
            state <= S_IDLE;
            ra <= (others => '0');
            rb <= (others => '0');
            rc <= (others => '0');
            rop <= (others => '0');
            rrm <= (others => '0');
            res <= (others => '0');
            fl <= (others => '0');
            count <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        ra <= a;
                        rb <= b;
                        rc <= c;
                        rop <= op;
                        rrm <= rm;
                        state <= S_PREP;
                    end if;

                when S_PREP =>
                    fl <= (others => '0');
                    state <= S_DONE;
                    if rop = FOP_DIV then
                        sg := ra(31) xor rb(31);
                        if is_nan(ra) or is_nan(rb) then
                            res <= QNAN;
                            if is_snan(ra) or is_snan(rb) then
                                fl <= F_NV;
                            end if;
                        elsif (is_inf(ra) and is_inf(rb)) or (is_zero(ra) and is_zero(rb)) then
                            res <= QNAN;
                            fl <= F_NV;
                        elsif is_inf(ra) then
                            res <= inf_of(sg);
                        elsif is_inf(rb) or is_zero(ra) then
                            res <= zero_of(sg);
                        elsif is_zero(rb) then
                            res <= inf_of(sg);
                            fl <= F_DZ;
                        else
                            drem <= '0' & norm_mant(ra);
                            ddiv <= '0' & norm_mant(rb);
                            quo <= (others => '0');
                            eres <= norm_exp(ra) - norm_exp(rb) - 27;
                            sres <= sg;
                            count <= 26;
                            state <= S_DIV;
                        end if;
                    elsif rop = FOP_SQRT then
                        if is_nan(ra) then
                            res <= QNAN;
                            if is_snan(ra) then
                                fl <= F_NV;
                            end if;
                        elsif is_zero(ra) then
                            res <= ra;
                        elsif ra(31) = '1' then
                            res <= QNAN;
                            fl <= F_NV;
                        elsif is_inf(ra) then
                            res <= ra;
                        else
                            x := norm_exp(ra) - 150;
                            if (x mod 2) = 1 then
                                s := 29;
                            else
                                s := 28;
                            end if;
                            rad <= shift_left(resize(norm_mant(ra), 54), s);
                            eres <= (x - s) / 2 - 1;
                            sres <= '0';
                            srem <= (others => '0');
                            quo <= (others => '0');
                            count <= 26;
                            state <= S_SQRT;
                        end if;
                    elsif rop = FOP_CVT_SW or rop = FOP_CVT_SU then
                        sg := '0';
                        mag := unsigned(ra);
                        if rop = FOP_CVT_SW and ra(31) = '1' then
                            sg := '1';
                            mag := 0 - unsigned(ra);
                        end if;
                        if mag = 0 then
                            res <= (others => '0');
                        else
                            mres <= resize(mag, 76);
                            eres <= 0;
                            sres <= sg;
                            state <= S_ROUND;
                        end if;
                    elsif rop = FOP_CVT_W or rop = FOP_CVT_WU then
                        is_signed := rop = FOP_CVT_W;
                        sg := ra(31);
                        if is_nan(ra) then
                            sg := '0';
                        end if;
                        x := raw_exp(ra) - 150;
                        big_val := is_nan(ra) or is_inf(ra) or x > 8;
                        g := '0';
                        st := '0';
                        imag := (others => '0');
                        if not big_val then
                            if x >= 0 then
                                imag := shift_left(resize(raw_mant(ra), 33), x);
                            else
                                d := -x;
                                if d > 26 then
                                    d := 26;
                                end if;
                                m26 := raw_mant(ra) & "00";
                                if shift_left(shift_right(m26, d), d) /= m26 then
                                    st := '1';
                                end if;
                                m26 := shift_right(m26, d);
                                imag := resize(m26(25 downto 2), 33);
                                g := m26(1);
                                st := st or m26(0);
                            end if;
                        end if;
                        case rrm is
                            when "000" => inc := g and (st or imag(0));
                            when "010" => inc := sg and (g or st);
                            when "011" => inc := (not sg) and (g or st);
                            when "100" => inc := g;
                            when others => inc := '0';
                        end case;
                        if inc = '1' then
                            imag := imag + 1;
                        end if;
                        if is_signed then
                            if sg = '0' and (big_val or imag > x"7FFFFFFF") then
                                res <= x"7FFFFFFF";
                                fl <= F_NV;
                            elsif sg = '1' and (big_val or imag > x"80000000") then
                                res <= x"80000000";
                                fl <= F_NV;
                            else
                                if sg = '1' then
                                    res <= std_logic_vector(0 - imag(31 downto 0));
                                else
                                    res <= std_logic_vector(imag(31 downto 0));
                                end if;
                                if (g or st) = '1' then
                                    fl <= F_NX;
                                end if;
                            end if;
                        else
                            if sg = '0' and (big_val or imag(32) = '1') then
                                res <= x"FFFFFFFF";
                                fl <= F_NV;
                            elsif sg = '1' and (big_val or imag /= 0) then
                                res <= x"00000000";
                                fl <= F_NV;
                            else
                                res <= std_logic_vector(imag(31 downto 0));
                                if (g or st) = '1' then
                                    fl <= F_NX;
                                end if;
                            end if;
                        end if;
                    else
                        -- Every add/mul/fma is computed as (va * vb) + vc.
                        va := ra;
                        vb := rb;
                        vc := rc;
                        if rop = FOP_ADD or rop = FOP_SUB then
                            vb := x"3F800000";
                            vc := rb;
                        end if;
                        s_p := va(31) xor vb(31);
                        if rop = FOP_NMSUB or rop = FOP_NMADD then
                            s_p := not s_p;
                        end if;
                        if rop = FOP_MUL then
                            vc := zero_of(s_p);
                        end if;
                        s_c := vc(31);
                        if rop = FOP_SUB or rop = FOP_MSUB or rop = FOP_NMADD then
                            s_c := not s_c;
                        end if;
                        pinf := is_inf(va) or is_inf(vb);
                        pzero := is_zero(va) or is_zero(vb);

                        if is_nan(va) or is_nan(vb) or is_nan(vc) or (pinf and pzero) then
                            res <= QNAN;
                            if is_snan(va) or is_snan(vb) or is_snan(vc) or (pinf and pzero) then
                                fl <= F_NV;
                            end if;
                        elsif pinf and is_inf(vc) and s_p /= s_c then
                            res <= QNAN;
                            fl <= F_NV;
                        elsif pinf then
                            res <= inf_of(s_p);
                        elsif is_inf(vc) then
                            res <= inf_of(s_c);
                        else
                            prod := norm_mant(va) * norm_mant(vb);
                            if pzero then
                                mp <= (others => '0');
                                ep <= -1000;
                            else
                                mp <= shift_left(resize(prod, 76), 25);
                                ep <= norm_exp(va) + norm_exp(vb) - 325;
                            end if;
                            if is_zero(vc) then
                                mc <= (others => '0');
                                ec <= -1000;
                            else
                                mc <= shift_left(resize(norm_mant(vc), 76), 49);
                                ec <= norm_exp(vc) - 199;
                            end if;
                            sp <= s_p;
                            sc <= s_c;
                            state <= S_ALIGN;
                        end if;
                    end if;

                when S_ALIGN =>
                    if ep >= ec then
                        big := mp;
                        small := mc;
                        d := ep - ec;
                        eres <= ep;
                        s_p := sp;
                        s_c := sc;
                    else
                        big := mc;
                        small := mp;
                        d := ec - ep;
                        eres <= ec;
                        s_p := sc;
                        s_c := sp;
                    end if;
                    if d > 76 then
                        d := 76;
                    end if;
                    shifted := shift_right(small, d);
                    if shift_left(shifted, d) /= small then
                        shifted(0) := '1';
                    end if;
                    if s_p = s_c then
                        sum := big + shifted;
                        sg := s_p;
                    elsif big >= shifted then
                        sum := big - shifted;
                        sg := s_p;
                    else
                        sum := shifted - big;
                        sg := s_c;
                    end if;
                    mres <= sum;
                    sres <= sg;
                    if sum = 0 then
                        if sp = sc then
                            res <= zero_of(sp);
                        elsif rrm = "010" then
                            res <= zero_of('1');
                        else
                            res <= zero_of('0');
                        end if;
                        state <= S_DONE;
                    else
                        state <= S_ROUND;
                    end if;

                when S_DIV =>
                    t25 := drem;
                    if t25 >= ddiv then
                        t25 := t25 - ddiv;
                        q27 := quo(25 downto 0) & '1';
                    else
                        q27 := quo(25 downto 0) & '0';
                    end if;
                    quo <= q27;
                    drem <= t25(23 downto 0) & '0';
                    if count = 0 then
                        if t25 /= 0 then
                            mres <= resize(q27 & '1', 76);
                        else
                            mres <= resize(q27 & '0', 76);
                        end if;
                        state <= S_ROUND;
                    else
                        count <= count - 1;
                    end if;

                when S_SQRT =>
                    t30 := srem(27 downto 0) & rad(53 downto 52);
                    trial := '0' & quo & "01";
                    if t30 >= trial then
                        t30 := t30 - trial;
                        q27 := quo(25 downto 0) & '1';
                    else
                        q27 := quo(25 downto 0) & '0';
                    end if;
                    quo <= q27;
                    srem <= t30;
                    rad <= rad(51 downto 0) & "00";
                    if count = 0 then
                        if t30 /= 0 then
                            mres <= resize(q27 & '1', 76);
                        else
                            mres <= resize(q27 & '0', 76);
                        end if;
                        state <= S_ROUND;
                    else
                        count <= count - 1;
                    end if;

                when S_ROUND =>
                    p := 75 - lzc(mres);
                    k := p - 23;
                    if k < -149 - eres then
                        k := -149 - eres;
                    end if;
                    ext := mres & "00";
                    lost := '0';
                    if k <= 0 then
                        sh := shift_left(ext, -k);
                    else
                        if k > 78 then
                            k := 78;
                        end if;
                        sh := shift_right(ext, k);
                        if shift_left(sh, k) /= ext then
                            lost := '1';
                        end if;
                    end if;
                    kept := sh(25 downto 2);
                    g := sh(1);
                    r := sh(0);
                    st := r or lost;
                    case rrm is
                        when "000" => inc := g and (st or kept(0)); inc2 := r;
                        when "010" => inc := sres and (g or st); inc2 := sres and st;
                        when "011" => inc := (not sres) and (g or st); inc2 := (not sres) and st;
                        when "100" => inc := g; inc2 := r;
                        when others => inc := '0'; inc2 := '0';
                    end case;
                    nx := g or st;
                    be := p + eres + 127;
                    base := 0;
                    if be >= 1 then
                        base := be - 1;
                    end if;
                    tiny := '0';
                    if be <= 0 then
                        tiny := '1';
                        if be = 0 and kept(22 downto 0) = "11111111111111111111111" and g = '1' and inc2 = '1' then
                            tiny := '0';
                        end if;
                    end if;
                    total := shift_left(resize(to_unsigned(base, 10), 33), 23) + resize(kept, 33);
                    if inc = '1' then
                        total := total + 1;
                    end if;
                    if total >= x"7F800000" then
                        case rrm is
                            when "001" => to_inf := '0';
                            when "010" => to_inf := sres;
                            when "011" => to_inf := not sres;
                            when others => to_inf := '1';
                        end case;
                        if to_inf = '1' then
                            res <= inf_of(sres);
                        else
                            res <= sres & "1111111011111111111111111111111";
                        end if;
                        fl <= "00101";
                    else
                        res <= sres & std_logic_vector(total(30 downto 0));
                        fl <= "000" & (tiny and nx) & nx;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- CPU top level
-- ---------------------------------------------------------------------------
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
    subtype word_t is std_logic_vector(31 downto 0);
    type reg_array is array (0 to 31) of word_t;
    constant ZERO : word_t := (others => '0');
    constant NOP : word_t := x"00000013";

    signal regs : reg_array := (others => (others => '0'));
    signal fregs : reg_array := (others => (others => '0'));

    -- IF
    signal pc : unsigned(31 downto 0) := (others => '0');
    signal expanded, fetch_ins, fetch_raw : word_t;
    signal fetch_c : std_logic;

    -- IF/ID
    signal ifid_valid, ifid_c : std_logic := '0';
    signal ifid_pc : unsigned(31 downto 0) := (others => '0');
    signal ifid_ins, ifid_raw : word_t := NOP;

    -- ID
    signal id_x1, id_x2, id_f1, id_f2, id_f3 : word_t;
    signal load_stall : std_logic;

    -- ID/EX
    signal idex_valid, idex_c : std_logic := '0';
    signal idex_pc : unsigned(31 downto 0) := (others => '0');
    signal idex_ins, idex_raw : word_t := NOP;
    signal idex_x1, idex_x2, idex_f1, idex_f2, idex_f3 : word_t := (others => '0');

    -- EX
    signal fx1, fx2, ff1, ff2, ff3 : word_t;
    signal ex_result, ex_addr, ex_wdata, ex_target, ex_tval, ex_csr_new : word_t;
    signal ex_wx, ex_wf, ex_load, ex_store, ex_redirect, ex_trap, ex_mret, ex_csr_we : std_logic;
    signal ex_use_div, ex_use_fpu, ex_stall : std_logic;
    signal ex_cause : natural range 0 to 15;
    signal ex_flags : std_logic_vector(4 downto 0);
    signal ex_fop : std_logic_vector(3 downto 0);
    signal ex_rm : std_logic_vector(2 downto 0);
    signal fpu_a : word_t;

    signal div_start, div_done, fpu_start, fpu_done : std_logic;
    signal div_result, fpu_result : word_t;
    signal fpu_flags : std_logic_vector(4 downto 0);

    -- EX/MEM
    signal exmem_wx, exmem_wf, exmem_load, exmem_store : std_logic := '0';
    signal exmem_rd : std_logic_vector(4 downto 0) := (others => '0');
    signal exmem_f3 : std_logic_vector(2 downto 0) := (others => '0');
    signal exmem_result, exmem_addr, exmem_wdata : word_t := (others => '0');
    signal mem_value : word_t;

    -- MEM/WB
    signal memwb_wx, memwb_wf : std_logic := '0';
    signal memwb_rd : std_logic_vector(4 downto 0) := (others => '0');
    signal memwb_data : word_t := (others => '0');

    -- CSRs
    signal st_mie, st_mpie : std_logic := '0';
    signal st_fs : std_logic_vector(1 downto 0) := "01";
    signal csr_fflags : std_logic_vector(4 downto 0) := (others => '0');
    signal csr_frm : std_logic_vector(2 downto 0) := (others => '0');
    signal mtvec, mscratch, mepc, mcause, mtval : word_t := (others => '0');
    signal mcycle, minstret : unsigned(63 downto 0) := (others => '0');

    function count_lz(v : word_t) return natural is
        variable n : natural range 0 to 32;
    begin
        n := 32;
        for i in 0 to 31 loop
            if v(i) = '1' then
                n := 31 - i;
            end if;
        end loop;
        return n;
    end function;

    function count_tz(v : word_t) return natural is
        variable n : natural range 0 to 32;
    begin
        n := 32;
        for i in 31 downto 0 loop
            if v(i) = '1' then
                n := i;
            end if;
        end loop;
        return n;
    end function;

    function count_ones(v : word_t) return natural is
        variable n : natural range 0 to 32;
    begin
        n := 0;
        for i in 0 to 31 loop
            if v(i) = '1' then
                n := n + 1;
            end if;
        end loop;
        return n;
    end function;

    function bool_word(c : boolean) return word_t is
        variable r : word_t;
    begin
        r := (others => '0');
        if c then
            r(0) := '1';
        end if;
        return r;
    end function;

    function f_is_nan(x : word_t) return boolean is
    begin
        return x(30 downto 23) = x"FF" and unsigned(x(22 downto 0)) /= 0;
    end function;

    -- Total order for non-NaN values, with -0.0 below +0.0.
    function f_before(a, b : word_t) return boolean is
    begin
        if a(31) /= b(31) then
            return a(31) = '1';
        elsif a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        end if;
        return unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
    end function;

    function f_class(x : word_t) return word_t is
        variable r : word_t;
        variable n : natural range 0 to 9;
    begin
        r := (others => '0');
        if x(30 downto 23) = x"FF" then
            if unsigned(x(22 downto 0)) /= 0 then
                if x(22) = '1' then
                    n := 9;
                else
                    n := 8;
                end if;
            elsif x(31) = '1' then
                n := 0;
            else
                n := 7;
            end if;
        elsif x(30 downto 23) = x"00" then
            if unsigned(x(22 downto 0)) = 0 then
                if x(31) = '1' then
                    n := 3;
                else
                    n := 4;
                end if;
            elsif x(31) = '1' then
                n := 2;
            else
                n := 5;
            end if;
        elsif x(31) = '1' then
            n := 1;
        else
            n := 6;
        end if;
        r(n) := '1';
        return r;
    end function;
begin
    -- ------------------------------------------------------------------ IF
    instr_addr <= std_logic_vector(pc);

    u_rvc : entity work.rvc_expander
        port map(ci => instr_data(15 downto 0), instr => expanded);

    fetch_c <= '0' when instr_data(1 downto 0) = "11" else '1';
    fetch_ins <= expanded when fetch_c = '1' else instr_data;
    fetch_raw <= (x"0000" & instr_data(15 downto 0)) when fetch_c = '1' else instr_data;

    -- ------------------------------------------------------------------ ID
    process(all)
        variable r1, r2, r3 : std_logic_vector(4 downto 0);
    begin
        r1 := ifid_ins(19 downto 15);
        r2 := ifid_ins(24 downto 20);
        r3 := ifid_ins(31 downto 27);

        if r1 = "00000" then
            id_x1 <= ZERO;
        elsif memwb_wx = '1' and memwb_rd = r1 then
            id_x1 <= memwb_data;
        else
            id_x1 <= regs(to_integer(unsigned(r1)));
        end if;
        if r2 = "00000" then
            id_x2 <= ZERO;
        elsif memwb_wx = '1' and memwb_rd = r2 then
            id_x2 <= memwb_data;
        else
            id_x2 <= regs(to_integer(unsigned(r2)));
        end if;

        if memwb_wf = '1' and memwb_rd = r1 then
            id_f1 <= memwb_data;
        else
            id_f1 <= fregs(to_integer(unsigned(r1)));
        end if;
        if memwb_wf = '1' and memwb_rd = r2 then
            id_f2 <= memwb_data;
        else
            id_f2 <= fregs(to_integer(unsigned(r2)));
        end if;
        if memwb_wf = '1' and memwb_rd = r3 then
            id_f3 <= memwb_data;
        else
            id_f3 <= fregs(to_integer(unsigned(r3)));
        end if;

        -- Conservative load-use interlock on any matching register field.
        load_stall <= '0';
        if idex_valid = '1' and ifid_valid = '1'
           and (idex_ins(6 downto 0) = "0000011" or idex_ins(6 downto 0) = "0000111") then
            if idex_ins(11 downto 7) = r1 or idex_ins(11 downto 7) = r2 or idex_ins(11 downto 7) = r3 then
                load_stall <= '1';
            end if;
        end if;
    end process;

    -- ------------------------------------------------------------------ EX
    process(all)
    begin
        fx1 <= idex_x1;
        fx2 <= idex_x2;
        ff1 <= idex_f1;
        ff2 <= idex_f2;
        ff3 <= idex_f3;

        if exmem_wx = '1' and exmem_rd = idex_ins(19 downto 15) then
            fx1 <= exmem_result;
        elsif memwb_wx = '1' and memwb_rd = idex_ins(19 downto 15) then
            fx1 <= memwb_data;
        end if;
        if exmem_wx = '1' and exmem_rd = idex_ins(24 downto 20) then
            fx2 <= exmem_result;
        elsif memwb_wx = '1' and memwb_rd = idex_ins(24 downto 20) then
            fx2 <= memwb_data;
        end if;
        if exmem_wf = '1' and exmem_rd = idex_ins(19 downto 15) then
            ff1 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = idex_ins(19 downto 15) then
            ff1 <= memwb_data;
        end if;
        if exmem_wf = '1' and exmem_rd = idex_ins(24 downto 20) then
            ff2 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = idex_ins(24 downto 20) then
            ff2 <= memwb_data;
        end if;
        if exmem_wf = '1' and exmem_rd = idex_ins(31 downto 27) then
            ff3 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = idex_ins(31 downto 27) then
            ff3 <= memwb_data;
        end if;
    end process;

    process(all)
        variable ins, a, b, res, imm_i, imm_s, imm_b, imm_u, imm_j, target, addr : word_t;
        variable csr_old, csr_src, csr_new, mask : word_t;
        variable b12 : std_logic_vector(11 downto 0);
        variable b13 : std_logic_vector(12 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
        variable opc, f7 : std_logic_vector(6 downto 0);
        variable f3, rm : std_logic_vector(2 downto 0);
        variable rs2f : std_logic_vector(4 downto 0);
        variable flags : std_logic_vector(4 downto 0);
        variable fop : std_logic_vector(3 downto 0);
        variable a33, b33 : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable link, pcv : unsigned(31 downto 0);
        variable shamt : natural range 0 to 31;
        variable illegal, wx, wf, ld, stv, jump, take, mret, csr_we : std_logic;
        variable use_div, use_fpu, fp_on, rm_ok, ecall, ebreak, misal, csr_ok : boolean;
    begin
        ins := idex_ins;
        opc := ins(6 downto 0);
        f3 := ins(14 downto 12);
        f7 := ins(31 downto 25);
        rs2f := ins(24 downto 20);
        a := fx1;
        b := fx2;
        pcv := idex_pc;
        if idex_c = '1' then
            link := pcv + 2;
        else
            link := pcv + 4;
        end if;

        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        b12 := ins(31 downto 25) & ins(11 downto 7);
        imm_s := std_logic_vector(resize(signed(b12), 32));
        b13 := ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0';
        imm_b := std_logic_vector(resize(signed(b13), 32));
        imm_u := ins(31 downto 12) & x"000";
        j21 := ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0';
        imm_j := std_logic_vector(resize(signed(j21), 32));

        res := ZERO;
        target := ZERO;
        addr := std_logic_vector(unsigned(a) + unsigned(imm_i));
        illegal := '0';
        wx := '0';
        wf := '0';
        ld := '0';
        stv := '0';
        jump := '0';
        mret := '0';
        csr_we := '0';
        csr_old := ZERO;
        csr_new := ZERO;
        flags := "00000";
        fop := FOP_ADD;
        use_div := false;
        use_fpu := false;
        ecall := false;
        ebreak := false;
        fp_on := st_fs /= "00";

        rm := f3;
        if f3 = "111" then
            rm := csr_frm;
        end if;
        rm_ok := rm = "000" or rm = "001" or rm = "010" or rm = "011" or rm = "100";

        case opc is
            when "0110111" =>
                res := imm_u;
                wx := '1';

            when "0010111" =>
                res := std_logic_vector(pcv + unsigned(imm_u));
                wx := '1';

            when "1101111" =>
                res := std_logic_vector(link);
                wx := '1';
                jump := '1';
                target := std_logic_vector(pcv + unsigned(imm_j));

            when "1100111" =>
                if f3 = "000" then
                    res := std_logic_vector(link);
                    wx := '1';
                    jump := '1';
                    target := addr(31 downto 1) & '0';
                else
                    illegal := '1';
                end if;

            when "1100011" =>
                take := '0';
                case f3 is
                    when "000" => if a = b then take := '1'; end if;
                    when "001" => if a /= b then take := '1'; end if;
                    when "100" => if signed(a) < signed(b) then take := '1'; end if;
                    when "101" => if signed(a) >= signed(b) then take := '1'; end if;
                    when "110" => if unsigned(a) < unsigned(b) then take := '1'; end if;
                    when "111" => if unsigned(a) >= unsigned(b) then take := '1'; end if;
                    when others => illegal := '1';
                end case;
                jump := take;
                target := std_logic_vector(pcv + unsigned(imm_b));

            when "0000011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101" then
                    ld := '1';
                    wx := '1';
                else
                    illegal := '1';
                end if;

            when "0100011" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    stv := '1';
                else
                    illegal := '1';
                end if;

            when "0000111" =>
                if f3 = "010" and fp_on then
                    ld := '1';
                    wf := '1';
                else
                    illegal := '1';
                end if;

            when "0100111" =>
                addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
                if f3 = "010" and fp_on then
                    stv := '1';
                else
                    illegal := '1';
                end if;

            when "0010011" =>
                wx := '1';
                shamt := to_integer(unsigned(rs2f));
                mask := std_logic_vector(shift_left(to_unsigned(1, 32), shamt));
                case f3 is
                    when "000" => res := addr;
                    when "010" => res := bool_word(signed(a) < signed(imm_i));
                    when "011" => res := bool_word(unsigned(a) < unsigned(imm_i));
                    when "100" => res := a xor imm_i;
                    when "110" => res := a or imm_i;
                    when "111" => res := a and imm_i;
                    when "001" =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_left(unsigned(a), shamt));
                            when "0100100" => res := a and not mask;
                            when "0110100" => res := a xor mask;
                            when "0010100" => res := a or mask;
                            when "0110000" =>
                                case rs2f is
                                    when "00000" => res := std_logic_vector(to_unsigned(count_lz(a), 32));
                                    when "00001" => res := std_logic_vector(to_unsigned(count_tz(a), 32));
                                    when "00010" => res := std_logic_vector(to_unsigned(count_ones(a), 32));
                                    when "00100" => res := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                                    when "00101" => res := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                                    when others => illegal := '1';
                                end case;
                            when others => illegal := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => res := std_logic_vector(shift_right(unsigned(a), shamt));
                            when "0100000" => res := std_logic_vector(shift_right(signed(a), shamt));
                            when "0110000" => res := std_logic_vector(rotate_right(unsigned(a), shamt));
                            when "0100100" => res := bool_word(a(shamt) = '1');
                            when "0010100" =>
                                if rs2f = "00111" then
                                    for i in 0 to 3 loop
                                        if a(8 * i + 7 downto 8 * i) /= x"00" then
                                            res(8 * i + 7 downto 8 * i) := x"FF";
                                        end if;
                                    end loop;
                                else
                                    illegal := '1';
                                end if;
                            when "0110100" =>
                                if rs2f = "11000" then
                                    res := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                                else
                                    illegal := '1';
                                end if;
                            when others => illegal := '1';
                        end case;
                end case;

            when "0110011" =>
                wx := '1';
                shamt := to_integer(unsigned(b(4 downto 0)));
                mask := std_logic_vector(shift_left(to_unsigned(1, 32), shamt));
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => res := std_logic_vector(unsigned(a) + unsigned(b));
                            when "001" => res := std_logic_vector(shift_left(unsigned(a), shamt));
                            when "010" => res := bool_word(signed(a) < signed(b));
                            when "011" => res := bool_word(unsigned(a) < unsigned(b));
                            when "100" => res := a xor b;
                            when "101" => res := std_logic_vector(shift_right(unsigned(a), shamt));
                            when "110" => res := a or b;
                            when others => res := a and b;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000" => res := std_logic_vector(unsigned(a) - unsigned(b));
                            when "101" => res := std_logic_vector(shift_right(signed(a), shamt));
                            when "111" => res := a and not b;
                            when "110" => res := a or not b;
                            when "100" => res := a xnor b;
                            when others => illegal := '1';
                        end case;
                    when "0000001" =>
                        if f3(2) = '1' then
                            use_div := true;
                            res := div_result;
                        else
                            a33 := signed(std_logic_vector'('0' & a));
                            b33 := signed(std_logic_vector'('0' & b));
                            if f3 /= "011" then
                                a33(32) := a(31);
                            end if;
                            if f3 = "001" then
                                b33(32) := b(31);
                            end if;
                            prod := a33 * b33;
                            if f3 = "000" then
                                res := std_logic_vector(prod(31 downto 0));
                            else
                                res := std_logic_vector(prod(63 downto 32));
                            end if;
                        end if;
                    when "0000101" =>
                        case f3 is
                            when "100" => if signed(a) < signed(b) then res := a; else res := b; end if;
                            when "101" => if unsigned(a) < unsigned(b) then res := a; else res := b; end if;
                            when "110" => if signed(a) > signed(b) then res := a; else res := b; end if;
                            when "111" => if unsigned(a) > unsigned(b) then res := a; else res := b; end if;
                            when others => illegal := '1';
                        end case;
                    when "0000100" =>
                        if f3 = "100" and rs2f = "00000" then
                            res := x"0000" & a(15 downto 0);
                        else
                            illegal := '1';
                        end if;
                    when "0000111" =>
                        case f3 is
                            when "101" => if b /= ZERO then res := a; end if;
                            when "111" => if b = ZERO then res := a; end if;
                            when others => illegal := '1';
                        end case;
                    when "0010000" =>
                        case f3 is
                            when "010" => res := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                            when "100" => res := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                            when "110" => res := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                            when others => illegal := '1';
                        end case;
                    when "0110000" =>
                        case f3 is
                            when "001" => res := std_logic_vector(rotate_left(unsigned(a), shamt));
                            when "101" => res := std_logic_vector(rotate_right(unsigned(a), shamt));
                            when others => illegal := '1';
                        end case;
                    when "0100100" =>
                        case f3 is
                            when "001" => res := a and not mask;
                            when "101" => res := bool_word(a(shamt) = '1');
                            when others => illegal := '1';
                        end case;
                    when "0110100" =>
                        if f3 = "001" then res := a xor mask; else illegal := '1'; end if;
                    when "0010100" =>
                        if f3 = "001" then res := a or mask; else illegal := '1'; end if;
                    when others => illegal := '1';
                end case;

            when "0001111" =>
                if f3 /= "000" then
                    illegal := '1';
                end if;

            when "1110011" =>
                if f3 = "000" then
                    if ins = x"00000073" then
                        ecall := true;
                    elsif ins = x"00100073" then
                        ebreak := true;
                    elsif ins = x"30200073" then
                        mret := '1';
                    else
                        illegal := '1';
                    end if;
                elsif f3 = "100" then
                    illegal := '1';
                else
                    wx := '1';
                    csr_ok := true;
                    case ins(31 downto 20) is
                        when x"001" => csr_old(4 downto 0) := csr_fflags; csr_ok := fp_on;
                        when x"002" => csr_old(2 downto 0) := csr_frm; csr_ok := fp_on;
                        when x"003" => csr_old(7 downto 0) := csr_frm & csr_fflags; csr_ok := fp_on;
                        when x"300" =>
                            csr_old(3) := st_mie;
                            csr_old(7) := st_mpie;
                            csr_old(12 downto 11) := "11";
                            csr_old(14 downto 13) := st_fs;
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
                        when x"F14" => csr_old := ZERO;
                        when others => csr_ok := false;
                    end case;
                    if f3(2) = '1' then
                        csr_src := std_logic_vector(resize(unsigned(ins(19 downto 15)), 32));
                    else
                        csr_src := a;
                    end if;
                    case f3(1 downto 0) is
                        when "01" => csr_new := csr_src; csr_we := '1';
                        when "10" => csr_new := csr_old or csr_src;
                        when others => csr_new := csr_old and not csr_src;
                    end case;
                    if ins(19 downto 15) /= "00000" then
                        csr_we := '1';
                    end if;
                    if not csr_ok or (csr_we = '1' and ins(31 downto 30) = "11") then
                        illegal := '1';
                    end if;
                    res := csr_old;
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>
                if fp_on and rm_ok and ins(26 downto 25) = "00" then
                    use_fpu := true;
                    wf := '1';
                    case opc(3 downto 2) is
                        when "00" => fop := FOP_MADD;
                        when "01" => fop := FOP_MSUB;
                        when "10" => fop := FOP_NMSUB;
                        when others => fop := FOP_NMADD;
                    end case;
                    res := fpu_result;
                    flags := fpu_flags;
                else
                    illegal := '1';
                end if;

            when "1010011" =>
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        case f7(3 downto 2) is
                            when "00" => fop := FOP_ADD;
                            when "01" => fop := FOP_SUB;
                            when "10" => fop := FOP_MUL;
                            when others => fop := FOP_DIV;
                        end case;
                        use_fpu := true;
                        wf := '1';
                        if not rm_ok then illegal := '1'; end if;
                    when "0101100" =>
                        fop := FOP_SQRT;
                        use_fpu := true;
                        wf := '1';
                        if not rm_ok or rs2f /= "00000" then illegal := '1'; end if;
                    when "1100000" =>
                        if rs2f(0) = '0' then fop := FOP_CVT_W; else fop := FOP_CVT_WU; end if;
                        use_fpu := true;
                        wx := '1';
                        if not rm_ok or rs2f(4 downto 1) /= "0000" then illegal := '1'; end if;
                    when "1101000" =>
                        if rs2f(0) = '0' then fop := FOP_CVT_SW; else fop := FOP_CVT_SU; end if;
                        use_fpu := true;
                        wf := '1';
                        if not rm_ok or rs2f(4 downto 1) /= "0000" then illegal := '1'; end if;
                    when "0010000" =>
                        wf := '1';
                        res := ff1;
                        case f3 is
                            when "000" => res(31) := ff2(31);
                            when "001" => res(31) := not ff2(31);
                            when "010" => res(31) := ff1(31) xor ff2(31);
                            when others => illegal := '1';
                        end case;
                    when "0010100" =>
                        wf := '1';
                        if f3 /= "000" and f3 /= "001" then
                            illegal := '1';
                        end if;
                        if f_is_nan(ff1) and f_is_nan(ff2) then
                            res := x"7FC00000";
                        elsif f_is_nan(ff1) then
                            res := ff2;
                        elsif f_is_nan(ff2) then
                            res := ff1;
                        elsif f_before(ff1, ff2) = (f3(0) = '0') then
                            res := ff1;
                        else
                            res := ff2;
                        end if;
                        if (f_is_nan(ff1) and ff1(22) = '0') or (f_is_nan(ff2) and ff2(22) = '0') then
                            flags := "10000";
                        end if;
                    when "1010000" =>
                        wx := '1';
                        if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                            illegal := '1';
                        end if;
                        if f_is_nan(ff1) or f_is_nan(ff2) then
                            if f3 /= "010" or (f_is_nan(ff1) and ff1(22) = '0')
                               or (f_is_nan(ff2) and ff2(22) = '0') then
                                flags := "10000";
                            end if;
                        elsif ff1 = ff2 or (unsigned(ff1(30 downto 0)) = 0 and unsigned(ff2(30 downto 0)) = 0) then
                            res := bool_word(f3 /= "001");
                        else
                            res := bool_word(f3 /= "010" and f_before(ff1, ff2));
                        end if;
                    when "1110000" =>
                        wx := '1';
                        if rs2f /= "00000" then
                            illegal := '1';
                        elsif f3 = "000" then
                            res := ff1;
                        elsif f3 = "001" then
                            res := f_class(ff1);
                        else
                            illegal := '1';
                        end if;
                    when "1111000" =>
                        wf := '1';
                        res := a;
                        if rs2f /= "00000" or f3 /= "000" then
                            illegal := '1';
                        end if;
                    when others => illegal := '1';
                end case;
                if not fp_on then
                    illegal := '1';
                end if;
                if use_fpu then
                    res := fpu_result;
                    flags := fpu_flags;
                end if;

            when others => illegal := '1';
        end case;

        misal := (ld = '1' or stv = '1')
                 and ((f3(1 downto 0) = "01" and addr(0) = '1')
                      or (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00"));

        ex_trap <= '0';
        ex_cause <= 0;
        ex_tval <= ZERO;
        if illegal = '1' then
            ex_trap <= '1';
            ex_cause <= 2;
            ex_tval <= idex_raw;
            use_div := false;
            use_fpu := false;
        elsif ecall then
            ex_trap <= '1';
            ex_cause <= 11;
        elsif ebreak then
            ex_trap <= '1';
            ex_cause <= 3;
            ex_tval <= std_logic_vector(pcv);
        elsif misal then
            ex_trap <= '1';
            ex_tval <= addr;
            if ld = '1' then
                ex_cause <= 4;
            else
                ex_cause <= 6;
            end if;
        end if;

        if ins(11 downto 7) = "00000" then
            wx := '0';
        end if;

        ex_redirect <= '0';
        ex_target <= target;
        if idex_valid = '1' then
            if illegal = '1' or ecall or ebreak or misal then
                ex_redirect <= '1';
                ex_target <= mtvec(31 downto 2) & "00";
            elsif mret = '1' then
                ex_redirect <= '1';
                ex_target <= mepc;
            elsif jump = '1' then
                ex_redirect <= '1';
            end if;
        end if;

        ex_result <= res;
        ex_addr <= addr;
        if opc = "0100111" then
            ex_wdata <= ff2;
        else
            ex_wdata <= b;
        end if;
        ex_wx <= wx;
        ex_wf <= wf;
        ex_load <= ld;
        ex_store <= stv;
        ex_mret <= mret;
        ex_csr_we <= csr_we;
        ex_csr_new <= csr_new;
        ex_flags <= flags;
        ex_fop <= fop;
        ex_rm <= rm;
        if use_div then ex_use_div <= '1'; else ex_use_div <= '0'; end if;
        if use_fpu then ex_use_fpu <= '1'; else ex_use_fpu <= '0'; end if;
    end process;

    div_start <= idex_valid and ex_use_div;
    fpu_start <= idex_valid and ex_use_fpu;
    ex_stall <= idex_valid and ((ex_use_div and not div_done) or (ex_use_fpu and not fpu_done));
    fpu_a <= fx1 when ex_fop = FOP_CVT_SW or ex_fop = FOP_CVT_SU else ff1;

    u_div : entity work.div_unit
        port map(clk => clk, rst => rst, start => div_start, op => idex_ins(13 downto 12),
                 a => fx1, b => fx2, done => div_done, result => div_result);

    u_fpu : entity work.fpu_unit
        port map(clk => clk, rst => rst, start => fpu_start, op => ex_fop, rm => ex_rm,
                 a => fpu_a, b => ff2, c => ff3, done => fpu_done,
                 result => fpu_result, flags => fpu_flags);

    -- ------------------------------------------------------------------ MEM
    data_addr <= exmem_addr;
    data_write <= exmem_store and not rst;
    data_width <= exmem_f3(1 downto 0);
    data_write_data <= exmem_wdata;

    process(all)
        variable bt : std_logic_vector(7 downto 0);
        variable hw : std_logic_vector(15 downto 0);
    begin
        case exmem_addr(1 downto 0) is
            when "00" => bt := data_read_data(7 downto 0);
            when "01" => bt := data_read_data(15 downto 8);
            when "10" => bt := data_read_data(23 downto 16);
            when others => bt := data_read_data(31 downto 24);
        end case;
        if exmem_addr(1) = '0' then
            hw := data_read_data(15 downto 0);
        else
            hw := data_read_data(31 downto 16);
        end if;
        mem_value <= exmem_result;
        if exmem_load = '1' then
            case exmem_f3 is
                when "000" => mem_value <= std_logic_vector(resize(signed(bt), 32));
                when "001" => mem_value <= std_logic_vector(resize(signed(hw), 32));
                when "100" => mem_value <= x"000000" & bt;
                when "101" => mem_value <= x"0000" & hw;
                when others => mem_value <= data_read_data;
            end case;
        end if;
    end process;

    -- ------------------------------------------------------------------ Pipeline registers
    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid_valid <= '0';
            ifid_c <= '0';
            ifid_pc <= (others => '0');
            ifid_ins <= NOP;
            ifid_raw <= NOP;
            idex_valid <= '0';
            idex_c <= '0';
            idex_pc <= (others => '0');
            idex_ins <= NOP;
            idex_raw <= NOP;
            idex_x1 <= ZERO;
            idex_x2 <= ZERO;
            idex_f1 <= ZERO;
            idex_f2 <= ZERO;
            idex_f3 <= ZERO;
            exmem_wx <= '0';
            exmem_wf <= '0';
            exmem_load <= '0';
            exmem_store <= '0';
            exmem_rd <= (others => '0');
            exmem_f3 <= (others => '0');
            exmem_result <= ZERO;
            exmem_addr <= ZERO;
            exmem_wdata <= ZERO;
            memwb_wx <= '0';
            memwb_wf <= '0';
            memwb_rd <= (others => '0');
            memwb_data <= ZERO;
        elsif rising_edge(clk) then
            if ex_redirect = '1' then
                pc <= unsigned(ex_target);
                ifid_valid <= '0';
                ifid_ins <= NOP;
                idex_valid <= '0';
                idex_ins <= NOP;
            elsif ex_stall = '1' then
                -- Keep forwarded operands while older instructions drain.
                idex_x1 <= fx1;
                idex_x2 <= fx2;
                idex_f1 <= ff1;
                idex_f2 <= ff2;
                idex_f3 <= ff3;
            elsif load_stall = '1' then
                idex_valid <= '0';
                idex_ins <= NOP;
            else
                if fetch_c = '1' then
                    pc <= pc + 2;
                else
                    pc <= pc + 4;
                end if;
                ifid_valid <= '1';
                ifid_c <= fetch_c;
                ifid_pc <= pc;
                ifid_ins <= fetch_ins;
                ifid_raw <= fetch_raw;
                idex_valid <= ifid_valid;
                idex_c <= ifid_c;
                idex_pc <= ifid_pc;
                idex_ins <= ifid_ins;
                idex_raw <= ifid_raw;
                idex_x1 <= id_x1;
                idex_x2 <= id_x2;
                idex_f1 <= id_f1;
                idex_f2 <= id_f2;
                idex_f3 <= id_f3;
            end if;

            if idex_valid = '1' and ex_stall = '0' and ex_trap = '0' then
                exmem_wx <= ex_wx;
                exmem_wf <= ex_wf;
                exmem_load <= ex_load;
                exmem_store <= ex_store;
                exmem_rd <= idex_ins(11 downto 7);
                exmem_f3 <= idex_ins(14 downto 12);
                exmem_result <= ex_result;
                exmem_addr <= ex_addr;
                exmem_wdata <= ex_wdata;
            else
                exmem_wx <= '0';
                exmem_wf <= '0';
                exmem_load <= '0';
                exmem_store <= '0';
            end if;

            memwb_wx <= exmem_wx;
            memwb_wf <= exmem_wf;
            memwb_rd <= exmem_rd;
            memwb_data <= mem_value;
        end if;
    end process;

    -- ------------------------------------------------------------------ WB
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if memwb_wx = '1' and memwb_rd /= "00000" then
                regs(to_integer(unsigned(memwb_rd))) <= memwb_data;
            end if;
            if memwb_wf = '1' then
                fregs(to_integer(unsigned(memwb_rd))) <= memwb_data;
            end if;
        end if;
    end process;

    -- ------------------------------------------------------------------ CSRs
    process(clk, rst)
    begin
        if rst = '1' then
            st_mie <= '0';
            st_mpie <= '0';
            st_fs <= "01";
            csr_fflags <= (others => '0');
            csr_frm <= (others => '0');
            mtvec <= ZERO;
            mscratch <= ZERO;
            mepc <= ZERO;
            mcause <= ZERO;
            mtval <= ZERO;
            mcycle <= (others => '0');
            minstret <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            if idex_valid = '1' and ex_stall = '0' then
                if ex_trap = '1' then
                    mepc <= std_logic_vector(idex_pc(31 downto 1)) & '0';
                    mcause <= std_logic_vector(to_unsigned(ex_cause, 32));
                    mtval <= ex_tval;
                    st_mpie <= st_mie;
                    st_mie <= '0';
                else
                    minstret <= minstret + 1;
                    if ex_mret = '1' then
                        st_mie <= st_mpie;
                        st_mpie <= '1';
                    end if;
                    if st_fs /= "00" and (ex_wf = '1' or ex_flags /= "00000") then
                        st_fs <= "11";
                    end if;
                    csr_fflags <= csr_fflags or ex_flags;
                    if ex_csr_we = '1' then
                        case idex_ins(31 downto 20) is
                            when x"001" =>
                                csr_fflags <= ex_csr_new(4 downto 0);
                                st_fs <= "11";
                            when x"002" =>
                                csr_frm <= ex_csr_new(2 downto 0);
                                st_fs <= "11";
                            when x"003" =>
                                csr_frm <= ex_csr_new(7 downto 5);
                                csr_fflags <= ex_csr_new(4 downto 0);
                                st_fs <= "11";
                            when x"300" =>
                                st_mie <= ex_csr_new(3);
                                st_mpie <= ex_csr_new(7);
                                st_fs <= ex_csr_new(14 downto 13);
                            when x"305" => mtvec <= ex_csr_new;
                            when x"340" => mscratch <= ex_csr_new;
                            when x"341" => mepc <= ex_csr_new(31 downto 1) & '0';
                            when x"342" => mcause <= ex_csr_new;
                            when x"343" => mtval <= ex_csr_new;
                            when x"B00" => mcycle <= mcycle(63 downto 32) & unsigned(ex_csr_new);
                            when x"B80" => mcycle <= unsigned(ex_csr_new) & mcycle(31 downto 0);
                            when x"B02" => minstret <= minstret(63 downto 32) & unsigned(ex_csr_new);
                            when x"B82" => minstret <= unsigned(ex_csr_new) & minstret(31 downto 0);
                            when others => null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;
end rtl;
