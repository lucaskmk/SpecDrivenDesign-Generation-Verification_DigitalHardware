library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        op_a   : in  std_logic_vector(31 downto 0);
        op_b   : in  std_logic_vector(31 downto 0);
        alu_op : in  std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end entity alu;

architecture rtl of alu is
    constant ALU_ADD    : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SLL    : std_logic_vector(3 downto 0) := "0001";
    constant ALU_SLT    : std_logic_vector(3 downto 0) := "0010";
    constant ALU_SLTU   : std_logic_vector(3 downto 0) := "0011";
    constant ALU_XOR    : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SRL    : std_logic_vector(3 downto 0) := "0101";
    constant ALU_OR     : std_logic_vector(3 downto 0) := "0110";
    constant ALU_AND    : std_logic_vector(3 downto 0) := "0111";
    constant ALU_SUB    : std_logic_vector(3 downto 0) := "1000";
    constant ALU_SRA    : std_logic_vector(3 downto 0) := "1101";
    constant ALU_PASS_B : std_logic_vector(3 downto 0) := "1111";
begin
    alu_proc : process(op_a, op_b, alu_op)
        variable shamt : natural range 0 to 31;
    begin
        -- Default output covers reserved alu_op encodings and prevents latches
        result <= (others => '0');

        case alu_op is
            when ALU_ADD =>
                result <= std_logic_vector(unsigned(op_a) + unsigned(op_b));

            when ALU_SUB =>
                result <= std_logic_vector(unsigned(op_a) - unsigned(op_b));

            when ALU_SLL =>
                shamt  := to_integer(unsigned(op_b(4 downto 0)));
                result <= std_logic_vector(shift_left(unsigned(op_a), shamt));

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

            when ALU_SRL =>
                shamt  := to_integer(unsigned(op_b(4 downto 0)));
                result <= std_logic_vector(shift_right(unsigned(op_a), shamt));

            when ALU_SRA =>
                shamt  := to_integer(unsigned(op_b(4 downto 0)));
                result <= std_logic_vector(shift_right(signed(op_a), shamt));

            when ALU_OR =>
                result <= op_a or op_b;

            when ALU_AND =>
                result <= op_a and op_b;

            when ALU_PASS_B =>
                result <= op_b;

            when others =>
                result <= (others => '0');
        end case;
    end process alu_proc;
end architecture rtl;
