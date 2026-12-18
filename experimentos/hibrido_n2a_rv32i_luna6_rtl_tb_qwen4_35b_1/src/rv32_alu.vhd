library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32_alu is
    port(
        operand_a : in std_logic_vector(31 downto 0);
        operand_b : in std_logic_vector(31 downto 0);
        operation : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        equal : out std_logic;
        less_signed : out std_logic;
        less_unsigned : out std_logic
    );
end rv32_alu;

architecture rtl of rv32_alu is
    constant OP_ADD  : std_logic_vector(3 downto 0) := "0000";
    constant OP_SUB  : std_logic_vector(3 downto 0) := "0001";
    constant OP_AND  : std_logic_vector(3 downto 0) := "0010";
    constant OP_OR   : std_logic_vector(3 downto 0) := "0011";
    constant OP_XOR  : std_logic_vector(3 downto 0) := "0100";
    constant OP_SLL  : std_logic_vector(3 downto 0) := "0101";
    constant OP_SRL  : std_logic_vector(3 downto 0) := "0110";
    constant OP_SRA  : std_logic_vector(3 downto 0) := "0111";
    constant OP_SLT  : std_logic_vector(3 downto 0) := "1000";
    constant OP_SLTU : std_logic_vector(3 downto 0) := "1001";
begin

    -- Purely combinational: no clock, no state.
    -- All comparison results are computed into local variables so that the
    -- SLT/SLTU result routing uses the value produced by the CURRENT operands
    -- instead of a previously scheduled (stale) signal value.
    process(operand_a, operand_b, operation)
        variable shamt : integer range 0 to 31;
        variable sum   : std_logic_vector(31 downto 0);
        variable diff  : std_logic_vector(31 downto 0);
        variable v_equal        : std_logic;
        variable v_less_signed  : std_logic;
        variable v_less_unsigned : std_logic;
    begin
        -- Default assignments: purely combinational, no latches.
        result        <= (others => '0');
        equal         <= '0';
        less_signed   <= '0';
        less_unsigned <= '0';

        shamt := to_integer(unsigned(operand_b(4 downto 0)));

        sum  := std_logic_vector(unsigned(operand_a) + unsigned(operand_b));
        diff := std_logic_vector(unsigned(operand_a) - unsigned(operand_b));

        -- Comparison outputs are independent of the operation encoding.
        v_equal := '0';
        if operand_a = operand_b then
            v_equal := '1';
        end if;

        v_less_signed := '0';
        if signed(operand_a) < signed(operand_b) then
            v_less_signed := '1';
        end if;

        v_less_unsigned := '0';
        if unsigned(operand_a) < unsigned(operand_b) then
            v_less_unsigned := '1';
        end if;

        -- Drive the comparison outputs from the freshly computed values.
        equal         <= v_equal;
        less_signed   <= v_less_signed;
        less_unsigned <= v_less_unsigned;

        case operation is
            when OP_ADD =>
                result <= sum;
            when OP_SUB =>
                result <= diff;
            when OP_AND =>
                result <= operand_a and operand_b;
            when OP_OR =>
                result <= operand_a or operand_b;
            when OP_XOR =>
                result <= operand_a xor operand_b;
            when OP_SLL =>
                result <= std_logic_vector(
                    shift_left(unsigned(operand_a), shamt));
            when OP_SRL =>
                result <= std_logic_vector(
                    shift_right(unsigned(operand_a), shamt));
            when OP_SRA =>
                result <= std_logic_vector(
                    shift_right(signed(operand_a), shamt));
            when OP_SLT =>
                if v_less_signed = '1' then
                    result <= (0 => '1', others => '0');
                else
                    result <= (others => '0');
                end if;
            when OP_SLTU =>
                if v_less_unsigned = '1' then
                    result <= (0 => '1', others => '0');
                else
                    result <= (others => '0');
                end if;
            when others =>
                result <= (others => '0');
        end case;
    end process;

end rtl;
