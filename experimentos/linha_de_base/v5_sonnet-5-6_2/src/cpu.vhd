-- RV32IMFCB_Zicond_Zicsr, five-stage pipeline (IF/ID/EX/MEM/WB), M-mode only.
-- All exceptions, CSR accesses, FP flag updates and redirects are resolved in EX,
-- so every instruction that leaves EX is guaranteed to retire.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package fp_pkg is
    subtype exp_t is integer range -2048 to 2047;

    type fp_t is record
        s    : std_logic;
        m    : unsigned(23 downto 0); -- normalized significand, value = m * 2**e
        e    : exp_t;
        zero : boolean;
        inf  : boolean;
        nan  : boolean;
        snan : boolean;
    end record;

    constant CANON_NAN : std_logic_vector(31 downto 0) := x"7FC00000";

    function unpack(x : std_logic_vector(31 downto 0)) return fp_t;
    function round_inc(rm : std_logic_vector(2 downto 0); s, lsb, g, st : std_logic) return std_logic;
    -- result: flags(36 downto 32) & value(31 downto 0)
    function round_pack(s : std_logic; e_in : exp_t; mag : unsigned(76 downto 0);
                        rm : std_logic_vector(2 downto 0)) return std_logic_vector;
    function f2i(x : std_logic_vector(31 downto 0); uns : std_logic;
                 rm : std_logic_vector(2 downto 0)) return std_logic_vector;
end package;

package body fp_pkg is

    function unpack(x : std_logic_vector(31 downto 0)) return fp_t is
        variable r    : fp_t;
        variable ef   : unsigned(7 downto 0);
        variable frac : unsigned(22 downto 0);
        variable pos  : integer range 0 to 22;
    begin
        ef   := unsigned(x(30 downto 23));
        frac := unsigned(x(22 downto 0));
        r.s    := x(31);
        r.zero := ef = 0 and frac = 0;
        r.inf  := ef = 255 and frac = 0;
        r.nan  := ef = 255 and frac /= 0;
        r.snan := ef = 255 and frac /= 0 and x(22) = '0';
        if ef = 0 then
            pos := 0;
            for i in 0 to 22 loop
                if frac(i) = '1' then
                    pos := i;
                end if;
            end loop;
            if frac = 0 then
                r.m := (others => '0');
                r.e := -149;
            else
                r.m := shift_left(resize(frac, 24), 23 - pos);
                r.e := -149 - (23 - pos);
            end if;
        else
            r.m := '1' & frac;
            r.e := to_integer(ef) - 150;
        end if;
        return r;
    end function;

    function round_inc(rm : std_logic_vector(2 downto 0); s, lsb, g, st : std_logic) return std_logic is
    begin
        case rm is
            when "000"  => return g and (st or lsb);
            when "001"  => return '0';
            when "010"  => return s and (g or st);
            when "011"  => return (not s) and (g or st);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    function round_pack(s : std_logic; e_in : exp_t; mag : unsigned(76 downto 0);
                        rm : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable p      : integer range 0 to 76;
        variable norm   : unsigned(76 downto 0);
        variable e      : integer range -4096 to 4095;
        variable v      : unsigned(24 downto 0);
        variable vs     : unsigned(24 downto 0);
        variable st     : std_logic;
        variable tiny   : boolean;
        variable sh     : integer range 0 to 26;
        variable base   : integer range 0 to 511;
        variable inc    : std_logic;
        variable packed : unsigned(31 downto 0);
        variable res    : std_logic_vector(31 downto 0);
        variable flags  : std_logic_vector(4 downto 0);
    begin
        flags := "00000";
        if mag = 0 then
            res := (others => '0');
            res(31) := s;
            return flags & res;
        end if;
        p := 0;
        for i in 0 to 76 loop
            if mag(i) = '1' then
                p := i;
            end if;
        end loop;
        norm := shift_left(mag, 76 - p);
        e := e_in + p;
        v := norm(76 downto 52);
        st := '0';
        if norm(51 downto 0) /= 0 then
            st := '1';
        end if;

        -- tininess is detected after rounding
        tiny := e < -126;
        if e = -127 and v(24 downto 1) = x"FFFFFF" then
            if round_inc(rm, s, v(1), v(0), st) = '1' then
                tiny := false;
            end if;
        end if;

        if e < -126 then
            if -126 - e > 26 then
                sh := 26;
            else
                sh := -126 - e;
            end if;
            vs := shift_right(v, sh);
            if shift_left(vs, sh) /= v then
                st := '1';
            end if;
            v := vs;
            base := 0;
        elsif e > 127 then
            base := 0;
        else
            base := e + 126;
        end if;

        inc := round_inc(rm, s, v(1), v(0), st);
        packed := shift_left(to_unsigned(base, 32), 23) + resize(v(24 downto 1), 32);
        if inc = '1' then
            packed := packed + 1;
        end if;

        if e > 127 or packed(30 downto 23) = x"FF" then
            flags := "00101"; -- OF, NX
            if rm = "001" or (rm = "010" and s = '0') or (rm = "011" and s = '1') then
                res := s & "1111111011111111111111111111111";
            else
                res := s & "1111111100000000000000000000000";
            end if;
        else
            res := s & std_logic_vector(packed(30 downto 0));
            if v(0) = '1' or st = '1' then
                flags(0) := '1';
                if tiny then
                    flags(1) := '1';
                end if;
            end if;
        end if;
        return flags & res;
    end function;

    function f2i(x : std_logic_vector(31 downto 0); uns : std_logic;
                 rm : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable u     : fp_t;
        variable ival  : unsigned(33 downto 0);
        variable ext   : unsigned(49 downto 0);
        variable g, st : std_logic;
        variable sh    : integer range 0 to 26;
        variable res   : std_logic_vector(31 downto 0);
        variable flags : std_logic_vector(4 downto 0);
        variable over  : boolean;
        variable neg   : std_logic;
    begin
        u := unpack(x);
        neg := u.s;
        over := false;
        ival := (others => '0');
        g := '0';
        st := '0';
        res := (others => '0');
        flags := "00000";
        if u.nan then
            over := true;
            neg := '0';
        elsif u.inf then
            over := true;
        elsif not u.zero then
            if u.e > 8 then
                over := true;
            elsif u.e >= 0 then
                ival := shift_left(resize(u.m, 34), u.e);
            else
                if u.e < -26 then
                    sh := 26;
                else
                    sh := -u.e;
                end if;
                ext := u.m & "00000000000000000000000000";
                ext := shift_right(ext, sh);
                ival := resize(ext(49 downto 26), 34);
                g := ext(25);
                if ext(24 downto 0) /= 0 then
                    st := '1';
                end if;
            end if;
            if round_inc(rm, u.s, ival(0), g, st) = '1' then
                ival := ival + 1;
            end if;
        end if;

        if not over then
            if uns = '1' then
                if (neg = '1' and ival /= 0) or ival(33 downto 32) /= "00" then
                    over := true;
                end if;
            else
                if neg = '1' then
                    if ival > resize(unsigned'(x"80000000"), 34) then
                        over := true;
                    end if;
                elsif ival > resize(unsigned'(x"7FFFFFFF"), 34) then
                    over := true;
                end if;
            end if;
        end if;

        if over then
            flags := "10000";
            if uns = '1' then
                if neg = '1' then
                    res := x"00000000";
                else
                    res := x"FFFFFFFF";
                end if;
            else
                if neg = '1' then
                    res := x"80000000";
                else
                    res := x"7FFFFFFF";
                end if;
            end if;
        else
            flags(0) := g or st;
            if neg = '1' then
                res := std_logic_vector((not ival(31 downto 0)) + 1);
            else
                res := std_logic_vector(ival(31 downto 0));
            end if;
        end if;
        return flags & res;
    end function;

end package body;

-- ---------------------------------------------------------------------------
-- Compressed instruction expander (Zca + Zcf). Illegal encodings give zero.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decompressor is
    port(
        ci  : in  std_logic_vector(15 downto 0);
        ins : out std_logic_vector(31 downto 0)
    );
end decompressor;

architecture rtl of decompressor is
    subtype word is std_logic_vector(31 downto 0);
    subtype reg is std_logic_vector(4 downto 0);
    subtype f3_t is std_logic_vector(2 downto 0);
    subtype op_t is std_logic_vector(6 downto 0);

    constant OPIMM : op_t := "0010011";
    constant OPR   : op_t := "0110011";
    constant LOAD  : op_t := "0000011";
    constant STORE : op_t := "0100011";
    constant LOADF : op_t := "0000111";
    constant STORF : op_t := "0100111";

    function itype(imm : std_logic_vector(11 downto 0); rs1 : reg; f3 : f3_t; rd : reg; op : op_t) return word is
    begin
        return imm & rs1 & f3 & rd & op;
    end function;

    function stype(imm : std_logic_vector(11 downto 0); rs2 : reg; rs1 : reg; f3 : f3_t; op : op_t) return word is
    begin
        return imm(11 downto 5) & rs2 & rs1 & f3 & imm(4 downto 0) & op;
    end function;

    function rtype(f7 : op_t; rs2 : reg; rs1 : reg; f3 : f3_t; rd : reg) return word is
    begin
        return f7 & rs2 & rs1 & f3 & rd & OPR;
    end function;

    function btype(imm : std_logic_vector(12 downto 0); rs1 : reg; f3 : f3_t) return word is
    begin
        return imm(12) & imm(10 downto 5) & "00000" & rs1 & f3 & imm(4 downto 1) & imm(11) & "1100011";
    end function;

    function jtype(imm : std_logic_vector(20 downto 0); rd : reg) return word is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) & imm(19 downto 12) & rd & "1101111";
    end function;
begin
    process(all)
        variable r, rd, rs2, rdp, rs1p : reg;
        variable f3 : f3_t;
        variable imm6 : std_logic_vector(5 downto 0);
        variable imm12, uimm_w, uimm_lsp, uimm_ssp, imm_sp : std_logic_vector(11 downto 0);
        variable j12 : std_logic_vector(11 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
        variable b9 : std_logic_vector(8 downto 0);
        variable b13 : std_logic_vector(12 downto 0);
        variable sp10 : std_logic_vector(9 downto 0);
        variable lui20 : std_logic_vector(19 downto 0);
        variable res : word;
    begin
        res := (others => '0');
        f3 := ci(15 downto 13);
        rd := ci(11 downto 7);
        r := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        imm6 := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(imm6), 12));
        uimm_w := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        uimm_lsp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        uimm_ssp := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
        j12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        j21 := std_logic_vector(resize(signed(j12), 21));
        b9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13 := std_logic_vector(resize(signed(b9), 13));
        sp10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        imm_sp := std_logic_vector(resize(signed(sp10), 12));
        lui20 := std_logic_vector(resize(signed(imm6), 20));

        case ci(1 downto 0) is
            when "00" =>
                case f3 is
                    when "000" =>
                        if ci(12 downto 5) /= "00000000" then
                            res := itype("00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00",
                                         "00010", "000", rdp, OPIMM);
                        end if;
                    when "010" => res := itype(uimm_w, rs1p, "010", rdp, LOAD);
                    when "011" => res := itype(uimm_w, rs1p, "010", rdp, LOADF);
                    when "110" => res := stype(uimm_w, rdp, rs1p, "010", STORE);
                    when "111" => res := stype(uimm_w, rdp, rs1p, "010", STORF);
                    when others => null;
                end case;
            when "01" =>
                case f3 is
                    when "000" => res := itype(imm12, r, "000", rd, OPIMM);
                    when "001" => res := jtype(j21, "00001");
                    when "010" => res := itype(imm12, "00000", "000", rd, OPIMM);
                    when "011" =>
                        if rd = "00010" then
                            if imm6 /= "000000" then
                                res := itype(imm_sp, "00010", "000", "00010", OPIMM);
                            end if;
                        elsif imm6 /= "000000" or rd = "00000" then
                            res := lui20 & rd & "0110111";
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    res := itype("0000000" & rs2, rs1p, "101", rs1p, OPIMM);
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    res := itype("0100000" & rs2, rs1p, "101", rs1p, OPIMM);
                                end if;
                            when "10" => res := itype(imm12, rs1p, "111", rs1p, OPIMM);
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => res := rtype("0100000", rdp, rs1p, "000", rs1p);
                                        when "01" => res := rtype("0000000", rdp, rs1p, "100", rs1p);
                                        when "10" => res := rtype("0000000", rdp, rs1p, "110", rs1p);
                                        when others => res := rtype("0000000", rdp, rs1p, "111", rs1p);
                                    end case;
                                end if;
                        end case;
                    when "101" => res := jtype(j21, "00000");
                    when "110" => res := btype(b13, rs1p, "000");
                    when others => res := btype(b13, rs1p, "001");
                end case;
            when "10" =>
                case f3 is
                    when "000" =>
                        if ci(12) = '0' then
                            res := itype("0000000" & rs2, r, "001", rd, OPIMM);
                        end if;
                    when "010" =>
                        if rd /= "00000" then
                            res := itype(uimm_lsp, "00010", "010", rd, LOAD);
                        end if;
                    when "011" => res := itype(uimm_lsp, "00010", "010", rd, LOADF);
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if r /= "00000" then
                                    res := itype(x"000", r, "000", "00000", "1100111");
                                end if;
                            else
                                res := rtype("0000000", rs2, "00000", "000", rd);
                            end if;
                        else
                            if rs2 = "00000" then
                                if r = "00000" then
                                    res := x"00100073";
                                else
                                    res := itype(x"000", r, "000", "00001", "1100111");
                                end if;
                            else
                                res := rtype("0000000", rs2, r, "000", rd);
                            end if;
                        end if;
                    when "110" => res := stype(uimm_ssp, rs2, "00010", "010", STORE);
                    when "111" => res := stype(uimm_ssp, rs2, "00010", "010", STORF);
                    when others => null;
                end case;
            when others => null;
        end case;
        ins <= res;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Integer register file with write-through bypass
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_regfile is
    port(
        clk, rst : in std_logic;
        we       : in std_logic;
        waddr    : in std_logic_vector(4 downto 0);
        wdata    : in std_logic_vector(31 downto 0);
        ra1, ra2 : in std_logic_vector(4 downto 0);
        rd1, rd2 : out std_logic_vector(31 downto 0)
    );
end int_regfile;

architecture rtl of int_regfile is
    type bank_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : bank_t;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and waddr /= "00000" then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process;

    process(all)
    begin
        if ra1 = "00000" then
            rd1 <= (others => '0');
        elsif we = '1' and waddr = ra1 then
            rd1 <= wdata;
        else
            rd1 <= regs(to_integer(unsigned(ra1)));
        end if;
        if ra2 = "00000" then
            rd2 <= (others => '0');
        elsif we = '1' and waddr = ra2 then
            rd2 <= wdata;
        else
            rd2 <= regs(to_integer(unsigned(ra2)));
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Floating-point register file (f0 is an ordinary register)
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_regfile is
    port(
        clk, rst      : in std_logic;
        we            : in std_logic;
        waddr         : in std_logic_vector(4 downto 0);
        wdata         : in std_logic_vector(31 downto 0);
        ra1, ra2, ra3 : in std_logic_vector(4 downto 0);
        rd1, rd2, rd3 : out std_logic_vector(31 downto 0)
    );
end fp_regfile;

architecture rtl of fp_regfile is
    type bank_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : bank_t;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process;

    process(all)
    begin
        if we = '1' and waddr = ra1 then
            rd1 <= wdata;
        else
            rd1 <= regs(to_integer(unsigned(ra1)));
        end if;
        if we = '1' and waddr = ra2 then
            rd2 <= wdata;
        else
            rd2 <= regs(to_integer(unsigned(ra2)));
        end if;
        if we = '1' and waddr = ra3 then
            rd3 <= wdata;
        else
            rd3 <= regs(to_integer(unsigned(ra3)));
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Iterative integer divider (restoring, one bit per cycle)
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk, rst  : in std_logic;
        start     : in std_logic;
        is_signed : in std_logic;
        is_rem    : in std_logic;
        a, b      : in std_logic_vector(31 downto 0);
        done      : out std_logic;
        result    : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state : state_t;
    signal quo, remd, dvs : unsigned(31 downto 0);
    signal neg_q, neg_r : std_logic;
    signal count : integer range 0 to 31;
begin
    process(clk, rst)
        variable trial : unsigned(32 downto 0);
        variable diff : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            quo <= (others => '0');
            remd <= (others => '0');
            dvs <= (others => '0');
            neg_q <= '0';
            neg_r <= '0';
            count <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        count <= 0;
                        if unsigned(b) = 0 then
                            quo <= (others => '1');
                            remd <= unsigned(a);
                            neg_q <= '0';
                            neg_r <= '0';
                            state <= S_DONE;
                        else
                            if is_signed = '1' and a(31) = '1' then
                                quo <= (not unsigned(a)) + 1;
                            else
                                quo <= unsigned(a);
                            end if;
                            if is_signed = '1' and b(31) = '1' then
                                dvs <= (not unsigned(b)) + 1;
                            else
                                dvs <= unsigned(b);
                            end if;
                            remd <= (others => '0');
                            neg_q <= is_signed and (a(31) xor b(31));
                            neg_r <= is_signed and a(31);
                            state <= S_RUN;
                        end if;
                    end if;
                when S_RUN =>
                    trial := remd & quo(31);
                    diff := trial - resize(dvs, 33);
                    if trial >= resize(dvs, 33) then
                        remd <= diff(31 downto 0);
                        quo <= quo(30 downto 0) & '1';
                    else
                        remd <= trial(31 downto 0);
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    if count = 31 then
                        state <= S_DONE;
                    else
                        count <= count + 1;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    process(all)
        variable v : unsigned(31 downto 0);
        variable n : std_logic;
    begin
        if is_rem = '1' then
            v := remd;
            n := neg_r;
        else
            v := quo;
            n := neg_q;
        end if;
        if n = '1' then
            v := (not v) + 1;
        end if;
        result <= std_logic_vector(v);
        if state = S_DONE then
            done <= '1';
        else
            done <= '0';
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
-- Multicycle FPU: fused a*b+c, divide, square root, integer to float
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fp_pkg.all;

entity fpu_unit is
    port(
        clk, rst : in std_logic;
        start    : in std_logic;
        op       : in std_logic_vector(1 downto 0); -- 00 fma, 01 div, 10 sqrt, 11 int->fp
        a, b, c  : in std_logic_vector(31 downto 0);
        int_in   : in std_logic_vector(31 downto 0);
        int_uns  : in std_logic;
        rm       : in std_logic_vector(2 downto 0);
        done     : out std_logic;
        result   : out std_logic_vector(31 downto 0);
        flags    : out std_logic_vector(4 downto 0)
    );
end fpu_unit;

architecture rtl of fpu_unit is
    type state_t is (S_IDLE, S_ALIGN, S_DIV, S_SQRT, S_DONE);
    signal state : state_t;

    signal xm, ym, rmag : unsigned(76 downto 0);
    signal xe, ye, re : exp_t;
    signal xs, ys, rs : std_logic;
    signal rmode : std_logic_vector(2 downto 0);
    signal use_spec : std_logic;
    signal spec_res : std_logic_vector(31 downto 0);
    signal spec_flags : std_logic_vector(4 downto 0);

    signal drem, dvs : unsigned(24 downto 0);
    signal quo : unsigned(26 downto 0);
    signal rad : unsigned(53 downto 0);
    signal srem : unsigned(29 downto 0);
    signal count : integer range 0 to 26;
begin
    process(clk, rst)
        variable ua, ub, uc : fp_t;
        variable ps : std_logic;
        variable pzinf, pinf : boolean;
        variable prod : unsigned(47 downto 0);
        variable mag32 : unsigned(31 downto 0);
        variable big, small, shifted, sum : unsigned(76 downto 0);
        variable d : integer range 0 to 4095;
        variable sbig, ssmall : std_logic;
        variable trial, nrem : unsigned(24 downto 0);
        variable qn : unsigned(26 downto 0);
        variable sr, st_trial : unsigned(29 downto 0);
        variable esq : signed(11 downto 0);
        variable msq : unsigned(24 downto 0);
        variable sticky : std_logic;

        procedure special(res : std_logic_vector(31 downto 0); fl : std_logic_vector(4 downto 0)) is
        begin
            use_spec <= '1';
            spec_res <= res;
            spec_flags <= fl;
            state <= S_DONE;
        end procedure;
    begin
        if rst = '1' then
            state <= S_IDLE;
            xm <= (others => '0');
            ym <= (others => '0');
            rmag <= (others => '0');
            xe <= 0;
            ye <= 0;
            re <= 0;
            xs <= '0';
            ys <= '0';
            rs <= '0';
            rmode <= "000";
            use_spec <= '0';
            spec_res <= (others => '0');
            spec_flags <= (others => '0');
            drem <= (others => '0');
            dvs <= (others => '0');
            quo <= (others => '0');
            rad <= (others => '0');
            srem <= (others => '0');
            count <= 0;
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        ua := unpack(a);
                        ub := unpack(b);
                        uc := unpack(c);
                        rmode <= rm;
                        use_spec <= '0';
                        count <= 0;
                        ps := ua.s xor ub.s;
                        case op is
                            when "00" =>
                                pzinf := (ua.inf and ub.zero) or (ub.inf and ua.zero);
                                pinf := ua.inf or ub.inf;
                                if ua.nan or ub.nan or uc.nan or pzinf then
                                    if ua.snan or ub.snan or uc.snan or pzinf then
                                        special(CANON_NAN, "10000");
                                    else
                                        special(CANON_NAN, "00000");
                                    end if;
                                elsif pinf and uc.inf and uc.s /= ps then
                                    special(CANON_NAN, "10000");
                                elsif pinf then
                                    special(ps & "1111111100000000000000000000000", "00000");
                                elsif uc.inf then
                                    special(uc.s & "1111111100000000000000000000000", "00000");
                                else
                                    prod := ua.m * ub.m;
                                    xm <= shift_left(resize(prod, 77), 26);
                                    xe <= ua.e + ub.e - 26;
                                    xs <= ps;
                                    ym <= shift_left(resize(uc.m, 77), 50);
                                    ye <= uc.e - 50;
                                    ys <= uc.s;
                                    state <= S_ALIGN;
                                end if;
                            when "01" =>
                                if ua.nan or ub.nan then
                                    if ua.snan or ub.snan then
                                        special(CANON_NAN, "10000");
                                    else
                                        special(CANON_NAN, "00000");
                                    end if;
                                elsif (ua.inf and ub.inf) or (ua.zero and ub.zero) then
                                    special(CANON_NAN, "10000");
                                elsif ua.inf then
                                    special(ps & "1111111100000000000000000000000", "00000");
                                elsif ub.inf or ua.zero then
                                    special(ps & "0000000000000000000000000000000", "00000");
                                elsif ub.zero then
                                    special(ps & "1111111100000000000000000000000", "01000");
                                else
                                    drem <= resize(ua.m, 25);
                                    dvs <= resize(ub.m, 25);
                                    quo <= (others => '0');
                                    re <= ua.e - ub.e - 27;
                                    rs <= ps;
                                    state <= S_DIV;
                                end if;
                            when "10" =>
                                if ua.nan then
                                    if ua.snan then
                                        special(CANON_NAN, "10000");
                                    else
                                        special(CANON_NAN, "00000");
                                    end if;
                                elsif ua.zero then
                                    special(a, "00000");
                                elsif ua.s = '1' then
                                    special(CANON_NAN, "10000");
                                elsif ua.inf then
                                    special(a, "00000");
                                else
                                    esq := to_signed(ua.e, 12);
                                    if esq(0) = '1' then
                                        msq := ua.m & '0';
                                        esq := esq - 1;
                                    else
                                        msq := '0' & ua.m;
                                    end if;
                                    esq := shift_right(esq - 28, 1) - 1;
                                    re <= to_integer(esq);
                                    rs <= '0';
                                    rad <= '0' & msq & "0000000000000000000000000000";
                                    srem <= (others => '0');
                                    quo <= (others => '0');
                                    state <= S_SQRT;
                                end if;
                            when others =>
                                if int_uns = '0' and int_in(31) = '1' then
                                    mag32 := (not unsigned(int_in)) + 1;
                                    rs <= '1';
                                else
                                    mag32 := unsigned(int_in);
                                    rs <= '0';
                                end if;
                                rmag <= resize(mag32, 77);
                                re <= 0;
                                state <= S_DONE;
                        end case;
                    end if;

                when S_ALIGN =>
                    state <= S_DONE;
                    if xm = 0 and ym = 0 then
                        rmag <= (others => '0');
                        re <= 0;
                        if xs = ys then
                            rs <= xs;
                        elsif rmode = "010" then
                            rs <= '1';
                        else
                            rs <= '0';
                        end if;
                    elsif xm = 0 then
                        rmag <= ym;
                        re <= ye;
                        rs <= ys;
                    elsif ym = 0 then
                        rmag <= xm;
                        re <= xe;
                        rs <= xs;
                    else
                        if xe >= ye then
                            big := xm;
                            small := ym;
                            sbig := xs;
                            ssmall := ys;
                            d := xe - ye;
                            re <= xe;
                        else
                            big := ym;
                            small := xm;
                            sbig := ys;
                            ssmall := xs;
                            d := ye - xe;
                            re <= ye;
                        end if;
                        if d > 77 then
                            d := 77;
                        end if;
                        shifted := shift_right(small, d);
                        if shift_left(shifted, d) /= small then
                            shifted(0) := '1';
                        end if;
                        if sbig = ssmall then
                            sum := big + shifted;
                            rs <= sbig;
                        elsif big >= shifted then
                            sum := big - shifted;
                            rs <= sbig;
                            if big = shifted then
                                if rmode = "010" then
                                    rs <= '1';
                                else
                                    rs <= '0';
                                end if;
                            end if;
                        else
                            sum := shifted - big;
                            rs <= ssmall;
                        end if;
                        rmag <= sum;
                    end if;

                when S_DIV =>
                    qn := quo(25 downto 0) & '0';
                    if drem >= dvs then
                        trial := drem - dvs;
                        qn(0) := '1';
                    else
                        trial := drem;
                    end if;
                    quo <= qn;
                    nrem := trial(23 downto 0) & '0';
                    drem <= nrem;
                    if count = 26 then
                        sticky := '0';
                        if trial /= 0 then
                            sticky := '1';
                        end if;
                        rmag <= resize(qn & sticky, 77);
                        state <= S_DONE;
                    else
                        count <= count + 1;
                    end if;

                when S_SQRT =>
                    sr := srem(27 downto 0) & rad(53 downto 52);
                    st_trial := '0' & quo & "01";
                    if sr >= st_trial then
                        sr := sr - st_trial;
                        qn := quo(25 downto 0) & '1';
                    else
                        qn := quo(25 downto 0) & '0';
                    end if;
                    srem <= sr;
                    quo <= qn;
                    rad <= rad(51 downto 0) & "00";
                    if count = 26 then
                        sticky := '0';
                        if sr /= 0 then
                            sticky := '1';
                        end if;
                        rmag <= resize(qn & sticky, 77);
                        state <= S_DONE;
                    else
                        count <= count + 1;
                    end if;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    process(all)
        variable r : std_logic_vector(36 downto 0);
    begin
        r := round_pack(rs, re, rmag, rmode);
        if use_spec = '1' then
            result <= spec_res;
            flags <= spec_flags;
        else
            result <= r(31 downto 0);
            flags <= r(36 downto 32);
        end if;
        if state = S_DONE then
            done <= '1';
        else
            done <= '0';
        end if;
    end process;
end rtl;

-- ---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fp_pkg.all;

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

    -- IF
    signal pc : unsigned(31 downto 0);
    -- IF/ID
    signal ifid_valid : std_logic;
    signal ifid_instr : word;
    signal ifid_pc : unsigned(31 downto 0);
    -- ID
    signal cexp, id_instr, id_raw : word;
    signal id_c : std_logic;
    signal x_rd1, x_rd2, f_rd1, f_rd2, f_rd3 : word;
    signal load_use : std_logic;
    -- ID/EX
    signal idex_valid, idex_c : std_logic;
    signal idex_instr, idex_raw : word;
    signal idex_pc : unsigned(31 downto 0);
    signal idex_x1, idex_x2, idex_f1, idex_f2, idex_f3 : word;
    -- EX
    signal op_x1, op_x2, op_f1, op_f2, op_f3 : word;
    signal ex_result, ex_addr, ex_store_data : word;
    signal ex_wx, ex_wf, ex_load, ex_store : std_logic;
    signal ex_trap, ex_jump, ex_mret : std_logic;
    signal ex_cause, ex_tval : word;
    signal ex_target : unsigned(31 downto 0);
    signal ex_need_div, ex_need_fpu : std_logic;
    signal ex_flags : std_logic_vector(4 downto 0);
    signal ex_csr_we : std_logic;
    signal ex_csr_wdata : word;
    signal ex_stall, ex_commit, ex_ok, redirect : std_logic;
    signal redirect_pc : unsigned(31 downto 0);
    -- units
    signal div_start, div_done, fpu_start, fpu_done, int_uns : std_logic;
    signal div_result, fpu_result : word;
    signal fpu_flags : std_logic_vector(4 downto 0);
    signal fpu_op : std_logic_vector(1 downto 0);
    signal fpu_a, fpu_b, fpu_c : word;
    signal eff_rm : std_logic_vector(2 downto 0);
    -- EX/MEM
    signal exmem_valid, exmem_wx, exmem_wf, exmem_load, exmem_store : std_logic;
    signal exmem_rd : std_logic_vector(4 downto 0);
    signal exmem_f3 : std_logic_vector(2 downto 0);
    signal exmem_result, exmem_addr, exmem_sdata : word;
    signal mem_value : word;
    -- MEM/WB
    signal memwb_wx, memwb_wf : std_logic;
    signal memwb_rd : std_logic_vector(4 downto 0);
    signal memwb_value : word;
    -- CSRs
    signal st_mie, st_mpie : std_logic;
    signal st_fs : std_logic_vector(1 downto 0);
    signal fflags : std_logic_vector(4 downto 0);
    signal frm : std_logic_vector(2 downto 0);
    signal mtvec, mscratch, mepc, mcause, mtval : word;
    signal mcycle, minstret : unsigned(63 downto 0);
begin

    instr_addr <= std_logic_vector(pc);

    -- ---------------- ID ----------------
    u_dec : entity work.decompressor
        port map(ci => ifid_instr(15 downto 0), ins => cexp);

    process(all)
    begin
        if ifid_instr(1 downto 0) = "11" then
            id_instr <= ifid_instr;
            id_raw <= ifid_instr;
            id_c <= '0';
        else
            id_instr <= cexp;
            id_raw <= x"0000" & ifid_instr(15 downto 0);
            id_c <= '1';
        end if;
    end process;

    u_xrf : entity work.int_regfile
        port map(clk => clk, rst => rst, we => memwb_wx, waddr => memwb_rd, wdata => memwb_value,
                 ra1 => id_instr(19 downto 15), ra2 => id_instr(24 downto 20),
                 rd1 => x_rd1, rd2 => x_rd2);

    u_frf : entity work.fp_regfile
        port map(clk => clk, rst => rst, we => memwb_wf, waddr => memwb_rd, wdata => memwb_value,
                 ra1 => id_instr(19 downto 15), ra2 => id_instr(24 downto 20),
                 ra3 => id_instr(31 downto 27),
                 rd1 => f_rd1, rd2 => f_rd2, rd3 => f_rd3);

    process(all)
        variable rd : std_logic_vector(4 downto 0);
    begin
        load_use <= '0';
        rd := idex_instr(11 downto 7);
        if idex_valid = '1' and ifid_valid = '1' then
            if idex_instr(6 downto 0) = "0000011" then
                if rd /= "00000" and (rd = id_instr(19 downto 15) or rd = id_instr(24 downto 20)) then
                    load_use <= '1';
                end if;
            elsif idex_instr(6 downto 0) = "0000111" then
                if rd = id_instr(19 downto 15) or rd = id_instr(24 downto 20)
                   or rd = id_instr(31 downto 27) then
                    load_use <= '1';
                end if;
            end if;
        end if;
    end process;

    -- ---------------- Forwarding ----------------
    process(all)
        variable r1, r2, r3 : std_logic_vector(4 downto 0);
    begin
        r1 := idex_instr(19 downto 15);
        r2 := idex_instr(24 downto 20);
        r3 := idex_instr(31 downto 27);

        op_x1 <= idex_x1;
        if exmem_wx = '1' and exmem_rd = r1 and r1 /= "00000" then
            op_x1 <= exmem_result;
        elsif memwb_wx = '1' and memwb_rd = r1 and r1 /= "00000" then
            op_x1 <= memwb_value;
        end if;

        op_x2 <= idex_x2;
        if exmem_wx = '1' and exmem_rd = r2 and r2 /= "00000" then
            op_x2 <= exmem_result;
        elsif memwb_wx = '1' and memwb_rd = r2 and r2 /= "00000" then
            op_x2 <= memwb_value;
        end if;

        op_f1 <= idex_f1;
        if exmem_wf = '1' and exmem_rd = r1 then
            op_f1 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = r1 then
            op_f1 <= memwb_value;
        end if;

        op_f2 <= idex_f2;
        if exmem_wf = '1' and exmem_rd = r2 then
            op_f2 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = r2 then
            op_f2 <= memwb_value;
        end if;

        op_f3 <= idex_f3;
        if exmem_wf = '1' and exmem_rd = r3 then
            op_f3 <= exmem_result;
        elsif memwb_wf = '1' and memwb_rd = r3 then
            op_f3 <= memwb_value;
        end if;
    end process;

    -- ---------------- Iterative units ----------------
    u_div : entity work.int_divider
        port map(clk => clk, rst => rst, start => div_start,
                 is_signed => not idex_instr(12), is_rem => idex_instr(13),
                 a => op_x1, b => op_x2, done => div_done, result => div_result);

    int_uns <= idex_instr(20);

    u_fpu : entity work.fpu_unit
        port map(clk => clk, rst => rst, start => fpu_start, op => fpu_op,
                 a => fpu_a, b => fpu_b, c => fpu_c, int_in => op_x1, int_uns => int_uns,
                 rm => eff_rm, done => fpu_done, result => fpu_result, flags => fpu_flags);

    eff_rm <= frm when idex_instr(14 downto 12) = "111" else idex_instr(14 downto 12);

    -- FPU operand selection
    process(all)
        variable op : std_logic_vector(6 downto 0);
        variable f7 : std_logic_vector(6 downto 0);
    begin
        op := idex_instr(6 downto 0);
        f7 := idex_instr(31 downto 25);
        fpu_op <= "00";
        fpu_a <= op_f1;
        fpu_b <= op_f2;
        fpu_c <= op_f3;
        if op = "1010011" then
            case f7 is
                when "0000000" => -- add
                    fpu_b <= x"3F800000";
                    fpu_c <= op_f2;
                when "0000100" => -- sub
                    fpu_b <= x"3F800000";
                    fpu_c <= (not op_f2(31)) & op_f2(30 downto 0);
                when "0001000" => -- mul
                    fpu_c <= (op_f1(31) xor op_f2(31)) & "0000000000000000000000000000000";
                when "0001100" => fpu_op <= "01";
                when "0101100" => fpu_op <= "10";
                when "1101000" => fpu_op <= "11";
                when others => null;
            end case;
        else
            -- FNMSUB / FNMADD negate the product
            if op = "1001011" or op = "1001111" then
                fpu_a <= (not op_f1(31)) & op_f1(30 downto 0);
            end if;
            -- FMSUB / FNMADD negate the addend
            if op = "1000111" or op = "1001111" then
                fpu_c <= (not op_f3(31)) & op_f3(30 downto 0);
            end if;
        end if;
    end process;

    -- ---------------- EX ----------------
    process(all)
        variable ins, a, b, res, addr : word;
        variable op, f7 : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable r2f, r1f : std_logic_vector(4 downto 0);
        variable imm_i, imm_s, imm_b, imm_u, imm_j : unsigned(31 downto 0);
        variable link, target : unsigned(31 downto 0);
        variable illegal, wx, wf, ld, st, jump, mret, need_div, need_fpu : std_logic;
        variable trap : std_logic;
        variable cause, tval : word;
        variable flags : std_logic_vector(4 downto 0);
        variable taken : boolean;
        -- ALU
        variable alu_b : word;
        variable alu_ok : boolean;
        variable alu_r : word;
        variable sh : integer range 0 to 31;
        variable cnt : integer range 0 to 32;
        variable found : boolean;
        variable onehot : unsigned(31 downto 0);
        variable ma, mb : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        -- CSR
        variable csr_a : std_logic_vector(11 downto 0);
        variable csr_old, csr_src, csr_new : word;
        variable csr_ok, csr_wr, csr_fp : boolean;
        -- FP
        variable fa, fb : word;
        variable nan_a, nan_b, snan_a, snan_b, both_zero, eq, lt, tlt : boolean;
        variable cvt : std_logic_vector(36 downto 0);
        variable use_rm, fp_ok : boolean;
        variable cls : integer range 0 to 9;
    begin
        ins := idex_instr;
        op := ins(6 downto 0);
        f3 := ins(14 downto 12);
        f7 := ins(31 downto 25);
        r1f := ins(19 downto 15);
        r2f := ins(24 downto 20);
        a := op_x1;
        b := op_x2;
        fa := op_f1;
        fb := op_f2;
        imm_i := unsigned(resize(signed(ins(31 downto 20)), 32));
        imm_s := unsigned(resize(signed(std_logic_vector'(ins(31 downto 25) & ins(11 downto 7))), 32));
        imm_b := unsigned(resize(signed(std_logic_vector'(ins(31) & ins(7) & ins(30 downto 25)
                                                          & ins(11 downto 8) & '0')), 32));
        imm_u := unsigned(std_logic_vector'(ins(31 downto 12) & x"000"));
        imm_j := unsigned(resize(signed(std_logic_vector'(ins(31) & ins(19 downto 12) & ins(20)
                                                          & ins(30 downto 21) & '0')), 32));
        if idex_c = '1' then
            link := idex_pc + 2;
        else
            link := idex_pc + 4;
        end if;

        res := (others => '0');
        addr := std_logic_vector(unsigned(a) + imm_i);
        target := idex_pc + imm_b;
        illegal := '0';
        wx := '0';
        wf := '0';
        ld := '0';
        st := '0';
        jump := '0';
        mret := '0';
        need_div := '0';
        need_fpu := '0';
        trap := '0';
        cause := (others => '0');
        tval := (others => '0');
        flags := "00000";
        csr_wr := false;
        csr_new := (others => '0');
        taken := false;

        -- integer ALU (register and immediate forms)
        alu_ok := false;
        alu_r := (others => '0');
        if op = "0010011" then
            alu_b := std_logic_vector(imm_i);
        else
            alu_b := b;
        end if;
        sh := to_integer(unsigned(alu_b(4 downto 0)));
        onehot := shift_left(to_unsigned(1, 32), sh);

        if op = "0110011" or (op = "0010011" and (f3 = "001" or f3 = "101")) then
            case f7 is
                when "0000000" =>
                    case f3 is
                        when "000" => alu_r := std_logic_vector(unsigned(a) + unsigned(alu_b)); alu_ok := true;
                        when "001" => alu_r := std_logic_vector(shift_left(unsigned(a), sh)); alu_ok := true;
                        when "010" =>
                            if signed(a) < signed(alu_b) then alu_r(0) := '1'; end if;
                            alu_ok := true;
                        when "011" =>
                            if unsigned(a) < unsigned(alu_b) then alu_r(0) := '1'; end if;
                            alu_ok := true;
                        when "100" => alu_r := a xor alu_b; alu_ok := true;
                        when "101" => alu_r := std_logic_vector(shift_right(unsigned(a), sh)); alu_ok := true;
                        when "110" => alu_r := a or alu_b; alu_ok := true;
                        when others => alu_r := a and alu_b; alu_ok := true;
                    end case;
                when "0100000" =>
                    case f3 is
                        when "000" => alu_r := std_logic_vector(unsigned(a) - unsigned(alu_b)); alu_ok := true;
                        when "101" => alu_r := std_logic_vector(shift_right(signed(a), sh)); alu_ok := true;
                        when "111" => alu_r := a and (not alu_b); alu_ok := op = "0110011";
                        when "110" => alu_r := a or (not alu_b); alu_ok := op = "0110011";
                        when "100" => alu_r := a xnor alu_b; alu_ok := op = "0110011";
                        when others => null;
                    end case;
                when "0010000" =>
                    if op = "0110011" then
                        case f3 is
                            when "010" =>
                                alu_r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b)); alu_ok := true;
                            when "100" =>
                                alu_r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b)); alu_ok := true;
                            when "110" =>
                                alu_r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b)); alu_ok := true;
                            when others => null;
                        end case;
                    end if;
                when "0000101" =>
                    if op = "0110011" then
                        case f3 is
                            when "100" =>
                                if signed(a) < signed(b) then alu_r := a; else alu_r := b; end if;
                                alu_ok := true;
                            when "101" =>
                                if unsigned(a) < unsigned(b) then alu_r := a; else alu_r := b; end if;
                                alu_ok := true;
                            when "110" =>
                                if signed(a) < signed(b) then alu_r := b; else alu_r := a; end if;
                                alu_ok := true;
                            when "111" =>
                                if unsigned(a) < unsigned(b) then alu_r := b; else alu_r := a; end if;
                                alu_ok := true;
                            when others => null;
                        end case;
                    end if;
                when "0000100" =>
                    if op = "0110011" and f3 = "100" and r2f = "00000" then
                        alu_r := x"0000" & a(15 downto 0);
                        alu_ok := true;
                    end if;
                when "0000111" =>
                    if op = "0110011" and f3 = "101" then
                        if unsigned(b) /= 0 then alu_r := a; end if;
                        alu_ok := true;
                    elsif op = "0110011" and f3 = "111" then
                        if unsigned(b) = 0 then alu_r := a; end if;
                        alu_ok := true;
                    end if;
                when "0110000" =>
                    if f3 = "101" then
                        alu_r := std_logic_vector(rotate_right(unsigned(a), sh));
                        alu_ok := true;
                    elsif f3 = "001" and op = "0110011" then
                        alu_r := std_logic_vector(rotate_left(unsigned(a), sh));
                        alu_ok := true;
                    elsif f3 = "001" then
                        cnt := 0;
                        found := false;
                        case r2f is
                            when "00000" => -- clz
                                for i in 31 downto 0 loop
                                    if a(i) = '1' then found := true; end if;
                                    if not found then cnt := cnt + 1; end if;
                                end loop;
                                alu_r := std_logic_vector(to_unsigned(cnt, 32));
                                alu_ok := true;
                            when "00001" => -- ctz
                                for i in 0 to 31 loop
                                    if a(i) = '1' then found := true; end if;
                                    if not found then cnt := cnt + 1; end if;
                                end loop;
                                alu_r := std_logic_vector(to_unsigned(cnt, 32));
                                alu_ok := true;
                            when "00010" => -- cpop
                                for i in 0 to 31 loop
                                    if a(i) = '1' then cnt := cnt + 1; end if;
                                end loop;
                                alu_r := std_logic_vector(to_unsigned(cnt, 32));
                                alu_ok := true;
                            when "00100" =>
                                alu_r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                                alu_ok := true;
                            when "00101" =>
                                alu_r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                                alu_ok := true;
                            when others => null;
                        end case;
                    end if;
                when "0100100" =>
                    if f3 = "001" then
                        alu_r := a and (not std_logic_vector(onehot));
                        alu_ok := true;
                    elsif f3 = "101" then
                        alu_r(0) := a(sh);
                        alu_ok := true;
                    end if;
                when "0110100" =>
                    if f3 = "001" then
                        alu_r := a xor std_logic_vector(onehot);
                        alu_ok := true;
                    elsif f3 = "101" and op = "0010011" and r2f = "11000" then
                        alu_r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                        alu_ok := true;
                    end if;
                when "0010100" =>
                    if f3 = "001" then
                        alu_r := a or std_logic_vector(onehot);
                        alu_ok := true;
                    elsif f3 = "101" and op = "0010011" and r2f = "00111" then
                        for i in 0 to 3 loop
                            if unsigned(a(8 * i + 7 downto 8 * i)) /= 0 then
                                alu_r(8 * i + 7 downto 8 * i) := x"FF";
                            end if;
                        end loop;
                        alu_ok := true;
                    end if;
                when others => null;
            end case;
        elsif op = "0010011" then
            alu_ok := true;
            case f3 is
                when "000" => alu_r := std_logic_vector(unsigned(a) + imm_i);
                when "010" =>
                    if signed(a) < signed(alu_b) then alu_r(0) := '1'; end if;
                when "011" =>
                    if unsigned(a) < unsigned(alu_b) then alu_r(0) := '1'; end if;
                when "100" => alu_r := a xor alu_b;
                when "110" => alu_r := a or alu_b;
                when others => alu_r := a and alu_b;
            end case;
        end if;

        -- multiplier
        if (f3 = "001" or f3 = "010") then
            ma := signed(std_logic_vector'(a(31) & a));
        else
            ma := signed(std_logic_vector'('0' & a));
        end if;
        if f3 = "001" then
            mb := signed(std_logic_vector'(b(31) & b));
        else
            mb := signed(std_logic_vector'('0' & b));
        end if;
        prod := ma * mb;

        -- CSR read
        csr_a := ins(31 downto 20);
        csr_old := (others => '0');
        csr_ok := true;
        csr_fp := false;
        case csr_a is
            when x"001" => csr_old(4 downto 0) := fflags; csr_fp := true;
            when x"002" => csr_old(2 downto 0) := frm; csr_fp := true;
            when x"003" => csr_old(7 downto 0) := frm & fflags; csr_fp := true;
            when x"300" =>
                csr_old(3) := st_mie;
                csr_old(7) := st_mpie;
                csr_old(12 downto 11) := "11";
                csr_old(14 downto 13) := st_fs;
            when x"301" => csr_old := x"40001126";
            when x"305" => csr_old := mtvec;
            when x"340" => csr_old := mscratch;
            when x"341" => csr_old := mepc;
            when x"342" => csr_old := mcause;
            when x"343" => csr_old := mtval;
            when x"304" | x"344" | x"310" => null;
            when x"B00" | x"C00" => csr_old := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => csr_old := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => csr_old := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => csr_old := std_logic_vector(minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => null;
            when others => csr_ok := false;
        end case;

        -- FP helpers
        nan_a := fa(30 downto 23) = x"FF" and unsigned(fa(22 downto 0)) /= 0;
        nan_b := fb(30 downto 23) = x"FF" and unsigned(fb(22 downto 0)) /= 0;
        snan_a := nan_a and fa(22) = '0';
        snan_b := nan_b and fb(22) = '0';
        both_zero := unsigned(fa(30 downto 0)) = 0 and unsigned(fb(30 downto 0)) = 0;
        if fa(31) /= fb(31) then
            tlt := fa(31) = '1';
        elsif fa(31) = '0' then
            tlt := unsigned(fa(30 downto 0)) < unsigned(fb(30 downto 0));
        else
            tlt := unsigned(fa(30 downto 0)) > unsigned(fb(30 downto 0));
        end if;
        eq := (fa = fb) or both_zero;
        lt := tlt and not both_zero;
        cvt := f2i(fa, r2f(0), eff_rm);
        use_rm := false;
        fp_ok := false;

        case op is
            when "0110111" =>
                wx := '1';
                res := std_logic_vector(imm_u);
            when "0010111" =>
                wx := '1';
                res := std_logic_vector(idex_pc + imm_u);
            when "1101111" =>
                wx := '1';
                res := std_logic_vector(link);
                jump := '1';
                target := idex_pc + imm_j;
            when "1100111" =>
                if f3 = "000" then
                    wx := '1';
                    res := std_logic_vector(link);
                    jump := '1';
                    target := unsigned(a) + imm_i;
                    target(0) := '0';
                else
                    illegal := '1';
                end if;
            when "1100011" =>
                case f3 is
                    when "000" => taken := a = b;
                    when "001" => taken := a /= b;
                    when "100" => taken := signed(a) < signed(b);
                    when "101" => taken := signed(a) >= signed(b);
                    when "110" => taken := unsigned(a) < unsigned(b);
                    when "111" => taken := unsigned(a) >= unsigned(b);
                    when others => illegal := '1';
                end case;
                if taken then
                    jump := '1';
                end if;
            when "0000011" =>
                if f3 = "011" or f3 = "110" or f3 = "111" then
                    illegal := '1';
                else
                    ld := '1';
                    wx := '1';
                end if;
            when "0100011" =>
                addr := std_logic_vector(unsigned(a) + imm_s);
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    st := '1';
                else
                    illegal := '1';
                end if;
            when "0010011" =>
                if alu_ok then
                    wx := '1';
                    res := alu_r;
                else
                    illegal := '1';
                end if;
            when "0110011" =>
                if f7 = "0000001" then
                    wx := '1';
                    if f3(2) = '1' then
                        need_div := '1';
                        res := div_result;
                    elsif f3 = "000" then
                        res := std_logic_vector(prod(31 downto 0));
                    else
                        res := std_logic_vector(prod(63 downto 32));
                    end if;
                elsif alu_ok then
                    wx := '1';
                    res := alu_r;
                else
                    illegal := '1';
                end if;
            when "0001111" =>
                if f3 /= "000" and f3 /= "001" then
                    illegal := '1';
                end if;
            when "1110011" =>
                if f3 = "000" then
                    if ins = x"00000073" then
                        trap := '1';
                        cause := x"0000000B";
                    elsif ins = x"00100073" then
                        trap := '1';
                        cause := x"00000003";
                        tval := std_logic_vector(idex_pc);
                    elsif ins = x"30200073" then
                        mret := '1';
                    elsif ins /= x"10500073" then -- WFI is a NOP
                        illegal := '1';
                    end if;
                elsif f3 = "100" then
                    illegal := '1';
                else
                    if f3(2) = '1' then
                        csr_src := (others => '0');
                        csr_src(4 downto 0) := r1f;
                    else
                        csr_src := a;
                    end if;
                    case f3(1 downto 0) is
                        when "01" =>
                            csr_new := csr_src;
                            csr_wr := true;
                        when "10" =>
                            csr_new := csr_old or csr_src;
                            csr_wr := r1f /= "00000";
                        when others =>
                            csr_new := csr_old and (not csr_src);
                            csr_wr := r1f /= "00000";
                    end case;
                    if not csr_ok or (csr_wr and csr_a(11 downto 10) = "11")
                       or (csr_fp and st_fs = "00") then
                        illegal := '1';
                    else
                        wx := '1';
                        res := csr_old;
                    end if;
                end if;
            when "0000111" =>
                if f3 = "010" and st_fs /= "00" then
                    ld := '1';
                    wf := '1';
                else
                    illegal := '1';
                end if;
            when "0100111" =>
                addr := std_logic_vector(unsigned(a) + imm_s);
                if f3 = "010" and st_fs /= "00" then
                    st := '1';
                else
                    illegal := '1';
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                if ins(26 downto 25) = "00" then
                    fp_ok := true;
                    use_rm := true;
                    need_fpu := '1';
                    wf := '1';
                    res := fpu_result;
                    flags := fpu_flags;
                end if;
                if not fp_ok or st_fs = "00"
                   or (use_rm and (eff_rm = "101" or eff_rm = "110" or eff_rm = "111")) then
                    illegal := '1';
                end if;
            when "1010011" =>
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        fp_ok := true;
                        use_rm := true;
                        need_fpu := '1';
                        wf := '1';
                        res := fpu_result;
                        flags := fpu_flags;
                    when "0101100" =>
                        if r2f = "00000" then
                            fp_ok := true;
                            use_rm := true;
                            need_fpu := '1';
                            wf := '1';
                            res := fpu_result;
                            flags := fpu_flags;
                        end if;
                    when "1101000" =>
                        if r2f = "00000" or r2f = "00001" then
                            fp_ok := true;
                            use_rm := true;
                            need_fpu := '1';
                            wf := '1';
                            res := fpu_result;
                            flags := fpu_flags;
                        end if;
                    when "1100000" =>
                        if r2f = "00000" or r2f = "00001" then
                            fp_ok := true;
                            use_rm := true;
                            wx := '1';
                            res := cvt(31 downto 0);
                            flags := cvt(36 downto 32);
                        end if;
                    when "0010000" =>
                        wf := '1';
                        fp_ok := true;
                        case f3 is
                            when "000" => res := fb(31) & fa(30 downto 0);
                            when "001" => res := (not fb(31)) & fa(30 downto 0);
                            when "010" => res := (fa(31) xor fb(31)) & fa(30 downto 0);
                            when others => fp_ok := false;
                        end case;
                    when "0010100" =>
                        if f3 = "000" or f3 = "001" then
                            fp_ok := true;
                            wf := '1';
                            if nan_a and nan_b then
                                res := CANON_NAN;
                            elsif nan_a then
                                res := fb;
                            elsif nan_b then
                                res := fa;
                            elsif tlt = (f3 = "000") then
                                res := fa;
                            else
                                res := fb;
                            end if;
                            if snan_a or snan_b then
                                flags := "10000";
                            end if;
                        end if;
                    when "1010000" =>
                        wx := '1';
                        fp_ok := true;
                        case f3 is
                            when "010" =>
                                if not (nan_a or nan_b) and eq then res(0) := '1'; end if;
                                if snan_a or snan_b then flags := "10000"; end if;
                            when "001" =>
                                if not (nan_a or nan_b) and lt then res(0) := '1'; end if;
                                if nan_a or nan_b then flags := "10000"; end if;
                            when "000" =>
                                if not (nan_a or nan_b) and (lt or eq) then res(0) := '1'; end if;
                                if nan_a or nan_b then flags := "10000"; end if;
                            when others => fp_ok := false;
                        end case;
                    when "1110000" =>
                        if r2f = "00000" and f3 = "000" then
                            fp_ok := true;
                            wx := '1';
                            res := fa;
                        elsif r2f = "00000" and f3 = "001" then
                            fp_ok := true;
                            wx := '1';
                            if nan_a then
                                if snan_a then cls := 8; else cls := 9; end if;
                            elsif fa(30 downto 23) = x"FF" then
                                if fa(31) = '1' then cls := 0; else cls := 7; end if;
                            elsif unsigned(fa(30 downto 0)) = 0 then
                                if fa(31) = '1' then cls := 3; else cls := 4; end if;
                            elsif fa(30 downto 23) = x"00" then
                                if fa(31) = '1' then cls := 2; else cls := 5; end if;
                            else
                                if fa(31) = '1' then cls := 1; else cls := 6; end if;
                            end if;
                            res(cls) := '1';
                        end if;
                    when "1111000" =>
                        if r2f = "00000" and f3 = "000" then
                            fp_ok := true;
                            wf := '1';
                            res := a;
                        end if;
                    when others => null;
                end case;
                if not fp_ok or st_fs = "00"
                   or (use_rm and (eff_rm = "101" or eff_rm = "110" or eff_rm = "111")) then
                    illegal := '1';
                end if;
            when others =>
                illegal := '1';
        end case;

        -- misaligned data accesses
        if illegal = '0' and (ld = '1' or st = '1') then
            if (f3(1 downto 0) = "01" and addr(0) = '1')
               or (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00") then
                trap := '1';
                tval := addr;
                if ld = '1' then
                    cause := x"00000004";
                else
                    cause := x"00000006";
                end if;
            end if;
        end if;

        if illegal = '1' then
            trap := '1';
            cause := x"00000002";
            tval := idex_raw;
        end if;

        ex_result <= res;
        ex_addr <= addr;
        if op = "0100111" then
            ex_store_data <= fb;
        else
            ex_store_data <= b;
        end if;
        ex_wx <= wx;
        ex_wf <= wf;
        ex_load <= ld;
        ex_store <= st;
        ex_trap <= trap;
        ex_cause <= cause;
        ex_tval <= tval;
        ex_jump <= jump;
        ex_mret <= mret;
        ex_target <= target;
        ex_need_div <= need_div;
        ex_need_fpu <= need_fpu;
        ex_flags <= flags;
        if csr_wr then
            ex_csr_we <= '1';
        else
            ex_csr_we <= '0';
        end if;
        ex_csr_wdata <= csr_new;
    end process;

    -- ---------------- Pipeline control ----------------
    div_start <= idex_valid and ex_need_div and not ex_trap;
    fpu_start <= idex_valid and ex_need_fpu and not ex_trap;
    ex_stall <= (div_start and not div_done) or (fpu_start and not fpu_done);
    ex_commit <= idex_valid and not ex_stall;
    ex_ok <= ex_commit and not ex_trap;
    redirect <= ex_commit and (ex_trap or ex_jump or ex_mret);

    process(all)
    begin
        if ex_trap = '1' then
            redirect_pc <= unsigned(std_logic_vector'(mtvec(31 downto 2) & "00"));
        elsif ex_mret = '1' then
            redirect_pc <= unsigned(mepc);
        else
            redirect_pc <= ex_target;
        end if;
    end process;

    -- PC, IF/ID and ID/EX
    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid_valid <= '0';
            ifid_instr <= x"00000013";
            ifid_pc <= (others => '0');
            idex_valid <= '0';
            idex_c <= '0';
            idex_instr <= x"00000013";
            idex_raw <= x"00000013";
            idex_pc <= (others => '0');
            idex_x1 <= (others => '0');
            idex_x2 <= (others => '0');
            idex_f1 <= (others => '0');
            idex_f2 <= (others => '0');
            idex_f3 <= (others => '0');
        elsif rising_edge(clk) then
            if ex_stall = '1' then
                -- keep forwarded operands while older instructions drain
                idex_x1 <= op_x1;
                idex_x2 <= op_x2;
                idex_f1 <= op_f1;
                idex_f2 <= op_f2;
                idex_f3 <= op_f3;
            elsif redirect = '1' then
                pc <= redirect_pc;
                ifid_valid <= '0';
                idex_valid <= '0';
            elsif load_use = '1' then
                idex_valid <= '0';
            else
                idex_valid <= ifid_valid;
                idex_c <= id_c;
                idex_instr <= id_instr;
                idex_raw <= id_raw;
                idex_pc <= ifid_pc;
                idex_x1 <= x_rd1;
                idex_x2 <= x_rd2;
                idex_f1 <= f_rd1;
                idex_f2 <= f_rd2;
                idex_f3 <= f_rd3;
                ifid_valid <= '1';
                ifid_instr <= instr_data;
                ifid_pc <= pc;
                if instr_data(1 downto 0) = "11" then
                    pc <= pc + 4;
                else
                    pc <= pc + 2;
                end if;
            end if;
        end if;
    end process;

    -- EX/MEM
    process(clk, rst)
    begin
        if rst = '1' then
            exmem_valid <= '0';
            exmem_wx <= '0';
            exmem_wf <= '0';
            exmem_load <= '0';
            exmem_store <= '0';
            exmem_rd <= (others => '0');
            exmem_f3 <= (others => '0');
            exmem_result <= (others => '0');
            exmem_addr <= (others => '0');
            exmem_sdata <= (others => '0');
        elsif rising_edge(clk) then
            exmem_valid <= ex_ok;
            exmem_wx <= ex_ok and ex_wx;
            exmem_wf <= ex_ok and ex_wf;
            exmem_load <= ex_ok and ex_load;
            exmem_store <= ex_ok and ex_store;
            exmem_rd <= idex_instr(11 downto 7);
            exmem_f3 <= idex_instr(14 downto 12);
            exmem_result <= ex_result;
            exmem_addr <= ex_addr;
            exmem_sdata <= ex_store_data;
        end if;
    end process;

    -- ---------------- MEM ----------------
    data_addr <= exmem_addr;
    data_write <= exmem_valid and exmem_store and not rst;
    data_width <= exmem_f3(1 downto 0);
    data_write_data <= exmem_sdata;

    process(all)
        variable bv : std_logic_vector(7 downto 0);
        variable hv : std_logic_vector(15 downto 0);
    begin
        case exmem_addr(1 downto 0) is
            when "00" => bv := data_read_data(7 downto 0);
            when "01" => bv := data_read_data(15 downto 8);
            when "10" => bv := data_read_data(23 downto 16);
            when others => bv := data_read_data(31 downto 24);
        end case;
        if exmem_addr(1) = '1' then
            hv := data_read_data(31 downto 16);
        else
            hv := data_read_data(15 downto 0);
        end if;
        mem_value <= exmem_result;
        if exmem_load = '1' then
            case exmem_f3 is
                when "000" => mem_value <= std_logic_vector(resize(signed(bv), 32));
                when "001" => mem_value <= std_logic_vector(resize(signed(hv), 32));
                when "100" => mem_value <= x"000000" & bv;
                when "101" => mem_value <= x"0000" & hv;
                when others => mem_value <= data_read_data;
            end case;
        end if;
    end process;

    -- MEM/WB
    process(clk, rst)
    begin
        if rst = '1' then
            memwb_wx <= '0';
            memwb_wf <= '0';
            memwb_rd <= (others => '0');
            memwb_value <= (others => '0');
        elsif rising_edge(clk) then
            memwb_wx <= exmem_wx;
            memwb_wf <= exmem_wf;
            memwb_rd <= exmem_rd;
            memwb_value <= mem_value;
        end if;
    end process;

    -- ---------------- CSRs ----------------
    process(clk, rst)
        variable retire : boolean;
    begin
        if rst = '1' then
            st_mie <= '0';
            st_mpie <= '0';
            st_fs <= "01";
            fflags <= (others => '0');
            frm <= (others => '0');
            mtvec <= (others => '0');
            mscratch <= (others => '0');
            mepc <= (others => '0');
            mcause <= (others => '0');
            mtval <= (others => '0');
            mcycle <= (others => '0');
            minstret <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            retire := ex_ok = '1';

            if ex_commit = '1' and ex_trap = '1' then
                mepc <= std_logic_vector(idex_pc(31 downto 1)) & '0';
                mcause <= ex_cause;
                mtval <= ex_tval;
                st_mpie <= st_mie;
                st_mie <= '0';
            elsif ex_ok = '1' then
                if ex_mret = '1' then
                    st_mie <= st_mpie;
                    st_mpie <= '1';
                end if;

                -- FP state updates
                if st_fs /= "00" and (ex_wf = '1' or ex_flags /= "00000") then
                    st_fs <= "11";
                end if;
                fflags <= fflags or ex_flags;

                if ex_csr_we = '1' then
                    case idex_instr(31 downto 20) is
                        when x"001" =>
                            fflags <= ex_csr_wdata(4 downto 0);
                            st_fs <= "11";
                        when x"002" =>
                            frm <= ex_csr_wdata(2 downto 0);
                            st_fs <= "11";
                        when x"003" =>
                            frm <= ex_csr_wdata(7 downto 5);
                            fflags <= ex_csr_wdata(4 downto 0);
                            st_fs <= "11";
                        when x"300" =>
                            st_mie <= ex_csr_wdata(3);
                            st_mpie <= ex_csr_wdata(7);
                            st_fs <= ex_csr_wdata(14 downto 13);
                        when x"305" => mtvec <= ex_csr_wdata;
                        when x"340" => mscratch <= ex_csr_wdata;
                        when x"341" => mepc <= ex_csr_wdata(31 downto 1) & '0';
                        when x"342" => mcause <= ex_csr_wdata;
                        when x"343" => mtval <= ex_csr_wdata;
                        when x"B00" =>
                            mcycle <= mcycle(63 downto 32) & unsigned(ex_csr_wdata);
                        when x"B80" =>
                            mcycle <= unsigned(ex_csr_wdata) & mcycle(31 downto 0);
                        when x"B02" =>
                            minstret <= minstret(63 downto 32) & unsigned(ex_csr_wdata);
                            retire := false;
                        when x"B82" =>
                            minstret <= unsigned(ex_csr_wdata) & minstret(31 downto 0);
                            retire := false;
                        when others => null;
                    end case;
                end if;
            end if;

            if retire then
                minstret <= minstret + 1;
            end if;
        end if;
    end process;

end rtl;
