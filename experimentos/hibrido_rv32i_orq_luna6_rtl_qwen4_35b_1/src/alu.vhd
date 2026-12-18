library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        alu_op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        equal : out std_logic;
        less_signed : out std_logic;
        less_unsigned : out std_logic
    );
end alu;

architecture rtl of alu is

    constant OP_ADD  : std_logic_vector(3 downto 0) := "0000";
    constant OP_SUB  : std_logic_vector(3 downto 0) := "0001";
    constant OP_AND  : std_logic_vector(3 downto 0) := "0010";
    constant OP_OR   : std_logic_vector(3 downto 0) := "0011";
    constant OP_XOR  : std_logic_vector(3 downto 0) := "0100";
    constant OP_SLT  : std_logic_vector(3 downto 0) := "0101";
    constant OP_SLTU : std_logic_vector(3 downto 0) := "0110";
    constant OP_SLL  : std_logic_vector(3 downto 0) := "0111";
    constant OP_SRL  : std_logic_vector(3 downto 0) := "1000";
    constant OP_SRA  : std_logic_vector(3 downto 0) := "1001";

begin

    process(a, b, alu_op)
        variable shamt : integer;
    begin
        -- Default assignments: no latches, reserved encodings give zero.
        result <= (others => '0');

        shamt := to_integer(unsigned(b(4 downto 0)));

        case alu_op is
            when OP_ADD =>
                result <= std_logic_vector(unsigned(a) + unsigned(b));

            when OP_SUB =>
                result <= std_logic_vector(unsigned(a) - unsigned(b));

            when OP_AND =>
                result <= a and b;

            when OP_OR =>
                result <= a or b;

            when OP_XOR =>
                result <= a xor b;

            when OP_SLT =>
                if signed(a) < signed(b) then
                    result <= (0 => '1', others => '0');
                else
                    result <= (others => '0');
                end if;

            when OP_SLTU =>
                if unsigned(a) < unsigned(b) then
                    result <= (0 => '1', others => '0');
                else
                    result <= (others => '0');
                end if;

            when OP_SLL =>
                result <= std_logic_vector(
                    unsigned(a) sll shamt);

            when OP_SRL =>
                result <= std_logic_vector(
                    unsigned(a) srl shamt);

            when OP_SRA =>
                result <= std_logic_vector(
                    resize(signed(a) sra shamt, 32));

            when others =>
                result <= (others => '0');
        end case;

        -- Comparison flags depend only on a and b.
        if a = b then
            equal <= '1';
        else
            equal <= '0';
        end if;

        if signed(a) < signed(b) then
            less_signed <= '1';
        else
            less_signed <= '0';
        end if;

        if unsigned(a) < unsigned(b) then
            less_unsigned <= '1';
        else
            less_unsigned <= '0';
        end if;
    end process;

end rtl;
