library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        op : in std_logic_vector(3 downto 0);
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        zero : out std_logic
    );
end alu;

architecture behavioral of alu is
    signal res : std_logic_vector(31 downto 0);
begin
    process(op, a, b)
        variable shamt : integer range 0 to 31;
        variable sa, sb : signed(31 downto 0);
        variable ua, ub : unsigned(31 downto 0);
    begin
        shamt := to_integer(unsigned(b(4 downto 0)));
        sa := signed(a);
        sb := signed(b);
        ua := unsigned(a);
        ub := unsigned(b);
        case op is
            when "0000" => -- ADD
                res <= std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" => -- SUB
                res <= std_logic_vector(unsigned(a) - unsigned(b));
            when "0010" => -- SLL
                res <= std_logic_vector(shift_left(ua, shamt));
            when "0011" => -- SLT
                if sa < sb then
                    res <= x"00000001";
                else
                    res <= x"00000000";
                end if;
            when "0100" => -- SLTU
                if ua < ub then
                    res <= x"00000001";
                else
                    res <= x"00000000";
                end if;
            when "0101" => -- XOR
                res <= a xor b;
            when "0110" => -- SRL
                res <= std_logic_vector(shift_right(ua, shamt));
            when "0111" => -- SRA
                res <= std_logic_vector(shift_right(sa, shamt));
            when "1000" => -- OR
                res <= a or b;
            when "1001" => -- AND
                res <= a and b;
            when others =>
                res <= (others => '0');
        end case;
    end process;

    result <= res;
    zero <= '1' when res = x"00000000" else '0';
end behavioral;
