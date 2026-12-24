library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity muldiv is
    port(
        clk : in std_logic;
        rst : in std_logic;
        start : in std_logic;
        op : in std_logic_vector(2 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        busy : out std_logic;
        done : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end muldiv;

architecture rtl of muldiv is

    type state_t is (S_IDLE, S_MUL, S_DIV, S_DONE);

    signal state : state_t := S_IDLE;
    signal op_reg : std_logic_vector(2 downto 0) := (others => '0');

    -- Multiplier registers
    signal mul_a : signed(32 downto 0) := (others => '0');
    signal mul_b : signed(32 downto 0) := (others => '0');
    signal product : signed(65 downto 0) := (others => '0');

    -- Divider registers
    signal quo : unsigned(31 downto 0) := (others => '0');
    signal remd : unsigned(31 downto 0) := (others => '0');
    signal divisor : unsigned(31 downto 0) := (others => '0');
    signal neg_quo : std_logic := '0';
    signal neg_rem : std_logic := '0';
    signal count : unsigned(4 downto 0) := (others => '0');

    function negate(x : unsigned(31 downto 0)) return unsigned is
    begin
        return (not x) + 1;
    end function;

begin

    control : process(clk, rst)
        variable a_signed : std_logic;
        variable b_signed : std_logic;
        variable div_signed : boolean;
        variable shifted : unsigned(32 downto 0);
        variable diff : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            op_reg <= (others => '0');
            mul_a <= (others => '0');
            mul_b <= (others => '0');
            product <= (others => '0');
            quo <= (others => '0');
            remd <= (others => '0');
            divisor <= (others => '0');
            neg_quo <= '0';
            neg_rem <= '0';
            count <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        op_reg <= op;
                        if op(2) = '0' then
                            -- MUL/MULH: both signed, MULHSU: a signed, MULHU: none
                            if op(1 downto 0) = "11" then
                                a_signed := '0';
                            else
                                a_signed := a(31);
                            end if;
                            if op(1) = '1' then
                                b_signed := '0';
                            else
                                b_signed := b(31);
                            end if;
                            mul_a <= signed(a_signed & a);
                            mul_b <= signed(b_signed & b);
                            state <= S_MUL;
                        else
                            -- DIV/REM operate on magnitudes; op(0) = '1' is unsigned
                            div_signed := op(0) = '0';
                            if div_signed and a(31) = '1' then
                                quo <= negate(unsigned(a));
                            else
                                quo <= unsigned(a);
                            end if;
                            if div_signed and b(31) = '1' then
                                divisor <= negate(unsigned(b));
                            else
                                divisor <= unsigned(b);
                            end if;
                            -- A zero divisor keeps the all-ones quotient unchanged
                            if div_signed and unsigned(b) /= 0 then
                                neg_quo <= a(31) xor b(31);
                            else
                                neg_quo <= '0';
                            end if;
                            if div_signed then
                                neg_rem <= a(31);
                            else
                                neg_rem <= '0';
                            end if;
                            remd <= (others => '0');
                            count <= (others => '0');
                            state <= S_DIV;
                        end if;
                    end if;

                when S_MUL =>
                    product <= mul_a * mul_b;
                    state <= S_DONE;

                when S_DIV =>
                    -- One radix-2 restoring step per cycle
                    shifted := remd & quo(31);
                    diff := shifted - ('0' & divisor);
                    if shifted >= ('0' & divisor) then
                        remd <= diff(31 downto 0);
                        quo <= quo(30 downto 0) & '1';
                    else
                        remd <= shifted(31 downto 0);
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    count <= count + 1;
                    if count = 31 then
                        state <= S_DONE;
                    end if;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    busy <= '1' when state = S_MUL or state = S_DIV else '0';
    done <= '1' when state = S_DONE else '0';

    output : process(op_reg, product, quo, remd, neg_quo, neg_rem)
    begin
        case op_reg is
            when "000" =>
                result <= std_logic_vector(product(31 downto 0));
            when "001" | "010" | "011" =>
                result <= std_logic_vector(product(63 downto 32));
            when "100" | "101" =>
                if neg_quo = '1' then
                    result <= std_logic_vector(negate(quo));
                else
                    result <= std_logic_vector(quo);
                end if;
            when others =>
                if neg_rem = '1' then
                    result <= std_logic_vector(negate(remd));
                else
                    result <= std_logic_vector(remd);
                end if;
        end case;
    end process;

end rtl;
