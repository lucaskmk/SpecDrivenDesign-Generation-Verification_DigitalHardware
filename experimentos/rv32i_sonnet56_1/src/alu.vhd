library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        alu_op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
begin
    process(a, b, alu_op)
        variable shamt : natural range 0 to 31;
    begin
        shamt := to_integer(unsigned(b(4 downto 0)));
        result <= (others => '0');

        case alu_op is
            when "0000" =>
                result <= std_logic_vector(unsigned(a) + unsigned(b));
            when "1000" =>
                result <= std_logic_vector(unsigned(a) - unsigned(b));
            when "0001" =>
                result <= std_logic_vector(shift_left(unsigned(a), shamt));
            when "0010" =>
                if signed(a) < signed(b) then
                    result(0) <= '1';
                end if;
            when "0011" =>
                if unsigned(a) < unsigned(b) then
                    result(0) <= '1';
                end if;
            when "0100" =>
                result <= a xor b;
            when "0101" =>
                result <= std_logic_vector(shift_right(unsigned(a), shamt));
            when "1101" =>
                result <= std_logic_vector(shift_right(signed(a), shamt));
            when "0110" =>
                result <= a or b;
            when "0111" =>
                result <= a and b;
            when others =>
                result <= (others => '0');
        end case;
    end process;
end rtl;
