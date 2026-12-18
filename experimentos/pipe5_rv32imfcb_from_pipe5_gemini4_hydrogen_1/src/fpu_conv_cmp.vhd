library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_conv_cmp is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        op     : in  std_logic_vector(3 downto 0);
        rm     : in  std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0);
        fflags : out std_logic_vector(4 downto 0)
    );
end fpu_conv_cmp;

architecture behavioral of fpu_conv_cmp is
    constant CANONICAL_QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant RM_RNE : std_logic_vector(2 downto 0) := "000";
    constant RM_RTZ : std_logic_vector(2 downto 0) := "001";
    constant RM_RDN : std_logic_vector(2 downto 0) := "010";
    constant RM_RUP : std_logic_vector(2 downto 0) := "011";
    constant RM_RMM : std_logic_vector(2 downto 0) := "100";
begin
    process(a, b, op, rm)
        variable a_s        : std_logic;
        variable a_e        : unsigned(7 downto 0);
        variable a_f        : unsigned(22 downto 0);
        variable b_s        : std_logic;
        variable b_e        : unsigned(7 downto 0);
        variable b_f        : unsigned(22 downto 0);

        variable a_is_zero  : boolean;
        variable a_is_sub   : boolean;
        variable a_is_norm  : boolean;
        variable a_is_inf   : boolean;
        variable a_is_nan   : boolean;
        variable a_is_snan  : boolean;
        variable a_is_qnan  : boolean;

        variable b_is_zero  : boolean;
        variable b_is_nan   : boolean;
        variable b_is_snan  : boolean;

        variable a_lt_b     : boolean;
        variable a_eq_b     : boolean;
        variable rm_valid   : boolean;

        variable e_int      : integer range 0 to 255;
        variable ue_v       : integer range -127 to 128;
        variable mant_v     : unsigned(23 downto 0);
        variable wide_v     : unsigned(47 downto 0);
        variable int_part_v : unsigned(31 downto 0);
        variable g_v        : std_logic;
        variable st_v       : std_logic;
        variable inexact_v  : std_logic;
        variable round_up_v : std_logic;
        variable rmag_v     : unsigned(31 downto 0);
        variable exact_mag  : unsigned(31 downto 0);

        variable int_s      : std_logic;
        variable imag_v     : unsigned(31 downto 0);
        variable lz_v       : integer range 0 to 32;
        variable norm_v     : unsigned(31 downto 0);
        variable exp_v      : unsigned(7 downto 0);
        variable frac_v     : unsigned(22 downto 0);
        variable exp_frac_v : unsigned(30 downto 0);
        variable lsb_v      : std_logic;
        variable class_v    : std_logic_vector(31 downto 0);
    begin
        result <= (others => '0');
        fflags <= (others => '0');

        a_s := a(31);
        a_e := unsigned(a(30 downto 23));
        a_f := unsigned(a(22 downto 0));
        b_s := b(31);
        b_e := unsigned(b(30 downto 23));
        b_f := unsigned(b(22 downto 0));

        a_is_zero := (a_e = 0) and (a_f = 0);
        a_is_sub  := (a_e = 0) and (a_f /= 0);
        a_is_norm := (a_e >= 1) and (a_e <= 254);
        a_is_inf  := (a_e = 255) and (a_f = 0);
        a_is_nan  := (a_e = 255) and (a_f /= 0);
        a_is_snan := a_is_nan and (a_f(22) = '0');
        a_is_qnan := a_is_nan and (a_f(22) = '1');

        b_is_zero := (b_e = 0) and (b_f = 0);
        b_is_nan  := (b_e = 255) and (b_f /= 0);
        b_is_snan := b_is_nan and (b_f(22) = '0');

        rm_valid := (rm = RM_RNE) or (rm = RM_RTZ) or (rm = RM_RDN) or
                    (rm = RM_RUP) or (rm = RM_RMM);

        if a_is_zero and b_is_zero then
            a_eq_b := true;
            a_lt_b := false;
        else
            a_eq_b := (a = b);
            if a_s /= b_s then
                a_lt_b := (a_s = '1');
            elsif a_s = '0' then
                a_lt_b := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
            else
                a_lt_b := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
            end if;
        end if;

        case op is
            when "0000" => -- FSGNJ.S
                result <= b_s & a(30 downto 0);

            when "0001" => -- FSGNJN.S
                result <= (not b_s) & a(30 downto 0);

            when "0010" => -- FSGNJX.S
                result <= (a_s xor b_s) & a(30 downto 0);

            when "0011" => -- FMIN.S
                if a_is_snan or b_is_snan then
                    fflags(4) <= '1';
                end if;
                if a_is_nan and b_is_nan then
                    result <= CANONICAL_QNAN;
                elsif a_is_nan then
                    result <= b;
                elsif b_is_nan then
                    result <= a;
                elsif a_is_zero and b_is_zero then
                    if (a_s = '1') or (b_s = '1') then
                        result <= x"80000000";
                    else
                        result <= x"00000000";
                    end if;
                elsif a_lt_b then
                    result <= a;
                else
                    result <= b;
                end if;

            when "0100" => -- FMAX.S
                if a_is_snan or b_is_snan then
                    fflags(4) <= '1';
                end if;
                if a_is_nan and b_is_nan then
                    result <= CANONICAL_QNAN;
                elsif a_is_nan then
                    result <= b;
                elsif b_is_nan then
                    result <= a;
                elsif a_is_zero and b_is_zero then
                    if (a_s = '0') or (b_s = '0') then
                        result <= x"00000000";
                    else
                        result <= x"80000000";
                    end if;
                elsif a_lt_b then
                    result <= b;
                else
                    result <= a;
                end if;

            when "0101" => -- FEQ.S
                if a_is_snan or b_is_snan then
                    fflags(4) <= '1';
                end if;
                if a_is_nan or b_is_nan then
                    result <= x"00000000";
                elsif a_eq_b then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when "0110" => -- FLT.S
                if a_is_nan or b_is_nan then
                    fflags(4) <= '1';
                    result    <= x"00000000";
                elsif a_lt_b then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when "0111" => -- FLE.S
                if a_is_nan or b_is_nan then
                    fflags(4) <= '1';
                    result    <= x"00000000";
                elsif a_lt_b or a_eq_b then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when "1000" => -- FCVT.W.S
                if not rm_valid then
                    result <= x"00000000";
                    fflags <= "00000";
                elsif a_is_nan or (a_is_inf and a_s = '0') then
                    result <= x"7FFFFFFF";
                    fflags <= "10000";
                elsif a_is_inf and a_s = '1' then
                    result <= x"80000000";
                    fflags <= "10000";
                elsif a_is_zero then
                    result <= x"00000000";
                    fflags <= "00000";
                else
                    e_int := to_integer(a_e);
                    ue_v  := e_int - 127;
                    mant_v := '1' & a_f;

                    if e_int >= 159 then -- |a| >= 2^32
                        if a_s = '0' then
                            result <= x"7FFFFFFF";
                        else
                            result <= x"80000000";
                        end if;
                        fflags <= "10000";
                    elsif e_int = 158 then -- 2^31 <= |a| < 2^32
                        if a_s = '0' then
                            result <= x"7FFFFFFF";
                            fflags <= "10000";
                        elsif a_f = 0 then
                            result <= x"80000000";
                            fflags <= "00000";
                        else
                            result <= x"80000000";
                            fflags <= "10000";
                        end if;
                    elsif e_int >= 150 then -- 2^23 <= |a| < 2^31 (exact integer)
                        exact_mag := shift_left(resize(mant_v, 32), ue_v - 23);
                        if a_s = '0' then
                            result <= std_logic_vector(exact_mag);
                        else
                            result <= std_logic_vector(-signed(exact_mag));
                        end if;
                        fflags <= "00000";
                    else -- |a| < 2^23 (fractional rounding possible)
                        if e_int <= 125 then -- 0 < |a| < 0.5
                            int_part_v := (others => '0');
                            g_v        := '0';
                            st_v       := '1';
                        else -- 0.5 <= |a| < 2^23
                            wide_v     := shift_left(resize(mant_v, 48), ue_v + 1);
                            int_part_v := resize(wide_v(47 downto 24), 32);
                            g_v        := wide_v(23);
                            if wide_v(22 downto 0) /= 0 then
                                st_v := '1';
                            else
                                st_v := '0';
                            end if;
                        end if;

                        inexact_v := g_v or st_v;
                        case rm is
                            when RM_RNE =>
                                round_up_v := g_v and (int_part_v(0) or st_v);
                            when RM_RTZ =>
                                round_up_v := '0';
                            when RM_RDN =>
                                round_up_v := a_s and inexact_v;
                            when RM_RUP =>
                                round_up_v := (not a_s) and inexact_v;
                            when RM_RMM =>
                                round_up_v := g_v;
                            when others =>
                                round_up_v := '0';
                        end case;

                        if round_up_v = '1' then
                            rmag_v := int_part_v + 1;
                        else
                            rmag_v := int_part_v;
                        end if;

                        if a_s = '0' then
                            result <= std_logic_vector(rmag_v);
                        else
                            result <= std_logic_vector(-signed(rmag_v));
                        end if;
                        fflags <= "0000" & inexact_v;
                    end if;
                end if;

            when "1001" => -- FCVT.WU.S
                if not rm_valid then
                    result <= x"00000000";
                    fflags <= "00000";
                elsif a_is_nan or (a_is_inf and a_s = '0') then
                    result <= x"FFFFFFFF";
                    fflags <= "10000";
                elsif a_is_inf and a_s = '1' then
                    result <= x"00000000";
                    fflags <= "10000";
                elsif a_is_zero then
                    result <= x"00000000";
                    fflags <= "00000";
                else
                    e_int := to_integer(a_e);
                    ue_v  := e_int - 127;
                    mant_v := '1' & a_f;

                    if e_int >= 159 then -- |a| >= 2^32
                        if a_s = '0' then
                            result <= x"FFFFFFFF";
                        else
                            result <= x"00000000";
                        end if;
                        fflags <= "10000";
                    elsif e_int >= 150 then -- 2^23 <= |a| < 2^32 (exact integer)
                        if a_s = '1' then
                            result <= x"00000000";
                            fflags <= "10000";
                        else
                            exact_mag := shift_left(resize(mant_v, 32), ue_v - 23);
                            result    <= std_logic_vector(exact_mag);
                            fflags    <= "00000";
                        end if;
                    else -- |a| < 2^23
                        if e_int <= 125 then -- 0 < |a| < 0.5
                            int_part_v := (others => '0');
                            g_v        := '0';
                            st_v       := '1';
                        else -- 0.5 <= |a| < 2^23
                            wide_v     := shift_left(resize(mant_v, 48), ue_v + 1);
                            int_part_v := resize(wide_v(47 downto 24), 32);
                            g_v        := wide_v(23);
                            if wide_v(22 downto 0) /= 0 then
                                st_v := '1';
                            else
                                st_v := '0';
                            end if;
                        end if;

                        inexact_v := g_v or st_v;
                        case rm is
                            when RM_RNE =>
                                round_up_v := g_v and (int_part_v(0) or st_v);
                            when RM_RTZ =>
                                round_up_v := '0';
                            when RM_RDN =>
                                round_up_v := a_s and inexact_v;
                            when RM_RUP =>
                                round_up_v := (not a_s) and inexact_v;
                            when RM_RMM =>
                                round_up_v := g_v;
                            when others =>
                                round_up_v := '0';
                        end case;

                        if round_up_v = '1' then
                            rmag_v := int_part_v + 1;
                        else
                            rmag_v := int_part_v;
                        end if;

                        if a_s = '1' then
                            if rmag_v = 0 then
                                result <= x"00000000";
                                fflags <= "0000" & inexact_v;
                            else
                                result <= x"00000000";
                                fflags <= "10000";
                            end if;
                        else
                            result <= std_logic_vector(rmag_v);
                            fflags <= "0000" & inexact_v;
                        end if;
                    end if;
                end if;

            when "1010" | "1011" => -- FCVT.S.W / FCVT.S.WU
                if not rm_valid then
                    result <= x"00000000";
                    fflags <= "00000";
                elsif a = x"00000000" then
                    result <= x"00000000";
                    fflags <= "00000";
                else
                    if op = "1010" then
                        int_s := a(31);
                        if a(31) = '1' then
                            imag_v := unsigned(-signed(a));
                        else
                            imag_v := unsigned(a);
                        end if;
                    else
                        int_s  := '0';
                        imag_v := unsigned(a);
                    end if;

                    lz_v := 0;
                    for i in 31 downto 0 loop
                        if imag_v(i) = '1' then
                            exit;
                        end if;
                        lz_v := lz_v + 1;
                    end loop;

                    norm_v := shift_left(imag_v, lz_v);
                    exp_v  := to_unsigned(158 - lz_v, 8);
                    frac_v := norm_v(30 downto 8);
                    lsb_v  := norm_v(8);
                    g_v    := norm_v(7);
                    if norm_v(6 downto 0) /= 0 then
                        st_v := '1';
                    else
                        st_v := '0';
                    end if;

                    inexact_v := g_v or st_v;
                    case rm is
                        when RM_RNE =>
                            round_up_v := g_v and (lsb_v or st_v);
                        when RM_RTZ =>
                            round_up_v := '0';
                        when RM_RDN =>
                            round_up_v := int_s and inexact_v;
                        when RM_RUP =>
                            round_up_v := (not int_s) and inexact_v;
                        when RM_RMM =>
                            round_up_v := g_v;
                        when others =>
                            round_up_v := '0';
                    end case;

                    exp_frac_v := exp_v & frac_v;
                    if round_up_v = '1' then
                        exp_frac_v := exp_frac_v + 1;
                    end if;

                    result <= int_s & std_logic_vector(exp_frac_v);
                    fflags <= "0000" & inexact_v;
                end if;

            when "1100" => -- FCLASS.S
                class_v := (others => '0');
                if a_is_inf and a_s = '1' then
                    class_v(0) := '1';
                elsif a_is_norm and a_s = '1' then
                    class_v(1) := '1';
                elsif a_is_sub and a_s = '1' then
                    class_v(2) := '1';
                elsif a_is_zero and a_s = '1' then
                    class_v(3) := '1';
                elsif a_is_zero and a_s = '0' then
                    class_v(4) := '1';
                elsif a_is_sub and a_s = '0' then
                    class_v(5) := '1';
                elsif a_is_norm and a_s = '0' then
                    class_v(6) := '1';
                elsif a_is_inf and a_s = '0' then
                    class_v(7) := '1';
                elsif a_is_snan then
                    class_v(8) := '1';
                elsif a_is_qnan then
                    class_v(9) := '1';
                end if;
                result <= class_v;

            when "1101" | "1110" => -- FMV.X.W / FMV.W.X
                result <= a;

            when others => -- Reserved (1111)
                result <= x"00000000";
                fflags <= "00000";
        end case;
    end process;
end behavioral;
