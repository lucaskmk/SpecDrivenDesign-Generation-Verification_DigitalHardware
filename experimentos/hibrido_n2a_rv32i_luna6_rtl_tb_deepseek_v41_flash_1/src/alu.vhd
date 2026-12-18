library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        operand_a : in std_logic_vector(31 downto 0);
        operand_b : in std_logic_vector(31 downto 0);
        operation : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        equal : out std_logic;
        signed_less : out std_logic;
        unsigned_less : out std_logic
    );
end alu;

architecture rtl of alu is
    signal shift_amount : integer range 0 to 31;
begin
    shift_amount <= to_integer(unsigned(operand_b(4 downto 0)));

    equal <= '1' when operand_a = operand_b else '0';
    signed_less <= '1' when signed(operand_a) < signed(operand_b) else '0';
    unsigned_less <= '1' when unsigned(operand_a) < unsigned(operand_b) else '0';

    process(all)
    begin
        result <= (others => '0');

        case operation is
            when "0000" =>
                result <= std_logic_vector(unsigned(operand_a) + unsigned(operand_b));

            when "0001" =>
                result <= std_logic_vector(unsigned(operand_a) - unsigned(operand_b));

            when "0010" =>
                result <= std_logic_vector(shift_left(unsigned(operand_a), shift_amount));

            when "0011" =>
                if signed(operand_a) < signed(operand_b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when "0100" =>
                if unsigned(operand_a) < unsigned(operand_b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;

            when "0101" =>
                result <= operand_a xor operand_b;

            when "0110" =>
                result <= std_logic_vector(shift_right(unsigned(operand_a), shift_amount));

            when "0111" =>
                result <= std_logic_vector(shift_right(signed(operand_a), shift_amount));

            when "1000" =>
                result <= operand_a or operand_b;

            when "1001" =>
                result <= operand_a and operand_b;

            when others =>
                result <= (others => '0');
        end case;
    end process;
end rtl;
