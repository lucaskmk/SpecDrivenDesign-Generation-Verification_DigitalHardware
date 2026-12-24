library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity divider is
    port(
        clk : in std_logic;
        rst : in std_logic;
        flush : in std_logic;
        start : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end divider;

architecture rtl of divider is
    signal busy_r    : std_logic;
    signal done_r    : std_logic;
    signal special_r : std_logic;
    signal is_rem_r  : std_logic;
    signal neg_quo_r : std_logic;
    signal neg_rem_r : std_logic;
    signal count_r   : unsigned(5 downto 0);
    signal rem_r     : unsigned(31 downto 0);
    signal quo_r     : unsigned(31 downto 0);
    signal div_r     : unsigned(31 downto 0);
    signal result_r  : std_logic_vector(31 downto 0);
begin

    busy   <= busy_r;
    done   <= done_r;
    result <= result_r;

    process(clk, rst)
        variable v_rem    : unsigned(32 downto 0);
        variable v_quo    : unsigned(31 downto 0);
        variable v_qbit   : std_logic;
        variable v_signed : std_logic;
        variable v_neg_a  : std_logic;
        variable v_neg_b  : std_logic;
        variable v_res    : unsigned(31 downto 0);
    begin
        if rst = '1' then
            busy_r    <= '0';
            done_r    <= '0';
            special_r <= '0';
            is_rem_r  <= '0';
            neg_quo_r <= '0';
            neg_rem_r <= '0';
            count_r   <= (others => '0');
            rem_r     <= (others => '0');
            quo_r     <= (others => '0');
            div_r     <= (others => '0');
            result_r  <= (others => '0');
        elsif rising_edge(clk) then
            if flush = '1' then
                -- Synchronous abort: highest priority
                busy_r <= '0';
                done_r <= '0';
            elsif busy_r = '1' then
                if special_r = '1' then
                    -- Divide by zero: result was prepared at acceptance
                    busy_r <= '0';
                    done_r <= '1';
                else
                    -- One restoring-division step
                    v_rem := rem_r & quo_r(31);
                    if v_rem >= ('0' & div_r) then
                        v_rem  := v_rem - ('0' & div_r);
                        v_qbit := '1';
                    else
                        v_qbit := '0';
                    end if;
                    v_quo := quo_r(30 downto 0) & v_qbit;
                    rem_r <= v_rem(31 downto 0);
                    quo_r <= v_quo;
                    count_r <= count_r + 1;
                    if count_r = to_unsigned(31, 6) then
                        -- Final step: apply sign fix-up and finish
                        if is_rem_r = '1' then
                            v_res := v_rem(31 downto 0);
                            if neg_rem_r = '1' then
                                v_res := (not v_res) + 1;
                            end if;
                        else
                            v_res := v_quo;
                            if neg_quo_r = '1' then
                                v_res := (not v_res) + 1;
                            end if;
                        end if;
                        result_r <= std_logic_vector(v_res);
                        busy_r   <= '0';
                        done_r   <= '1';
                    end if;
                end if;
            elsif done_r = '1' then
                -- Done lasts exactly one cycle; start is ignored here
                done_r <= '0';
            elsif start = '1' then
                -- Acceptance edge: latch operands and operation
                busy_r   <= '1';
                count_r  <= (others => '0');
                is_rem_r <= funct3(1);
                v_signed := not funct3(0);
                v_neg_a  := v_signed and a(31);
                v_neg_b  := v_signed and b(31);
                neg_quo_r <= v_neg_a xor v_neg_b;
                neg_rem_r <= v_neg_a;
                rem_r <= (others => '0');
                if v_neg_a = '1' then
                    quo_r <= (not unsigned(a)) + 1;
                else
                    quo_r <= unsigned(a);
                end if;
                if v_neg_b = '1' then
                    div_r <= (not unsigned(b)) + 1;
                else
                    div_r <= unsigned(b);
                end if;
                if b = x"00000000" then
                    special_r <= '1';
                    if funct3(1) = '1' then
                        result_r <= a;
                    else
                        result_r <= x"FFFFFFFF";
                    end if;
                else
                    special_r <= '0';
                end if;
            end if;
        end if;
    end process;

end rtl;
