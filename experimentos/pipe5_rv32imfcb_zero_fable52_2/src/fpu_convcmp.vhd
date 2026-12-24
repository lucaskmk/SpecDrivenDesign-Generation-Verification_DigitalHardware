library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_convcmp is
    port(
        funct7 : in std_logic_vector(6 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        rs2_field : in std_logic_vector(4 downto 0);
        rm : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        int_in : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags : out std_logic_vector(4 downto 0)
    );
end fpu_convcmp;

architecture rtl of fpu_convcmp is
    signal r_sign   : std_logic;
    signal r_exp    : signed(11 downto 0);
    signal r_sig    : std_logic_vector(26 downto 0);
    signal r_result : std_logic_vector(31 downto 0);
    signal r_flags  : std_logic_vector(4 downto 0);
begin

    -- Single shared round-and-pack instance (integer to float only)
    u_round : entity work.fp_round
        port map(
            sign   => r_sign,
            exp    => r_exp,
            sig    => r_sig,
            rm     => rm,
            result => r_result,
            flags  => r_flags
        );

    -- Integer to float preparation: magnitude, leading-one search, normalize
    i2f_prep : process(int_in, rs2_field)
        variable m      : unsigned(31 downto 0);
        variable n      : unsigned(31 downto 0);
        variable p      : integer range 0 to 31;
        variable neg    : std_logic;
        variable sticky : std_logic;
    begin
        neg := '0';
        m := unsigned(int_in);
        if rs2_field = "00000" and int_in(31) = '1' then
            neg := '1';
            m := to_unsigned(0, 32) - unsigned(int_in);
        end if;

        p := 0;
        for i in 0 to 31 loop
            if m(i) = '1' then
                p := i;
            end if;
        end loop;

        n := shift_left(m, 31 - p);

        sticky := '0';
        if n(5 downto 0) /= "000000" then
            sticky := '1';
        end if;

        if m = to_unsigned(0, 32) then
            r_sign <= '0';
            r_sig  <= (others => '0');
            r_exp  <= to_signed(127, 12);
        else
            r_sign <= neg;
            r_sig  <= std_logic_vector(n(31 downto 8)) & n(7) & n(6) & sticky;
            r_exp  <= to_signed(127 + p, 12);
        end if;
    end process;

    main : process(funct7, funct3, rs2_field, rm, a, b, int_in, r_result, r_flags)
        variable a_exp_ones, b_exp_ones : boolean;
        variable a_exp_zero             : boolean;
        variable a_frac_zero, b_frac_zero : boolean;
        variable a_nan, b_nan           : boolean;
        variable a_snan, b_snan         : boolean;
        variable a_inf                  : boolean;
        variable a_zero, b_zero         : boolean;
        variable both_zero              : boolean;
        variable mag_lt                 : boolean;
        variable lt_val, eq_val         : boolean;
        variable lt_total               : boolean;
        variable res                    : std_logic_vector(31 downto 0);
        variable flg                    : std_logic_vector(4 downto 0);
        -- float to int
        variable expi   : integer range 0 to 255;
        variable eff    : integer range 1 to 255;
        variable sh     : integer range 0 to 255;
        variable mant   : unsigned(23 downto 0);
        variable ext    : unsigned(49 downto 0);
        variable mag    : unsigned(32 downto 0);
        variable mag_r  : unsigned(32 downto 0);
        variable g, t, inc : std_logic;
        variable big    : boolean;
        variable sgn    : std_logic;
        variable is_wu  : boolean;
    begin
        res := (others => '0');
        flg := (others => '0');

        a_exp_ones  := a(30 downto 23) = "11111111";
        b_exp_ones  := b(30 downto 23) = "11111111";
        a_exp_zero  := a(30 downto 23) = "00000000";
        a_frac_zero := unsigned(a(22 downto 0)) = 0;
        b_frac_zero := unsigned(b(22 downto 0)) = 0;
        a_nan  := a_exp_ones and not a_frac_zero;
        b_nan  := b_exp_ones and not b_frac_zero;
        a_snan := a_nan and a(22) = '0';
        b_snan := b_nan and b(22) = '0';
        a_inf  := a_exp_ones and a_frac_zero;
        a_zero := unsigned(a(30 downto 0)) = 0;
        b_zero := unsigned(b(30 downto 0)) = 0;
        both_zero := a_zero and b_zero;

        -- Ordering (valid when neither operand is NaN)
        mag_lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        if a(31) /= b(31) then
            lt_total := a(31) = '1';
            lt_val   := (a(31) = '1') and not both_zero;
        elsif a(31) = '0' then
            lt_total := mag_lt;
            lt_val   := mag_lt;
        else
            lt_total := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
            lt_val   := lt_total;
        end if;
        eq_val := (a = b) or both_zero;

        case funct7 is
            -- Sign injection
            when "0010000" =>
                case funct3 is
                    when "000" =>
                        res := b(31) & a(30 downto 0);
                    when "001" =>
                        res := (not b(31)) & a(30 downto 0);
                    when "010" =>
                        res := (a(31) xor b(31)) & a(30 downto 0);
                    when others =>
                        null;
                end case;

            -- Min / max
            when "0010100" =>
                if funct3 = "000" or funct3 = "001" then
                    if a_snan or b_snan then
                        flg(4) := '1';
                    end if;
                    if a_nan and b_nan then
                        res := x"7FC00000";
                    elsif a_nan then
                        res := b;
                    elsif b_nan then
                        res := a;
                    elsif funct3 = "000" then
                        if lt_total then
                            res := a;
                        else
                            res := b;
                        end if;
                    else
                        if lt_total then
                            res := b;
                        else
                            res := a;
                        end if;
                    end if;
                end if;

            -- Comparisons
            when "1010000" =>
                case funct3 is
                    when "000" =>  -- FLE
                        if a_nan or b_nan then
                            flg(4) := '1';
                        elsif lt_val or eq_val then
                            res(0) := '1';
                        end if;
                    when "001" =>  -- FLT
                        if a_nan or b_nan then
                            flg(4) := '1';
                        elsif lt_val then
                            res(0) := '1';
                        end if;
                    when "010" =>  -- FEQ
                        if a_snan or b_snan then
                            flg(4) := '1';
                        end if;
                        if (not a_nan) and (not b_nan) and eq_val then
                            res(0) := '1';
                        end if;
                    when others =>
                        null;
                end case;

            -- Float to integer
            when "1100000" =>
                if rs2_field = "00000" or rs2_field = "00001" then
                    is_wu := rs2_field = "00001";
                    sgn := a(31);
                    expi := to_integer(unsigned(a(30 downto 23)));
                    if expi = 0 then
                        eff := 1;
                        mant := unsigned('0' & a(22 downto 0));
                    else
                        eff := expi;
                        mant := unsigned('1' & a(22 downto 0));
                    end if;

                    mag := (others => '0');
                    g := '0';
                    t := '0';
                    big := false;

                    if eff >= 159 then
                        big := true;
                    elsif eff >= 150 then
                        mag := shift_left(resize(mant, 33), eff - 150);
                    else
                        sh := 150 - eff;
                        if sh > 26 then
                            sh := 26;
                        end if;
                        ext := shift_right(mant & to_unsigned(0, 26), sh);
                        mag := resize(ext(49 downto 26), 33);
                        g := ext(25);
                        if ext(24 downto 0) /= to_unsigned(0, 25) then
                            t := '1';
                        end if;
                    end if;

                    case rm is
                        when "001" =>
                            inc := '0';
                        when "010" =>
                            inc := sgn and (g or t);
                        when "011" =>
                            inc := (not sgn) and (g or t);
                        when "100" =>
                            inc := g;
                        when others =>
                            inc := g and (t or mag(0));
                    end case;

                    mag_r := mag;
                    if inc = '1' then
                        mag_r := mag + 1;
                    end if;

                    if a_nan then
                        flg(4) := '1';
                        if is_wu then
                            res := x"FFFFFFFF";
                        else
                            res := x"7FFFFFFF";
                        end if;
                    elsif a_inf or big then
                        flg(4) := '1';
                        if is_wu then
                            if sgn = '1' then
                                res := x"00000000";
                            else
                                res := x"FFFFFFFF";
                            end if;
                        else
                            if sgn = '1' then
                                res := x"80000000";
                            else
                                res := x"7FFFFFFF";
                            end if;
                        end if;
                    elsif is_wu then
                        if sgn = '1' then
                            res := x"00000000";
                            if mag_r /= to_unsigned(0, 33) then
                                flg(4) := '1';
                            else
                                flg(0) := g or t;
                            end if;
                        else
                            if mag_r(32) = '1' then
                                res := x"FFFFFFFF";
                                flg(4) := '1';
                            else
                                res := std_logic_vector(mag_r(31 downto 0));
                                flg(0) := g or t;
                            end if;
                        end if;
                    else
                        if sgn = '1' then
                            if mag_r(32) = '1' or
                               (mag_r(31) = '1' and mag_r(30 downto 0) /= to_unsigned(0, 31)) then
                                res := x"80000000";
                                flg(4) := '1';
                            else
                                res := std_logic_vector(to_unsigned(0, 32) - mag_r(31 downto 0));
                                flg(0) := g or t;
                            end if;
                        else
                            if mag_r(32) = '1' or mag_r(31) = '1' then
                                res := x"7FFFFFFF";
                                flg(4) := '1';
                            else
                                res := std_logic_vector(mag_r(31 downto 0));
                                flg(0) := g or t;
                            end if;
                        end if;
                    end if;
                end if;

            -- Integer to float (through fp_round)
            when "1101000" =>
                if rs2_field = "00000" or rs2_field = "00001" then
                    res := r_result;
                    flg := r_flags;
                end if;

            -- FMV.X.W / FCLASS.S
            when "1110000" =>
                if funct3 = "000" then
                    res := a;
                elsif funct3 = "001" then
                    if a_nan then
                        if a(22) = '1' then
                            res(9) := '1';
                        else
                            res(8) := '1';
                        end if;
                    elsif a_inf then
                        if a(31) = '1' then
                            res(0) := '1';
                        else
                            res(7) := '1';
                        end if;
                    elsif a_zero then
                        if a(31) = '1' then
                            res(3) := '1';
                        else
                            res(4) := '1';
                        end if;
                    elsif a_exp_zero then
                        if a(31) = '1' then
                            res(2) := '1';
                        else
                            res(5) := '1';
                        end if;
                    else
                        if a(31) = '1' then
                            res(1) := '1';
                        else
                            res(6) := '1';
                        end if;
                    end if;
                end if;

            -- FMV.W.X
            when "1111000" =>
                if funct3 = "000" then
                    res := int_in;
                end if;

            when others =>
                null;
        end case;

        result <= res;
        flags  <= flg;
    end process;

end rtl;
