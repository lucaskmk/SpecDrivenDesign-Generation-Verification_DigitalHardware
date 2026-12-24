library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Combinational RV32I integer unit.
entity alu is
    port(
        operand_a : in std_logic_vector(31 downto 0);
        operand_b : in std_logic_vector(31 downto 0);
        alu_op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
begin

    process(all)
        variable shamt : natural range 0 to 31;
    begin
        -- Safe default: unassigned selectors return zero.
        result <= (others => '0');
        shamt := to_integer(unsigned(operand_b(4 downto 0)));

        case alu_op is
            when "0000" => -- ADD
                result <= std_logic_vector(unsigned(operand_a) + unsigned(operand_b));

            when "1000" => -- SUB
                result <= std_logic_vector(unsigned(operand_a) - unsigned(operand_b));

            when "0001" => -- SLL
                result <= std_logic_vector(shift_left(unsigned(operand_a), shamt));

            when "0010" => -- SLT (signed)
                if signed(operand_a) < signed(operand_b) then
                    result(0) <= '1';
                end if;

            when "0011" => -- SLTU (unsigned)
                if unsigned(operand_a) < unsigned(operand_b) then
                    result(0) <= '1';
                end if;

            when "0100" => -- XOR
                result <= operand_a xor operand_b;

            when "0101" => -- SRL
                result <= std_logic_vector(shift_right(unsigned(operand_a), shamt));

            when "1101" => -- SRA
                result <= std_logic_vector(shift_right(signed(operand_a), shamt));

            when "0110" => -- OR
                result <= operand_a or operand_b;

            when "0111" => -- AND
                result <= operand_a and operand_b;

            when others =>
                result <= (others => '0');
        end case;
    end process;

end rtl;
