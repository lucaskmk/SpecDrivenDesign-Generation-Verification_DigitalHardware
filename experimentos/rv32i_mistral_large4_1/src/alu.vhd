library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        alu_ctrl : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        zero : out std_logic;
        lt_signed : out std_logic;
        lt_unsigned : out std_logic
    );
end alu;

architecture rtl of alu is
begin
    alu_process: process(a, b, alu_ctrl)
        variable shamt : natural;
    begin
        shamt := to_integer(unsigned(b(4 downto 0)));

        case alu_ctrl is
            when "0000" =>  -- ADD
                result <= std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" =>  -- SUB
                result <= std_logic_vector(unsigned(a) - unsigned(b));
            when "0010" =>  -- AND
                result <= a and b;
            when "0011" =>  -- OR
                result <= a or b;
            when "0100" =>  -- XOR
                result <= a xor b;
            when "0101" =>  -- SLL
                result <= std_logic_vector(shift_left(unsigned(a), shamt));
            when "0110" =>  -- SRL
                result <= std_logic_vector(shift_right(unsigned(a), shamt));
            when "0111" =>  -- SRA
                result <= std_logic_vector(shift_right(signed(a), shamt));
            when "1000" =>  -- SLT
                if signed(a) < signed(b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;
            when "1001" =>  -- SLTU
                if unsigned(a) < unsigned(b) then
                    result <= x"00000001";
                else
                    result <= x"00000000";
                end if;
            when "1010" =>  -- PASS_B
                result <= b;
            when others =>  -- reserved
                result <= x"00000000";
        end case;
    end process alu_process;

    zero <= '1' when result = x"00000000" else '0';
    lt_signed <= '1' when signed(a) < signed(b) else '0';
    lt_unsigned <= '1' when unsigned(a) < unsigned(b) else '0';

end rtl;
