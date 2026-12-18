library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        alu_op : in  std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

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
    process(a, b, alu_op)
        variable shamt : natural range 0 to 31;
    begin
        shamt  := to_integer(unsigned(b(4 downto 0)));
        result <= (others => '0');

        case alu_op is
            when ALU_ADD =>
                result <= std_logic_vector(unsigned(a) + unsigned(b));

            when ALU_SUB =>
                result <= std_logic_vector(unsigned(a) - unsigned(b));

            when ALU_SLL =>
                result <= std_logic_vector(shift_left(unsigned(a), shamt));

            when ALU_SLT =>
                if signed(a) < signed(b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when ALU_SLTU =>
                if unsigned(a) < unsigned(b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when ALU_XOR =>
                result <= a xor b;

            when ALU_SRL =>
                result <= std_logic_vector(shift_right(unsigned(a), shamt));

            when ALU_SRA =>
                result <= std_logic_vector(shift_right(signed(a), shamt));

            when ALU_OR =>
                result <= a or b;

            when ALU_AND =>
                result <= a and b;

            when ALU_PASS_B =>
                result <= b;

            when others =>
                result <= (others => '0');
        end case;
    end process;
end rtl;
