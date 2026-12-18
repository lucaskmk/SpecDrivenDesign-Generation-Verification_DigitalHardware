library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        alu_op : in  std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        zero   : out std_logic
    );
end alu;

architecture rtl of alu is
begin
    process(a, b, alu_op)
        variable r     : std_logic_vector(31 downto 0);
        variable shamt : integer;
    begin
        r := x"00000000";
        shamt := to_integer(unsigned(b(4 downto 0)));

        case alu_op is
            when "0000" =>  -- ADD
                r := std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" =>  -- SLL
                r := std_logic_vector(shift_left(unsigned(a), shamt));
            when "0010" =>  -- SLT (signed)
                if signed(a) < signed(b) then
                    r := x"00000001";
                else
                    r := x"00000000";
                end if;
            when "0011" =>  -- SLTU (unsigned)
                if unsigned(a) < unsigned(b) then
                    r := x"00000001";
                else
                    r := x"00000000";
                end if;
            when "0100" =>  -- XOR
                r := a xor b;
            when "0101" =>  -- SRL
                r := std_logic_vector(shift_right(unsigned(a), shamt));
            when "0110" =>  -- OR
                r := a or b;
            when "0111" =>  -- AND
                r := a and b;
            when "1000" =>  -- SUB
                r := std_logic_vector(unsigned(a) - unsigned(b));
            when "1101" =>  -- SRA
                r := std_logic_vector(shift_right(signed(a), shamt));
            when others =>  -- reserved encodings
                r := x"00000000";
        end case;

        result <= r;
        if r = x"00000000" then
            zero <= '1';
        else
            zero <= '0';
        end if;
    end process;
end rtl;
