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

-- Purely combinational ALU.
-- Everything (result selection and comparison flags) is evaluated inside a
-- single process that is sensitive to all inputs, so no intermediate signal
-- can be read one delta cycle late (which would leave stale/X data on the
-- outputs).
architecture rtl of rv32_alu is
    constant OP_ADD  : std_logic_vector(3 downto 0) := "0000";
    constant OP_SUB  : std_logic_vector(3 downto 0) := "0001";
    constant OP_SLL  : std_logic_vector(3 downto 0) := "0010";
    constant OP_SRL  : std_logic_vector(3 downto 0) := "0011";
    constant OP_SRA  : std_logic_vector(3 downto 0) := "0100";
    constant OP_AND  : std_logic_vector(3 downto 0) := "0101";
    constant OP_OR   : std_logic_vector(3 downto 0) := "0110";
    constant OP_XOR  : std_logic_vector(3 downto 0) := "0111";
    constant OP_SLT  : std_logic_vector(3 downto 0) := "1000";
    constant OP_SLTU : std_logic_vector(3 downto 0) := "1001";
begin

    process(operand_a, operand_b, operation)
        variable sum_t  : unsigned(32 downto 0);
        variable diff_t : unsigned(32 downto 0);
        variable sll_t  : unsigned(31 downto 0);
        variable srl_t  : unsigned(31 downto 0);
        variable sra_t  : signed(31 downto 0);
        variable shamt  : integer range 0 to 31;
        variable eq_t   : std_logic;
        variable lts_t  : std_logic;
        variable ltu_t  : std_logic;
    begin
        -- Default values: no latch, deterministic output for any input.
        result        <= (others => '0');
        equal         <= '0';
        less_signed   <= '0';
        less_unsigned <= '0';

        -- Shift amount uses only operand_b(4 downto 0).
        shamt := to_integer(unsigned(operand_b(4 downto 0)));

        -- Comparison flags are independent of the operation code.
        eq_t  := '0';
        lts_t := '0';
        ltu_t := '0';
        if operand_a = operand_b then
            eq_t := '1';
        end if;
        if signed(operand_a) < signed(operand_b) then
            lts_t := '1';
        end if;
        if unsigned(operand_a) < unsigned(operand_b) then
            ltu_t := '1';
        end if;
        equal       <= eq_t;
        less_signed <= lts_t;
        less_unsigned <= ltu_t;

        case operation is
            when OP_ADD =>
                sum_t := resize(unsigned(operand_a), 33)
                      + resize(unsigned(operand_b), 33);
                result <= std_logic_vector(sum_t(31 downto 0));

            when OP_SUB =>
                diff_t := resize(unsigned(operand_a), 33)
                        - resize(unsigned(operand_b), 33);
                result <= std_logic_vector(diff_t(31 downto 0));

            when OP_SLL =>
                sll_t := shift_left(unsigned(operand_a), shamt);
                result <= std_logic_vector(sll_t);

            when OP_SRL =>
                srl_t := shift_right(unsigned(operand_a), shamt);
                result <= std_logic_vector(srl_t);

            when OP_SRA =>
                sra_t := shift_right(signed(operand_a), shamt);
                result <= std_logic_vector(sra_t);

            when OP_AND =>
                result <= operand_a and operand_b;

            when OP_OR =>
                result <= operand_a or operand_b;

            when OP_XOR =>
                result <= operand_a xor operand_b;

            when OP_SLT =>
                if lts_t = '1' then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when OP_SLTU =>
                if ltu_t = '1' then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when others =>
                -- Unsupported codes ("1010".."1111") give a zero result while
                -- the comparison outputs keep their operand-defined meaning.
                result <= x"00000000";
        end case;
    end process;

end rtl;
