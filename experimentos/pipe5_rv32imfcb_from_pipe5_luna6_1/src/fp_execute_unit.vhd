library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_execute_unit is
    port(
        instr       : in  std_logic_vector(31 downto 0);
        valid       : in  std_logic;
        fs_enabled  : in  std_logic;
        frm         : in  std_logic_vector(2 downto 0);
        fs1_data    : in  std_logic_vector(31 downto 0);
        fs2_data    : in  std_logic_vector(31 downto 0);
        fs3_data    : in  std_logic_vector(31 downto 0);
        x_rs1_data  : in  std_logic_vector(31 downto 0);
        result      : out std_logic_vector(31 downto 0);
        writes_fp   : out std_logic;
        writes_x    : out std_logic;
        rd_addr     : out std_logic_vector(4 downto 0);
        flags       : out std_logic_vector(4 downto 0);
        flags_valid : out std_logic;
        illegal     : out std_logic
    );
end entity fp_execute_unit;

architecture rtl of fp_execute_unit is
    subtype big_t is unsigned(511 downto 0);

    type fp_value_t is record
        sign    : std_logic;
        sig     : big_t;
        exp2    : integer;
        expf    : integer;
        frac    : unsigned(22 downto 0);
        is_zero : boolean;
        is_inf  : boolean;
        is_nan  : boolean;
        is_snan : boolean;
    end record;

    type packed_t is record
        bits : std_logic_vector(31 downto 0);
        flg  : std_logic_vector(4 downto 0);
    end record;

    function unpack(a : std_logic_vector(31 downto 0)) return fp_value_t is
        variable v : fp_value_t;
        variable e : integer;
    begin
        v.sign := a(31);
        e := to_integer(unsigned(a(30 downto 23)));
        v.expf := e;
        v.frac := unsigned(a(22 downto 0));
        v.is_zero := (e = 0) and (v.frac = 0);
        v.is_inf := (e = 255) and (v.frac = 0);
        v.is_nan := (e = 255) and (v.frac /= 0);
        v.is_snan := (e = 255) and (v.frac /= 0) and (a(22) = '0');
        if e = 0 then
            v.sig := resize(v.frac, 512);
            v.exp2 := -149;
        else
            v.sig := shift_left(to_unsigned(1, 512), 23) + resize(v.frac, 512);
            v.exp2 := e - 150;
        end if;
        return v;
    end function;

    function is_nan_bits(a : std_logic_vector(31 downto 0)) return boolean is
    begin
        return a(30 downto 23) = x"FF" and
               a(22 downto 0) /= "00000000000000000000000";
    end function;

    function is_snan_bits(a : std_logic_vector(31 downto 0)) return boolean is
    begin
        return a(30 downto 23) = x"FF" and
               a(22 downto 0) /= "00000000000000000000000" and
               a(22) = '0';
    end function;

    function is_zero_bits(a : std_logic_vector(31 downto 0)) return boolean is
    begin
        return a(30 downto 0) = "0000000000000000000000000000000";
    end function;

    function round_increment(rm : std_logic_vector(2 downto 0);
                             sign_bit : std_logic;
                             guard_bit : std_logic;
                             sticky_bit : std_logic;
                             lsb_bit : std_logic) return boolean is
    begin
        if guard_bit = '0' and sticky_bit = '0' then
            return false;
        end if;
        case rm is
            when "000" =>
                return guard_bit = '1' and
                       (sticky_bit = '1' or lsb_bit = '1');
            when "001" =>
                return false;
            when "010" =>
                return sign_bit = '1';
            when "011" =>
                return sign_bit = '0';
            when "100" =>
                return guard_bit = '1';
            when others =>
                return false;
        end case;
    end function;

    function pack_value(sign_bit : std_logic;
                        mag : big_t;
                        exp2 : integer;
                        rm : std_logic_vector(2 downto 0)) return packed_t is
        variable p : packed_t;
        variable q : big_t;
        variable hi : integer := -1;
        variable sh : integer;
        variable e : integer;
        variable g : std_logic := '0';
        variable st : std_logic := '0';
        variable inex : boolean := false;
        variable inc : boolean := false;
        variable tiny_before_rounding : boolean := false;
        variable out_exp : integer;
        variable out_frac : unsigned(22 downto 0);
        variable inf_out : boolean;
    begin
        p.bits := (others => '0');
        p.flg := (others => '0');

        for k in 0 to 511 loop
            if mag(k) = '1' then
                hi := k;
            end if;
        end loop;

        if hi < 0 then
            p.bits(31) := sign_bit;
            return p;
        end if;

        e := hi + exp2;
        tiny_before_rounding := e < -126;

        if e > 127 then
            p.flg(2) := '1';
            p.flg(0) := '1';
            inf_out := (rm = "000") or (rm = "100") or
                       (rm = "011" and sign_bit = '0') or
                       (rm = "010" and sign_bit = '1');
            if inf_out then
                p.bits := sign_bit & x"FF" & "00000000000000000000000";
            else
                p.bits := sign_bit & x"FE" & "11111111111111111111111";
            end if;
            return p;
        end if;

        if e >= -126 then
            sh := hi - 23;
            out_exp := e;
        else
            sh := -149 - exp2;
            out_exp := -127;
        end if;

        if sh > 0 then
            q := shift_right(mag, sh);
            if sh - 1 <= 511 then
                g := mag(sh - 1);
            end if;
            if sh > 1 then
                for k in 0 to 511 loop
                    if k < sh - 1 and mag(k) = '1' then
                        st := '1';
                    end if;
                end loop;
            end if;
            inex := (g = '1') or (st = '1');
        elsif sh < 0 then
            q := shift_left(mag, -sh);
        else
            q := mag;
        end if;

        if inex then
            p.flg(0) := '1';
        end if;

        inc := round_increment(rm, sign_bit, g, st, q(0));
        if inc then
            q := q + 1;
        end if;

        if out_exp /= -127 then
            if q(24) = '1' then
                q := shift_right(q, 1);
                out_exp := out_exp + 1;
            end if;
            if out_exp > 127 then
                p.flg(2) := '1';
                p.flg(0) := '1';
                inf_out := (rm = "000") or (rm = "100") or
                           (rm = "011" and sign_bit = '0') or
                           (rm = "010" and sign_bit = '1');
                if inf_out then
                    p.bits := sign_bit & x"FF" & "00000000000000000000000";
                else
                    p.bits := sign_bit & x"FE" & "11111111111111111111111";
                end if;
                return p;
            end if;
            out_frac := q(22 downto 0);
            p.bits(31) := sign_bit;
            p.bits(30 downto 23) := std_logic_vector(to_unsigned(out_exp + 127, 8));
            p.bits(22 downto 0) := std_logic_vector(out_frac);
        else
            if q(23) = '1' then
                p.bits(31) := sign_bit;
                p.bits(30 downto 23) := x"01";
                p.bits(22 downto 0) := std_logic_vector(q(22 downto 0));
            else
                p.bits(31) := sign_bit;
                p.bits(30 downto 23) := x"00";
                p.bits(22 downto 0) := std_logic_vector(q(22 downto 0));
            end if;
        end if;

        -- Use tininess before rounding: a tiny inexact value raises UF even
        -- when rounding carries it up to the minimum normal value.
        if inex and tiny_before_rounding then
            p.flg(1) := '1';
        end if;

        return p;
    end function;

    function fp_add(a_bits : std_logic_vector(31 downto 0);
                    b_bits : std_logic_vector(31 downto 0);
                    subtract_b : boolean;
                    rm : std_logic_vector(2 downto 0)) return packed_t is
        variable a, b : fp_value_t;
        variable ma, mb, m : big_t;
        variable common_exp : integer;
        variable s : std_logic;
        variable bsign : std_logic;
        variable p : packed_t;
    begin
        a := unpack(a_bits);
        b := unpack(b_bits);
        bsign := b.sign;
        if subtract_b then
            bsign := not bsign;
        end if;

        if a.is_nan or b.is_nan then
            p.bits := x"7FC00000";
            p.flg := (others => '0');
            if a.is_snan or b.is_snan then
                p.flg(4) := '1';
            end if;
            return p;
        end if;

        if a.is_inf or b.is_inf then
            if a.is_inf and b.is_inf and a.sign /= bsign then
                p.bits := x"7FC00000";
                p.flg := (others => '0');
                p.flg(4) := '1';
            elsif a.is_inf then
                p.bits := a_bits;
                p.flg := (others => '0');
            else
                p.bits := b_bits;
                p.bits(31) := bsign;
                p.flg := (others => '0');
            end if;
            return p;
        end if;

        if a.is_zero and b.is_zero then
            p.bits := (others => '0');
            if a.sign = bsign then
                p.bits(31) := a.sign;
            elsif rm = "010" then
                p.bits(31) := '1';
            end if;
            p.flg := (others => '0');
            return p;
        end if;

        common_exp := a.exp2;
        if b.exp2 < common_exp then
            common_exp := b.exp2;
        end if;
        ma := shift_left(a.sig, a.exp2 - common_exp);
        mb := shift_left(b.sig, b.exp2 - common_exp);

        if a.sign = bsign then
            m := ma + mb;
            s := a.sign;
        elsif ma >= mb then
            m := ma - mb;
            s := a.sign;
        else
            m := mb - ma;
            s := bsign;
        end if;
        if m = 0 then
            if rm = "010" then
                s := '1';
            else
                s := '0';
            end if;
        end if;
        return pack_value(s, m, common_exp, rm);
    end function;

    function fp_mul(a_bits : std_logic_vector(31 downto 0);
                    b_bits : std_logic_vector(31 downto 0);
                    rm : std_logic_vector(2 downto 0)) return packed_t is
        variable a, b : fp_value_t;
        variable prod : unsigned(47 downto 0);
        variable mag : big_t;
        variable p : packed_t;
        variable s : std_logic;
    begin
        a := unpack(a_bits);
        b := unpack(b_bits);
        s := a.sign xor b.sign;
        if a.is_nan or b.is_nan then
            p.bits := x"7FC00000";
            p.flg := (others => '0');
            if a.is_snan or b.is_snan then
                p.flg(4) := '1';
            end if;
            return p;
        end if;
        if (a.is_zero and b.is_inf) or (a.is_inf and b.is_zero) then
            p.bits := x"7FC00000";
            p.flg := (others => '0');
            p.flg(4) := '1';
            return p;
        end if;
        if a.is_inf or b.is_inf then
            p.bits := s & x"FF" & "00000000000000000000000";
            p.flg := (others => '0');
            return p;
        end if;
        if a.is_zero or b.is_zero then
            p.bits := (others => '0');
            p.bits(31) := s;
            p.flg := (others => '0');
            return p;
        end if;

        prod := a.sig(23 downto 0) * b.sig(23 downto 0);
        mag := resize(prod, 512);
        return pack_value(s, mag, a.exp2 + b.exp2, rm);
    end function;

    function fp_fma(a_bits : std_logic_vector(31 downto 0);
                    b_bits : std_logic_vector(31 downto 0);
                    c_bits : std_logic_vector(31 downto 0);
                    negate_product : boolean;
                    negate_c : boolean;
                    rm : std_logic_vector(2 downto 0)) return packed_t is
        variable a, b, c : fp_value_t;
        variable prod : unsigned(47 downto 0);
        variable pm, cm, mag : big_t;
        variable pe, common_exp : integer;
        variable ps, cs, final_sign : std_logic;
        variable p : packed_t;
    begin
        a := unpack(a_bits);
        b := unpack(b_bits);
        c := unpack(c_bits);
        ps := a.sign xor b.sign;
        cs := c.sign;
        if negate_product then
            ps := not ps;
        end if;
        if negate_c then
            cs := not cs;
        end if;

        if (a.is_zero and b.is_inf) or (a.is_inf and b.is_zero) then
            p.bits := x"7FC00000";
            p.flg := (others => '0');
            p.flg(4) := '1';
            return p;
        end if;
        if a.is_nan or b.is_nan or c.is_nan then
            p.bits := x"7FC00000";
            p.flg := (others => '0');
            if a.is_snan or b.is_snan or c.is_snan then
                p.flg(4) := '1';
            end if;
            return p;
        end if;

        if a.is_inf or b.is_inf then
            if c.is_inf and ps /= cs then
                p.bits := x"7FC00000";
                p.flg := (others => '0');
                p.flg(4) := '1';
            else
                p.bits := ps & x"FF" & "00000000000000000000000";
                p.flg := (others => '0');
            end if;
            return p;
        end if;
        if c.is_inf then
            p.bits := cs & x"FF" & "00000000000000000000000";
            p.flg := (others => '0');
            return p;
        end if;

        prod := a.sig(23 downto 0) * b.sig(23 downto 0);
        pm := resize(prod, 512);
        pe := a.exp2 + b.exp2;
        cm := c.sig;
        common_exp := pe;
        if c.exp2 < common_exp then
            common_exp := c.exp2;
        end if;
        pm := shift_left(pm, pe - common_exp);
        cm := shift_left(cm, c.exp2 - common_exp);

        if ps = cs then
            mag := pm + cm;
            final_sign := ps;
        elsif pm >= cm then
            mag := pm - cm;
            final_sign := ps;
        else
            mag := cm - pm;
            final_sign := cs;
        end if;
        if mag = 0 then
            if ps = cs then
                final_sign := ps;
            elsif rm = "010" then
                final_sign := '1';
            else
                final_sign := '0';
            end if;
        end if;
        return pack_value(final_sign, mag, common_exp, rm);
    end function;

    function compare_ordered(a, b : std_logic_vector(31 downto 0)) return integer is
        variable ua, ub : unsigned(31 downto 0);
    begin
        if is_zero_bits(a) and is_zero_bits(b) then
            return 0;
        end if;
        if a(31) /= b(31) then
            if a(31) = '1' then
                return -1;
            else
                return 1;
            end if;
        end if;

        ua := resize(unsigned(a(30 downto 0)), ua'length);
        ub := resize(unsigned(b(30 downto 0)), ub'length);

        if a(31) = '0' then
            if ua < ub then
                return -1;
            elsif ua > ub then
                return 1;
            else
                return 0;
            end if;
        else
            if ua > ub then
                return -1;
            elsif ua < ub then
                return 1;
            else
                return 0;
            end if;
        end if;
    end function;

    function fp_to_int(a_bits : std_logic_vector(31 downto 0);
                       is_unsigned : boolean;
                       rm : std_logic_vector(2 downto 0)) return packed_t is
        variable p : packed_t;
        variable a : fp_value_t;
        variable mag, q : big_t;
        variable sh : integer := 0;
        variable g, st : std_logic := '0';
        variable inex, inc : boolean := false;
        variable neg : boolean;
        variable val : unsigned(63 downto 0);
        variable limit : unsigned(63 downto 0);
        variable bad : boolean := false;
    begin
        p.bits := (others => '0');
        p.flg := (others => '0');
        a := unpack(a_bits);
        neg := a.sign = '1';

        if a.is_nan then
            p.flg(4) := '1';
            if is_unsigned then
                p.bits := x"FFFFFFFF";
            else
                p.bits := x"7FFFFFFF";
            end if;
            return p;
        end if;
        if a.is_inf then
            p.flg(4) := '1';
            if is_unsigned then
                if neg then
                    p.bits := x"00000000";
                else
                    p.bits := x"FFFFFFFF";
                end if;
            else
                if neg then
                    p.bits := x"80000000";
                else
                    p.bits := x"7FFFFFFF";
                end if;
            end if;
            return p;
        end if;

        mag := a.sig;
        if a.exp2 >= 0 then
            if a.exp2 > 400 then
                bad := true;
                q := (others => '0');
            else
                q := shift_left(mag, a.exp2);
            end if;
        else
            sh := -a.exp2;
            q := shift_right(mag, sh);
            if sh > 0 and sh <= 512 then
                g := mag(sh - 1);
            end if;
            if sh > 1 then
                for k in 0 to 511 loop
                    if k < sh - 1 and mag(k) = '1' then
                        st := '1';
                    end if;
                end loop;
            end if;
            inex := (g = '1') or (st = '1');
            inc := round_increment(rm, a.sign, g, st, q(0));
            if inc then
                q := q + 1;
            end if;
        end if;

        if q(511 downto 64) /= 0 then
            bad := true;
        end if;
        val := q(63 downto 0);

        if is_unsigned then
            if neg and val /= 0 then
                bad := true;
            end if;
            if val > unsigned'(x"00000000FFFFFFFF") then
                bad := true;
            end if;
            if bad then
                p.flg(4) := '1';
                if neg then
                    p.bits := x"00000000";
                else
                    p.bits := x"FFFFFFFF";
                end if;
                return p;
            end if;
            p.bits := std_logic_vector(val(31 downto 0));
        else
            if neg then
                limit := unsigned'(x"0000000080000000");
                if val > limit then
                    bad := true;
                end if;
            else
                limit := unsigned'(x"000000007FFFFFFF");
                if val > limit then
                    bad := true;
                end if;
            end if;
            if bad then
                p.flg(4) := '1';
                if neg then
                    p.bits := x"80000000";
                else
                    p.bits := x"7FFFFFFF";
                end if;
                return p;
            end if;
            if neg then
                p.bits := std_logic_vector(unsigned(not std_logic_vector(val(31 downto 0))) + 1);
            else
                p.bits := std_logic_vector(val(31 downto 0));
            end if;
        end if;
        if inex then
            p.flg(0) := '1';
        end if;
        return p;
    end function;

    function classify(a : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable r : unsigned(31 downto 0) := (others => '0');
        variable e : unsigned(7 downto 0);
        variable f : unsigned(22 downto 0);
        variable idx : integer;
    begin
        e := unsigned(a(30 downto 23));
        f := unsigned(a(22 downto 0));
        if e = 255 then
            if f = 0 then
                if a(31) = '1' then
                    idx := 0;
                else
                    idx := 7;
                end if;
            elsif a(22) = '0' then
                idx := 8;
            else
                idx := 9;
            end if;
        elsif e = 0 then
            if f = 0 then
                if a(31) = '1' then
                    idx := 3;
                else
                    idx := 4;
                end if;
            else
                if a(31) = '1' then
                    idx := 2;
                else
                    idx := 5;
                end if;
            end if;
        else
            if a(31) = '1' then
                idx := 1;
            else
                idx := 6;
            end if;
        end if;
        r(idx) := '1';
        return std_logic_vector(r);
    end function;

begin
    process(all)
        variable op : std_logic_vector(6 downto 0);
        variable f7 : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable rs2 : std_logic_vector(4 downto 0);
        variable rm : std_logic_vector(2 downto 0);
        variable r : std_logic_vector(31 downto 0);
        variable fl : std_logic_vector(4 downto 0);
        variable p : packed_t;
        variable owned, legal, rounding_op, fp_dest, x_dest, flag_op : boolean;
        variable delegated : boolean;
        variable cmp : integer;
        variable intmag : unsigned(31 downto 0);
        variable s : std_logic;
        variable mag : big_t;
        variable u32 : unsigned(31 downto 0);
    begin
        r := (others => '0');
        fl := (others => '0');
        writes_fp <= '0';
        writes_x <= '0';
        rd_addr <= (others => '0');
        flags <= (others => '0');
        flags_valid <= '0';
        illegal <= '0';
        result <= (others => '0');

        op := instr(6 downto 0);
        f7 := instr(31 downto 25);
        f3 := instr(14 downto 12);
        rs2 := instr(24 downto 20);
        rm := f3;
        owned := false;
        legal := false;
        rounding_op := false;
        fp_dest := false;
        x_dest := false;
        flag_op := false;
        delegated := false;

        if valid = '1' then
            if op = "1000011" or op = "1000111" or
               op = "1001011" or op = "1001111" then
                owned := true;
            elsif op = "1010011" then
                case f7 is
                    when "0000000" | "0000100" | "0001000" |
                         "0001100" | "0101100" | "0010000" |
                         "0010100" | "1010000" | "1100000" |
                         "1101000" | "1110000" | "1111000" =>
                        owned := true;
                    when others =>
                        null;
                end case;
            end if;

            if op = "1010011" and instr(26 downto 25) = "00" then
                if f7 = "0001100" then
                    if f3 = "111" then
                        delegated := frm /= "101" and frm /= "110" and frm /= "111";
                    else
                        delegated := f3 /= "101" and f3 /= "110";
                    end if;
                elsif f7 = "0101100" and rs2 = "00000" then
                    if f3 = "111" then
                        delegated := frm /= "101" and frm /= "110" and frm /= "111";
                    else
                        delegated := f3 /= "101" and f3 /= "110";
                    end if;
                end if;
            end if;
            if delegated then
                owned := false;
            end if;

            if owned then
                if fs_enabled = '0' then
                    illegal <= '1';
                else
                    if op = "1000011" or op = "1000111" or
                       op = "1001011" or op = "1001111" then
                        if instr(26 downto 25) = "00" then
                            rounding_op := true;
                            fp_dest := true;
                            flag_op := true;
                            legal := true;
                        end if;
                    else
                        case f7 is
                            when "0000000" | "0000100" | "0001000" =>
                                rounding_op := true;
                                fp_dest := true;
                                flag_op := true;
                                legal := instr(26 downto 25) = "00";
                            when "0001100" =>
                                legal := false;
                            when "0101100" =>
                                legal := false;
                            when "0010000" =>
                                fp_dest := true;
                                legal := instr(26 downto 25) = "00" and
                                         (f3 = "000" or f3 = "001" or f3 = "010");
                            when "0010100" =>
                                fp_dest := true;
                                flag_op := true;
                                legal := instr(26 downto 25) = "00" and
                                         (f3 = "000" or f3 = "001");
                            when "1010000" =>
                                x_dest := true;
                                flag_op := true;
                                legal := instr(26 downto 25) = "00" and
                                         (f3 = "000" or f3 = "001" or f3 = "010");
                            when "1100000" =>
                                rounding_op := true;
                                x_dest := true;
                                flag_op := true;
                                legal := instr(26 downto 25) = "00" and
                                         (rs2 = "00000" or rs2 = "00001");
                            when "1101000" =>
                                rounding_op := true;
                                fp_dest := true;
                                flag_op := true;
                                legal := instr(26 downto 25) = "00" and
                                         (rs2 = "00000" or rs2 = "00001");
                            when "1110000" =>
                                if rs2 = "00000" and
                                   (f3 = "000" or f3 = "001") and
                                   instr(26 downto 25) = "00" then
                                    legal := true;
                                    x_dest := true;
                                end if;
                            when "1111000" =>
                                if rs2 = "00000" and f3 = "000" and
                                   instr(26 downto 25) = "00" then
                                    legal := true;
                                    fp_dest := true;
                                end if;
                            when others =>
                                null;
                        end case;
                    end if;

                    if rounding_op then
                        if rm = "111" then
                            if frm = "101" or frm = "110" or frm = "111" then
                                legal := false;
                            else
                                rm := frm;
                            end if;
                        elsif rm = "101" or rm = "110" then
                            legal := false;
                        end if;
                    end if;

                    if legal then
                        if fp_dest then
                            writes_fp <= '1';
                        end if;
                        if x_dest then
                            writes_x <= '1';
                        end if;
                        rd_addr <= instr(11 downto 7);
                        if flag_op then
                            flags_valid <= '1';
                        end if;

                        if op = "1000011" or op = "1000111" or
                           op = "1001011" or op = "1001111" then
                            p := fp_fma(fs1_data, fs2_data, fs3_data,
                                        op = "1001011" or op = "1001111",
                                        op = "1000111" or op = "1001111", rm);
                            r := p.bits;
                            fl := p.flg;
                        else
                            case f7 is
                                when "0000000" =>
                                    p := fp_add(fs1_data, fs2_data, false, rm);
                                    r := p.bits;
                                    fl := p.flg;
                                when "0000100" =>
                                    p := fp_add(fs1_data, fs2_data, true, rm);
                                    r := p.bits;
                                    fl := p.flg;
                                when "0001000" =>
                                    p := fp_mul(fs1_data, fs2_data, rm);
                                    r := p.bits;
                                    fl := p.flg;
                                when "0010000" =>
                                    r(30 downto 0) := fs1_data(30 downto 0);
                                    case f3 is
                                        when "000" =>
                                            r(31) := fs2_data(31);
                                        when "001" =>
                                            r(31) := not fs2_data(31);
                                        when others =>
                                            r(31) := fs1_data(31) xor fs2_data(31);
                                    end case;
                                when "0010100" =>
                                    if is_nan_bits(fs1_data) or is_nan_bits(fs2_data) then
                                        if is_nan_bits(fs1_data) and is_nan_bits(fs2_data) then
                                            r := x"7FC00000";
                                        elsif is_nan_bits(fs1_data) then
                                            r := fs2_data;
                                        else
                                            r := fs1_data;
                                        end if;
                                        if is_snan_bits(fs1_data) or is_snan_bits(fs2_data) then
                                            fl(4) := '1';
                                        end if;
                                    else
                                        cmp := compare_ordered(fs1_data, fs2_data);
                                        if f3 = "000" then
                                            if cmp <= 0 then
                                                r := fs1_data;
                                            else
                                                r := fs2_data;
                                            end if;
                                            if is_zero_bits(fs1_data) and is_zero_bits(fs2_data) then
                                                if fs1_data(31) = '1' or fs2_data(31) = '1' then
                                                    r := x"80000000";
                                                else
                                                    r := x"00000000";
                                                end if;
                                            end if;
                                        else
                                            if cmp >= 0 then
                                                r := fs1_data;
                                            else
                                                r := fs2_data;
                                            end if;
                                            if is_zero_bits(fs1_data) and is_zero_bits(fs2_data) then
                                                if fs1_data(31) = '0' or fs2_data(31) = '0' then
                                                    r := x"00000000";
                                                else
                                                    r := x"80000000";
                                                end if;
                                            end if;
                                        end if;
                                    end if;
                                when "1010000" =>
                                    if is_nan_bits(fs1_data) or is_nan_bits(fs2_data) then
                                        r := x"00000000";
                                        if f3 = "010" then
                                            if is_snan_bits(fs1_data) or is_snan_bits(fs2_data) then
                                                fl(4) := '1';
                                            end if;
                                        else
                                            fl(4) := '1';
                                        end if;
                                    else
                                        cmp := compare_ordered(fs1_data, fs2_data);
                                        if (f3 = "010" and cmp = 0) or
                                           (f3 = "001" and cmp < 0) or
                                           (f3 = "000" and cmp <= 0) then
                                            r := x"00000001";
                                        end if;
                                    end if;
                                when "1100000" =>
                                    p := fp_to_int(fs1_data, rs2 = "00001", rm);
                                    r := p.bits;
                                    fl := p.flg;
                                when "1101000" =>
                                    u32 := unsigned(x_rs1_data);
                                    if rs2 = "00000" and x_rs1_data(31) = '1' then
                                        intmag := unsigned(not x_rs1_data) + 1;
                                        s := '1';
                                    else
                                        intmag := u32;
                                        s := '0';
                                    end if;
                                    mag := resize(intmag, 512);
                                    p := pack_value(s, mag, 0, rm);
                                    r := p.bits;
                                    fl := p.flg;
                                when "1110000" =>
                                    if f3 = "000" then
                                        r := fs1_data;
                                    else
                                        r := classify(fs1_data);
                                    end if;
                                when "1111000" =>
                                    r := x_rs1_data;
                                when others =>
                                    null;
                            end case;
                        end if;
                        flags <= fl;
                        result <= r;
                    else
                        illegal <= '1';
                    end if;
                end if;
            end if;
        end if;
    end process;
end architecture rtl;
