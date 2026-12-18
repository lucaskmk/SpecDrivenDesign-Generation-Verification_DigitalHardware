library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_fma is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        op     : in  std_logic_vector(2 downto 0);
        rm     : in  std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0);
        fflags : out std_logic_vector(4 downto 0)
    );
end fpu_fma;

architecture rtl of fpu_fma is
    constant CANONICAL_QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant POS_ONE        : std_logic_vector(31 downto 0) := x"3F800000";

    function clz24(v : unsigned(23 downto 0)) return integer is
    begin
        for i in 23 downto 0 loop
            if v(i) = '1' then
                return 23 - i;
            end if;
        end loop;
        return 24;
    end function;

    function clz48(v : unsigned(47 downto 0)) return integer is
    begin
        for i in 47 downto 0 loop
            if v(i) = '1' then
                return 47 - i;
            end if;
        end loop;
        return 48;
    end function;

    function clz53(v : unsigned(52 downto 0)) return integer is
    begin
        for i in 52 downto 0 loop
            if v(i) = '1' then
                return 52 - i;
            end if;
        end loop;
        return 53;
    end function;

    function or_reduce26(v : unsigned(25 downto 0)) return std_logic is
    begin
        if v /= 0 then
            return '1';
        else
            return '0';
        end if;
    end function;

    function compute_round_up(
        rm_in   : std_logic_vector(2 downto 0);
        sign_in : std_logic;
        lsb_in  : std_logic;
        g_in    : std_logic;
        r_in    : std_logic;
        s_in    : std_logic
    ) return std_logic is
        variable inx : std_logic;
    begin
        inx := g_in or r_in or s_in;
        case rm_in is
            when "000" => return g_in and (r_in or s_in or lsb_in); -- RNE
            when "001" => return '0';                               -- RTZ
            when "010" => return sign_in and inx;                   -- RDN
            when "011" => return (not sign_in) and inx;             -- RUP
            when "100" => return g_in;                              -- RMM
            when others => return '0';
        end case;
    end function;
begin
    process(a, b, c, op, rm)
        variable op_a       : std_logic_vector(31 downto 0);
        variable op_b       : std_logic_vector(31 downto 0);
        variable op_c       : std_logic_vector(31 downto 0);
        variable neg_prod   : std_logic;
        variable neg_c      : std_logic;
        variable is_mul     : std_logic;

        variable a_sign     : std_logic;
        variable a_exp      : unsigned(7 downto 0);
        variable a_frac     : unsigned(22 downto 0);
        variable a_is_zero  : boolean;
        variable a_is_inf   : boolean;
        variable a_is_nan   : boolean;
        variable a_is_snan  : boolean;
        variable a_is_qnan  : boolean;

        variable b_sign     : std_logic;
        variable b_exp      : unsigned(7 downto 0);
        variable b_frac     : unsigned(22 downto 0);
        variable b_is_zero  : boolean;
        variable b_is_inf   : boolean;
        variable b_is_nan   : boolean;
        variable b_is_snan  : boolean;
        variable b_is_qnan  : boolean;

        variable c_sign     : std_logic;
        variable c_exp      : unsigned(7 downto 0);
        variable c_frac     : unsigned(22 downto 0);
        variable c_is_zero  : boolean;
        variable c_is_inf   : boolean;
        variable c_is_nan   : boolean;
        variable c_is_snan  : boolean;
        variable c_is_qnan  : boolean;

        variable p_sign     : std_logic;
        variable c_eff_sign : std_logic;
        variable p_is_inf   : boolean;
        variable p_is_zero  : boolean;

        variable mant_a     : unsigned(23 downto 0);
        variable mant_b     : unsigned(23 downto 0);
        variable mant_c     : unsigned(23 downto 0);
        variable exp_a_unb  : integer;
        variable exp_b_unb  : integer;
        variable exp_c_unb  : integer;

        variable prod_mant  : unsigned(47 downto 0);
        variable lz_p       : integer;
        variable prod_norm  : unsigned(47 downto 0);
        variable exp_p      : integer;

        variable lz_c       : integer;
        variable c_norm     : unsigned(23 downto 0);
        variable exp_c      : integer;

        variable eff_sub    : std_logic;
        variable exp_hi     : integer;
        variable diff_exp   : integer;
        variable hi_vec     : unsigned(52 downto 0);
        variable lo_vec     : unsigned(52 downto 0);
        variable shift_src  : unsigned(51 downto 0);
        variable shifted_52 : unsigned(51 downto 0);
        variable sticky_lo  : std_logic;

        variable mag_sum    : unsigned(52 downto 0);
        variable res_sign   : std_logic;
        variable sticky_pre : std_logic;

        variable lz_m       : integer;
        variable norm_sig   : unsigned(51 downto 0);
        variable sticky_nrm : std_logic;
        variable exp_norm   : integer;

        variable sig24      : unsigned(23 downto 0);
        variable g_bit      : std_logic;
        variable r_bit      : std_logic;
        variable s_bit      : std_logic;
        variable inexact    : std_logic;
        variable round_up   : std_logic;
        variable sig_rnd    : unsigned(24 downto 0);
        variable final_exp  : integer;
        variable final_frac : unsigned(22 downto 0);

        variable sub_shift  : integer;
        variable sub_sh_vec : unsigned(51 downto 0);
        variable lost_bits  : std_logic;
        variable g_unb      : std_logic;
        variable r_unb      : std_logic;
        variable s_unb      : std_logic;
        variable rup_unb    : std_logic;
        variable tiny_after : std_logic;

        variable z_sign     : std_logic;
        variable ovf_inf    : boolean;
    begin
        result <= CANONICAL_QNAN;
        fflags <= "00000";

        if op = "111" or rm = "101" or rm = "110" or rm = "111" then
            result <= CANONICAL_QNAN;
            fflags <= "00000";
        else
            neg_prod := '0';
            neg_c    := '0';
            is_mul   := '0';
            op_a     := a;
            op_b     := b;
            op_c     := c;

            case op is
                when "000" => -- FADD.S: a * 1.0 + b
                    op_b := POS_ONE;
                    op_c := b;
                when "001" => -- FSUB.S: a * 1.0 - b
                    op_b  := POS_ONE;
                    op_c  := b;
                    neg_c := '1';
                when "010" => -- FMUL.S: a * b
                    op_c   := (others => '0');
                    is_mul := '1';
                when "011" => -- FMADD.S: +(a * b) + c
                    null;
                when "100" => -- FMSUB.S: +(a * b) - c
                    neg_c := '1';
                when "101" => -- FNMSUB.S: -(a * b) + c
                    neg_prod := '1';
                when "110" => -- FNMADD.S: -(a * b) - c
                    neg_prod := '1';
                    neg_c    := '1';
                when others =>
                    null;
            end case;

            a_sign    := op_a(31);
            a_exp     := unsigned(op_a(30 downto 23));
            a_frac    := unsigned(op_a(22 downto 0));
            a_is_zero := (a_exp = 0) and (a_frac = 0);
            a_is_inf  := (a_exp = 255) and (a_frac = 0);
            a_is_nan  := (a_exp = 255) and (a_frac /= 0);
            a_is_snan := a_is_nan and (a_frac(22) = '0');
            a_is_qnan := a_is_nan and (a_frac(22) = '1');

            b_sign    := op_b(31);
            b_exp     := unsigned(op_b(30 downto 23));
            b_frac    := unsigned(op_b(22 downto 0));
            b_is_zero := (b_exp = 0) and (b_frac = 0);
            b_is_inf  := (b_exp = 255) and (b_frac = 0);
            b_is_nan  := (b_exp = 255) and (b_frac /= 0);
            b_is_snan := b_is_nan and (b_frac(22) = '0');
            b_is_qnan := b_is_nan and (b_frac(22) = '1');

            c_sign    := op_c(31);
            c_exp     := unsigned(op_c(30 downto 23));
            c_frac    := unsigned(op_c(22 downto 0));
            c_is_zero := (c_exp = 0) and (c_frac = 0);
            c_is_inf  := (c_exp = 255) and (c_frac = 0);
            c_is_nan  := (c_exp = 255) and (c_frac /= 0);
            c_is_snan := c_is_nan and (c_frac(22) = '0');
            c_is_qnan := c_is_nan and (c_frac(22) = '1');

            p_sign     := a_sign xor b_sign xor neg_prod;
            c_eff_sign := c_sign xor neg_c;
            p_is_inf   := a_is_inf or b_is_inf;
            p_is_zero  := a_is_zero or b_is_zero;

            -- 1. Check NV: active sNaN or 0 * Inf
            if a_is_snan or b_is_snan or ((is_mul = '0') and c_is_snan) or
               (a_is_zero and b_is_inf) or (a_is_inf and b_is_zero) then
                result <= CANONICAL_QNAN;
                fflags <= "10000";

            -- 2. Check qNaN
            elsif a_is_qnan or b_is_qnan or ((is_mul = '0') and c_is_qnan) then
                result <= CANONICAL_QNAN;
                fflags <= "00000";

            -- 3. Check Inf
            elsif p_is_inf and (is_mul = '0') and c_is_inf then
                if p_sign /= c_eff_sign then
                    result <= CANONICAL_QNAN;
                    fflags <= "10000";
                else
                    result <= p_sign & "11111111" & (22 downto 0 => '0');
                    fflags <= "00000";
                end if;
            elsif p_is_inf then
                result <= p_sign & "11111111" & (22 downto 0 => '0');
                fflags <= "00000";
            elsif (is_mul = '0') and c_is_inf then
                result <= c_eff_sign & "11111111" & (22 downto 0 => '0');
                fflags <= "00000";

            -- 4. Check Zero shortcuts
            elsif (is_mul = '1') and p_is_zero then
                result <= p_sign & (30 downto 0 => '0');
                fflags <= "00000";
            elsif p_is_zero and c_is_zero then
                if p_sign = c_eff_sign then
                    z_sign := p_sign;
                elsif rm = "010" then
                    z_sign := '1';
                else
                    z_sign := '0';
                end if;
                result <= z_sign & (30 downto 0 => '0');
                fflags <= "00000";
            elsif p_is_zero then
                result <= c_eff_sign & op_c(30 downto 0);
                fflags <= "00000";

            -- 5. Finite nonzero product (and possibly finite nonzero c)
            else
                if a_exp = 0 then
                    mant_a    := '0' & a_frac;
                    exp_a_unb := -126;
                else
                    mant_a    := '1' & a_frac;
                    exp_a_unb := to_integer(a_exp) - 127;
                end if;

                if b_exp = 0 then
                    mant_b    := '0' & b_frac;
                    exp_b_unb := -126;
                else
                    mant_b    := '1' & b_frac;
                    exp_b_unb := to_integer(b_exp) - 127;
                end if;

                prod_mant := mant_a * mant_b;
                lz_p      := clz48(prod_mant);
                prod_norm := shift_left(prod_mant, lz_p);
                exp_p     := exp_a_unb + exp_b_unb + 1 - lz_p;

                if (is_mul = '1') or c_is_zero then
                    eff_sub    := '0';
                    exp_hi     := exp_p;
                    hi_vec     := '0' & prod_norm & "0000";
                    lo_vec     := (others => '0');
                    sticky_lo  := '0';
                    res_sign   := p_sign;
                else
                    if c_exp = 0 then
                        mant_c    := '0' & c_frac;
                        exp_c_unb := -126;
                    else
                        mant_c    := '1' & c_frac;
                        exp_c_unb := to_integer(c_exp) - 127;
                    end if;
                    lz_c   := clz24(mant_c);
                    c_norm := shift_left(mant_c, lz_c);
                    exp_c  := exp_c_unb - lz_c;

                    eff_sub := p_sign xor c_eff_sign;

                    if exp_p >= exp_c then
                        exp_hi    := exp_p;
                        diff_exp  := exp_p - exp_c;
                        hi_vec    := '0' & prod_norm & "0000";
                        shift_src := c_norm & (27 downto 0 => '0');
                        if diff_exp = 0 then
                            lo_vec    := '0' & shift_src;
                            sticky_lo := '0';
                        elsif diff_exp >= 52 then
                            lo_vec    := (others => '0');
                            sticky_lo := '1';
                        else
                            shifted_52 := shift_right(shift_src, diff_exp);
                            lo_vec     := '0' & shifted_52;
                            sticky_lo  := '0';
                            for i in 0 to 50 loop
                                if i < diff_exp and shift_src(i) = '1' then
                                    sticky_lo := '1';
                                end if;
                            end loop;
                        end if;
                    else
                        exp_hi    := exp_c;
                        diff_exp  := exp_c - exp_p;
                        hi_vec    := '0' & c_norm & (27 downto 0 => '0');
                        shift_src := prod_norm & "0000";
                        if diff_exp >= 52 then
                            lo_vec    := (others => '0');
                            sticky_lo := '1';
                        else
                            shifted_52 := shift_right(shift_src, diff_exp);
                            lo_vec     := '0' & shifted_52;
                            sticky_lo  := '0';
                            for i in 0 to 50 loop
                                if i < diff_exp and shift_src(i) = '1' then
                                    sticky_lo := '1';
                                end if;
                            end loop;
                        end if;
                    end if;
                end if;

                if (is_mul = '1') or c_is_zero then
                    mag_sum    := hi_vec;
                    sticky_pre := '0';
                elsif eff_sub = '0' then
                    mag_sum    := hi_vec + lo_vec;
                    res_sign   := p_sign;
                    sticky_pre := sticky_lo;
                else
                    if sticky_lo = '1' then
                        mag_sum    := hi_vec - lo_vec - 1;
                        sticky_pre := '1';
                        if exp_p >= exp_c then
                            res_sign := p_sign;
                        else
                            res_sign := c_eff_sign;
                        end if;
                    elsif hi_vec > lo_vec then
                        mag_sum    := hi_vec - lo_vec;
                        sticky_pre := '0';
                        if exp_p >= exp_c then
                            res_sign := p_sign;
                        else
                            res_sign := c_eff_sign;
                        end if;
                    elsif lo_vec > hi_vec then
                        mag_sum    := lo_vec - hi_vec;
                        sticky_pre := '0';
                        if exp_p >= exp_c then
                            res_sign := c_eff_sign;
                        else
                            res_sign := p_sign;
                        end if;
                    else
                        mag_sum    := (others => '0');
                        sticky_pre := '0';
                        if rm = "010" then
                            res_sign := '1';
                        else
                            res_sign := '0';
                        end if;
                    end if;
                end if;

                if mag_sum = 0 then
                    result <= res_sign & (30 downto 0 => '0');
                    fflags <= "00000";
                else
                    lz_m := clz53(mag_sum);
                    if lz_m = 0 then
                        norm_sig   := mag_sum(52 downto 1);
                        sticky_nrm := sticky_pre or mag_sum(0);
                        exp_norm   := exp_hi + 1;
                    else
                        norm_sig   := shift_left(mag_sum(51 downto 0), lz_m - 1);
                        sticky_nrm := sticky_pre;
                        exp_norm   := exp_hi - (lz_m - 1);
                    end if;

                    if exp_norm >= -126 then
                        sig24    := norm_sig(51 downto 28);
                        g_bit    := norm_sig(27);
                        r_bit    := norm_sig(26);
                        s_bit    := or_reduce26(norm_sig(25 downto 0)) or sticky_nrm;
                        inexact  := g_bit or r_bit or s_bit;
                        round_up := compute_round_up(rm, res_sign, sig24(0), g_bit, r_bit, s_bit);

                        sig_rnd := ('0' & sig24) + (to_unsigned(0, 24) & round_up);
                        if sig_rnd(24) = '1' then
                            final_exp  := exp_norm + 1;
                            final_frac := (others => '0');
                        else
                            final_exp  := exp_norm;
                            final_frac := sig_rnd(22 downto 0);
                        end if;

                        if final_exp > 127 then
                            fflags <= "00101"; -- OF + NX
                            case rm is
                                when "000" | "100" => ovf_inf := true;
                                when "001"         => ovf_inf := false;
                                when "010"         => ovf_inf := (res_sign = '1');
                                when "011"         => ovf_inf := (res_sign = '0');
                                when others        => ovf_inf := true;
                            end case;
                            if ovf_inf then
                                result <= res_sign & "11111111" & (22 downto 0 => '0');
                            else
                                result <= res_sign & "11111110" & (22 downto 0 => '1');
                            end if;
                        else
                            result <= res_sign & std_logic_vector(to_unsigned(final_exp + 127, 8)) & std_logic_vector(final_frac);
                            fflags <= "0000" & inexact;
                        end if;
                    else
                        -- Subnormal / tininess regime (exp_norm < -126)
                        sub_shift := -126 - exp_norm;

                        -- Unbounded-exponent rounding check for post-rounding tininess at exp_norm = -127
                        if exp_norm < -127 then
                            tiny_after := '1';
                        else
                            g_unb   := norm_sig(27);
                            r_unb   := norm_sig(26);
                            s_unb   := or_reduce26(norm_sig(25 downto 0)) or sticky_nrm;
                            rup_unb := compute_round_up(rm, res_sign, norm_sig(28), g_unb, r_unb, s_unb);
                            if (norm_sig(51 downto 28) = x"FFFFFF") and (rup_unb = '1') then
                                tiny_after := '0';
                            else
                                tiny_after := '1';
                            end if;
                        end if;

                        if sub_shift >= 26 then
                            sig24 := (others => '0');
                            g_bit := '0';
                            r_bit := '0';
                            s_bit := '1';
                        else
                            sub_sh_vec := shift_right(norm_sig, sub_shift);
                            lost_bits  := '0';
                            for i in 0 to 24 loop
                                if i < sub_shift and norm_sig(i) = '1' then
                                    lost_bits := '1';
                                end if;
                            end loop;
                            sig24 := sub_sh_vec(51 downto 28);
                            g_bit := sub_sh_vec(27);
                            r_bit := sub_sh_vec(26);
                            s_bit := or_reduce26(sub_sh_vec(25 downto 0)) or lost_bits or sticky_nrm;
                        end if;

                        inexact  := g_bit or r_bit or s_bit;
                        round_up := compute_round_up(rm, res_sign, sig24(0), g_bit, r_bit, s_bit);
                        sig_rnd  := ('0' & sig24) + (to_unsigned(0, 24) & round_up);

                        if sig_rnd(23) = '1' then
                            result <= res_sign & "00000001" & std_logic_vector(sig_rnd(22 downto 0));
                        else
                            result <= res_sign & "00000000" & std_logic_vector(sig_rnd(22 downto 0));
                        end if;
                        fflags <= "000" & (tiny_after and inexact) & inexact;
                    end if;
                end if;
            end if;
        end if;
    end process;
end rtl;
