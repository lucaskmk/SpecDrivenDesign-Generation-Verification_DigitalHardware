library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_div_sqrt is
    port(
        clk     : in  std_logic;
        rst     : in  std_logic;
        start   : in  std_logic;
        is_sqrt : in  std_logic;
        a       : in  std_logic_vector(31 downto 0);
        b       : in  std_logic_vector(31 downto 0);
        rm      : in  std_logic_vector(2 downto 0);
        result  : out std_logic_vector(31 downto 0);
        fflags  : out std_logic_vector(4 downto 0);
        busy    : out std_logic;
        done    : out std_logic
    );
end fpu_div_sqrt;

architecture rtl of fpu_div_sqrt is
    type t_state is (S_IDLE, S_PREP, S_DIV, S_SQRT, S_ROUND);

    constant C_QNAN    : std_logic_vector(31 downto 0) := x"7FC00000";
    constant C_ZERO_23 : std_logic_vector(22 downto 0) := (others => '0');
    constant C_ONES_23 : std_logic_vector(22 downto 0) := (others => '1');
    constant C_ZERO_31 : std_logic_vector(30 downto 0) := (others => '0');

    signal state_r    : t_state := S_IDLE;
    signal busy_r     : std_logic := '0';
    signal done_r     : std_logic := '0';
    signal result_r   : std_logic_vector(31 downto 0) := (others => '0');
    signal fflags_r   : std_logic_vector(4 downto 0) := (others => '0');

    signal is_sqrt_r  : std_logic := '0';
    signal a_r        : std_logic_vector(31 downto 0) := (others => '0');
    signal b_r        : std_logic_vector(31 downto 0) := (others => '0');
    signal rm_r       : std_logic_vector(2 downto 0) := (others => '0');

    signal s_res_r    : std_logic := '0';
    signal exp_q_r    : integer range -512 to 511 := 0;
    signal div_b_r    : unsigned(23 downto 0) := (others => '0');
    signal rem_div_r  : unsigned(24 downto 0) := (others => '0');
    signal radicand_r : unsigned(49 downto 0) := (others => '0');
    signal rem_sqrt_r : unsigned(27 downto 0) := (others => '0');
    signal q_reg_r    : unsigned(24 downto 0) := (others => '0');
    signal step_cnt_r : integer range 0 to 24 := 0;

    procedure normalize_finite(
        constant exp_bits  : in  std_logic_vector(7 downto 0);
        constant frac_bits : in  std_logic_vector(22 downto 0);
        variable mant_out  : out unsigned(23 downto 0);
        variable exp_out   : out integer
    ) is
        variable v_shift : integer range 0 to 23;
    begin
        if exp_bits /= x"00" then
            mant_out := unsigned('1' & frac_bits);
            exp_out  := to_integer(unsigned(exp_bits)) - 127;
        else
            v_shift := 23;
            for i in 0 to 22 loop
                if frac_bits(i) = '1' then
                    v_shift := 23 - i;
                end if;
            end loop;
            mant_out := shift_left(unsigned('0' & frac_bits), v_shift);
            exp_out  := -126 - v_shift;
        end if;
    end procedure normalize_finite;

begin
    busy   <= busy_r;
    done   <= done_r;
    result <= result_r;
    fflags <= fflags_r;

    process(clk, rst)
        variable v_sa      : std_logic;
        variable v_ea      : std_logic_vector(7 downto 0);
        variable v_fa      : std_logic_vector(22 downto 0);
        variable v_sb      : std_logic;
        variable v_eb      : std_logic_vector(7 downto 0);
        variable v_fb      : std_logic_vector(22 downto 0);

        variable v_a_zero  : boolean;
        variable v_b_zero  : boolean;
        variable v_a_inf   : boolean;
        variable v_b_inf   : boolean;
        variable v_a_nan   : boolean;
        variable v_b_nan   : boolean;
        variable v_a_snan  : boolean;
        variable v_b_snan  : boolean;
        variable v_s_div   : std_logic;

        variable v_mant_a  : unsigned(23 downto 0);
        variable v_mant_b  : unsigned(23 downto 0);
        variable v_exp_a   : integer;
        variable v_exp_b   : integer;
        variable v_exp_a_s : signed(9 downto 0);

        variable v_div_b   : unsigned(24 downto 0);
        variable v_rem_dif : unsigned(24 downto 0);

        variable v_rem_nxt : unsigned(27 downto 0);
        variable v_trial   : unsigned(27 downto 0);

        variable v_rem_nz      : std_logic;
        variable v_shift       : integer;
        variable v_e_unrounded : integer;
        variable v_sig_24      : unsigned(23 downto 0);
        variable v_g_bit       : std_logic;
        variable v_t_bit       : std_logic;
        variable v_l_bit       : std_logic;
        variable v_inexact     : std_logic;
        variable v_round_up    : std_logic;
        variable v_sig_rounded : unsigned(24 downto 0);
        variable v_e_final     : integer;
        variable v_f_final     : std_logic_vector(22 downto 0);
    begin
        if rst = '1' then
            state_r    <= S_IDLE;
            busy_r     <= '0';
            done_r     <= '0';
            result_r   <= (others => '0');
            fflags_r   <= (others => '0');
            is_sqrt_r  <= '0';
            a_r        <= (others => '0');
            b_r        <= (others => '0');
            rm_r       <= (others => '0');
            s_res_r    <= '0';
            exp_q_r    <= 0;
            div_b_r    <= (others => '0');
            rem_div_r  <= (others => '0');
            radicand_r <= (others => '0');
            rem_sqrt_r <= (others => '0');
            q_reg_r    <= (others => '0');
            step_cnt_r <= 0;
        elsif rising_edge(clk) then
            case state_r is
                when S_IDLE =>
                    done_r <= '0';
                    if start = '1' then
                        is_sqrt_r <= is_sqrt;
                        a_r       <= a;
                        b_r       <= b;
                        rm_r      <= rm;
                        busy_r    <= '1';
                        state_r   <= S_PREP;
                    else
                        busy_r <= '0';
                    end if;

                when S_PREP =>
                    v_sa := a_r(31);
                    v_ea := a_r(30 downto 23);
                    v_fa := a_r(22 downto 0);
                    v_sb := b_r(31);
                    v_eb := b_r(30 downto 23);
                    v_fb := b_r(22 downto 0);

                    v_a_zero := (v_ea = x"00") and (v_fa = C_ZERO_23);
                    v_b_zero := (v_eb = x"00") and (v_fb = C_ZERO_23);
                    v_a_inf  := (v_ea = x"FF") and (v_fa = C_ZERO_23);
                    v_b_inf  := (v_eb = x"FF") and (v_fb = C_ZERO_23);
                    v_a_nan  := (v_ea = x"FF") and (v_fa /= C_ZERO_23);
                    v_b_nan  := (v_eb = x"FF") and (v_fb /= C_ZERO_23);
                    v_a_snan := v_a_nan and (v_fa(22) = '0');
                    v_b_snan := v_b_nan and (v_fb(22) = '0');

                    if is_sqrt_r = '1' then
                        if v_a_nan then
                            result_r <= C_QNAN;
                            if v_a_snan then
                                fflags_r <= "10000";
                            else
                                fflags_r <= "00000";
                            end if;
                            busy_r  <= '0';
                            done_r  <= '1';
                            state_r <= S_IDLE;
                        elsif v_a_zero then
                            result_r <= v_sa & C_ZERO_31;
                            fflags_r <= "00000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        elsif v_sa = '1' then
                            result_r <= C_QNAN;
                            fflags_r <= "10000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        elsif v_a_inf then
                            result_r <= x"7F800000";
                            fflags_r <= "00000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        else
                            normalize_finite(v_ea, v_fa, v_mant_a, v_exp_a);
                            s_res_r   <= '0';
                            v_exp_a_s := to_signed(v_exp_a, 10);
                            if v_exp_a_s(0) = '1' then
                                exp_q_r    <= to_integer(shift_right(v_exp_a_s - 1, 1));
                                radicand_r <= v_mant_a & (25 downto 0 => '0');
                            else
                                exp_q_r    <= to_integer(shift_right(v_exp_a_s, 1));
                                radicand_r <= '0' & v_mant_a & (24 downto 0 => '0');
                            end if;
                            rem_sqrt_r <= (others => '0');
                            q_reg_r    <= (others => '0');
                            step_cnt_r <= 24;
                            state_r    <= S_SQRT;
                        end if;
                    else
                        v_s_div := v_sa xor v_sb;
                        if v_a_nan or v_b_nan then
                            result_r <= C_QNAN;
                            if v_a_snan or v_b_snan then
                                fflags_r <= "10000";
                            else
                                fflags_r <= "00000";
                            end if;
                            busy_r  <= '0';
                            done_r  <= '1';
                            state_r <= S_IDLE;
                        elsif (v_a_inf and v_b_inf) or (v_a_zero and v_b_zero) then
                            result_r <= C_QNAN;
                            fflags_r <= "10000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        elsif v_a_inf then
                            result_r <= v_s_div & x"FF" & C_ZERO_23;
                            fflags_r <= "00000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        elsif v_b_zero then
                            result_r <= v_s_div & x"FF" & C_ZERO_23;
                            fflags_r <= "01000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        elsif v_a_zero or v_b_inf then
                            result_r <= v_s_div & C_ZERO_31;
                            fflags_r <= "00000";
                            busy_r   <= '0';
                            done_r   <= '1';
                            state_r  <= S_IDLE;
                        else
                            normalize_finite(v_ea, v_fa, v_mant_a, v_exp_a);
                            normalize_finite(v_eb, v_fb, v_mant_b, v_exp_b);
                            s_res_r <= v_s_div;
                            div_b_r <= v_mant_b;
                            if v_mant_a >= v_mant_b then
                                exp_q_r   <= v_exp_a - v_exp_b;
                                rem_div_r <= '0' & v_mant_a;
                            else
                                exp_q_r   <= v_exp_a - v_exp_b - 1;
                                rem_div_r <= v_mant_a & '0';
                            end if;
                            q_reg_r    <= (others => '0');
                            step_cnt_r <= 24;
                            state_r    <= S_DIV;
                        end if;
                    end if;

                when S_DIV =>
                    v_div_b := '0' & div_b_r;
                    if rem_div_r >= v_div_b then
                        v_rem_dif := rem_div_r - v_div_b;
                        q_reg_r   <= q_reg_r(23 downto 0) & '1';
                    else
                        v_rem_dif := rem_div_r;
                        q_reg_r   <= q_reg_r(23 downto 0) & '0';
                    end if;

                    if step_cnt_r = 0 then
                        rem_div_r <= v_rem_dif;
                        state_r   <= S_ROUND;
                    else
                        rem_div_r  <= v_rem_dif(23 downto 0) & '0';
                        step_cnt_r <= step_cnt_r - 1;
                    end if;

                when S_SQRT =>
                    v_rem_nxt  := rem_sqrt_r(25 downto 0) & radicand_r(49 downto 48);
                    v_trial    := '0' & q_reg_r & "01";
                    radicand_r <= radicand_r(47 downto 0) & "00";

                    if v_rem_nxt >= v_trial then
                        rem_sqrt_r <= v_rem_nxt - v_trial;
                        q_reg_r    <= q_reg_r(23 downto 0) & '1';
                    else
                        rem_sqrt_r <= v_rem_nxt;
                        q_reg_r    <= q_reg_r(23 downto 0) & '0';
                    end if;

                    if step_cnt_r = 0 then
                        state_r <= S_ROUND;
                    else
                        step_cnt_r <= step_cnt_r - 1;
                    end if;

                when S_ROUND =>
                    if is_sqrt_r = '1' then
                        if rem_sqrt_r /= to_unsigned(0, 28) then
                            v_rem_nz := '1';
                        else
                            v_rem_nz := '0';
                        end if;
                    else
                        if rem_div_r /= to_unsigned(0, 25) then
                            v_rem_nz := '1';
                        else
                            v_rem_nz := '0';
                        end if;
                    end if;

                    if exp_q_r < -126 then
                        v_shift       := -126 - exp_q_r;
                        v_e_unrounded := 0;
                    else
                        v_shift       := 0;
                        v_e_unrounded := exp_q_r + 127;
                    end if;

                    v_sig_24 := (others => '0');
                    for i in 0 to 23 loop
                        if v_shift <= 23 - i then
                            v_sig_24(i) := q_reg_r(i + 1 + v_shift);
                        end if;
                    end loop;

                    if v_shift <= 24 then
                        v_g_bit := q_reg_r(v_shift);
                    else
                        v_g_bit := '0';
                    end if;

                    v_t_bit := v_rem_nz;
                    for j in 0 to 24 loop
                        if j < v_shift then
                            v_t_bit := v_t_bit or q_reg_r(j);
                        end if;
                    end loop;

                    v_l_bit   := v_sig_24(0);
                    v_inexact := v_g_bit or v_t_bit;

                    case rm_r is
                        when "000" =>
                            v_round_up := v_g_bit and (v_t_bit or v_l_bit);
                        when "001" =>
                            v_round_up := '0';
                        when "010" =>
                            v_round_up := s_res_r and v_inexact;
                        when "011" =>
                            v_round_up := (not s_res_r) and v_inexact;
                        when "100" =>
                            v_round_up := v_g_bit;
                        when others =>
                            v_round_up := '0';
                    end case;

                    if v_round_up = '1' then
                        v_sig_rounded := resize(v_sig_24, 25) + to_unsigned(1, 25);
                    else
                        v_sig_rounded := resize(v_sig_24, 25);
                    end if;

                    if v_e_unrounded = 0 then
                        if v_sig_rounded(23) = '1' then
                            result_r <= s_res_r & "00000001" & C_ZERO_23;
                            fflags_r <= "0000" & v_inexact;
                        else
                            result_r <= s_res_r & "00000000" & std_logic_vector(v_sig_rounded(22 downto 0));
                            fflags_r <= "000" & v_inexact & v_inexact;
                        end if;
                    else
                        if v_sig_rounded(24) = '1' then
                            v_e_final := v_e_unrounded + 1;
                            v_f_final := C_ZERO_23;
                        else
                            v_e_final := v_e_unrounded;
                            v_f_final := std_logic_vector(v_sig_rounded(22 downto 0));
                        end if;

                        if v_e_final >= 255 then
                            fflags_r <= "00101";
                            case rm_r is
                                when "000" | "100" =>
                                    result_r <= s_res_r & x"FF" & C_ZERO_23;
                                when "001" =>
                                    result_r <= s_res_r & x"FE" & C_ONES_23;
                                when "010" =>
                                    if s_res_r = '1' then
                                        result_r <= s_res_r & x"FF" & C_ZERO_23;
                                    else
                                        result_r <= s_res_r & x"FE" & C_ONES_23;
                                    end if;
                                when "011" =>
                                    if s_res_r = '0' then
                                        result_r <= s_res_r & x"FF" & C_ZERO_23;
                                    else
                                        result_r <= s_res_r & x"FE" & C_ONES_23;
                                    end if;
                                when others =>
                                    result_r <= s_res_r & x"FF" & C_ZERO_23;
                            end case;
                        else
                            result_r <= s_res_r & std_logic_vector(to_unsigned(v_e_final, 8)) & v_f_final;
                            fflags_r <= "0000" & v_inexact;
                        end if;
                    end if;

                    busy_r  <= '0';
                    done_r  <= '1';
                    state_r <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;
