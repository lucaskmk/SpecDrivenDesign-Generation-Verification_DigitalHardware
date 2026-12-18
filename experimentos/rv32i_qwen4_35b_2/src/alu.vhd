library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        op_a : in std_logic_vector(31 downto 0);
        op_b : in std_logic_vector(31 downto 0);
        alu_sel : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        cmp_lt_s : out std_logic;
        cmp_lt_u : out std_logic
    );
end alu;

architecture rtl of alu is

    constant ALU_ADD   : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SUB   : std_logic_vector(3 downto 0) := "0001";
    constant ALU_SLL   : std_logic_vector(3 downto 0) := "0010";
    constant ALU_SRL   : std_logic_vector(3 downto 0) := "0011";
    constant ALU_SRA   : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SLT   : std_logic_vector(3 downto 0) := "0101";
    constant ALU_SLTU  : std_logic_vector(3 downto 0) := "0110";
    constant ALU_XOR   : std_logic_vector(3 downto 0) := "0111";
    constant ALU_OR    : std_logic_vector(3 downto 0) := "1000";
    constant ALU_AND   : std_logic_vector(3 downto 0) := "1001";
    constant ALU_LUI   : std_logic_vector(3 downto 0) := "1010";
    constant ALU_AUIPC : std_logic_vector(3 downto 0) := "1011";

begin

    -- Comparison flags are a pure function of the operands and are valid for
    -- every selector code, including the reserved ones.
    cmp_lt_s <= '1' when signed(op_a) < signed(op_b) else '0';
    cmp_lt_u <= '1' when unsigned(op_a) < unsigned(op_b) else '0';

    process(op_a, op_b, alu_sel)
        variable shamt : integer range 0 to 31;
    begin
        -- Default assignment: reserved codes and any other selector yield zero.
        result <= (others => '0');

        shamt := to_integer(unsigned(op_b(4 downto 0)));

        case alu_sel is
            when ALU_ADD =>
                result <= std_logic_vector(unsigned(op_a) + unsigned(op_b));
            when ALU_SUB =>
                result <= std_logic_vector(unsigned(op_a) - unsigned(op_b));
            when ALU_SLL =>
                result <= std_logic_vector(shift_left(unsigned(op_a), shamt));
            when ALU_SRL =>
                result <= std_logic_vector(shift_right(unsigned(op_a), shamt));
            when ALU_SRA =>
                result <= std_logic_vector(shift_right(signed(op_a), shamt));
            when ALU_SLT =>
                if signed(op_a) < signed(op_b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;
            when ALU_SLTU =>
                if unsigned(op_a) < unsigned(op_b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;
            when ALU_XOR =>
                result <= op_a xor op_b;
            when ALU_OR =>
                result <= op_a or op_b;
            when ALU_AND =>
                result <= op_a and op_b;
            when ALU_LUI =>
                result <= op_b;
            when ALU_AUIPC =>
                result <= std_logic_vector(unsigned(op_a) + unsigned(op_b));
            when others =>
                result <= (others => '0');
        end case;
    end process;

end rtl;
