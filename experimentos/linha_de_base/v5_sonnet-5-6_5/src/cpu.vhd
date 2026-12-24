-- ============================================================================
-- RVC (Zca + Zcf) decompressor: purely combinational
-- ============================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_decompressor is
    port(
        ci      : in  std_logic_vector(15 downto 0);
        instr   : out std_logic_vector(31 downto 0);
        illegal : out std_logic
    );
end rvc_decompressor;

architecture rtl of rvc_decompressor is
    subtype word_t is std_logic_vector(31 downto 0);
    subtype reg_t is std_logic_vector(4 downto 0);
    subtype f3_t is std_logic_vector(2 downto 0);
    subtype op_t is std_logic_vector(6 downto 0);

    constant OPC_LOAD   : op_t := "0000011";
    constant OPC_LOADFP : op_t := "0000111";
    constant OPC_STORE  : op_t := "0100011";
    constant OPC_STOREFP: op_t := "0100111";
    constant OPC_IMM    : op_t := "0010011";
    constant OPC_REG    : op_t := "0110011";
    constant OPC_LUI    : op_t := "0110111";
    constant OPC_JAL    : op_t := "1101111";
    constant OPC_JALR   : op_t := "1100111";
    constant OPC_BRANCH : op_t := "1100011";

    function enc_i(imm : std_logic_vector(11 downto 0); rs1 : reg_t; f3 : f3_t;
                   rd : reg_t; opc : op_t) return word_t is
    begin
        return imm & rs1 & f3 & rd & opc;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0); rs2 : reg_t; rs1 : reg_t;
                   f3 : f3_t; opc : op_t) return word_t is
    begin
        return imm(11 downto 5) & rs2 & rs1 & f3 & imm(4 downto 0) & opc;
    end function;

    function enc_r(f7 : op_t; rs2 : reg_t; rs1 : reg_t; f3 : f3_t;
                   rd : reg_t) return word_t is
    begin
        return f7 & rs2 & rs1 & f3 & rd & OPC_REG;
    end function;
begin
    process(all)
        variable f3 : f3_t;
        variable rd, rs2, rdp, rs1p : reg_t;
        variable imm6 : std_logic_vector(5 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable jraw : std_logic_vector(11 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
        variable braw : std_logic_vector(8 downto 0);
        variable b13 : std_logic_vector(12 downto 0);
        variable sp10 : std_logic_vector(9 downto 0);
        variable imm20 : std_logic_vector(19 downto 0);
        variable sel2 : std_logic_vector(1 downto 0);
        variable res : word_t;
        variable bad : std_logic;
    begin
        f3 := ci(15 downto 13);
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        imm6 := ci(12) & ci(6 downto 2);
        res := x"00000013";
        bad := '0';

        jraw := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        j21 := std_logic_vector(resize(signed(jraw), 21));
        braw := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13 := std_logic_vector(resize(signed(braw), 13));

        case ci(1 downto 0) is
            when "00" =>
                imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                case f3 is
                    when "000" =>
                        imm12 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        res := enc_i(imm12, "00010", "000", rdp, OPC_IMM);
                        if ci(12 downto 5) = "00000000" then bad := '1'; end if;
                    when "010" => res := enc_i(imm12, rs1p, "010", rdp, OPC_LOAD);
                    when "011" => res := enc_i(imm12, rs1p, "010", rdp, OPC_LOADFP);
                    when "110" => res := enc_s(imm12, rdp, rs1p, "010", OPC_STORE);
                    when "111" => res := enc_s(imm12, rdp, rs1p, "010", OPC_STOREFP);
                    when others => bad := '1';
                end case;

            when "01" =>
                imm12 := std_logic_vector(resize(signed(imm6), 12));
                case f3 is
                    when "000" => res := enc_i(imm12, rd, "000", rd, OPC_IMM);
                    when "001" =>
                        res := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12) & "00001" & OPC_JAL;
                    when "010" => res := enc_i(imm12, "00000", "000", rd, OPC_IMM);
                    when "011" =>
                        if rd = "00010" then
                            sp10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                            imm12 := std_logic_vector(resize(signed(sp10), 12));
                            res := enc_i(imm12, "00010", "000", "00010", OPC_IMM);
                        else
                            imm20 := std_logic_vector(resize(signed(imm6), 20));
                            res := imm20 & rd & OPC_LUI;
                        end if;
                        if imm6 = "000000" then bad := '1'; end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                imm12 := "0000000" & ci(6 downto 2);
                                res := enc_i(imm12, rs1p, "101", rs1p, OPC_IMM);
                                bad := ci(12);
                            when "01" =>
                                imm12 := "0100000" & ci(6 downto 2);
                                res := enc_i(imm12, rs1p, "101", rs1p, OPC_IMM);
                                bad := ci(12);
                            when "10" =>
                                res := enc_i(imm12, rs1p, "111", rs1p, OPC_IMM);
                            when others =>
                                sel2 := ci(6 downto 5);
                                case sel2 is
                                    when "00" => res := enc_r("0100000", rdp, rs1p, "000", rs1p);
                                    when "01" => res := enc_r("0000000", rdp, rs1p, "100", rs1p);
                                    when "10" => res := enc_r("0000000", rdp, rs1p, "110", rs1p);
                                    when others => res := enc_r("0000000", rdp, rs1p, "111", rs1p);
                                end case;
                                bad := ci(12);
                        end case;
                    when "101" =>
                        res := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12) & "00000" & OPC_JAL;
                    when "110" =>
                        res := b13(12) & b13(10 downto 5) & "00000" & rs1p & "000" & b13(4 downto 1) & b13(11) & OPC_BRANCH;
                    when others =>
                        res := b13(12) & b13(10 downto 5) & "00000" & rs1p & "001" & b13(4 downto 1) & b13(11) & OPC_BRANCH;
                end case;

            when "10" =>
                case f3 is
                    when "000" =>
                        imm12 := "0000000" & ci(6 downto 2);
                        res := enc_i(imm12, rd, "001", rd, OPC_IMM);
                        bad := ci(12);
                    when "010" =>
                        imm12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        res := enc_i(imm12, "00010", "010", rd, OPC_LOAD);
                        if rd = "00000" then bad := '1'; end if;
                    when "011" =>
                        imm12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        res := enc_i(imm12, "00010", "010", rd, OPC_LOADFP);
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                res := enc_i(x"000", rd, "000", "00000", OPC_JALR);
                                if rd = "00000" then bad := '1'; end if;
                            else
                                res := enc_r("0000000", rs2, "00000", "000", rd);
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    res := x"00100073";
                                else
                                    res := enc_i(x"000", rd, "000", "00001", OPC_JALR);
                                end if;
                            else
                                res := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        end if;
                    when "110" =>
                        imm12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        res := enc_s(imm12, rs2, "00010", "010", OPC_STORE);
                    when "111" =>
                        imm12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        res := enc_s(imm12, rs2, "00010", "010", OPC_STOREFP);
                    when others => bad := '1';
                end case;

            when others => bad := '1';
        end case;

        instr <= res;
        illegal <= bad;
    end process;
end rtl;

-- ============================================================================
-- Iterative integer divider (restoring, 32 steps)
-- ============================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk       : in  std_logic;
        rst       : in  std_logic;
        start     : in  std_logic;
        is_signed : in  std_logic;
        a         : in  std_logic_vector(31 downto 0);
        b         : in  std_logic_vector(31 downto 0);
        done      : out std_logic;
        quotient  : out std_logic_vector(31 downto 0);
        remainder : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (D_IDLE, D_RUN, D_DONE);
    signal state : state_t;
    signal q, divisor : unsigned(31 downto 0);
    signal r : unsigned(31 downto 0);
    signal count : integer range 0 to 31;
    signal neg_q, neg_r : std_logic;
begin
    process(clk, rst)
        variable trial : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state <= D_IDLE;
            q <= (others => '0');
            r <= (others => '0');
            divisor <= (others => '0');
            count <= 0;
            neg_q <= '0';
            neg_r <= '0';
        elsif rising_edge(clk) then
            case state is
                when D_IDLE =>
                    if start = '1' then
                        if is_signed = '1' and a(31) = '1' then
                            q <= unsigned(not a) + 1;
                        else
                            q <= unsigned(a);
                        end if;
                        if is_signed = '1' and b(31) = '1' then
                            divisor <= unsigned(not b) + 1;
                        else
                            divisor <= unsigned(b);
                        end if;
                        if b = x"00000000" then
                            neg_q <= '0';
                        else
                            neg_q <= is_signed and (a(31) xor b(31));
                        end if;
                        neg_r <= is_signed and a(31);
                        r <= (others => '0');
                        count <= 31;
                        state <= D_RUN;
                    end if;
                when D_RUN =>
                    trial := r & q(31);
                    if trial >= ('0' & divisor) then
                        trial := trial - ('0' & divisor);
                        q <= q(30 downto 0) & '1';
                    else
                        q <= q(30 downto 0) & '0';
                    end if;
                    r <= trial(31 downto 0);
                    if count = 0 then
                        state <= D_DONE;
                    else
                        count <= count - 1;
                    end if;
                when D_DONE =>
                    state <= D_IDLE;
            end case;
        end if;
    end process;

    done <= '1' when state = D_DONE else '0';
    quotient <= std_logic_vector((not q) + 1) when neg_q = '1' else std_logic_vector(q);
    remainder <= std_logic_vector((not r) + 1) when neg_r = '1' else std_logic_vector(r);
end rtl;

-- ============================================================================
-- Multicycle FPU: fused a*b+c, divide, square root, int-to-float
-- ============================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_arith is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  std_logic_vector(1 downto 0); -- 00 fma, 01 div, 10 sqrt, 11 cvt
        rm     : in  std_logic_vector(2 downto 0);
        uns    : in  std_logic;
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_arith;

architecture rtl of fpu_arith is
    type state_t is (S_IDLE, S_UNPACK, S_OPNORM, S_ADD, S_DIV, S_DIVEND,
                     S_SQRT, S_SQRTEND, S_NORM, S_DENORM, S_ROUND, S_DONE);
    subtype exp_t is integer range -8192 to 8191;

    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FLAG_NV : std_logic_vector(4 downto 0) := "10000";
    constant FLAG_DZ : std_logic_vector(4 downto 0) := "01000";

    signal state : state_t;
    signal ra, rb, rc, res : std_logic_vector(31 downto 0);
    signal rop : std_logic_vector(1 downto 0);
    signal rrm : std_logic_vector(2 downto 0);
    signal runs : std_logic;
    signal fl : std_logic_vector(4 downto 0);

    signal pm : unsigned(47 downto 0);
    signal cm : unsigned(23 downto 0);
    signal pe, ce : exp_t;
    signal sp, sc : std_logic;
    signal xm, ym : unsigned(75 downto 0);
    signal xe, ye : exp_t;

    signal wm : unsigned(75 downto 0);
    signal wexp : exp_t;
    signal wsign : std_logic;

    signal n27 : unsigned(26 downto 0);
    signal nexp : exp_t;
    signal is_sub, is_tiny : std_logic;

    signal drem, ddiv : unsigned(24 downto 0);
    signal dq : unsigned(26 downto 0);
    signal rad : unsigned(53 downto 0);
    signal srem : unsigned(29 downto 0);
    signal count : integer range 0 to 31;

    function msb_pos(v : unsigned) return natural is
        variable u : unsigned(v'length - 1 downto 0) := v;
        variable p : natural range 0 to v'length - 1 := 0;
    begin
        for i in 0 to v'length - 1 loop
            if u(i) = '1' then
                p := i;
            end if;
        end loop;
        return p;
    end function;

    function round_up(mode : std_logic_vector(2 downto 0); s, lsb, g, st : std_logic)
        return std_logic is
    begin
        case mode is
            when "000" => return g and (st or lsb);
            when "010" => return s and (g or st);
            when "011" => return (not s) and (g or st);
            when "100" => return g;
            when others => return '0';
        end case;
    end function;

    function exp_of(v : std_logic_vector(31 downto 0)) return exp_t is
    begin
        if v(30 downto 23) = x"00" then
            return -149;
        end if;
        return to_integer(unsigned(v(30 downto 23))) - 150;
    end function;

    function sig_of(v : std_logic_vector(31 downto 0)) return unsigned is
        variable m : unsigned(23 downto 0);
    begin
        m(22 downto 0) := unsigned(v(22 downto 0));
        if v(30 downto 23) = x"00" then
            m(23) := '0';
        else
            m(23) := '1';
        end if;
        return m;
    end function;

    function is_nan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = x"FF" and unsigned(v(22 downto 0)) /= 0;
    end function;

    function is_snan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return is_nan(v) and v(22) = '0';
    end function;

    function is_inf(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = x"FF" and unsigned(v(22 downto 0)) = 0;
    end function;

    function is_zero(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return unsigned(v(30 downto 0)) = 0;
    end function;

    function signed_inf(s : std_logic) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := s & x"FF" & "00000000000000000000000";
        return r;
    end function;

    function signed_zero(s : std_logic) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0) := (others => '0');
    begin
        r(31) := s;
        return r;
    end function;
begin
    process(clk, rst)
        variable sgn : std_logic;
        variable ma, mb : unsigned(23 downto 0);
        variable pa, pb : natural range 0 to 23;
        variable ea, eb : exp_t;
        variable p48 : natural range 0 to 47;
        variable p24 : natural range 0 to 23;
        variable p76 : natural range 0 to 75;
        variable big_m, small_m, shifted, sum : unsigned(75 downto 0);
        variable big_e, diff : exp_t;
        variable big_s, small_s : std_logic;
        variable norm : unsigned(75 downto 0);
        variable t27, sh27 : unsigned(26 downto 0);
        variable d : exp_t;
        variable inc, g, st : std_logic;
        variable q25 : unsigned(24 downto 0);
        variable e_adj : exp_t;
        variable mag : unsigned(31 downto 0);
        variable srem_n, trial : unsigned(29 downto 0);
        variable e_lsb : exp_t;
        variable k : integer range 28 to 29;
        variable nv : boolean;
    begin
        if rst = '1' then
            state <= S_IDLE;
            ra <= (others => '0');
            rb <= (others => '0');
            rc <= (others => '0');
            res <= (others => '0');
            fl <= (others => '0');
            rop <= "00";
            rrm <= "000";
            runs <= '0';
            pm <= (others => '0');
            cm <= (others => '0');
            pe <= 0;
            ce <= 0;
            sp <= '0';
            sc <= '0';
            xm <= (others => '0');
            ym <= (others => '0');
            xe <= 0;
            ye <= 0;
            wm <= (others => '0');
            wexp <= 0;
            wsign <= '0';
            n27 <= (others => '0');
            nexp <= 0;
            is_sub <= '0';
            is_tiny <= '0';
            drem <= (others => '0');
            ddiv <= (others => '0');
            dq <= (others => '0');
            rad <= (others => '0');
            srem <= (others => '0');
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
                        runs <= uns;
                        fl <= (others => '0');
                        state <= S_UNPACK;
                    end if;

                when S_UNPACK =>
                    case rop is
                        when "00" =>
                            sgn := ra(31) xor rb(31);
                            sp <= sgn;
                            sc <= rc(31);
                            nv := is_snan(ra) or is_snan(rb) or is_snan(rc)
                                  or (is_inf(ra) and is_zero(rb))
                                  or (is_zero(ra) and is_inf(rb));
                            if (is_inf(ra) or is_inf(rb)) and is_inf(rc)
                               and not is_nan(ra) and not is_nan(rb) and sgn /= rc(31) then
                                nv := true;
                            end if;
                            if nv or is_nan(ra) or is_nan(rb) or is_nan(rc) then
                                res <= QNAN;
                                if nv then fl <= FLAG_NV; end if;
                                state <= S_DONE;
                            elsif is_inf(ra) or is_inf(rb) then
                                res <= signed_inf(sgn);
                                state <= S_DONE;
                            elsif is_inf(rc) then
                                res <= rc;
                                state <= S_DONE;
                            else
                                pm <= sig_of(ra) * sig_of(rb);
                                pe <= exp_of(ra) + exp_of(rb);
                                cm <= sig_of(rc);
                                ce <= exp_of(rc);
                                state <= S_OPNORM;
                            end if;

                        when "01" =>
                            sgn := ra(31) xor rb(31);
                            wsign <= sgn;
                            if is_nan(ra) or is_nan(rb) then
                                res <= QNAN;
                                if is_snan(ra) or is_snan(rb) then fl <= FLAG_NV; end if;
                                state <= S_DONE;
                            elsif (is_inf(ra) and is_inf(rb)) or (is_zero(ra) and is_zero(rb)) then
                                res <= QNAN;
                                fl <= FLAG_NV;
                                state <= S_DONE;
                            elsif is_inf(ra) then
                                res <= signed_inf(sgn);
                                state <= S_DONE;
                            elsif is_inf(rb) or is_zero(ra) then
                                res <= signed_zero(sgn);
                                state <= S_DONE;
                            elsif is_zero(rb) then
                                res <= signed_inf(sgn);
                                fl <= FLAG_DZ;
                                state <= S_DONE;
                            else
                                ma := sig_of(ra);
                                mb := sig_of(rb);
                                pa := msb_pos(ma);
                                pb := msb_pos(mb);
                                ea := exp_of(ra) + pa;
                                eb := exp_of(rb) + pb;
                                drem <= '0' & shift_left(ma, 23 - pa);
                                ddiv <= '0' & shift_left(mb, 23 - pb);
                                dq <= (others => '0');
                                wexp <= ea - eb - 27;
                                count <= 26;
                                state <= S_DIV;
                            end if;

                        when "10" =>
                            wsign <= '0';
                            if is_nan(ra) then
                                res <= QNAN;
                                if is_snan(ra) then fl <= FLAG_NV; end if;
                                state <= S_DONE;
                            elsif is_zero(ra) then
                                res <= ra;
                                state <= S_DONE;
                            elsif ra(31) = '1' then
                                res <= QNAN;
                                fl <= FLAG_NV;
                                state <= S_DONE;
                            elsif is_inf(ra) then
                                res <= ra;
                                state <= S_DONE;
                            else
                                ma := sig_of(ra);
                                pa := msb_pos(ma);
                                ma := shift_left(ma, 23 - pa);
                                e_lsb := exp_of(ra) + pa - 23;
                                if (e_lsb mod 2) = 0 then
                                    k := 28;
                                else
                                    k := 29;
                                end if;
                                rad <= shift_left(resize(ma, 54), k);
                                wexp <= (e_lsb - k) / 2 - 1;
                                srem <= (others => '0');
                                dq <= (others => '0');
                                count <= 26;
                                state <= S_SQRT;
                            end if;

                        when others =>
                            sgn := (not runs) and ra(31);
                            if sgn = '1' then
                                mag := unsigned(not ra) + 1;
                            else
                                mag := unsigned(ra);
                            end if;
                            wsign <= sgn;
                            wm <= resize(mag, 76);
                            wexp <= 0;
                            if mag = 0 then
                                res <= (others => '0');
                                state <= S_DONE;
                            else
                                state <= S_NORM;
                            end if;
                    end case;

                when S_OPNORM =>
                    p48 := msb_pos(pm);
                    p24 := msb_pos(cm);
                    xm <= shift_left(resize(pm, 76), 74 - p48);
                    ym <= shift_left(resize(cm, 76), 74 - p24);
                    if pm = 0 then
                        xe <= -2000;
                    else
                        xe <= pe + p48;
                    end if;
                    if cm = 0 then
                        ye <= -2000;
                    else
                        ye <= ce + p24;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if xe > ye or (xe = ye and xm >= ym) then
                        big_m := xm; big_e := xe; big_s := sp;
                        small_m := ym; small_s := sc;
                        diff := xe - ye;
                    else
                        big_m := ym; big_e := ye; big_s := sc;
                        small_m := xm; small_s := sp;
                        diff := ye - xe;
                    end if;
                    if diff > 76 then
                        diff := 76;
                    end if;
                    shifted := shift_right(small_m, diff);
                    if shift_left(shifted, diff) /= small_m then
                        shifted(0) := '1';
                    end if;
                    if big_s = small_s then
                        sum := big_m + shifted;
                    else
                        sum := big_m - shifted;
                    end if;
                    wm <= sum;
                    wexp <= big_e - 74;
                    wsign <= big_s;
                    if sum = 0 then
                        if sp = sc then
                            res <= signed_zero(sp);
                        elsif rrm = "010" then
                            res <= signed_zero('1');
                        else
                            res <= signed_zero('0');
                        end if;
                        state <= S_DONE;
                    else
                        state <= S_NORM;
                    end if;

                when S_DIV =>
                    if drem >= ddiv then
                        dq <= dq(25 downto 0) & '1';
                        drem <= shift_left(drem - ddiv, 1);
                    else
                        dq <= dq(25 downto 0) & '0';
                        drem <= shift_left(drem, 1);
                    end if;
                    if count = 0 then
                        state <= S_DIVEND;
                    else
                        count <= count - 1;
                    end if;

                when S_DIVEND =>
                    norm := (others => '0');
                    norm(27 downto 1) := dq;
                    if drem /= 0 then
                        norm(0) := '1';
                    end if;
                    wm <= norm;
                    state <= S_NORM;

                when S_SQRT =>
                    srem_n := srem(27 downto 0) & rad(53 downto 52);
                    trial := resize(dq & "01", 30);
                    if srem_n >= trial then
                        srem <= srem_n - trial;
                        dq <= dq(25 downto 0) & '1';
                    else
                        srem <= srem_n;
                        dq <= dq(25 downto 0) & '0';
                    end if;
                    rad <= shift_left(rad, 2);
                    if count = 0 then
                        state <= S_SQRTEND;
                    else
                        count <= count - 1;
                    end if;

                when S_SQRTEND =>
                    norm := (others => '0');
                    norm(27 downto 1) := dq;
                    if srem /= 0 then
                        norm(0) := '1';
                    end if;
                    wm <= norm;
                    state <= S_NORM;

                when S_NORM =>
                    p76 := msb_pos(wm);
                    norm := shift_left(wm, 75 - p76);
                    t27(26 downto 1) := norm(75 downto 50);
                    if norm(49 downto 0) /= 0 then
                        t27(0) := '1';
                    else
                        t27(0) := '0';
                    end if;
                    n27 <= t27;
                    nexp <= wexp + p76;
                    state <= S_DENORM;

                when S_DENORM =>
                    is_sub <= '0';
                    is_tiny <= '0';
                    if nexp < -126 then
                        is_sub <= '1';
                        is_tiny <= '1';
                        inc := round_up(rrm, wsign, n27(3), n27(2), n27(1) or n27(0));
                        if nexp = -127 and n27(26 downto 3) = x"FFFFFF" and inc = '1' then
                            is_tiny <= '0';
                        end if;
                        d := -126 - nexp;
                        if d > 27 then
                            d := 27;
                        end if;
                        sh27 := shift_right(n27, d);
                        if shift_left(sh27, d) /= n27 then
                            sh27(0) := '1';
                        end if;
                        n27 <= sh27;
                    end if;
                    state <= S_ROUND;

                when S_ROUND =>
                    g := n27(2);
                    st := n27(1) or n27(0);
                    inc := round_up(rrm, wsign, n27(3), g, st);
                    q25 := '0' & n27(26 downto 3);
                    if inc = '1' then
                        q25 := q25 + 1;
                    end if;
                    fl <= (others => '0');
                    fl(0) <= g or st;
                    if is_sub = '1' then
                        fl(1) <= is_tiny and (g or st);
                        res <= wsign & "0000000" & std_logic_vector(q25(23 downto 0));
                    else
                        e_adj := nexp + 127;
                        if q25(24) = '1' then
                            e_adj := e_adj + 1;
                            q25 := shift_right(q25, 1);
                        end if;
                        if e_adj >= 255 then
                            fl <= "00101";
                            if rrm = "001" or (rrm = "010" and wsign = '0')
                               or (rrm = "011" and wsign = '1') then
                                res <= wsign & "1111111" & "011111111111111111111111";
                            else
                                res <= signed_inf(wsign);
                            end if;
                        else
                            res <= wsign & std_logic_vector(to_unsigned(e_adj mod 256, 8))
                                   & std_logic_vector(q25(22 downto 0));
                        end if;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    done <= '1' when state = S_DONE else '0';
    result <= res;
    flags <= fl;
end rtl;

-- ============================================================================
-- Single-cycle FP operations: sign injection, min/max, compare, class,
-- float-to-int and moves
-- ============================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_misc is
    port(
        f5     : in  std_logic_vector(4 downto 0);
        f3     : in  std_logic_vector(2 downto 0);
        uns    : in  std_logic;
        rm     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_misc;

architecture rtl of fpu_misc is
begin
    process(all)
        variable nan_a, nan_b, snan_a, snan_b : boolean;
        variable zero_both, eq, lt, ord_lt : boolean;
        variable r : std_logic_vector(31 downto 0);
        variable fl : std_logic_vector(4 downto 0);
        variable e, sh : integer range -512 to 511;
        variable m : unsigned(23 downto 0);
        variable v, vs : unsigned(57 downto 0);
        variable g, st, inc : std_logic;
        variable ival : unsigned(32 downto 0);
        variable ovf, neg : boolean;
        variable cls : integer range 0 to 9;
    begin
        nan_a := a(30 downto 23) = x"FF" and unsigned(a(22 downto 0)) /= 0;
        nan_b := b(30 downto 23) = x"FF" and unsigned(b(22 downto 0)) /= 0;
        snan_a := nan_a and a(22) = '0';
        snan_b := nan_b and b(22) = '0';
        zero_both := unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0;

        -- total order used by min/max (-0 < +0)
        if a(31) /= b(31) then
            ord_lt := a(31) = '1';
        elsif a(31) = '0' then
            ord_lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            ord_lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
        eq := a = b or zero_both;
        lt := ord_lt and not zero_both;

        r := (others => '0');
        fl := (others => '0');

        case f5 is
            when "00100" =>
                r := a;
                case f3 is
                    when "000" => r(31) := b(31);
                    when "001" => r(31) := not b(31);
                    when others => r(31) := a(31) xor b(31);
                end case;

            when "00101" =>
                if snan_a or snan_b then fl(4) := '1'; end if;
                if nan_a and nan_b then
                    r := x"7FC00000";
                elsif nan_a then
                    r := b;
                elsif nan_b then
                    r := a;
                elsif ord_lt = (f3(0) = '0') then
                    r := a;
                else
                    r := b;
                end if;

            when "10100" =>
                if nan_a or nan_b then
                    if f3 /= "010" or snan_a or snan_b then fl(4) := '1'; end if;
                else
                    case f3 is
                        when "010" => if eq then r(0) := '1'; end if;
                        when "001" => if lt then r(0) := '1'; end if;
                        when others => if lt or eq then r(0) := '1'; end if;
                    end case;
                end if;

            when "11000" =>
                m(22 downto 0) := unsigned(a(22 downto 0));
                if a(30 downto 23) = x"00" then
                    m(23) := '0';
                    e := -149;
                else
                    m(23) := '1';
                    e := to_integer(unsigned(a(30 downto 23))) - 150;
                end if;
                neg := a(31) = '1' and not nan_a;
                ovf := a(30 downto 23) = x"FF" or e > 8;
                sh := 0;
                if not ovf then
                    sh := 8 - e;
                    if sh > 58 then sh := 58; end if;
                end if;
                v := shift_left(resize(m, 58), 34);
                vs := shift_right(v, sh);
                g := vs(25);
                st := '0';
                if vs(24 downto 0) /= 0 or shift_left(vs, sh) /= v then st := '1'; end if;
                case rm is
                    when "000" => inc := g and (st or vs(26));
                    when "010" => inc := a(31) and (g or st);
                    when "011" => inc := (not a(31)) and (g or st);
                    when "100" => inc := g;
                    when others => inc := '0';
                end case;
                ival := '0' & vs(57 downto 26);
                if inc = '1' then ival := ival + 1; end if;
                if uns = '0' then
                    if neg then
                        if ovf or ival > "010000000000000000000000000000000" then
                            r := x"80000000";
                            fl(4) := '1';
                        else
                            r := std_logic_vector((not ival(31 downto 0)) + 1);
                            fl(0) := g or st;
                        end if;
                    else
                        if ovf or ival > "001111111111111111111111111111111" then
                            r := x"7FFFFFFF";
                            fl(4) := '1';
                        else
                            r := std_logic_vector(ival(31 downto 0));
                            fl(0) := g or st;
                        end if;
                    end if;
                else
                    if neg then
                        if ovf or ival /= 0 then
                            fl(4) := '1';
                        else
                            fl(0) := g or st;
                        end if;
                        r := x"00000000";
                    else
                        if ovf or ival(32) = '1' then
                            r := x"FFFFFFFF";
                            fl(4) := '1';
                        else
                            r := std_logic_vector(ival(31 downto 0));
                            fl(0) := g or st;
                        end if;
                    end if;
                end if;

            when "11100" =>
                if f3 = "000" then
                    r := a;
                else
                    if a(30 downto 23) = x"FF" then
                        if unsigned(a(22 downto 0)) = 0 then
                            if a(31) = '1' then cls := 0; else cls := 7; end if;
                        elsif a(22) = '1' then
                            cls := 9;
                        else
                            cls := 8;
                        end if;
                    elsif a(30 downto 23) = x"00" then
                        if unsigned(a(22 downto 0)) = 0 then
                            if a(31) = '1' then cls := 3; else cls := 4; end if;
                        else
                            if a(31) = '1' then cls := 2; else cls := 5; end if;
                        end if;
                    else
                        if a(31) = '1' then cls := 1; else cls := 6; end if;
                    end if;
                    r(cls) := '1';
                end if;

            when others =>
                r := a; -- fmv.w.x
        end case;

        result <= r;
        flags <= fl;
    end process;
end rtl;

-- ============================================================================
-- CPU top level: 5-stage pipeline
-- ============================================================================
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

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
    subtype regid_t is std_logic_vector(5 downto 0); -- bit 5 selects the FP bank
    type regfile_t is array (0 to 31) of word_t;

    type kind_t is (K_ILLEGAL, K_NOP, K_ALU, K_LUI, K_AUIPC, K_JAL, K_JALR,
                    K_BRANCH, K_LOAD, K_STORE, K_MUL, K_DIV, K_CSR, K_ECALL,
                    K_EBREAK, K_MRET, K_FMISC, K_FARITH);

    type alu_t is (OP_ADD, OP_SUB, OP_SLL, OP_SLT, OP_SLTU, OP_XOR, OP_SRL,
                   OP_SRA, OP_OR, OP_AND, OP_ANDN, OP_ORN, OP_XNOR, OP_SH1ADD,
                   OP_SH2ADD, OP_SH3ADD, OP_MIN, OP_MINU, OP_MAX, OP_MAXU,
                   OP_ZEXTH, OP_ROL, OP_ROR, OP_CZEQZ, OP_CZNEZ, OP_BCLR,
                   OP_BEXT, OP_BINV, OP_BSET, OP_CLZ, OP_CTZ, OP_CPOP,
                   OP_SEXTB, OP_SEXTH, OP_ORCB, OP_REV8);

    type ifid_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        is_c  : std_logic;
        bad   : std_logic;
    end record;

    type idex_t is record
        valid  : std_logic;
        pc     : word_t;
        instr  : word_t;
        raw    : word_t;
        is_c   : std_logic;
        kind   : kind_t;
        alu    : alu_t;
        use1   : std_logic;
        use2   : std_logic;
        use3   : std_logic;
        rs1    : regid_t;
        rs2    : regid_t;
        rs3    : regid_t;
        v1     : word_t;
        v2     : word_t;
        v3     : word_t;
        imm    : word_t;
        useimm : std_logic;
        rd     : regid_t;
        wen    : std_logic;
        is_fp  : std_logic;
        has_rm : std_logic;
    end record;

    type exmem_t is record
        wen      : std_logic;
        rd       : regid_t;
        result   : word_t;
        is_load  : std_logic;
        is_store : std_logic;
        f3       : std_logic_vector(2 downto 0);
        addr     : word_t;
        sdata    : word_t;
    end record;

    type memwb_t is record
        wen   : std_logic;
        rd    : regid_t;
        value : word_t;
    end record;

    constant IFID_BUBBLE : ifid_t := (
        valid => '0', pc => (others => '0'), instr => x"00000013",
        raw => (others => '0'), is_c => '0', bad => '0');

    constant IDEX_BUBBLE : idex_t := (
        valid => '0', pc => (others => '0'), instr => x"00000013",
        raw => (others => '0'), is_c => '0', kind => K_NOP, alu => OP_ADD,
        use1 => '0', use2 => '0', use3 => '0', rs1 => (others => '0'),
        rs2 => (others => '0'), rs3 => (others => '0'), v1 => (others => '0'),
        v2 => (others => '0'), v3 => (others => '0'), imm => (others => '0'),
        useimm => '0', rd => (others => '0'), wen => '0', is_fp => '0',
        has_rm => '0');

    constant EXMEM_BUBBLE : exmem_t := (
        wen => '0', rd => (others => '0'), result => (others => '0'),
        is_load => '0', is_store => '0', f3 => "000", addr => (others => '0'),
        sdata => (others => '0'));

    constant MEMWB_BUBBLE : memwb_t := (
        wen => '0', rd => (others => '0'), value => (others => '0'));

    signal regs  : regfile_t;
    signal fregs : regfile_t;

    signal pc : word_t;
    signal ifid : ifid_t;
    signal dec, idex : idex_t;
    signal ex_mem : exmem_t;
    signal mem_wb : memwb_t;

    -- fetch
    signal c_instr : word_t;
    signal c_bad : std_logic;
    signal fetch : ifid_t;
    signal pc_seq : word_t;

    -- execute
    signal op1, op2, op3 : word_t;
    signal ex_trap, ex_redirect, ex_stall, load_use : std_logic;
    signal ex_cause : integer range 0 to 15;
    signal ex_tval, ex_target, ex_result, ex_addr : word_t;
    signal ex_flags : std_logic_vector(4 downto 0);
    signal eff_rm : std_logic_vector(2 downto 0);

    signal div_start, div_done : std_logic;
    signal div_q, div_r : word_t;

    signal fpu_start, fpu_done : std_logic;
    signal fpu_op : std_logic_vector(1 downto 0);
    signal fpu_a, fpu_b, fpu_c, fpu_res, misc_res : word_t;
    signal fpu_flags, misc_flags : std_logic_vector(4 downto 0);

    signal load_value : word_t;

    -- CSRs
    signal fflags : std_logic_vector(4 downto 0);
    signal frm : std_logic_vector(2 downto 0);
    signal mst_mie, mst_mpie : std_logic;
    signal mst_fs : std_logic_vector(1 downto 0);
    signal mtvec, mscratch, mepc, mcause, mtval : word_t;
    signal mcycle, minstret : unsigned(63 downto 0);
    signal csr_rdata, csr_wdata : word_t;
    signal csr_ok, csr_we : std_logic;
begin
    ---------------------------------------------------------------------------
    -- IF
    ---------------------------------------------------------------------------
    instr_addr <= pc;

    u_rvc : entity work.rvc_decompressor
        port map(ci => instr_data(15 downto 0), instr => c_instr, illegal => c_bad);

    process(all)
        variable f : ifid_t;
    begin
        f.valid := '1';
        f.pc := pc;
        if instr_data(1 downto 0) = "11" then
            f.instr := instr_data;
            f.raw := instr_data;
            f.is_c := '0';
            f.bad := '0';
            pc_seq <= std_logic_vector(unsigned(pc) + 4);
        else
            f.instr := c_instr;
            f.raw := x"0000" & instr_data(15 downto 0);
            f.is_c := '1';
            f.bad := c_bad;
            pc_seq <= std_logic_vector(unsigned(pc) + 2);
        end if;
        fetch <= f;
    end process;

    ---------------------------------------------------------------------------
    -- ID: decode and register read
    ---------------------------------------------------------------------------
    process(all)
        variable d : idex_t;
        variable i : word_t;
        variable opc, f7 : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable f5, rdf, r1f, r2f : std_logic_vector(4 downto 0);
        variable imm_i, imm_s, imm_b, imm_u, imm_j : word_t;
        variable b13 : std_logic_vector(12 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
        variable s12 : std_logic_vector(11 downto 0);
        variable wx, wf : boolean;
    begin
        i := ifid.instr;
        opc := i(6 downto 0);
        f3 := i(14 downto 12);
        f7 := i(31 downto 25);
        f5 := i(31 downto 27);
        rdf := i(11 downto 7);
        r1f := i(19 downto 15);
        r2f := i(24 downto 20);

        imm_i := std_logic_vector(resize(signed(i(31 downto 20)), 32));
        s12 := i(31 downto 25) & i(11 downto 7);
        imm_s := std_logic_vector(resize(signed(s12), 32));
        b13 := i(31) & i(7) & i(30 downto 25) & i(11 downto 8) & '0';
        imm_b := std_logic_vector(resize(signed(b13), 32));
        imm_u := i(31 downto 12) & x"000";
        j21 := i(31) & i(19 downto 12) & i(20) & i(30 downto 21) & '0';
        imm_j := std_logic_vector(resize(signed(j21), 32));

        d := IDEX_BUBBLE;
        d.valid := ifid.valid;
        d.pc := ifid.pc;
        d.instr := i;
        d.raw := ifid.raw;
        d.is_c := ifid.is_c;
        d.kind := K_ILLEGAL;
        d.rs1 := '0' & r1f;
        d.rs2 := '0' & r2f;
        d.rs3 := '1' & i(31 downto 27);
        d.imm := imm_i;
        wx := false;
        wf := false;

        case opc is
            when "0110111" =>
                d.kind := K_LUI; d.imm := imm_u; wx := true;
            when "0010111" =>
                d.kind := K_AUIPC; d.imm := imm_u; wx := true;
            when "1101111" =>
                d.kind := K_JAL; d.imm := imm_j; wx := true;
            when "1100111" =>
                if f3 = "000" then
                    d.kind := K_JALR; d.use1 := '1'; wx := true;
                end if;
            when "1100011" =>
                if f3 /= "010" and f3 /= "011" then
                    d.kind := K_BRANCH; d.imm := imm_b; d.use1 := '1'; d.use2 := '1';
                end if;
            when "0000011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101" then
                    d.kind := K_LOAD; d.use1 := '1'; wx := true;
                end if;
            when "0100011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    d.kind := K_STORE; d.imm := imm_s; d.use1 := '1'; d.use2 := '1';
                end if;
            when "0000111" =>
                if f3 = "010" then
                    d.kind := K_LOAD; d.use1 := '1'; d.is_fp := '1'; wf := true;
                end if;
            when "0100111" =>
                if f3 = "010" then
                    d.kind := K_STORE; d.imm := imm_s; d.use1 := '1'; d.use2 := '1';
                    d.rs2 := '1' & r2f; d.is_fp := '1';
                end if;
            when "0001111" =>
                if f3 = "000" then
                    d.kind := K_NOP;
                end if;

            when "0010011" =>
                d.useimm := '1';
                d.use1 := '1';
                wx := true;
                d.kind := K_ALU;
                case f3 is
                    when "000" => d.alu := OP_ADD;
                    when "010" => d.alu := OP_SLT;
                    when "011" => d.alu := OP_SLTU;
                    when "100" => d.alu := OP_XOR;
                    when "110" => d.alu := OP_OR;
                    when "111" => d.alu := OP_AND;
                    when "001" =>
                        if f7 = "0000000" then d.alu := OP_SLL;
                        elsif f7 = "0100100" then d.alu := OP_BCLR;
                        elsif f7 = "0110100" then d.alu := OP_BINV;
                        elsif f7 = "0010100" then d.alu := OP_BSET;
                        elsif f7 = "0110000" and r2f = "00000" then d.alu := OP_CLZ;
                        elsif f7 = "0110000" and r2f = "00001" then d.alu := OP_CTZ;
                        elsif f7 = "0110000" and r2f = "00010" then d.alu := OP_CPOP;
                        elsif f7 = "0110000" and r2f = "00100" then d.alu := OP_SEXTB;
                        elsif f7 = "0110000" and r2f = "00101" then d.alu := OP_SEXTH;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when others =>
                        if f7 = "0000000" then d.alu := OP_SRL;
                        elsif f7 = "0100000" then d.alu := OP_SRA;
                        elsif f7 = "0110000" then d.alu := OP_ROR;
                        elsif f7 = "0100100" then d.alu := OP_BEXT;
                        elsif f7 = "0010100" and r2f = "00111" then d.alu := OP_ORCB;
                        elsif f7 = "0110100" and r2f = "11000" then d.alu := OP_REV8;
                        else d.kind := K_ILLEGAL;
                        end if;
                end case;

            when "0110011" =>
                d.use1 := '1';
                d.use2 := '1';
                wx := true;
                d.kind := K_ALU;
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => d.alu := OP_ADD;
                            when "001" => d.alu := OP_SLL;
                            when "010" => d.alu := OP_SLT;
                            when "011" => d.alu := OP_SLTU;
                            when "100" => d.alu := OP_XOR;
                            when "101" => d.alu := OP_SRL;
                            when "110" => d.alu := OP_OR;
                            when others => d.alu := OP_AND;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000" => d.alu := OP_SUB;
                            when "101" => d.alu := OP_SRA;
                            when "111" => d.alu := OP_ANDN;
                            when "110" => d.alu := OP_ORN;
                            when "100" => d.alu := OP_XNOR;
                            when others => d.kind := K_ILLEGAL;
                        end case;
                    when "0000001" =>
                        if f3(2) = '0' then d.kind := K_MUL; else d.kind := K_DIV; end if;
                    when "0010000" =>
                        case f3 is
                            when "010" => d.alu := OP_SH1ADD;
                            when "100" => d.alu := OP_SH2ADD;
                            when "110" => d.alu := OP_SH3ADD;
                            when others => d.kind := K_ILLEGAL;
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100" => d.alu := OP_MIN;
                            when "101" => d.alu := OP_MINU;
                            when "110" => d.alu := OP_MAX;
                            when "111" => d.alu := OP_MAXU;
                            when others => d.kind := K_ILLEGAL;
                        end case;
                    when "0000100" =>
                        if f3 = "100" and r2f = "00000" then d.alu := OP_ZEXTH;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when "0110000" =>
                        if f3 = "001" then d.alu := OP_ROL;
                        elsif f3 = "101" then d.alu := OP_ROR;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when "0000111" =>
                        if f3 = "101" then d.alu := OP_CZEQZ;
                        elsif f3 = "111" then d.alu := OP_CZNEZ;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when "0100100" =>
                        if f3 = "001" then d.alu := OP_BCLR;
                        elsif f3 = "101" then d.alu := OP_BEXT;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when "0110100" =>
                        if f3 = "001" then d.alu := OP_BINV;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when "0010100" =>
                        if f3 = "001" then d.alu := OP_BSET;
                        else d.kind := K_ILLEGAL;
                        end if;
                    when others => d.kind := K_ILLEGAL;
                end case;

            when "1110011" =>
                if f3 = "000" then
                    if i = x"00000073" then d.kind := K_ECALL;
                    elsif i = x"00100073" then d.kind := K_EBREAK;
                    elsif i = x"30200073" then d.kind := K_MRET;
                    elsif i = x"10500073" then d.kind := K_NOP;
                    end if;
                elsif f3 /= "100" then
                    d.kind := K_CSR;
                    d.use1 := not f3(2);
                    wx := true;
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>
                if i(26 downto 25) = "00" then
                    d.kind := K_FARITH;
                    d.is_fp := '1';
                    d.has_rm := '1';
                    d.use1 := '1'; d.use2 := '1'; d.use3 := '1';
                    d.rs1 := '1' & r1f;
                    d.rs2 := '1' & r2f;
                    wf := true;
                end if;

            when "1010011" =>
                if i(26 downto 25) = "00" then
                    d.is_fp := '1';
                    d.use1 := '1';
                    d.rs1 := '1' & r1f;
                    d.rs2 := '1' & r2f;
                    case f5 is
                        when "00000" | "00001" | "00010" | "00011" =>
                            d.kind := K_FARITH; d.has_rm := '1'; d.use2 := '1'; wf := true;
                        when "01011" =>
                            if r2f = "00000" then
                                d.kind := K_FARITH; d.has_rm := '1'; wf := true;
                            end if;
                        when "00100" =>
                            if f3 = "000" or f3 = "001" or f3 = "010" then
                                d.kind := K_FMISC; d.use2 := '1'; wf := true;
                            end if;
                        when "00101" =>
                            if f3 = "000" or f3 = "001" then
                                d.kind := K_FMISC; d.use2 := '1'; wf := true;
                            end if;
                        when "10100" =>
                            if f3 = "000" or f3 = "001" or f3 = "010" then
                                d.kind := K_FMISC; d.use2 := '1'; wx := true;
                            end if;
                        when "11000" =>
                            if r2f(4 downto 1) = "0000" then
                                d.kind := K_FMISC; d.has_rm := '1'; wx := true;
                            end if;
                        when "11010" =>
                            if r2f(4 downto 1) = "0000" then
                                d.kind := K_FARITH; d.has_rm := '1'; d.rs1 := '0' & r1f; wf := true;
                            end if;
                        when "11100" =>
                            if r2f = "00000" and (f3 = "000" or f3 = "001") then
                                d.kind := K_FMISC; wx := true;
                            end if;
                        when "11110" =>
                            if r2f = "00000" and f3 = "000" then
                                d.kind := K_FMISC; d.rs1 := '0' & r1f; wf := true;
                            end if;
                        when others => null;
                    end case;
                end if;

            when others => null;
        end case;

        if ifid.bad = '1' then
            d.kind := K_ILLEGAL;
        end if;

        if wf then
            d.rd := '1' & rdf;
            d.wen := '1';
        elsif wx and rdf /= "00000" then
            d.rd := '0' & rdf;
            d.wen := '1';
        end if;

        if d.kind = K_ILLEGAL then
            d.wen := '0';
            d.use1 := '0';
            d.use2 := '0';
            d.use3 := '0';
            d.is_fp := '0';
            d.has_rm := '0';
        end if;

        -- register read with WB bypass
        if d.rs1(5) = '1' then
            d.v1 := fregs(to_integer(unsigned(d.rs1(4 downto 0))));
        else
            d.v1 := regs(to_integer(unsigned(d.rs1(4 downto 0))));
        end if;
        if d.rs2(5) = '1' then
            d.v2 := fregs(to_integer(unsigned(d.rs2(4 downto 0))));
        else
            d.v2 := regs(to_integer(unsigned(d.rs2(4 downto 0))));
        end if;
        d.v3 := fregs(to_integer(unsigned(d.rs3(4 downto 0))));
        if mem_wb.wen = '1' then
            if mem_wb.rd = d.rs1 then d.v1 := mem_wb.value; end if;
            if mem_wb.rd = d.rs2 then d.v2 := mem_wb.value; end if;
            if mem_wb.rd = d.rs3 then d.v3 := mem_wb.value; end if;
        end if;

        if ifid.valid = '0' then
            d := IDEX_BUBBLE;
        end if;
        dec <= d;
    end process;

    load_use <= '1' when idex.valid = '1' and idex.kind = K_LOAD and idex.wen = '1'
                         and ((dec.use1 = '1' and dec.rs1 = idex.rd)
                              or (dec.use2 = '1' and dec.rs2 = idex.rd)
                              or (dec.use3 = '1' and dec.rs3 = idex.rd))
                else '0';

    ---------------------------------------------------------------------------
    -- EX: forwarding
    ---------------------------------------------------------------------------
    process(all)
    begin
        op1 <= idex.v1;
        op2 <= idex.v2;
        op3 <= idex.v3;
        if ex_mem.wen = '1' and ex_mem.rd = idex.rs1 then
            op1 <= ex_mem.result;
        elsif mem_wb.wen = '1' and mem_wb.rd = idex.rs1 then
            op1 <= mem_wb.value;
        end if;
        if ex_mem.wen = '1' and ex_mem.rd = idex.rs2 then
            op2 <= ex_mem.result;
        elsif mem_wb.wen = '1' and mem_wb.rd = idex.rs2 then
            op2 <= mem_wb.value;
        end if;
        if ex_mem.wen = '1' and ex_mem.rd = idex.rs3 then
            op3 <= ex_mem.result;
        elsif mem_wb.wen = '1' and mem_wb.rd = idex.rs3 then
            op3 <= mem_wb.value;
        end if;
    end process;

    eff_rm <= frm when idex.instr(14 downto 12) = "111" else idex.instr(14 downto 12);
    ex_addr <= std_logic_vector(unsigned(op1) + unsigned(idex.imm));

    ---------------------------------------------------------------------------
    -- EX: functional units
    ---------------------------------------------------------------------------
    u_div : entity work.int_divider
        port map(
            clk => clk, rst => rst, start => div_start,
            is_signed => not idex.instr(12),
            a => op1, b => op2,
            done => div_done, quotient => div_q, remainder => div_r);

    process(all)
        variable f5 : std_logic_vector(4 downto 0);
        variable a, b, c : word_t;
    begin
        f5 := idex.instr(31 downto 27);
        a := op1;
        b := op2;
        c := op3;
        fpu_op <= "00";
        if idex.instr(6 downto 0) = "1010011" then
            case f5 is
                when "00000" =>
                    b := x"3F800000";
                    c := op2;
                when "00001" =>
                    b := x"3F800000";
                    c := (not op2(31)) & op2(30 downto 0);
                when "00010" =>
                    c := (others => '0');
                    c(31) := op1(31) xor op2(31);
                when "00011" => fpu_op <= "01";
                when "01011" => fpu_op <= "10";
                when others => fpu_op <= "11";
            end case;
        else
            a(31) := op1(31) xor idex.instr(3);
            c(31) := op3(31) xor idex.instr(2);
        end if;
        fpu_a <= a;
        fpu_b <= b;
        fpu_c <= c;
    end process;

    u_fpu : entity work.fpu_arith
        port map(
            clk => clk, rst => rst, start => fpu_start, op => fpu_op,
            rm => eff_rm, uns => idex.instr(20),
            a => fpu_a, b => fpu_b, c => fpu_c,
            done => fpu_done, result => fpu_res, flags => fpu_flags);

    u_misc : entity work.fpu_misc
        port map(
            f5 => idex.instr(31 downto 27), f3 => idex.instr(14 downto 12),
            uns => idex.instr(20), rm => eff_rm, a => op1, b => op2,
            result => misc_res, flags => misc_flags);

    ---------------------------------------------------------------------------
    -- CSR read / write data
    ---------------------------------------------------------------------------
    process(all)
        variable addr : std_logic_vector(11 downto 0);
        variable rdata, src, wdata : word_t;
        variable ok, we : std_logic;
    begin
        addr := idex.instr(31 downto 20);
        rdata := (others => '0');
        ok := '1';
        case addr is
            when x"001" => rdata(4 downto 0) := fflags;
            when x"002" => rdata(2 downto 0) := frm;
            when x"003" => rdata(7 downto 0) := frm & fflags;
            when x"300" =>
                rdata(3) := mst_mie;
                rdata(7) := mst_mpie;
                rdata(12 downto 11) := "11";
                rdata(14 downto 13) := mst_fs;
            when x"301" => rdata := x"40001126";
            when x"305" => rdata := mtvec;
            when x"340" => rdata := mscratch;
            when x"341" => rdata := mepc;
            when x"342" => rdata := mcause;
            when x"343" => rdata := mtval;
            when x"B00" | x"C00" => rdata := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => rdata := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => rdata := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => rdata := std_logic_vector(minstret(63 downto 32));
            when x"F14" | x"F11" | x"F12" | x"F13" | x"F15" => null;
            when x"304" | x"344" | x"310" => null;
            when others => ok := '0';
        end case;

        if idex.instr(14) = '1' then
            src := (others => '0');
            src(4 downto 0) := idex.instr(19 downto 15);
        else
            src := op1;
        end if;

        case idex.instr(13 downto 12) is
            when "10" => wdata := rdata or src;
            when "11" => wdata := rdata and not src;
            when others => wdata := src;
        end case;

        we := '1';
        if idex.instr(13) = '1' and idex.instr(19 downto 15) = "00000" then
            we := '0';
        end if;

        if we = '1' and addr(11 downto 10) = "11" then
            ok := '0';
        end if;
        if (addr = x"001" or addr = x"002" or addr = x"003") and mst_fs = "00" then
            ok := '0';
        end if;

        csr_rdata <= rdata;
        csr_wdata <= wdata;
        csr_ok <= ok;
        csr_we <= we;
    end process;

    ---------------------------------------------------------------------------
    -- EX: ALU, branches, traps and stalls
    ---------------------------------------------------------------------------
    process(all)
        variable a, b, r, link, target, tval : word_t;
        variable sh, cnt : integer range 0 to 32;
        variable onehot : word_t;
        variable ma, mb : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable taken, trap, redirect, found : boolean;
        variable cause : integer range 0 to 15;
        variable f3 : std_logic_vector(2 downto 0);
        variable flg : std_logic_vector(4 downto 0);
    begin
        f3 := idex.instr(14 downto 12);
        a := op1;
        if idex.useimm = '1' then
            b := idex.imm;
        else
            b := op2;
        end if;
        sh := to_integer(unsigned(b(4 downto 0)));
        onehot := (others => '0');
        onehot(sh) := '1';
        r := (others => '0');
        flg := (others => '0');
        cnt := 0;
        found := false;

        if idex.is_c = '1' then
            link := std_logic_vector(unsigned(idex.pc) + 2);
        else
            link := std_logic_vector(unsigned(idex.pc) + 4);
        end if;

        -- multiplier
        if f3 /= "011" then
            ma := signed(a(31) & a);
        else
            ma := signed('0' & a);
        end if;
        if f3(1) = '0' then
            mb := signed(op2(31) & op2);
        else
            mb := signed('0' & op2);
        end if;
        prod := ma * mb;

        case idex.kind is
            when K_ALU =>
                case idex.alu is
                    when OP_ADD => r := std_logic_vector(unsigned(a) + unsigned(b));
                    when OP_SUB => r := std_logic_vector(unsigned(a) - unsigned(b));
                    when OP_SLL => r := std_logic_vector(shift_left(unsigned(a), sh));
                    when OP_SLT => if signed(a) < signed(b) then r(0) := '1'; end if;
                    when OP_SLTU => if unsigned(a) < unsigned(b) then r(0) := '1'; end if;
                    when OP_XOR => r := a xor b;
                    when OP_SRL => r := std_logic_vector(shift_right(unsigned(a), sh));
                    when OP_SRA => r := std_logic_vector(shift_right(signed(a), sh));
                    when OP_OR => r := a or b;
                    when OP_AND => r := a and b;
                    when OP_ANDN => r := a and not b;
                    when OP_ORN => r := a or not b;
                    when OP_XNOR => r := not (a xor b);
                    when OP_SH1ADD => r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                    when OP_SH2ADD => r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                    when OP_SH3ADD => r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                    when OP_MIN => if signed(a) < signed(b) then r := a; else r := b; end if;
                    when OP_MINU => if unsigned(a) < unsigned(b) then r := a; else r := b; end if;
                    when OP_MAX => if signed(a) < signed(b) then r := b; else r := a; end if;
                    when OP_MAXU => if unsigned(a) < unsigned(b) then r := b; else r := a; end if;
                    when OP_ZEXTH => r := x"0000" & a(15 downto 0);
                    when OP_ROL => r := std_logic_vector(rotate_left(unsigned(a), sh));
                    when OP_ROR => r := std_logic_vector(rotate_right(unsigned(a), sh));
                    when OP_CZEQZ => if b /= x"00000000" then r := a; end if;
                    when OP_CZNEZ => if b = x"00000000" then r := a; end if;
                    when OP_BCLR => r := a and not onehot;
                    when OP_BEXT => r(0) := a(sh);
                    when OP_BINV => r := a xor onehot;
                    when OP_BSET => r := a or onehot;
                    when OP_CLZ =>
                        cnt := 32;
                        for k in 0 to 31 loop
                            if a(k) = '1' then cnt := 31 - k; end if;
                        end loop;
                        r := std_logic_vector(to_unsigned(cnt, 32));
                    when OP_CTZ =>
                        cnt := 32;
                        for k in 31 downto 0 loop
                            if a(k) = '1' then cnt := k; end if;
                        end loop;
                        r := std_logic_vector(to_unsigned(cnt, 32));
                    when OP_CPOP =>
                        for k in 0 to 31 loop
                            if a(k) = '1' then cnt := cnt + 1; end if;
                        end loop;
                        r := std_logic_vector(to_unsigned(cnt, 32));
                    when OP_SEXTB => r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                    when OP_SEXTH => r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                    when OP_ORCB =>
                        for k in 0 to 3 loop
                            if a(8 * k + 7 downto 8 * k) /= x"00" then
                                r(8 * k + 7 downto 8 * k) := x"FF";
                            end if;
                        end loop;
                    when OP_REV8 =>
                        r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                end case;
            when K_LUI => r := idex.imm;
            when K_AUIPC => r := std_logic_vector(unsigned(idex.pc) + unsigned(idex.imm));
            when K_JAL | K_JALR => r := link;
            when K_MUL =>
                if f3 = "000" then
                    r := std_logic_vector(prod(31 downto 0));
                else
                    r := std_logic_vector(prod(63 downto 32));
                end if;
            when K_DIV =>
                if f3(1) = '1' then r := div_r; else r := div_q; end if;
            when K_CSR => r := csr_rdata;
            when K_FMISC =>
                r := misc_res;
                flg := misc_flags;
            when K_FARITH =>
                r := fpu_res;
                flg := fpu_flags;
            when others => null;
        end case;

        -- control transfer
        case f3 is
            when "000" => taken := op1 = op2;
            when "001" => taken := op1 /= op2;
            when "100" => taken := signed(op1) < signed(op2);
            when "101" => taken := signed(op1) >= signed(op2);
            when "110" => taken := unsigned(op1) < unsigned(op2);
            when others => taken := unsigned(op1) >= unsigned(op2);
        end case;

        -- exceptions
        trap := false;
        cause := 2;
        tval := idex.raw;
        case idex.kind is
            when K_ILLEGAL => trap := true;
            when K_ECALL => trap := true; cause := 11; tval := (others => '0');
            when K_EBREAK => trap := true; cause := 3; tval := idex.pc;
            when K_LOAD | K_STORE =>
                if (f3(1 downto 0) = "01" and ex_addr(0) = '1')
                   or (f3(1 downto 0) = "10" and ex_addr(1 downto 0) /= "00") then
                    trap := true;
                    if idex.kind = K_LOAD then cause := 4; else cause := 6; end if;
                    tval := ex_addr;
                end if;
            when K_CSR =>
                if csr_ok = '0' then trap := true; end if;
            when others => null;
        end case;
        if idex.is_fp = '1' then
            if mst_fs = "00"
               or (idex.has_rm = '1' and (eff_rm = "101" or eff_rm = "110" or eff_rm = "111")) then
                trap := true;
                cause := 2;
                tval := idex.raw;
            end if;
        end if;
        if idex.valid = '0' then
            trap := false;
        end if;

        redirect := false;
        target := std_logic_vector(unsigned(idex.pc) + unsigned(idex.imm));
        if idex.valid = '1' then
            if trap then
                redirect := true;
                target := mtvec(31 downto 2) & "00";
            elsif idex.kind = K_MRET then
                redirect := true;
                target := mepc;
            elsif idex.kind = K_JAL then
                redirect := true;
            elsif idex.kind = K_JALR then
                redirect := true;
                target := ex_addr(31 downto 1) & '0';
            elsif idex.kind = K_BRANCH and taken then
                redirect := true;
            end if;
        end if;

        -- multicycle units
        div_start <= '0';
        fpu_start <= '0';
        ex_stall <= '0';
        if idex.valid = '1' and not trap then
            if idex.kind = K_DIV then
                div_start <= '1';
                ex_stall <= not div_done;
            elsif idex.kind = K_FARITH then
                fpu_start <= '1';
                ex_stall <= not fpu_done;
            end if;
        end if;

        ex_result <= r;
        ex_flags <= flg;
        ex_cause <= cause;
        ex_tval <= tval;
        ex_target <= target;
        if trap then ex_trap <= '1'; else ex_trap <= '0'; end if;
        if redirect then ex_redirect <= '1'; else ex_redirect <= '0'; end if;
    end process;

    ---------------------------------------------------------------------------
    -- Pipeline registers
    ---------------------------------------------------------------------------
    process(clk, rst)
        variable m : exmem_t;
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid <= IFID_BUBBLE;
            idex <= IDEX_BUBBLE;
            ex_mem <= EXMEM_BUBBLE;
            mem_wb <= MEMWB_BUBBLE;
        elsif rising_edge(clk) then
            -- MEM -> WB
            mem_wb.wen <= ex_mem.wen;
            mem_wb.rd <= ex_mem.rd;
            if ex_mem.is_load = '1' then
                mem_wb.value <= load_value;
            else
                mem_wb.value <= ex_mem.result;
            end if;

            -- EX -> MEM
            m := EXMEM_BUBBLE;
            if idex.valid = '1' and ex_trap = '0' and ex_stall = '0' then
                m.wen := idex.wen;
                m.rd := idex.rd;
                m.result := ex_result;
                m.f3 := idex.instr(14 downto 12);
                m.addr := ex_addr;
                m.sdata := op2;
                if idex.kind = K_LOAD then m.is_load := '1'; end if;
                if idex.kind = K_STORE then m.is_store := '1'; end if;
            end if;
            ex_mem <= m;

            -- front end
            if ex_stall = '1' then
                -- keep forwarded operands while older instructions drain
                idex.v1 <= op1;
                idex.v2 <= op2;
                idex.v3 <= op3;
            elsif ex_redirect = '1' then
                pc <= ex_target;
                ifid <= IFID_BUBBLE;
                idex <= IDEX_BUBBLE;
            elsif load_use = '1' then
                idex <= IDEX_BUBBLE;
            else
                pc <= pc_seq;
                ifid <= fetch;
                idex <= dec;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Register files (WB)
    ---------------------------------------------------------------------------
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if mem_wb.wen = '1' then
                if mem_wb.rd(5) = '1' then
                    fregs(to_integer(unsigned(mem_wb.rd(4 downto 0)))) <= mem_wb.value;
                elsif mem_wb.rd(4 downto 0) /= "00000" then
                    regs(to_integer(unsigned(mem_wb.rd(4 downto 0)))) <= mem_wb.value;
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- CSR state (all side effects commit when an instruction leaves EX)
    ---------------------------------------------------------------------------
    process(clk, rst)
        variable addr : std_logic_vector(11 downto 0);
    begin
        if rst = '1' then
            fflags <= (others => '0');
            frm <= (others => '0');
            mst_mie <= '0';
            mst_mpie <= '0';
            mst_fs <= "01";
            mtvec <= (others => '0');
            mscratch <= (others => '0');
            mepc <= (others => '0');
            mcause <= (others => '0');
            mtval <= (others => '0');
            mcycle <= (others => '0');
            minstret <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            addr := idex.instr(31 downto 20);
            if idex.valid = '1' and ex_stall = '0' then
                if ex_trap = '1' then
                    mepc <= idex.pc(31 downto 1) & '0';
                    mcause <= std_logic_vector(to_unsigned(ex_cause, 32));
                    mtval <= ex_tval;
                    mst_mpie <= mst_mie;
                    mst_mie <= '0';
                else
                    minstret <= minstret + 1;

                    if idex.is_fp = '1' then
                        fflags <= fflags or ex_flags;
                        if (idex.wen = '1' and idex.rd(5) = '1')
                           or (ex_flags and not fflags) /= "00000" then
                            mst_fs <= "11";
                        end if;
                    end if;

                    if idex.kind = K_MRET then
                        mst_mie <= mst_mpie;
                        mst_mpie <= '1';
                    end if;

                    if idex.kind = K_CSR and csr_we = '1' then
                        case addr is
                            when x"001" =>
                                fflags <= csr_wdata(4 downto 0);
                                mst_fs <= "11";
                            when x"002" =>
                                frm <= csr_wdata(2 downto 0);
                                mst_fs <= "11";
                            when x"003" =>
                                frm <= csr_wdata(7 downto 5);
                                fflags <= csr_wdata(4 downto 0);
                                mst_fs <= "11";
                            when x"300" =>
                                mst_mie <= csr_wdata(3);
                                mst_mpie <= csr_wdata(7);
                                mst_fs <= csr_wdata(14 downto 13);
                            when x"305" => mtvec <= csr_wdata(31 downto 2) & '0' & csr_wdata(0);
                            when x"340" => mscratch <= csr_wdata;
                            when x"341" => mepc <= csr_wdata(31 downto 1) & '0';
                            when x"342" => mcause <= csr_wdata;
                            when x"343" => mtval <= csr_wdata;
                            when x"B00" =>
                                mcycle <= mcycle(63 downto 32) & unsigned(csr_wdata);
                            when x"B80" =>
                                mcycle <= unsigned(csr_wdata) & mcycle(31 downto 0);
                            when x"B02" =>
                                minstret <= minstret(63 downto 32) & unsigned(csr_wdata);
                            when x"B82" =>
                                minstret <= unsigned(csr_wdata) & minstret(31 downto 0);
                            when others => null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- MEM
    ---------------------------------------------------------------------------
    data_addr <= ex_mem.addr;
    data_write <= ex_mem.is_store and not rst;
    data_width <= ex_mem.f3(1 downto 0);
    data_write_data <= ex_mem.sdata;

    process(all)
        variable b : std_logic_vector(7 downto 0);
        variable h : std_logic_vector(15 downto 0);
    begin
        case ex_mem.addr(1 downto 0) is
            when "00" => b := data_read_data(7 downto 0);
            when "01" => b := data_read_data(15 downto 8);
            when "10" => b := data_read_data(23 downto 16);
            when others => b := data_read_data(31 downto 24);
        end case;
        if ex_mem.addr(1) = '0' then
            h := data_read_data(15 downto 0);
        else
            h := data_read_data(31 downto 16);
        end if;
        case ex_mem.f3 is
            when "000" => load_value <= std_logic_vector(resize(signed(b), 32));
            when "001" => load_value <= std_logic_vector(resize(signed(h), 32));
            when "100" => load_value <= x"000000" & b;
            when "101" => load_value <= x"0000" & h;
            when others => load_value <= data_read_data;
        end case;
    end process;
end rtl;
