library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_div_sqrt_unit is
    port(
        clk        : in  std_logic;
        rst        : in  std_logic;
        start      : in  std_logic;
        sqrt_mode  : in  std_logic;
        rm         : in  std_logic_vector(2 downto 0);
        operand_a  : in  std_logic_vector(31 downto 0);
        operand_b  : in  std_logic_vector(31 downto 0);
        busy       : out std_logic;
        done       : out std_logic;
        result     : out std_logic_vector(31 downto 0);
        flags      : out std_logic_vector(4 downto 0)
    );
end entity fp_div_sqrt_unit;

architecture rtl of fp_div_sqrt_unit is
    type state_t is (idle, special_wait, divide_run, sqrt_run);

    type fp_result_t is record
        bits  : std_logic_vector(31 downto 0);
        flags : std_logic_vector(4 downto 0);
    end record;

    signal state       : state_t := idle;
    signal done_reg    : std_logic := '0';
    signal result_reg  : std_logic_vector(31 downto 0) := (others => '0');
    signal flags_reg   : std_logic_vector(4 downto 0) := (others => '0');

    signal div_input   : unsigned(55 downto 0) := (others => '0');
    signal divisor_reg : unsigned(55 downto 0) := (others => '0');
    signal div_rem     : unsigned(55 downto 0) := (others => '0');
    signal div_quot    : unsigned(55 downto 0) := (others => '0');
    signal div_count   : integer range 0 to 28 := 0;
    signal div_exp     : integer range -300 to 300 := 0;
    signal div_sub     : std_logic := '0';
    signal div_sign    : std_logic := '0';
    signal div_rm      : std_logic_vector(2 downto 0) := (others => '0');

    signal sqrt_input  : unsigned(53 downto 0) := (others => '0');
    signal sqrt_rem    : unsigned(55 downto 0) := (others => '0');
    signal sqrt_root   : unsigned(55 downto 0) := (others => '0');
    signal sqrt_count  : integer range 0 to 27 := 0;
    signal sqrt_exp    : integer range -300 to 300 := 0;
    signal sqrt_rm     : std_logic_vector(2 downto 0) := (others => '0');

    signal special_bits  : std_logic_vector(31 downto 0) := (others => '0');
    signal special_flags : std_logic_vector(4 downto 0) := (others => '0');

    function top_bit(v : unsigned(23 downto 0)) return integer is
    begin
        for i in 23 downto 0 loop
            if v(i) = '1' then
                return i;
            end if;
        end loop;
        return 0;
    end function;

    function is_nan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = "11111111" and
               v(22 downto 0) /= (22 downto 0 => '0');
    end function;

    function is_snan(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return is_nan(v) and v(22) = '0';
    end function;

    function is_inf(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 23) = "11111111" and
               v(22 downto 0) = (22 downto 0 => '0');
    end function;

    function is_zero(v : std_logic_vector(31 downto 0)) return boolean is
    begin
        return v(30 downto 0) = (30 downto 0 => '0');
    end function;

    function overflow_result(
        s    : std_logic;
        mode : std_logic_vector(2 downto 0)
    ) return std_logic_vector is
        variable r      : std_logic_vector(31 downto 0);
        variable to_inf : boolean;
    begin
        to_inf := false;
        case mode is
            when "000" | "100" => to_inf := true;
            when "001"         => to_inf := false;
            when "010"         => to_inf := (s = '1');
            when "011"         => to_inf := (s = '0');
            when others        => to_inf := true;
        end case;

        if to_inf then
            r := s & "11111111" & "00000000000000000000000";
        else
            r := s & "11111110" & "11111111111111111111111";
        end if;
        return r;
    end function;

    function round_division(
        q    : unsigned(55 downto 0);
        remn : unsigned(55 downto 0);
        den  : unsigned(55 downto 0);
        e    : integer;
        subn : std_logic;
        s    : std_logic;
        mode : std_logic_vector(2 downto 0)
    ) return fp_result_t is
        variable r          : fp_result_t;
        variable qv         : unsigned(55 downto 0);
        variable twice_rem  : unsigned(56 downto 0);
        variable den_ext    : unsigned(56 downto 0);
        variable inexact    : boolean;
        variable increment  : boolean;
        variable normal_exp : integer;
        variable fraction   : unsigned(22 downto 0);
    begin
        r.bits := (others => '0');
        r.flags := (others => '0');
        qv := q;
        inexact := remn /= to_unsigned(0, remn'length);
        increment := false;

        if inexact then
            twice_rem := shift_left(resize(remn, 57), 1);
            den_ext := resize(den, 57);
            case mode is
                when "000" =>
                    increment := (twice_rem > den_ext) or
                                 ((twice_rem = den_ext) and qv(0) = '1');
                when "001" =>
                    increment := false;
                when "010" =>
                    increment := (s = '1');
                when "011" =>
                    increment := (s = '0');
                when "100" =>
                    increment := twice_rem >= den_ext;
                when others =>
                    increment := false;
            end case;
        end if;

        if increment then
            qv := qv + 1;
        end if;

        if inexact then
            r.flags(0) := '1';
        end if;

        if subn = '1' then
            if qv >= to_unsigned(16#800000#, qv'length) then
                r.bits := s & "00000001" & "00000000000000000000000";
            else
                r.bits := s & "00000000" & std_logic_vector(qv(22 downto 0));
                if inexact then
                    r.flags(1) := '1';
                end if;
            end if;
        else
            normal_exp := e;
            if qv >= to_unsigned(16#1000000#, qv'length) then
                qv := shift_right(qv, 1);
                normal_exp := normal_exp + 1;
            end if;

            if normal_exp > 127 then
                r.bits := overflow_result(s, mode);
                r.flags(2) := '1';
                r.flags(0) := '1';
            else
                fraction := qv(22 downto 0);
                r.bits := s & std_logic_vector(to_unsigned(normal_exp + 127, 8)) &
                          std_logic_vector(fraction);
            end if;
        end if;
        return r;
    end function;

    function round_sqrt(
        q    : unsigned(55 downto 0);
        remn : unsigned(55 downto 0);
        e    : integer;
        mode : std_logic_vector(2 downto 0)
    ) return fp_result_t is
        variable r         : fp_result_t;
        variable qv        : unsigned(55 downto 0);
        variable inexact   : boolean;
        variable sticky    : std_logic;
        variable increment : boolean;
        variable expv      : integer;
    begin
        r.bits := (others => '0');
        r.flags := (others => '0');
        qv := q;
        inexact := qv(2 downto 0) /= "000" or
                   remn /= to_unsigned(0, remn'length);
        sticky := qv(0);
        if remn /= to_unsigned(0, remn'length) then
            sticky := '1';
        end if;

        increment := false;
        if inexact then
            case mode is
                when "000" =>
                    increment := qv(2) = '1' and
                                 (qv(1) = '1' or sticky = '1' or qv(3) = '1');
                when "001" =>
                    increment := false;
                when "010" =>
                    increment := false;
                when "011" =>
                    increment := true;
                when "100" =>
                    increment := qv(2) = '1';
                when others =>
                    increment := false;
            end case;
        end if;

        if increment then
            qv := qv + 1;
        end if;
        if inexact then
            r.flags(0) := '1';
        end if;

        expv := e;
        if qv >= to_unsigned(16#8000000#, qv'length) then
            qv := shift_right(qv, 1);
            expv := expv + 1;
        end if;

        -- The root contains three extra rounding bits. Pack the 23
        -- fraction bits above those guard/round/sticky bits.
        r.bits := '0' & std_logic_vector(to_unsigned(expv + 127, 8)) &
                  std_logic_vector(qv(25 downto 3));
        return r;
    end function;

begin
    busy <= '1' when state /= idle else '0';
    done <= done_reg;
    result <= result_reg;
    flags <= flags_reg;

    process(clk, rst)
        variable a          : std_logic_vector(31 downto 0);
        variable b          : std_logic_vector(31 downto 0);
        variable ma         : unsigned(23 downto 0);
        variable mb         : unsigned(23 downto 0);
        variable na         : unsigned(23 downto 0);
        variable nb         : unsigned(23 downto 0);
        variable ea         : integer;
        variable eb         : integer;
        variable ta         : integer;
        variable tb         : integer;
        variable evalue     : integer;
        variable k          : integer;
        variable num        : unsigned(55 downto 0);
        variable den        : unsigned(55 downto 0);
        variable remv       : unsigned(55 downto 0);
        variable qv         : unsigned(55 downto 0);
        variable trial      : unsigned(55 downto 0);
        variable rad        : unsigned(53 downto 0);
        variable rootv      : unsigned(55 downto 0);
        variable outv       : fp_result_t;
        variable signv      : std_logic;
        variable expfield_a : integer;
        variable expfield_b : integer;
        variable incoming   : unsigned(1 downto 0);
        variable eout       : integer;
        variable shiftv     : integer;
        variable invalid    : boolean;
        variable tiny_up    : boolean;
    begin
        if rst = '1' then
            state <= idle;
            done_reg <= '0';
            result_reg <= (others => '0');
            flags_reg <= (others => '0');
            div_input <= (others => '0');
            divisor_reg <= (others => '0');
            div_rem <= (others => '0');
            div_quot <= (others => '0');
            div_count <= 0;
            div_exp <= 0;
            div_sub <= '0';
            div_sign <= '0';
            div_rm <= (others => '0');
            sqrt_input <= (others => '0');
            sqrt_rem <= (others => '0');
            sqrt_root <= (others => '0');
            sqrt_count <= 0;
            sqrt_exp <= 0;
            sqrt_rm <= (others => '0');
            special_bits <= (others => '0');
            special_flags <= (others => '0');
        elsif rising_edge(clk) then
            done_reg <= '0';

            case state is
                when idle =>
                    if start = '1' then
                        a := operand_a;
                        b := operand_b;
                        signv := a(31) xor b(31);
                        outv.bits := (others => '0');
                        outv.flags := (others => '0');

                        if sqrt_mode = '1' then
                            invalid := false;
                            if is_nan(a) then
                                outv.bits := x"7FC00000";
                                if is_snan(a) then
                                    outv.flags(4) := '1';
                                end if;
                                invalid := true;
                            elsif a(31) = '1' and not is_zero(a) then
                                outv.bits := x"7FC00000";
                                outv.flags(4) := '1';
                                invalid := true;
                            elsif is_zero(a) then
                                outv.bits := a(31) & x"00000000";
                                invalid := true;
                            elsif is_inf(a) then
                                outv.bits := x"7F800000";
                                invalid := true;
                            end if;

                            if invalid then
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            else
                                expfield_a := to_integer(unsigned(a(30 downto 23)));
                                if expfield_a = 0 then
                                    ma := '0' & unsigned(a(22 downto 0));
                                    ea := -149;
                                else
                                    ma := '1' & unsigned(a(22 downto 0));
                                    ea := expfield_a - 150;
                                end if;

                                ta := top_bit(ma);
                                evalue := ea + ta;
                                na := shift_left(ma, 23 - ta);
                                if (evalue mod 2) /= 0 then
                                    eout := (evalue - 1) / 2;
                                else
                                    eout := evalue / 2;
                                end if;

                                shiftv := 29 + evalue - 2 * eout;
                                rad := shift_left(resize(na, 54), shiftv);
                                sqrt_input <= rad;
                                sqrt_rem <= (others => '0');
                                sqrt_root <= (others => '0');
                                sqrt_count <= 27;
                                sqrt_exp <= eout;
                                sqrt_rm <= rm;
                                state <= sqrt_run;
                            end if;
                        else
                            if is_nan(a) or is_nan(b) then
                                outv.bits := x"7FC00000";
                                if is_snan(a) or is_snan(b) then
                                    outv.flags(4) := '1';
                                end if;
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            elsif (is_zero(a) and is_zero(b)) or
                                  (is_inf(a) and is_inf(b)) then
                                outv.bits := x"7FC00000";
                                outv.flags(4) := '1';
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            elsif is_inf(a) then
                                outv.bits := signv & "11111111" & "00000000000000000000000";
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            elsif is_inf(b) then
                                outv.bits := signv & "00000000" & "00000000000000000000000";
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            elsif is_zero(b) then
                                outv.bits := signv & "11111111" & "00000000000000000000000";
                                outv.flags(3) := '1';
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            elsif is_zero(a) then
                                outv.bits := signv & "00000000" & "00000000000000000000000";
                                special_bits <= outv.bits;
                                special_flags <= outv.flags;
                                state <= special_wait;
                            else
                                expfield_a := to_integer(unsigned(a(30 downto 23)));
                                expfield_b := to_integer(unsigned(b(30 downto 23)));

                                if expfield_a = 0 then
                                    ma := '0' & unsigned(a(22 downto 0));
                                    ea := -149;
                                else
                                    ma := '1' & unsigned(a(22 downto 0));
                                    ea := expfield_a - 150;
                                end if;

                                if expfield_b = 0 then
                                    mb := '0' & unsigned(b(22 downto 0));
                                    eb := -149;
                                else
                                    mb := '1' & unsigned(b(22 downto 0));
                                    eb := expfield_b - 150;
                                end if;

                                ta := top_bit(ma);
                                tb := top_bit(mb);
                                na := shift_left(ma, 23 - ta);
                                nb := shift_left(mb, 23 - tb);

                                evalue := (ea + ta) - (eb + tb);
                                if na < nb then
                                    evalue := evalue - 1;
                                end if;

                                if evalue > 127 then
                                    outv.bits := overflow_result(signv, rm);
                                    outv.flags(2) := '1';
                                    outv.flags(0) := '1';
                                    special_bits <= outv.bits;
                                    special_flags <= outv.flags;
                                    state <= special_wait;
                                elsif evalue <= -150 then
                                    tiny_up := false;
                                    case rm is
                                        when "000" =>
                                            tiny_up := (evalue = -150) and (na /= nb);
                                        when "001" =>
                                            tiny_up := false;
                                        when "010" =>
                                            tiny_up := (signv = '1');
                                        when "011" =>
                                            tiny_up := (signv = '0');
                                        when "100" =>
                                            tiny_up := (evalue = -150);
                                        when others =>
                                            tiny_up := false;
                                    end case;

                                    outv.bits := signv & "00000000" &
                                                 "00000000000000000000000";
                                    if tiny_up then
                                        outv.bits(0) := '1';
                                    end if;
                                    outv.flags(0) := '1';
                                    outv.flags(1) := '1';
                                    special_bits <= outv.bits;
                                    special_flags <= outv.flags;
                                    state <= special_wait;
                                else
                                    if evalue >= -126 then
                                        if na < nb then
                                            k := 24;
                                        else
                                            k := 23;
                                        end if;
                                        div_sub <= '0';
                                    else
                                        k := ea - eb + ta - tb + 149;
                                        div_sub <= '1';
                                    end if;

                                    num := shift_left(resize(na, 56), k);
                                    den := resize(nb, 56);

                                    div_input <= num;
                                    divisor_reg <= den;
                                    div_rem <= (others => '0');
                                    div_quot <= (others => '0');
                                    div_count <= 28;
                                    div_exp <= evalue;
                                    div_sign <= signv;
                                    div_rm <= rm;
                                    state <= divide_run;
                                end if;
                            end if;
                        end if;
                    end if;

                when special_wait =>
                    result_reg <= special_bits;
                    flags_reg <= special_flags;
                    done_reg <= '1';
                    state <= idle;

                when divide_run =>
                    remv := div_rem;
                    qv := div_quot;
                    num := div_input;

                    for i in 1 to 2 loop
                        remv := shift_left(remv, 1);
                        remv(0) := num(55);
                        num := shift_left(num, 1);
                        qv := shift_left(qv, 1);
                        if remv >= divisor_reg then
                            remv := remv - divisor_reg;
                            qv(0) := '1';
                        end if;
                    end loop;

                    div_input <= num;
                    div_rem <= remv;
                    div_quot <= qv;
                    if div_count = 1 then
                        outv := round_division(qv, remv, divisor_reg, div_exp,
                                               div_sub, div_sign, div_rm);
                        result_reg <= outv.bits;
                        flags_reg <= outv.flags;
                        done_reg <= '1';
                        div_count <= 0;
                        state <= idle;
                    else
                        div_count <= div_count - 1;
                    end if;

                when sqrt_run =>
                    remv := sqrt_rem;
                    rootv := sqrt_root;
                    rad := sqrt_input;

                    incoming := rad(53 downto 52);
                    rad := shift_left(rad, 2);
                    remv := shift_left(remv, 2);
                    remv(1 downto 0) := incoming;
                    trial := shift_left(rootv, 2);
                    trial(0) := '1';
                    rootv := shift_left(rootv, 1);
                    if remv >= trial then
                        remv := remv - trial;
                        rootv(0) := '1';
                    end if;

                    sqrt_input <= rad;
                    sqrt_rem <= remv;
                    sqrt_root <= rootv;
                    if sqrt_count = 1 then
                        outv := round_sqrt(rootv, remv, sqrt_exp, sqrt_rm);
                        result_reg <= outv.bits;
                        flags_reg <= outv.flags;
                        done_reg <= '1';
                        sqrt_count <= 0;
                        state <= idle;
                    else
                        sqrt_count <= sqrt_count - 1;
                    end if;
            end case;
        end if;
    end process;
end architecture rtl;
