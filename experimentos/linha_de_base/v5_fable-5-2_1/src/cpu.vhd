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
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    constant ZERO32    : word_t := (others => '0');
    constant NOP_INSTR : word_t := x"00000013";
    constant QNAN      : word_t := x"7FC00000";
    constant FP_ONE    : word_t := x"3F800000";

    type alu_op_t is (A_ADD, A_SUB, A_SLL, A_SLT, A_SLTU, A_XOR, A_SRL, A_SRA, A_OR, A_AND,
                      A_ANDN, A_ORN, A_XNOR, A_SH1ADD, A_SH2ADD, A_SH3ADD,
                      A_MIN, A_MINU, A_MAX, A_MAXU, A_ZEXTH, A_ROL, A_ROR,
                      A_CLZ, A_CTZ, A_CPOP, A_SEXTB, A_SEXTH, A_ORCB, A_REV8,
                      A_BCLR, A_BEXT, A_BINV, A_BSET, A_CZEQZ, A_CZNEZ,
                      A_MUL, A_MULH, A_MULHSU, A_MULHU, A_ILL);

    type mc_kind_t is (K_DIV, K_FDIV, K_FSQRT, K_FMA);
    type mc_state_t is (MC_IDLE, MC_DIV, MC_DIVFIN, MC_FDIV, MC_FSQRT, MC_FMA1, MC_FMA2, MC_ROUND, MC_FIN);

    type ifid_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        comp  : std_logic;
        ill   : std_logic;
    end record;
    constant IFID_RST : ifid_t := ('0', ZERO32, NOP_INSTR, ZERO32, '0', '0');

    type idex_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        comp  : std_logic;
        ill   : std_logic;
        a     : word_t;
        b     : word_t;
        c     : word_t;
        a_fp  : std_logic;
        b_fp  : std_logic;
    end record;
    constant IDEX_RST : idex_t := ('0', ZERO32, NOP_INSTR, ZERO32, '0', '0', ZERO32, ZERO32, ZERO32, '0', '0');

    type exmem_t is record
        wr_x     : std_logic;
        wr_f     : std_logic;
        rd       : std_logic_vector(4 downto 0);
        result   : word_t;
        is_load  : std_logic;
        is_store : std_logic;
        f3       : std_logic_vector(2 downto 0);
        sdata    : word_t;
    end record;
    constant EXMEM_RST : exmem_t := ('0', '0', "00000", ZERO32, '0', '0', "000", ZERO32);

    type memwb_t is record
        wr_x : std_logic;
        wr_f : std_logic;
        rd   : std_logic_vector(4 downto 0);
        data : word_t;
    end record;
    constant MEMWB_RST : memwb_t := ('0', '0', "00000", ZERO32);

    ---------------------------------------------------------------------------
    -- Generic helpers
    ---------------------------------------------------------------------------
    function clz(v : unsigned) return natural is
        variable x     : unsigned(v'length - 1 downto 0);
        variable n     : natural := 0;
        variable found : boolean := false;
    begin
        x := v;
        for i in x'high downto 0 loop
            if not found then
                if x(i) = '1' then
                    found := true;
                else
                    n := n + 1;
                end if;
            end if;
        end loop;
        return n;
    end function;

    function f_isnan(x : word_t) return boolean is
    begin
        return (x(30 downto 23) = "11111111") and (unsigned(x(22 downto 0)) /= 0);
    end function;

    function f_issnan(x : word_t) return boolean is
    begin
        return f_isnan(x) and (x(22) = '0');
    end function;

    function f_isinf(x : word_t) return boolean is
    begin
        return (x(30 downto 23) = "11111111") and (unsigned(x(22 downto 0)) = 0);
    end function;

    function f_iszero(x : word_t) return boolean is
    begin
        return unsigned(x(30 downto 0)) = 0;
    end function;

    -- ordering with -0 < +0, operands must not be NaN
    function f_lt(a : word_t; b : word_t) return boolean is
    begin
        if a(31) /= b(31) then
            return a(31) = '1';
        elsif a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            return unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
    end function;

    function round_inc(rm : std_logic_vector(2 downto 0); sign : std_logic; lsb : std_logic;
                       g : std_logic; s : std_logic) return std_logic is
    begin
        case rm is
            when "000"  => return g and (s or lsb);
            when "010"  => return sign and (g or s);
            when "011"  => return (not sign) and (g or s);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    -- Round and pack. sig_in: leading one at bit 26 (24 significand bits, G, R, S),
    -- exp_in: biased exponent of the leading one. Returns flags(36..32) & result.
    function fp_round(sign : std_logic; exp_in : integer; sig_in : unsigned(26 downto 0);
                      rm : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable sig     : unsigned(26 downto 0);
        variable e       : integer;
        variable sh      : natural;
        variable st      : std_logic := '0';
        variable inc     : std_logic;
        variable inc0    : std_logic;
        variable inexact : std_logic;
        variable tiny    : boolean := false;
        variable m25     : unsigned(24 downto 0);
        variable flags   : std_logic_vector(4 downto 0) := "00000";
        variable res     : word_t;
    begin
        sig := sig_in;
        e := exp_in;
        inc0 := round_inc(rm, sign, sig(3), sig(2), sig(1) or sig(0));
        if e < 1 then
            tiny := true;
            if e = 0 and inc0 = '1' and sig(26 downto 3) = x"FFFFFF" then
                tiny := false;
            end if;
            if e < -26 then
                sh := 27;
            else
                sh := 1 - e;
            end if;
            for i in 0 to 26 loop
                if i < sh and sig(i) = '1' then
                    st := '1';
                end if;
            end loop;
            sig := shift_right(sig, sh);
            sig(0) := sig(0) or st;
            e := 0;
        end if;
        inexact := sig(2) or sig(1) or sig(0);
        inc := round_inc(rm, sign, sig(3), sig(2), sig(1) or sig(0));
        m25 := '0' & sig(26 downto 3);
        if inc = '1' then
            m25 := m25 + 1;
        end if;
        if m25(24) = '1' then
            e := e + 1;
            m25 := shift_right(m25, 1);
        elsif e = 0 and m25(23) = '1' then
            e := 1;
        end if;
        if e >= 255 then
            flags := "00101";
            if rm = "001" or (rm = "010" and sign = '0') or (rm = "011" and sign = '1') then
                res := x"7F7FFFFF";
            else
                res := x"7F800000";
            end if;
            res(31) := sign;
        else
            res := sign & std_logic_vector(to_unsigned(e, 8)) & std_logic_vector(m25(22 downto 0));
            flags(0) := inexact;
            if tiny and inexact = '1' then
                flags(1) := '1';
            end if;
        end if;
        return flags & res;
    end function;

    function int_to_fp(x : word_t; uns : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector is
        variable sign : std_logic;
        variable mag  : unsigned(31 downto 0);
        variable lz   : natural;
        variable sig  : unsigned(26 downto 0);
        variable zero : std_logic_vector(36 downto 0) := (others => '0');
    begin
        sign := (not uns) and x(31);
        mag := unsigned(x);
        if sign = '1' then
            mag := 0 - mag;
        end if;
        if mag = 0 then
            return zero;
        end if;
        lz := clz(mag);
        mag := shift_left(mag, lz);
        sig := mag(31 downto 5);
        if mag(4 downto 0) /= 0 then
            sig(0) := '1';
        end if;
        return fp_round(sign, 158 - lz, sig, rm);
    end function;

    function fp_to_int(x : word_t; uns : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector is
        variable sign    : std_logic;
        variable e       : integer;
        variable m       : unsigned(23 downto 0);
        variable ext     : unsigned(25 downto 0);
        variable mag     : unsigned(31 downto 0) := (others => '0');
        variable res     : unsigned(31 downto 0) := (others => '0');
        variable invalid : boolean := false;
        variable isnan   : boolean;
        variable inexact : std_logic := '0';
        variable st      : std_logic := '0';
        variable inc     : std_logic;
        variable sh      : natural;
        variable flags   : std_logic_vector(4 downto 0) := "00000";
    begin
        sign := x(31);
        isnan := f_isnan(x);
        if x(30 downto 23) = "00000000" then
            m := '0' & unsigned(x(22 downto 0));
            e := 1;
        else
            m := '1' & unsigned(x(22 downto 0));
            e := to_integer(unsigned(x(30 downto 23)));
        end if;
        if isnan or f_isinf(x) then
            invalid := true;
        elsif e > 158 then
            invalid := true;
        elsif e >= 150 then
            mag := shift_left(resize(m, 32), e - 150);
        else
            sh := 150 - e;
            if sh > 26 then
                sh := 26;
            end if;
            ext := m & "00";
            for i in 0 to 25 loop
                if i < sh and ext(i) = '1' then
                    st := '1';
                end if;
            end loop;
            ext := shift_right(ext, sh);
            ext(0) := ext(0) or st;
            inc := round_inc(rm, sign, ext(2), ext(1), ext(0));
            mag := resize(ext(25 downto 2), 32);
            if inc = '1' then
                mag := mag + 1;
            end if;
            inexact := ext(1) or ext(0);
        end if;
        if not invalid then
            if uns = '1' then
                if sign = '1' and mag /= 0 then
                    invalid := true;
                else
                    res := mag;
                end if;
            else
                if sign = '0' then
                    if mag(31) = '1' then
                        invalid := true;
                    else
                        res := mag;
                    end if;
                else
                    if mag > x"80000000" then
                        invalid := true;
                    else
                        res := 0 - mag;
                    end if;
                end if;
            end if;
        end if;
        if invalid then
            flags := "10000";
            if sign = '1' and not isnan then
                if uns = '1' then
                    res := x"00000000";
                else
                    res := x"80000000";
                end if;
            else
                if uns = '1' then
                    res := x"FFFFFFFF";
                else
                    res := x"7FFFFFFF";
                end if;
            end if;
        else
            flags(0) := inexact;
        end if;
        return flags & std_logic_vector(res);
    end function;

    -- Unpack with normalization of subnormals (value must be finite and non-zero)
    procedure fp_unpack(x : in word_t; m : out unsigned(23 downto 0); e : out integer) is
        variable mm : unsigned(23 downto 0);
        variable ee : integer;
        variable lz : natural;
    begin
        if x(30 downto 23) = "00000000" then
            mm := '0' & unsigned(x(22 downto 0));
            ee := 1;
        else
            mm := '1' & unsigned(x(22 downto 0));
            ee := to_integer(unsigned(x(30 downto 23)));
        end if;
        lz := clz(mm);
        if lz < 24 then
            mm := shift_left(mm, lz);
            ee := ee - lz;
        end if;
        m := mm;
        e := ee;
    end procedure;

    function shr_sticky(v : unsigned(51 downto 0); n : natural) return unsigned is
        variable r  : unsigned(51 downto 0);
        variable st : std_logic := '0';
    begin
        if n >= 52 then
            r := (others => '0');
            if v /= 0 then
                r(0) := '1';
            end if;
        else
            for i in 0 to 51 loop
                if i < n and v(i) = '1' then
                    st := '1';
                end if;
            end loop;
            r := shift_right(v, n);
            r(0) := r(0) or st;
        end if;
        return r;
    end function;

    ---------------------------------------------------------------------------
    -- RV32C decompressor: returns illegal(32) & instr(31..0)
    ---------------------------------------------------------------------------
    function decompress(ci : std_logic_vector(15 downto 0)) return std_logic_vector is
        variable r    : word_t := NOP_INSTR;
        variable ill  : std_logic := '0';
        variable rdp  : std_logic_vector(4 downto 0);
        variable rs1p : std_logic_vector(4 downto 0);
        variable rd   : std_logic_vector(4 downto 0);
        variable rs2  : std_logic_vector(4 downto 0);
        variable s6   : std_logic_vector(5 downto 0);
        variable imm6 : std_logic_vector(11 downto 0);
        variable u12  : std_logic_vector(11 downto 0);
        variable j12  : std_logic_vector(11 downto 0);
        variable jimm : std_logic_vector(20 downto 0);
        variable b9   : std_logic_vector(8 downto 0);
        variable bimm : std_logic_vector(12 downto 0);
        variable a10  : std_logic_vector(9 downto 0);
        variable a12  : std_logic_vector(11 downto 0);
        variable l20  : std_logic_vector(19 downto 0);
        variable sel  : std_logic_vector(4 downto 0);
        variable f3b  : std_logic_vector(2 downto 0);
    begin
        rdp  := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rd   := ci(11 downto 7);
        rs2  := ci(6 downto 2);
        s6   := ci(12) & ci(6 downto 2);
        imm6 := std_logic_vector(resize(signed(s6), 12));
        j12  := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        jimm := std_logic_vector(resize(signed(j12), 21));
        b9   := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        bimm := std_logic_vector(resize(signed(b9), 13));
        sel  := ci(15 downto 13) & ci(1 downto 0);
        case sel is
            -- Quadrant 0
            when "00000" =>
                u12 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                if unsigned(u12) = 0 then
                    ill := '1';
                end if;
                r := u12 & "00010" & "000" & rdp & "0010011";
            when "01000" =>
                u12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                r := u12 & rs1p & "010" & rdp & "0000011";
            when "01100" =>
                u12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                r := u12 & rs1p & "010" & rdp & "0000111";
            when "11000" =>
                u12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                r := u12(11 downto 5) & rdp & rs1p & "010" & u12(4 downto 0) & "0100011";
            when "11100" =>
                u12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                r := u12(11 downto 5) & rdp & rs1p & "010" & u12(4 downto 0) & "0100111";
            -- Quadrant 1
            when "00001" =>
                r := imm6 & rd & "000" & rd & "0010011";
            when "00101" =>
                r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00001" & "1101111";
            when "01001" =>
                r := imm6 & "00000" & "000" & rd & "0010011";
            when "01101" =>
                if rd = "00010" then
                    a10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                    a12 := std_logic_vector(resize(signed(a10), 12));
                    if unsigned(a10) = 0 then
                        ill := '1';
                    end if;
                    r := a12 & "00010" & "000" & "00010" & "0010011";
                else
                    l20 := std_logic_vector(resize(signed(s6), 20));
                    if unsigned(s6) = 0 then
                        ill := '1';
                    end if;
                    r := l20 & rd & "0110111";
                end if;
            when "10001" =>
                case ci(11 downto 10) is
                    when "00" =>
                        if ci(12) = '1' then
                            ill := '1';
                        end if;
                        r := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
                    when "01" =>
                        if ci(12) = '1' then
                            ill := '1';
                        end if;
                        r := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
                    when "10" =>
                        r := imm6 & rs1p & "111" & rs1p & "0010011";
                    when others =>
                        if ci(12) = '1' then
                            ill := '1';
                        end if;
                        case ci(6 downto 5) is
                            when "00" =>
                                r := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                            when "01" =>
                                r := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                            when "10" =>
                                r := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                            when others =>
                                r := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                        end case;
                end case;
            when "10101" =>
                r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00000" & "1101111";
            when "11001" | "11101" =>
                f3b := "00" & ci(13);
                r := bimm(12) & bimm(10 downto 5) & "00000" & rs1p & f3b & bimm(4 downto 1) & bimm(11) & "1100011";
            -- Quadrant 2
            when "00010" =>
                if ci(12) = '1' then
                    ill := '1';
                end if;
                r := "0000000" & rs2 & rd & "001" & rd & "0010011";
            when "01010" =>
                u12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                if rd = "00000" then
                    ill := '1';
                end if;
                r := u12 & "00010" & "010" & rd & "0000011";
            when "01110" =>
                u12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                r := u12 & "00010" & "010" & rd & "0000111";
            when "10010" =>
                if ci(12) = '0' then
                    if rs2 = "00000" then
                        if rd = "00000" then
                            ill := '1';
                        end if;
                        r := "000000000000" & rd & "000" & "00000" & "1100111";
                    else
                        r := "0000000" & rs2 & "00000" & "000" & rd & "0110011";
                    end if;
                else
                    if rs2 = "00000" then
                        if rd = "00000" then
                            r := x"00100073";
                        else
                            r := "000000000000" & rd & "000" & "00001" & "1100111";
                        end if;
                    else
                        r := "0000000" & rs2 & rd & "000" & rd & "0110011";
                    end if;
                end if;
            when "11010" =>
                u12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                r := u12(11 downto 5) & rs2 & "00010" & "010" & u12(4 downto 0) & "0100011";
            when "11110" =>
                u12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                r := u12(11 downto 5) & rs2 & "00010" & "010" & u12(4 downto 0) & "0100111";
            when others =>
                ill := '1';
        end case;
        return ill & r;
    end function;

    ---------------------------------------------------------------------------
    -- Integer ALU decode and execution
    ---------------------------------------------------------------------------
    function dec_op(f7 : std_logic_vector(6 downto 0); f3 : std_logic_vector(2 downto 0);
                    rs2f : std_logic_vector(4 downto 0)) return alu_op_t is
        variable op : alu_op_t := A_ILL;
    begin
        case f7 is
            when "0000000" =>
                case f3 is
                    when "000"  => op := A_ADD;
                    when "001"  => op := A_SLL;
                    when "010"  => op := A_SLT;
                    when "011"  => op := A_SLTU;
                    when "100"  => op := A_XOR;
                    when "101"  => op := A_SRL;
                    when "110"  => op := A_OR;
                    when "111"  => op := A_AND;
                    when others => op := A_ILL;
                end case;
            when "0100000" =>
                case f3 is
                    when "000"  => op := A_SUB;
                    when "101"  => op := A_SRA;
                    when "111"  => op := A_ANDN;
                    when "110"  => op := A_ORN;
                    when "100"  => op := A_XNOR;
                    when others => op := A_ILL;
                end case;
            when "0000001" =>
                case f3 is
                    when "000"  => op := A_MUL;
                    when "001"  => op := A_MULH;
                    when "010"  => op := A_MULHSU;
                    when "011"  => op := A_MULHU;
                    when others => op := A_ILL;
                end case;
            when "0010000" =>
                case f3 is
                    when "010"  => op := A_SH1ADD;
                    when "100"  => op := A_SH2ADD;
                    when "110"  => op := A_SH3ADD;
                    when others => op := A_ILL;
                end case;
            when "0000101" =>
                case f3 is
                    when "100"  => op := A_MIN;
                    when "101"  => op := A_MINU;
                    when "110"  => op := A_MAX;
                    when "111"  => op := A_MAXU;
                    when others => op := A_ILL;
                end case;
            when "0000100" =>
                if f3 = "100" and rs2f = "00000" then
                    op := A_ZEXTH;
                end if;
            when "0110000" =>
                case f3 is
                    when "001"  => op := A_ROL;
                    when "101"  => op := A_ROR;
                    when others => op := A_ILL;
                end case;
            when "0100100" =>
                case f3 is
                    when "001"  => op := A_BCLR;
                    when "101"  => op := A_BEXT;
                    when others => op := A_ILL;
                end case;
            when "0110100" =>
                if f3 = "001" then
                    op := A_BINV;
                end if;
            when "0010100" =>
                if f3 = "001" then
                    op := A_BSET;
                end if;
            when "0000111" =>
                case f3 is
                    when "101"  => op := A_CZEQZ;
                    when "111"  => op := A_CZNEZ;
                    when others => op := A_ILL;
                end case;
            when others =>
                op := A_ILL;
        end case;
        return op;
    end function;

    function dec_opimm(f7 : std_logic_vector(6 downto 0); f3 : std_logic_vector(2 downto 0);
                       rs2f : std_logic_vector(4 downto 0)) return alu_op_t is
        variable op : alu_op_t := A_ILL;
    begin
        case f3 is
            when "000" => op := A_ADD;
            when "010" => op := A_SLT;
            when "011" => op := A_SLTU;
            when "100" => op := A_XOR;
            when "110" => op := A_OR;
            when "111" => op := A_AND;
            when "001" =>
                case f7 is
                    when "0000000" => op := A_SLL;
                    when "0110000" =>
                        case rs2f is
                            when "00000" => op := A_CLZ;
                            when "00001" => op := A_CTZ;
                            when "00010" => op := A_CPOP;
                            when "00100" => op := A_SEXTB;
                            when "00101" => op := A_SEXTH;
                            when others  => op := A_ILL;
                        end case;
                    when "0100100" => op := A_BCLR;
                    when "0110100" => op := A_BINV;
                    when "0010100" => op := A_BSET;
                    when others    => op := A_ILL;
                end case;
            when "101" =>
                case f7 is
                    when "0000000" => op := A_SRL;
                    when "0100000" => op := A_SRA;
                    when "0110000" => op := A_ROR;
                    when "0010100" =>
                        if rs2f = "00111" then
                            op := A_ORCB;
                        end if;
                    when "0110100" =>
                        if rs2f = "11000" then
                            op := A_REV8;
                        end if;
                    when "0100100" => op := A_BEXT;
                    when others    => op := A_ILL;
                end case;
            when others =>
                op := A_ILL;
        end case;
        return op;
    end function;

    function alu_exec(op : alu_op_t; a : word_t; b : word_t) return word_t is
        variable ua  : unsigned(31 downto 0);
        variable ub  : unsigned(31 downto 0);
        variable r   : unsigned(31 downto 0) := (others => '0');
        variable sh  : natural range 0 to 31;
        variable one : unsigned(31 downto 0);
        variable rev : unsigned(31 downto 0);
        variable cnt : natural range 0 to 32;
        variable ma  : signed(32 downto 0);
        variable mb  : signed(32 downto 0);
        variable p   : signed(65 downto 0);
    begin
        ua := unsigned(a);
        ub := unsigned(b);
        sh := to_integer(ub(4 downto 0));
        one := shift_left(to_unsigned(1, 32), sh);
        case op is
            when A_ADD  => r := ua + ub;
            when A_SUB  => r := ua - ub;
            when A_SLL  => r := shift_left(ua, sh);
            when A_SLT  =>
                if signed(a) < signed(b) then
                    r(0) := '1';
                end if;
            when A_SLTU =>
                if ua < ub then
                    r(0) := '1';
                end if;
            when A_XOR  => r := ua xor ub;
            when A_SRL  => r := shift_right(ua, sh);
            when A_SRA  => r := unsigned(shift_right(signed(a), sh));
            when A_OR   => r := ua or ub;
            when A_AND  => r := ua and ub;
            when A_ANDN => r := ua and (not ub);
            when A_ORN  => r := ua or (not ub);
            when A_XNOR => r := not (ua xor ub);
            when A_SH1ADD => r := shift_left(ua, 1) + ub;
            when A_SH2ADD => r := shift_left(ua, 2) + ub;
            when A_SH3ADD => r := shift_left(ua, 3) + ub;
            when A_MIN  =>
                if signed(a) < signed(b) then r := ua; else r := ub; end if;
            when A_MINU =>
                if ua < ub then r := ua; else r := ub; end if;
            when A_MAX  =>
                if signed(a) < signed(b) then r := ub; else r := ua; end if;
            when A_MAXU =>
                if ua < ub then r := ub; else r := ua; end if;
            when A_ZEXTH => r := x"0000" & ua(15 downto 0);
            when A_ROL  => r := rotate_left(ua, sh);
            when A_ROR  => r := rotate_right(ua, sh);
            when A_CLZ  => r := to_unsigned(clz(ua), 32);
            when A_CTZ  =>
                for i in 0 to 31 loop
                    rev(i) := ua(31 - i);
                end loop;
                r := to_unsigned(clz(rev), 32);
            when A_CPOP =>
                cnt := 0;
                for i in 0 to 31 loop
                    if ua(i) = '1' then
                        cnt := cnt + 1;
                    end if;
                end loop;
                r := to_unsigned(cnt, 32);
            when A_SEXTB => r := unsigned(resize(signed(a(7 downto 0)), 32));
            when A_SEXTH => r := unsigned(resize(signed(a(15 downto 0)), 32));
            when A_ORCB =>
                for i in 0 to 3 loop
                    if ua(8 * i + 7 downto 8 * i) /= 0 then
                        r(8 * i + 7 downto 8 * i) := x"FF";
                    else
                        r(8 * i + 7 downto 8 * i) := x"00";
                    end if;
                end loop;
            when A_REV8 => r := ua(7 downto 0) & ua(15 downto 8) & ua(23 downto 16) & ua(31 downto 24);
            when A_BCLR => r := ua and (not one);
            when A_BEXT => r(0) := ua(sh);
            when A_BINV => r := ua xor one;
            when A_BSET => r := ua or one;
            when A_CZEQZ =>
                if ub = 0 then r := (others => '0'); else r := ua; end if;
            when A_CZNEZ =>
                if ub /= 0 then r := (others => '0'); else r := ua; end if;
            when A_MUL | A_MULH | A_MULHSU | A_MULHU =>
                if op = A_MULHU then
                    ma := signed(resize(ua, 33));
                else
                    ma := resize(signed(a), 33);
                end if;
                if op = A_MULHU or op = A_MULHSU then
                    mb := signed(resize(ub, 33));
                else
                    mb := resize(signed(b), 33);
                end if;
                p := ma * mb;
                if op = A_MUL then
                    r := unsigned(p(31 downto 0));
                else
                    r := unsigned(p(63 downto 32));
                end if;
            when others => r := (others => '0');
        end case;
        return std_logic_vector(r);
    end function;

    ---------------------------------------------------------------------------
    -- Signals
    ---------------------------------------------------------------------------
    signal pc    : word_t;
    signal ifid  : ifid_t;
    signal idex  : idex_t;
    signal exmem : exmem_t;
    signal memwb : memwb_t;

    signal xreg : reg_array_t;
    signal freg : reg_array_t;

    -- ID stage
    signal id_a, id_b, id_c : word_t;
    signal id_a_fp, id_b_fp : std_logic;

    -- IF stage
    signal if_comp  : std_logic;
    signal if_instr : word_t;
    signal if_raw   : word_t;
    signal if_ill   : std_logic;

    -- EX stage
    signal ex_result    : word_t;
    signal ex_wr_x      : std_logic;
    signal ex_wr_f      : std_logic;
    signal ex_is_load   : std_logic;
    signal ex_is_store  : std_logic;
    signal ex_jump      : std_logic;
    signal ex_target    : word_t;
    signal ex_trap      : std_logic;
    signal ex_cause     : word_t;
    signal ex_tval      : word_t;
    signal ex_mret      : std_logic;
    signal ex_csr_we    : std_logic;
    signal ex_csr_wdata : word_t;
    signal ex_csr_addr  : std_logic_vector(11 downto 0);
    signal ex_flags     : std_logic_vector(4 downto 0);
    signal ex_load_use  : std_logic;
    signal ex_fwd_a, ex_fwd_b, ex_fwd_c : word_t;
    signal ex_mc_req    : std_logic;
    signal ex_mc_kind   : mc_kind_t;
    signal ex_mc_a, ex_mc_b, ex_mc_c : word_t;
    signal ex_mc_negp   : std_logic;
    signal ex_mc_ismul  : std_logic;
    signal ex_rm        : std_logic_vector(2 downto 0);

    signal ex_stall      : std_logic;
    signal ex_commit     : std_logic;
    signal ex_trap_taken : std_logic;
    signal ex_redirect   : std_logic;
    signal ex_next_pc    : word_t;

    -- MEM stage
    signal mem_data : word_t;

    -- CSRs
    signal ms_mie       : std_logic;
    signal ms_mpie      : std_logic;
    signal ms_fs        : std_logic_vector(1 downto 0);
    signal csr_mtvec    : word_t;
    signal csr_mepc     : word_t;
    signal csr_mcause   : word_t;
    signal csr_mtval    : word_t;
    signal csr_mscratch : word_t;
    signal csr_mie      : word_t;
    signal csr_fflags   : std_logic_vector(4 downto 0);
    signal csr_frm      : std_logic_vector(2 downto 0);
    signal mcycle       : unsigned(63 downto 0);
    signal minstret     : unsigned(63 downto 0);

    -- Multi-cycle unit
    signal mc_state  : mc_state_t;
    signal mc_cnt    : integer range 0 to 63;
    signal mc_r      : unsigned(32 downto 0);
    signal mc_q      : unsigned(31 downto 0);
    signal mc_d      : unsigned(31 downto 0);
    signal mc_n      : unsigned(53 downto 0);
    signal mc_negq   : std_logic;
    signal mc_negr   : std_logic;
    signal mc_isrem  : std_logic;
    signal mc_rm     : std_logic_vector(2 downto 0);
    signal mc_result : word_t;
    signal mc_flags  : std_logic_vector(4 downto 0);
    signal rnd_sign  : std_logic;
    signal rnd_exp   : integer range -2047 to 2047;
    signal rnd_sig   : unsigned(26 downto 0);
    signal f_pm      : unsigned(47 downto 0);
    signal f_mc      : unsigned(23 downto 0);
    signal f_ep      : integer range -2047 to 2047;
    signal f_ec      : integer range -2047 to 2047;
    signal f_sp      : std_logic;
    signal f_sc      : std_logic;
    signal f_czero   : std_logic;
    signal f_sum     : unsigned(51 downto 0);
    signal f_sign    : std_logic;
    signal f_ex      : integer range -2047 to 2047;

begin

    ---------------------------------------------------------------------------
    -- External interface
    ---------------------------------------------------------------------------
    instr_addr      <= pc;
    data_addr       <= exmem.result when (exmem.is_load = '1' or exmem.is_store = '1') else ZERO32;
    data_write      <= exmem.is_store and (not rst);
    data_width      <= exmem.f3(1 downto 0);
    data_write_data <= exmem.sdata;

    ---------------------------------------------------------------------------
    -- IF stage: length detection and decompression
    ---------------------------------------------------------------------------
    if_comb : process(all)
        variable d : std_logic_vector(32 downto 0);
    begin
        d := decompress(instr_data(15 downto 0));
        if instr_data(1 downto 0) /= "11" then
            if_comp  <= '1';
            if_instr <= d(31 downto 0);
            if_ill   <= d(32);
            if_raw   <= x"0000" & instr_data(15 downto 0);
        else
            if_comp  <= '0';
            if_instr <= instr_data;
            if_ill   <= '0';
            if_raw   <= instr_data;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- ID stage: register read with WB bypass
    ---------------------------------------------------------------------------
    id_comb : process(all)
        variable op  : std_logic_vector(6 downto 0);
        variable afp : std_logic;
        variable bfp : std_logic;
        variable r1  : integer range 0 to 31;
        variable r2  : integer range 0 to 31;
        variable r3  : integer range 0 to 31;
    begin
        op := ifid.instr(6 downto 0);
        afp := '0';
        bfp := '0';
        if op = "1010011" then
            bfp := '1';
            if not (ifid.instr(31) = '1' and ifid.instr(30) = '1' and ifid.instr(28) = '1') then
                afp := '1';
            end if;
        elsif op(6 downto 4) = "100" and op(1 downto 0) = "11" then
            afp := '1';
            bfp := '1';
        elsif op = "0100111" then
            bfp := '1';
        end if;
        r1 := to_integer(unsigned(ifid.instr(19 downto 15)));
        r2 := to_integer(unsigned(ifid.instr(24 downto 20)));
        r3 := to_integer(unsigned(ifid.instr(31 downto 27)));

        if afp = '1' then
            if memwb.wr_f = '1' and memwb.rd = ifid.instr(19 downto 15) then
                id_a <= memwb.data;
            else
                id_a <= freg(r1);
            end if;
        else
            if memwb.wr_x = '1' and memwb.rd = ifid.instr(19 downto 15) then
                id_a <= memwb.data;
            else
                id_a <= xreg(r1);
            end if;
        end if;

        if bfp = '1' then
            if memwb.wr_f = '1' and memwb.rd = ifid.instr(24 downto 20) then
                id_b <= memwb.data;
            else
                id_b <= freg(r2);
            end if;
        else
            if memwb.wr_x = '1' and memwb.rd = ifid.instr(24 downto 20) then
                id_b <= memwb.data;
            else
                id_b <= xreg(r2);
            end if;
        end if;

        if memwb.wr_f = '1' and memwb.rd = ifid.instr(31 downto 27) then
            id_c <= memwb.data;
        else
            id_c <= freg(r3);
        end if;

        id_a_fp <= afp;
        id_b_fp <= bfp;
    end process;

    ---------------------------------------------------------------------------
    -- EX stage: decode, forwarding, ALU, FP misc, CSR read, trap detection
    ---------------------------------------------------------------------------
    ex_comb : process(all)
        variable instr   : word_t;
        variable opcode  : std_logic_vector(6 downto 0);
        variable f3      : std_logic_vector(2 downto 0);
        variable f7      : std_logic_vector(6 downto 0);
        variable rs1f    : std_logic_vector(4 downto 0);
        variable rs2f    : std_logic_vector(4 downto 0);
        variable rs3f    : std_logic_vector(4 downto 0);
        variable rdf     : std_logic_vector(4 downto 0);
        variable a, b, c : word_t;
        variable res     : word_t;
        variable ill, wr_x, wr_f, is_load, is_store, jump, trap, mret : std_logic;
        variable csr_we, mcop, load_use, ecall, ebreak, misal, fp_op, uses_rm : std_logic;
        variable taken   : boolean;
        variable use1, use2, use3 : std_logic;
        variable is_fma  : boolean;
        variable imm_i, imm_s, imm_b, imm_u, imm_j : word_t;
        variable s12     : std_logic_vector(11 downto 0);
        variable b13     : std_logic_vector(12 downto 0);
        variable j21     : std_logic_vector(20 downto 0);
        variable link    : word_t;
        variable target  : word_t;
        variable tval    : word_t;
        variable cause   : word_t;
        variable addr    : unsigned(31 downto 0);
        variable flags   : std_logic_vector(4 downto 0);
        variable rm      : std_logic_vector(2 downto 0);
        variable aop     : alu_op_t;
        variable r37     : std_logic_vector(36 downto 0);
        variable kind    : mc_kind_t;
        variable mca, mcb, mcc : word_t;
        variable negp, ismul : std_logic;
        variable csr_addr : std_logic_vector(11 downto 0);
        variable csr_rd, csr_wd, csr_src : word_t;
        variable csr_ok, csr_fp, csr_wr : std_logic;
        variable nan_a, nan_b, snan_a, snan_b, bothz, lt, eq : boolean;
    begin
        instr  := idex.instr;
        opcode := instr(6 downto 0);
        f3     := instr(14 downto 12);
        f7     := instr(31 downto 25);
        rs1f   := instr(19 downto 15);
        rs2f   := instr(24 downto 20);
        rs3f   := instr(31 downto 27);
        rdf    := instr(11 downto 7);
        csr_addr := instr(31 downto 20);

        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        s12   := instr(31 downto 25) & instr(11 downto 7);
        imm_s := std_logic_vector(resize(signed(s12), 32));
        b13   := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        imm_b := std_logic_vector(resize(signed(b13), 32));
        imm_u := instr(31 downto 12) & x"000";
        j21   := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        imm_j := std_logic_vector(resize(signed(j21), 32));

        if idex.comp = '1' then
            link := std_logic_vector(unsigned(idex.pc) + 2);
        else
            link := std_logic_vector(unsigned(idex.pc) + 4);
        end if;

        -- operand usage (only used to limit load-use stalls)
        is_fma := (opcode(6 downto 4) = "100") and (opcode(1 downto 0) = "11");
        use1 := '1';
        if opcode = "0110111" or opcode = "0010111" or opcode = "1101111" then
            use1 := '0';
        end if;
        use2 := '0';
        if opcode = "1100011" or opcode = "0100011" or opcode = "0110011" or
           opcode = "0100111" or opcode = "1010011" or is_fma then
            use2 := '1';
        end if;
        use3 := '0';
        if is_fma then
            use3 := '1';
        end if;

        -- forwarding
        a := idex.a;
        b := idex.b;
        c := idex.c;
        load_use := '0';
        if idex.a_fp = '0' then
            if exmem.wr_x = '1' and exmem.rd = rs1f then
                if exmem.is_load = '1' then
                    load_use := load_use or use1;
                else
                    a := exmem.result;
                end if;
            elsif memwb.wr_x = '1' and memwb.rd = rs1f then
                a := memwb.data;
            end if;
        else
            if exmem.wr_f = '1' and exmem.rd = rs1f then
                if exmem.is_load = '1' then
                    load_use := load_use or use1;
                else
                    a := exmem.result;
                end if;
            elsif memwb.wr_f = '1' and memwb.rd = rs1f then
                a := memwb.data;
            end if;
        end if;
        if idex.b_fp = '0' then
            if exmem.wr_x = '1' and exmem.rd = rs2f then
                if exmem.is_load = '1' then
                    load_use := load_use or use2;
                else
                    b := exmem.result;
                end if;
            elsif memwb.wr_x = '1' and memwb.rd = rs2f then
                b := memwb.data;
            end if;
        else
            if exmem.wr_f = '1' and exmem.rd = rs2f then
                if exmem.is_load = '1' then
                    load_use := load_use or use2;
                else
                    b := exmem.result;
                end if;
            elsif memwb.wr_f = '1' and memwb.rd = rs2f then
                b := memwb.data;
            end if;
        end if;
        if exmem.wr_f = '1' and exmem.rd = rs3f then
            if exmem.is_load = '1' then
                load_use := load_use or use3;
            else
                c := exmem.result;
            end if;
        elsif memwb.wr_f = '1' and memwb.rd = rs3f then
            c := memwb.data;
        end if;

        -- CSR read
        csr_ok := '1';
        csr_fp := '0';
        csr_rd := ZERO32;
        case csr_addr is
            when x"001" =>
                csr_rd(4 downto 0) := csr_fflags;
                csr_fp := '1';
            when x"002" =>
                csr_rd(2 downto 0) := csr_frm;
                csr_fp := '1';
            when x"003" =>
                csr_rd(7 downto 0) := csr_frm & csr_fflags;
                csr_fp := '1';
            when x"300" =>
                csr_rd(3) := ms_mie;
                csr_rd(7) := ms_mpie;
                csr_rd(12 downto 11) := "11";
                csr_rd(14 downto 13) := ms_fs;
                if ms_fs = "11" then
                    csr_rd(31) := '1';
                end if;
            when x"301" => csr_rd := x"40001126";
            when x"304" => csr_rd := csr_mie;
            when x"305" => csr_rd := csr_mtvec;
            when x"310" | x"320" | x"344" => null;
            when x"340" => csr_rd := csr_mscratch;
            when x"341" => csr_rd := csr_mepc;
            when x"342" => csr_rd := csr_mcause;
            when x"343" => csr_rd := csr_mtval;
            when x"B00" | x"C00" => csr_rd := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => csr_rd := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => csr_rd := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => csr_rd := std_logic_vector(minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => null;
            when others =>
                if (csr_addr(11 downto 5) = "1011000" or csr_addr(11 downto 5) = "1011100" or
                    csr_addr(11 downto 5) = "1100000" or csr_addr(11 downto 5) = "1100100" or
                    csr_addr(11 downto 5) = "0011001") and unsigned(csr_addr(4 downto 0)) >= 3 then
                    null;
                else
                    csr_ok := '0';
                end if;
        end case;

        -- rounding mode
        if f3 = "111" then
            rm := csr_frm;
        else
            rm := f3;
        end if;

        -- defaults
        res := ZERO32;
        ill := '0'; wr_x := '0'; wr_f := '0'; is_load := '0'; is_store := '0';
        jump := '0'; mret := '0'; csr_we := '0'; mcop := '0';
        ecall := '0'; ebreak := '0'; misal := '0'; fp_op := '0'; uses_rm := '0';
        taken := false;
        target := ZERO32;
        addr := (others => '0');
        flags := "00000";
        kind := K_DIV;
        mca := a; mcb := b; mcc := c;
        negp := '0'; ismul := '0';
        csr_wd := ZERO32;
        r37 := (others => '0');

        case opcode is
            when "0110111" =>
                res := imm_u;
                wr_x := '1';
            when "0010111" =>
                res := std_logic_vector(unsigned(idex.pc) + unsigned(imm_u));
                wr_x := '1';
            when "1101111" =>
                res := link;
                wr_x := '1';
                jump := '1';
                target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_j));
            when "1100111" =>
                if f3 = "000" then
                    res := link;
                    wr_x := '1';
                    jump := '1';
                    target := std_logic_vector(unsigned(a) + unsigned(imm_i));
                    target(0) := '0';
                else
                    ill := '1';
                end if;
            when "1100011" =>
                case f3 is
                    when "000" => taken := (a = b);
                    when "001" => taken := (a /= b);
                    when "100" => taken := (signed(a) < signed(b));
                    when "101" => taken := (signed(a) >= signed(b));
                    when "110" => taken := (unsigned(a) < unsigned(b));
                    when "111" => taken := (unsigned(a) >= unsigned(b));
                    when others => ill := '1';
                end case;
                if taken then
                    jump := '1';
                end if;
                target := std_logic_vector(unsigned(idex.pc) + unsigned(imm_b));
            when "0000011" | "0000111" =>
                addr := unsigned(a) + unsigned(imm_i);
                res := std_logic_vector(addr);
                is_load := '1';
                if opcode = "0000011" then
                    wr_x := '1';
                    case f3 is
                        when "000" | "100" => null;
                        when "001" | "101" => misal := addr(0);
                        when "010" => misal := addr(1) or addr(0);
                        when others => ill := '1';
                    end case;
                else
                    wr_f := '1';
                    fp_op := '1';
                    if f3 = "010" then
                        misal := addr(1) or addr(0);
                    else
                        ill := '1';
                    end if;
                end if;
            when "0100011" | "0100111" =>
                addr := unsigned(a) + unsigned(imm_s);
                res := std_logic_vector(addr);
                is_store := '1';
                if opcode = "0100011" then
                    case f3 is
                        when "000" => null;
                        when "001" => misal := addr(0);
                        when "010" => misal := addr(1) or addr(0);
                        when others => ill := '1';
                    end case;
                else
                    fp_op := '1';
                    if f3 = "010" then
                        misal := addr(1) or addr(0);
                    else
                        ill := '1';
                    end if;
                end if;
            when "0010011" =>
                aop := dec_opimm(f7, f3, rs2f);
                if aop = A_ILL then
                    ill := '1';
                else
                    res := alu_exec(aop, a, imm_i);
                    wr_x := '1';
                end if;
            when "0110011" =>
                if f7 = "0000001" and f3(2) = '1' then
                    mcop := '1';
                    kind := K_DIV;
                    wr_x := '1';
                else
                    aop := dec_op(f7, f3, rs2f);
                    if aop = A_ILL then
                        ill := '1';
                    else
                        res := alu_exec(aop, a, b);
                        wr_x := '1';
                    end if;
                end if;
            when "0001111" =>
                null;  -- FENCE / FENCE.TSO / hints execute as NOP
            when "1110011" =>
                if f3 = "000" then
                    if instr = x"00000073" then
                        ecall := '1';
                    elsif instr = x"00100073" then
                        ebreak := '1';
                    elsif instr = x"30200073" then
                        mret := '1';
                    elsif instr = x"10500073" then
                        null;  -- WFI as NOP
                    else
                        ill := '1';
                    end if;
                elsif f3 = "100" then
                    ill := '1';
                else
                    if f3(2) = '1' then
                        csr_src := x"000000" & "000" & rs1f;
                    else
                        csr_src := a;
                    end if;
                    csr_wr := '0';
                    if f3(1 downto 0) = "01" or rs1f /= "00000" then
                        csr_wr := '1';
                    end if;
                    case f3(1 downto 0) is
                        when "01"   => csr_wd := csr_src;
                        when "10"   => csr_wd := csr_rd or csr_src;
                        when others => csr_wd := csr_rd and (not csr_src);
                    end case;
                    if csr_ok = '0' or (csr_wr = '1' and csr_addr(11 downto 10) = "11") or
                       (csr_fp = '1' and ms_fs = "00") then
                        ill := '1';
                    end if;
                    res := csr_rd;
                    wr_x := '1';
                    csr_we := csr_wr;
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                fp_op := '1';
                uses_rm := '1';
                if instr(26 downto 25) /= "00" then
                    ill := '1';
                end if;
                wr_f := '1';
                mcop := '1';
                kind := K_FMA;
                if opcode(2) = '1' then
                    mcc(31) := not c(31);
                end if;
                negp := opcode(3);
            when "1010011" =>
                fp_op := '1';
                nan_a := f_isnan(a);
                nan_b := f_isnan(b);
                snan_a := f_issnan(a);
                snan_b := f_issnan(b);
                case f7 is
                    when "0000000" | "0000100" =>
                        uses_rm := '1'; wr_f := '1'; mcop := '1'; kind := K_FMA;
                        mcb := FP_ONE;
                        mcc := b;
                        if f7(2) = '1' then
                            mcc(31) := not b(31);
                        end if;
                    when "0001000" =>
                        uses_rm := '1'; wr_f := '1'; mcop := '1'; kind := K_FMA;
                        ismul := '1';
                    when "0001100" =>
                        uses_rm := '1'; wr_f := '1'; mcop := '1'; kind := K_FDIV;
                    when "0101100" =>
                        uses_rm := '1'; wr_f := '1'; mcop := '1'; kind := K_FSQRT;
                        if rs2f /= "00000" then
                            ill := '1';
                        end if;
                    when "0010000" =>
                        wr_f := '1';
                        res := a;
                        case f3 is
                            when "000" => res(31) := b(31);
                            when "001" => res(31) := not b(31);
                            when "010" => res(31) := a(31) xor b(31);
                            when others => ill := '1';
                        end case;
                    when "0010100" =>
                        wr_f := '1';
                        if f3 /= "000" and f3 /= "001" then
                            ill := '1';
                        end if;
                        if snan_a or snan_b then
                            flags(4) := '1';
                        end if;
                        if nan_a and nan_b then
                            res := QNAN;
                        elsif nan_a then
                            res := b;
                        elsif nan_b then
                            res := a;
                        else
                            lt := f_lt(a, b);
                            if f3(0) = '0' then
                                if lt then res := a; else res := b; end if;
                            else
                                if lt then res := b; else res := a; end if;
                            end if;
                        end if;
                    when "1010000" =>
                        wr_x := '1';
                        bothz := f_iszero(a) and f_iszero(b);
                        eq := (not nan_a) and (not nan_b) and ((a = b) or bothz);
                        lt := (not nan_a) and (not nan_b) and (not bothz) and f_lt(a, b);
                        case f3 is
                            when "010" =>
                                if eq then res(0) := '1'; end if;
                                if snan_a or snan_b then flags(4) := '1'; end if;
                            when "001" =>
                                if lt then res(0) := '1'; end if;
                                if nan_a or nan_b then flags(4) := '1'; end if;
                            when "000" =>
                                if lt or eq then res(0) := '1'; end if;
                                if nan_a or nan_b then flags(4) := '1'; end if;
                            when others => ill := '1';
                        end case;
                    when "1100000" =>
                        wr_x := '1';
                        uses_rm := '1';
                        if rs2f(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                        r37 := fp_to_int(a, instr(20), rm);
                        res := r37(31 downto 0);
                        flags := r37(36 downto 32);
                    when "1101000" =>
                        wr_f := '1';
                        uses_rm := '1';
                        if rs2f(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                        r37 := int_to_fp(a, instr(20), rm);
                        res := r37(31 downto 0);
                        flags := r37(36 downto 32);
                    when "1110000" =>
                        wr_x := '1';
                        if rs2f /= "00000" then
                            ill := '1';
                        end if;
                        if f3 = "000" then
                            res := a;
                        elsif f3 = "001" then
                            if a(30 downto 23) = "00000000" then
                                if unsigned(a(22 downto 0)) = 0 then
                                    if a(31) = '1' then res(3) := '1'; else res(4) := '1'; end if;
                                else
                                    if a(31) = '1' then res(2) := '1'; else res(5) := '1'; end if;
                                end if;
                            elsif a(30 downto 23) = "11111111" then
                                if unsigned(a(22 downto 0)) = 0 then
                                    if a(31) = '1' then res(0) := '1'; else res(7) := '1'; end if;
                                else
                                    if a(22) = '1' then res(9) := '1'; else res(8) := '1'; end if;
                                end if;
                            else
                                if a(31) = '1' then res(1) := '1'; else res(6) := '1'; end if;
                            end if;
                        else
                            ill := '1';
                        end if;
                    when "1111000" =>
                        wr_f := '1';
                        res := a;
                        if rs2f /= "00000" or f3 /= "000" then
                            ill := '1';
                        end if;
                    when others =>
                        ill := '1';
                end case;
            when others =>
                ill := '1';
        end case;

        -- state-dependent illegal conditions
        if fp_op = '1' and ms_fs = "00" then
            ill := '1';
        end if;
        if uses_rm = '1' and (rm = "101" or rm = "110" or rm = "111") then
            ill := '1';
        end if;
        if idex.ill = '1' then
            ill := '1';
        end if;

        trap := '0';
        cause := ZERO32;
        tval := ZERO32;
        if ill = '1' then
            trap := '1';
            cause := x"00000002";
            tval := idex.raw;
        elsif ecall = '1' then
            trap := '1';
            cause := x"0000000B";
        elsif ebreak = '1' then
            trap := '1';
            cause := x"00000003";
            tval := idex.pc;
        elsif misal = '1' then
            trap := '1';
            if is_store = '1' then
                cause := x"00000006";
            else
                cause := x"00000004";
            end if;
            tval := std_logic_vector(addr);
        end if;

        if mcop = '1' then
            res := mc_result;
            flags := mc_flags;
        end if;

        if rdf = "00000" then
            wr_x := '0';
        end if;

        ex_result    <= res;
        ex_wr_x      <= wr_x;
        ex_wr_f      <= wr_f;
        ex_is_load   <= is_load;
        ex_is_store  <= is_store;
        ex_jump      <= jump;
        ex_target    <= target;
        ex_trap      <= trap and idex.valid;
        ex_cause     <= cause;
        ex_tval      <= tval;
        ex_mret      <= mret;
        ex_csr_we    <= csr_we;
        ex_csr_wdata <= csr_wd;
        ex_csr_addr  <= csr_addr;
        ex_flags     <= flags;
        ex_load_use  <= load_use and idex.valid;
        ex_fwd_a     <= a;
        ex_fwd_b     <= b;
        ex_fwd_c     <= c;
        ex_mc_req    <= mcop and (not ill) and (not load_use) and idex.valid;
        ex_mc_kind   <= kind;
        ex_mc_a      <= mca;
        ex_mc_b      <= mcb;
        ex_mc_c      <= mcc;
        ex_mc_negp   <= negp;
        ex_mc_ismul  <= ismul;
        ex_rm        <= rm;
    end process;

    ex_stall <= '1' when (ex_load_use = '1') or (ex_mc_req = '1' and mc_state /= MC_FIN) else '0';
    ex_trap_taken <= ex_trap and (not ex_stall);
    ex_commit <= idex.valid and (not ex_stall) and (not ex_trap);
    ex_redirect <= idex.valid and (not ex_stall) and (ex_trap or ex_mret or ex_jump);
    ex_next_pc <= (csr_mtvec(31 downto 2) & "00") when ex_trap = '1' else
                  csr_mepc when ex_mret = '1' else
                  ex_target;

    ---------------------------------------------------------------------------
    -- MEM stage: load data selection
    ---------------------------------------------------------------------------
    mem_comb : process(all)
        variable w  : word_t;
        variable sh : word_t;
        variable ld : word_t;
    begin
        w := data_read_data;
        case exmem.result(1 downto 0) is
            when "00"   => sh := w;
            when "01"   => sh := x"00" & w(31 downto 8);
            when "10"   => sh := x"0000" & w(31 downto 16);
            when others => sh := x"000000" & w(31 downto 24);
        end case;
        case exmem.f3 is
            when "000"  => ld := std_logic_vector(resize(signed(sh(7 downto 0)), 32));
            when "001"  => ld := std_logic_vector(resize(signed(sh(15 downto 0)), 32));
            when "100"  => ld := x"000000" & sh(7 downto 0);
            when "101"  => ld := x"0000" & sh(15 downto 0);
            when others => ld := sh;
        end case;
        if exmem.is_load = '1' then
            mem_data <= ld;
        else
            mem_data <= exmem.result;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Pipeline registers and PC
    ---------------------------------------------------------------------------
    pipe_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc    <= ZERO32;
            ifid  <= IFID_RST;
            idex  <= IDEX_RST;
            exmem <= EXMEM_RST;
            memwb <= MEMWB_RST;
        elsif rising_edge(clk) then
            -- MEM/WB
            memwb.wr_x <= exmem.wr_x;
            memwb.wr_f <= exmem.wr_f;
            memwb.rd   <= exmem.rd;
            memwb.data <= mem_data;

            -- EX/MEM
            if ex_commit = '1' then
                exmem.wr_x     <= ex_wr_x;
                exmem.wr_f     <= ex_wr_f;
                exmem.rd       <= idex.instr(11 downto 7);
                exmem.result   <= ex_result;
                exmem.is_load  <= ex_is_load;
                exmem.is_store <= ex_is_store;
                exmem.f3       <= idex.instr(14 downto 12);
                exmem.sdata    <= ex_fwd_b;
            else
                exmem <= EXMEM_RST;
            end if;

            -- PC, IF/ID, ID/EX
            if ex_redirect = '1' then
                pc   <= ex_next_pc;
                ifid <= IFID_RST;
                idex <= IDEX_RST;
            elsif ex_stall = '1' then
                -- keep forwarded operands alive while the EX stage is stalled
                idex.a <= ex_fwd_a;
                idex.b <= ex_fwd_b;
                idex.c <= ex_fwd_c;
            else
                if if_comp = '1' then
                    pc <= std_logic_vector(unsigned(pc) + 2);
                else
                    pc <= std_logic_vector(unsigned(pc) + 4);
                end if;
                ifid.valid <= '1';
                ifid.pc    <= pc;
                ifid.instr <= if_instr;
                ifid.raw   <= if_raw;
                ifid.comp  <= if_comp;
                ifid.ill   <= if_ill;

                idex.valid <= ifid.valid;
                idex.pc    <= ifid.pc;
                idex.instr <= ifid.instr;
                idex.raw   <= ifid.raw;
                idex.comp  <= ifid.comp;
                idex.ill   <= ifid.ill;
                idex.a     <= id_a;
                idex.b     <= id_b;
                idex.c     <= id_c;
                idex.a_fp  <= id_a_fp;
                idex.b_fp  <= id_b_fp;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Register files (write in WB)
    ---------------------------------------------------------------------------
    regs_proc : process(clk, rst)
    begin
        if rst = '1' then
            xreg <= (others => (others => '0'));
            freg <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if memwb.wr_x = '1' and memwb.rd /= "00000" then
                xreg(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
            if memwb.wr_f = '1' then
                freg(to_integer(unsigned(memwb.rd))) <= memwb.data;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- CSR state (all architectural updates happen when EX commits)
    ---------------------------------------------------------------------------
    csr_proc : process(clk, rst)
        variable w : word_t;
    begin
        if rst = '1' then
            ms_mie       <= '0';
            ms_mpie      <= '0';
            ms_fs        <= "01";
            csr_mtvec    <= ZERO32;
            csr_mepc     <= ZERO32;
            csr_mcause   <= ZERO32;
            csr_mtval    <= ZERO32;
            csr_mscratch <= ZERO32;
            csr_mie      <= ZERO32;
            csr_fflags   <= "00000";
            csr_frm      <= "000";
            mcycle       <= (others => '0');
            minstret     <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            if ex_trap_taken = '1' then
                csr_mepc   <= idex.pc(31 downto 1) & '0';
                csr_mcause <= ex_cause;
                csr_mtval  <= ex_tval;
                ms_mpie    <= ms_mie;
                ms_mie     <= '0';
            elsif ex_commit = '1' then
                minstret <= minstret + 1;
                if ex_mret = '1' then
                    ms_mie  <= ms_mpie;
                    ms_mpie <= '1';
                end if;
                if (csr_fflags or ex_flags) /= csr_fflags then
                    csr_fflags <= csr_fflags or ex_flags;
                    ms_fs <= "11";
                end if;
                if ex_wr_f = '1' then
                    ms_fs <= "11";
                end if;
                if ex_csr_we = '1' then
                    w := ex_csr_wdata;
                    case ex_csr_addr is
                        when x"001" =>
                            csr_fflags <= w(4 downto 0);
                            ms_fs <= "11";
                        when x"002" =>
                            csr_frm <= w(2 downto 0);
                            ms_fs <= "11";
                        when x"003" =>
                            csr_fflags <= w(4 downto 0);
                            csr_frm <= w(7 downto 5);
                            ms_fs <= "11";
                        when x"300" =>
                            ms_mie  <= w(3);
                            ms_mpie <= w(7);
                            ms_fs   <= w(14 downto 13);
                        when x"304" => csr_mie <= w and x"00000888";
                        when x"305" =>
                            if w(1) = '0' then
                                csr_mtvec <= w;
                            end if;
                        when x"340" => csr_mscratch <= w;
                        when x"341" => csr_mepc <= w(31 downto 1) & '0';
                        when x"342" => csr_mcause <= w;
                        when x"343" => csr_mtval <= w;
                        when x"B00" => mcycle <= mcycle(63 downto 32) & unsigned(w);
                        when x"B80" => mcycle <= unsigned(w) & mcycle(31 downto 0);
                        when x"B02" => minstret <= minstret(63 downto 32) & unsigned(w);
                        when x"B82" => minstret <= unsigned(w) & minstret(31 downto 0);
                        when others => null;
                    end case;
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Iterative multi-cycle unit: DIV/REM, FDIV, FSQRT, FMA-class
    ---------------------------------------------------------------------------
    mc_proc : process(clk, rst)
        variable va, vb, vc : word_t;
        variable ua, ub : unsigned(31 downto 0);
        variable sgn : std_logic;
        variable t33 : unsigned(32 downto 0);
        variable d33 : unsigned(32 downto 0);
        variable qb : std_logic;
        variable v32 : unsigned(31 downto 0);
        variable nan_a, nan_b, nan_c, snan_a, snan_b, snan_c : boolean;
        variable inf_a, inf_b, inf_c, zero_a, zero_b, zero_c, invalid : boolean;
        variable sp, sc, sign : std_logic;
        variable ma, mb, mcv : unsigned(23 downto 0);
        variable ea, eb, ec, e : integer range -2047 to 2047;
        variable r25 : unsigned(24 downto 0);
        variable sig27 : unsigned(26 downto 0);
        variable xp, xc, x52, y52, s52 : unsigned(51 downto 0);
        variable d : integer range -4095 to 4095;
        variable sx, sy : std_logic;
        variable exv : integer range -2047 to 2047;
        variable lz : natural;
        variable r37 : std_logic_vector(36 downto 0);
        variable trial : unsigned(32 downto 0);
        variable resw : word_t;
    begin
        if rst = '1' then
            mc_state  <= MC_IDLE;
            mc_cnt    <= 0;
            mc_r      <= (others => '0');
            mc_q      <= (others => '0');
            mc_d      <= (others => '0');
            mc_n      <= (others => '0');
            mc_negq   <= '0';
            mc_negr   <= '0';
            mc_isrem  <= '0';
            mc_rm     <= "000";
            mc_result <= ZERO32;
            mc_flags  <= "00000";
            rnd_sign  <= '0';
            rnd_exp   <= 0;
            rnd_sig   <= (others => '0');
            f_pm      <= (others => '0');
            f_mc      <= (others => '0');
            f_ep      <= 0;
            f_ec      <= 0;
            f_sp      <= '0';
            f_sc      <= '0';
            f_czero   <= '0';
            f_sum     <= (others => '0');
            f_sign    <= '0';
            f_ex      <= 0;
        elsif rising_edge(clk) then
            case mc_state is
                when MC_IDLE =>
                    if ex_mc_req = '1' then
                        va := ex_mc_a;
                        vb := ex_mc_b;
                        vc := ex_mc_c;
                        mc_rm <= ex_rm;
                        mc_flags <= "00000";
                        case ex_mc_kind is
                            when K_DIV =>
                                sgn := not idex.instr(12);
                                ua := unsigned(va);
                                ub := unsigned(vb);
                                if sgn = '1' and va(31) = '1' then
                                    ua := 0 - ua;
                                end if;
                                if sgn = '1' and vb(31) = '1' then
                                    ub := 0 - ub;
                                end if;
                                mc_q <= ua;
                                mc_d <= ub;
                                mc_r <= (others => '0');
                                if sgn = '1' and (va(31) /= vb(31)) and unsigned(vb) /= 0 then
                                    mc_negq <= '1';
                                else
                                    mc_negq <= '0';
                                end if;
                                mc_negr <= sgn and va(31);
                                mc_isrem <= idex.instr(13);
                                mc_cnt <= 31;
                                mc_state <= MC_DIV;

                            when K_FDIV =>
                                nan_a := f_isnan(va); nan_b := f_isnan(vb);
                                inf_a := f_isinf(va); inf_b := f_isinf(vb);
                                zero_a := f_iszero(va); zero_b := f_iszero(vb);
                                sign := va(31) xor vb(31);
                                if nan_a or nan_b then
                                    mc_result <= QNAN;
                                    if f_issnan(va) or f_issnan(vb) then
                                        mc_flags <= "10000";
                                    end if;
                                    mc_state <= MC_FIN;
                                elsif inf_a then
                                    if inf_b then
                                        mc_result <= QNAN;
                                        mc_flags <= "10000";
                                    else
                                        resw := x"7F800000";
                                        resw(31) := sign;
                                        mc_result <= resw;
                                    end if;
                                    mc_state <= MC_FIN;
                                elsif inf_b then
                                    resw := ZERO32;
                                    resw(31) := sign;
                                    mc_result <= resw;
                                    mc_state <= MC_FIN;
                                elsif zero_b then
                                    if zero_a then
                                        mc_result <= QNAN;
                                        mc_flags <= "10000";
                                    else
                                        resw := x"7F800000";
                                        resw(31) := sign;
                                        mc_result <= resw;
                                        mc_flags <= "01000";
                                    end if;
                                    mc_state <= MC_FIN;
                                elsif zero_a then
                                    resw := ZERO32;
                                    resw(31) := sign;
                                    mc_result <= resw;
                                    mc_state <= MC_FIN;
                                else
                                    fp_unpack(va, ma, ea);
                                    fp_unpack(vb, mb, eb);
                                    e := ea - eb + 127;
                                    if ma < mb then
                                        r25 := ma & '0';
                                        e := e - 1;
                                    else
                                        r25 := '0' & ma;
                                    end if;
                                    mc_r <= resize(r25, 33);
                                    mc_d <= resize(mb, 32);
                                    mc_q <= (others => '0');
                                    mc_cnt <= 26;
                                    rnd_exp <= e;
                                    rnd_sign <= sign;
                                    mc_state <= MC_FDIV;
                                end if;

                            when K_FSQRT =>
                                if f_isnan(va) then
                                    mc_result <= QNAN;
                                    if f_issnan(va) then
                                        mc_flags <= "10000";
                                    end if;
                                    mc_state <= MC_FIN;
                                elsif f_iszero(va) then
                                    mc_result <= va;
                                    mc_state <= MC_FIN;
                                elsif va(31) = '1' then
                                    mc_result <= QNAN;
                                    mc_flags <= "10000";
                                    mc_state <= MC_FIN;
                                elsif f_isinf(va) then
                                    mc_result <= va;
                                    mc_state <= MC_FIN;
                                else
                                    fp_unpack(va, ma, ea);
                                    if (ea mod 2) = 0 then
                                        mc_n <= ma & "000000000000000000000000000000";
                                        rnd_exp <= (ea - 128) / 2 + 127;
                                    else
                                        mc_n <= '0' & ma & "00000000000000000000000000000";
                                        rnd_exp <= (ea - 127) / 2 + 127;
                                    end if;
                                    mc_r <= (others => '0');
                                    mc_q <= (others => '0');
                                    mc_cnt <= 26;
                                    rnd_sign <= '0';
                                    mc_state <= MC_FSQRT;
                                end if;

                            when K_FMA =>
                                sp := va(31) xor vb(31) xor ex_mc_negp;
                                if ex_mc_ismul = '1' then
                                    vc := ZERO32;
                                    vc(31) := sp;
                                end if;
                                sc := vc(31);
                                nan_a := f_isnan(va); nan_b := f_isnan(vb); nan_c := f_isnan(vc);
                                snan_a := f_issnan(va); snan_b := f_issnan(vb); snan_c := f_issnan(vc);
                                inf_a := f_isinf(va); inf_b := f_isinf(vb); inf_c := f_isinf(vc);
                                zero_a := f_iszero(va); zero_b := f_iszero(vb); zero_c := f_iszero(vc);
                                invalid := snan_a or snan_b or snan_c or
                                           (inf_a and zero_b) or (zero_a and inf_b) or
                                           ((inf_a or inf_b) and (not nan_a) and (not nan_b) and
                                            inf_c and (sp /= sc));
                                if nan_a or nan_b or nan_c or invalid then
                                    mc_result <= QNAN;
                                    if invalid then
                                        mc_flags <= "10000";
                                    end if;
                                    mc_state <= MC_FIN;
                                elsif inf_a or inf_b then
                                    resw := x"7F800000";
                                    resw(31) := sp;
                                    mc_result <= resw;
                                    mc_state <= MC_FIN;
                                elsif inf_c then
                                    mc_result <= vc;
                                    mc_state <= MC_FIN;
                                elsif zero_a or zero_b then
                                    if zero_c then
                                        resw := ZERO32;
                                        if sp = sc then
                                            resw(31) := sp;
                                        elsif ex_rm = "010" then
                                            resw(31) := '1';
                                        end if;
                                        mc_result <= resw;
                                    else
                                        mc_result <= vc;
                                    end if;
                                    mc_state <= MC_FIN;
                                else
                                    fp_unpack(va, ma, ea);
                                    fp_unpack(vb, mb, eb);
                                    f_pm <= ma * mb;
                                    f_ep <= ea + eb - 127;
                                    f_sp <= sp;
                                    f_sc <= sc;
                                    if zero_c then
                                        f_czero <= '1';
                                        f_mc <= (others => '0');
                                        f_ec <= 0;
                                    else
                                        fp_unpack(vc, mcv, ec);
                                        f_czero <= '0';
                                        f_mc <= mcv;
                                        f_ec <= ec;
                                    end if;
                                    mc_state <= MC_FMA1;
                                end if;
                        end case;
                    end if;

                when MC_DIV =>
                    t33 := mc_r(31 downto 0) & mc_q(31);
                    d33 := '0' & mc_d;
                    if t33 >= d33 then
                        t33 := t33 - d33;
                        qb := '1';
                    else
                        qb := '0';
                    end if;
                    mc_r <= t33;
                    mc_q <= mc_q(30 downto 0) & qb;
                    if mc_cnt = 0 then
                        mc_state <= MC_DIVFIN;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_DIVFIN =>
                    if mc_isrem = '1' then
                        v32 := mc_r(31 downto 0);
                        if mc_negr = '1' then
                            v32 := 0 - v32;
                        end if;
                    else
                        v32 := mc_q;
                        if mc_negq = '1' then
                            v32 := 0 - v32;
                        end if;
                    end if;
                    mc_result <= std_logic_vector(v32);
                    mc_flags <= "00000";
                    mc_state <= MC_FIN;

                when MC_FDIV =>
                    t33 := mc_r;
                    d33 := '0' & mc_d;
                    if t33 >= d33 then
                        t33 := t33 - d33;
                        qb := '1';
                    else
                        qb := '0';
                    end if;
                    mc_r <= shift_left(t33, 1);
                    mc_q <= mc_q(30 downto 0) & qb;
                    if mc_cnt = 0 then
                        sig27 := mc_q(25 downto 0) & qb;
                        if t33 /= 0 then
                            sig27(0) := '1';
                        end if;
                        rnd_sig <= sig27;
                        mc_state <= MC_ROUND;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_FSQRT =>
                    t33 := mc_r(30 downto 0) & mc_n(53 downto 52);
                    trial := resize(mc_q(28 downto 0) & "01", 33);
                    if t33 >= trial then
                        t33 := t33 - trial;
                        qb := '1';
                    else
                        qb := '0';
                    end if;
                    mc_r <= t33;
                    mc_q <= mc_q(30 downto 0) & qb;
                    mc_n <= mc_n(51 downto 0) & "00";
                    if mc_cnt = 0 then
                        sig27 := mc_q(25 downto 0) & qb;
                        if t33 /= 0 then
                            sig27(0) := '1';
                        end if;
                        rnd_sig <= sig27;
                        mc_state <= MC_ROUND;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_FMA1 =>
                    -- align and add: both operands in 2.46 format plus 3 guard bits
                    xp := '0' & f_pm & "000";
                    xc := "00" & f_mc & "00000000000000000000000000";
                    if f_czero = '1' or f_ep >= f_ec then
                        x52 := xp;
                        y52 := xc;
                        d := f_ep - f_ec;
                        exv := f_ep;
                        sx := f_sp;
                        sy := f_sc;
                    else
                        x52 := xc;
                        y52 := xp;
                        d := f_ec - f_ep;
                        exv := f_ec;
                        sx := f_sc;
                        sy := f_sp;
                    end if;
                    if f_czero = '1' then
                        d := 0;
                    end if;
                    if d > 52 then
                        d := 52;
                    end if;
                    y52 := shr_sticky(y52, d);
                    if sx = sy then
                        s52 := x52 + y52;
                        sign := sx;
                    elsif x52 >= y52 then
                        s52 := x52 - y52;
                        sign := sx;
                    else
                        s52 := y52 - x52;
                        sign := sy;
                    end if;
                    f_sum <= s52;
                    f_sign <= sign;
                    f_ex <= exv;
                    mc_state <= MC_FMA2;

                when MC_FMA2 =>
                    if f_sum = 0 then
                        resw := ZERO32;
                        if mc_rm = "010" then
                            resw(31) := '1';
                        end if;
                        mc_result <= resw;
                        mc_flags <= "00000";
                        mc_state <= MC_FIN;
                    else
                        lz := clz(f_sum);
                        s52 := shift_left(f_sum, lz);
                        sig27 := s52(51 downto 25);
                        if s52(24 downto 0) /= 0 then
                            sig27(0) := '1';
                        end if;
                        rnd_sig <= sig27;
                        rnd_exp <= f_ex + 2 - lz;
                        rnd_sign <= f_sign;
                        mc_state <= MC_ROUND;
                    end if;

                when MC_ROUND =>
                    r37 := fp_round(rnd_sign, rnd_exp, rnd_sig, mc_rm);
                    mc_result <= r37(31 downto 0);
                    mc_flags <= r37(36 downto 32);
                    mc_state <= MC_FIN;

                when MC_FIN =>
                    mc_state <= MC_IDLE;
            end case;
        end if;
    end process;

end architecture rtl;
