library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity div_unit is
    port(
        clk      : in  std_logic;
        rst      : in  std_logic;
        start    : in  std_logic;
        div_op   : in  std_logic_vector(1 downto 0);
        dividend : in  std_logic_vector(31 downto 0);
        divisor  : in  std_logic_vector(31 downto 0);
        result   : out std_logic_vector(31 downto 0);
        busy     : out std_logic;
        done     : out std_logic
    );
end div_unit;

architecture rtl of div_unit is
    type state_t is (S_IDLE, S_BUSY, S_DONE);

    signal state            : state_t;
    signal iter_cnt         : unsigned(4 downto 0);
    signal op_reg           : std_logic_vector(1 downto 0);
    signal dividend_reg     : std_logic_vector(31 downto 0);
    signal divisor_zero_reg : std_logic;
    signal overflow_reg     : std_logic;
    signal q_neg_reg        : std_logic;
    signal r_neg_reg        : std_logic;
    signal div_mag_reg      : unsigned(31 downto 0);
    signal rem_reg          : unsigned(31 downto 0);
    signal quo_reg          : unsigned(31 downto 0);
    signal result_reg       : std_logic_vector(31 downto 0);
begin
    process(clk, rst)
        variable v_is_signed   : std_logic;
        variable v_div_neg     : std_logic;
        variable v_dvr_neg     : std_logic;
        variable v_div_mag     : unsigned(31 downto 0);
        variable v_dvr_mag     : unsigned(31 downto 0);
        variable v_rem_shifted : unsigned(32 downto 0);
        variable v_dvr_ext     : unsigned(32 downto 0);
        variable v_diff        : unsigned(32 downto 0);
        variable v_rem_next    : unsigned(31 downto 0);
        variable v_quo_next    : unsigned(31 downto 0);
    begin
        if rst = '1' then
            state            <= S_IDLE;
            iter_cnt         <= (others => '0');
            op_reg           <= (others => '0');
            dividend_reg     <= (others => '0');
            divisor_zero_reg <= '0';
            overflow_reg     <= '0';
            q_neg_reg        <= '0';
            r_neg_reg        <= '0';
            div_mag_reg      <= (others => '0');
            rem_reg          <= (others => '0');
            quo_reg          <= (others => '0');
            result_reg       <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        v_is_signed := not div_op(0);
                        v_div_neg   := v_is_signed and dividend(31);
                        v_dvr_neg   := v_is_signed and divisor(31);

                        if v_div_neg = '1' then
                            v_div_mag := to_unsigned(0, 32) - unsigned(dividend);
                        else
                            v_div_mag := unsigned(dividend);
                        end if;

                        if v_dvr_neg = '1' then
                            v_dvr_mag := to_unsigned(0, 32) - unsigned(divisor);
                        else
                            v_dvr_mag := unsigned(divisor);
                        end if;

                        op_reg       <= div_op;
                        dividend_reg <= dividend;

                        if divisor = x"00000000" then
                            divisor_zero_reg <= '1';
                        else
                            divisor_zero_reg <= '0';
                        end if;

                        if (v_is_signed = '1') and (dividend = x"80000000") and (divisor = x"FFFFFFFF") then
                            overflow_reg <= '1';
                        else
                            overflow_reg <= '0';
                        end if;

                        q_neg_reg   <= v_div_neg xor v_dvr_neg;
                        r_neg_reg   <= v_div_neg;
                        div_mag_reg <= v_dvr_mag;
                        rem_reg     <= (others => '0');
                        quo_reg     <= v_div_mag;
                        iter_cnt    <= (others => '0');
                        state       <= S_BUSY;
                    end if;

                when S_BUSY =>
                    v_rem_shifted := rem_reg & quo_reg(31);
                    v_dvr_ext     := '0' & div_mag_reg;

                    if v_rem_shifted >= v_dvr_ext then
                        v_diff     := v_rem_shifted - v_dvr_ext;
                        v_rem_next := v_diff(31 downto 0);
                        v_quo_next := quo_reg(30 downto 0) & '1';
                    else
                        v_rem_next := v_rem_shifted(31 downto 0);
                        v_quo_next := quo_reg(30 downto 0) & '0';
                    end if;

                    rem_reg <= v_rem_next;
                    quo_reg <= v_quo_next;

                    if iter_cnt = to_unsigned(31, 5) then
                        if divisor_zero_reg = '1' then
                            if op_reg(1) = '1' then
                                result_reg <= dividend_reg;
                            else
                                result_reg <= (others => '1');
                            end if;
                        elsif overflow_reg = '1' then
                            if op_reg(1) = '1' then
                                result_reg <= (others => '0');
                            else
                                result_reg <= x"80000000";
                            end if;
                        else
                            if op_reg(1) = '1' then
                                if r_neg_reg = '1' then
                                    result_reg <= std_logic_vector(to_unsigned(0, 32) - v_rem_next);
                                else
                                    result_reg <= std_logic_vector(v_rem_next);
                                end if;
                            else
                                if q_neg_reg = '1' then
                                    result_reg <= std_logic_vector(to_unsigned(0, 32) - v_quo_next);
                                else
                                    result_reg <= std_logic_vector(v_quo_next);
                                end if;
                            end if;
                        end if;
                        state <= S_DONE;
                    else
                        iter_cnt <= iter_cnt + 1;
                    end if;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    result <= result_reg;
    busy   <= '1' when state = S_BUSY else '0';
    done   <= '1' when state = S_DONE else '0';
end rtl;
