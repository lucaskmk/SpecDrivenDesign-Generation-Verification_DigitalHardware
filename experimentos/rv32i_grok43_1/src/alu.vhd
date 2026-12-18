library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        alu_op : in  std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0);
        zero   : out std_logic;
        less   : out std_logic;
        lessu  : out std_logic
    );
end alu;

architecture behavioral of alu is
    signal res   : std_logic_vector(31 downto 0);
    signal shamt : natural range 0 to 31;
begin
    shamt <= to_integer(unsigned(b(4 downto 0)));

    process(a, b, alu_op)
    begin
        res <= (others => '0');
        case alu_op is
            when "0000" =>
                res <= std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" =>
                res <= std_logic_vector(unsigned(a) - unsigned(b));
            when "0010" =>
                res <= a and b;
            when "0011" =>
                res <= a or b;
            when "0100" =>
                res <= a xor b;
            when "0101" =>
                res <= std_logic_vector(shift_left(unsigned(a), shamt));
            when "0110" =>
                res <= std_logic_vector(shift_right(unsigned(a), shamt));
            when "0111" =>
                res <= std_logic_vector(shift_right(signed(a), shamt));
            when "1000" =>
                if signed(a) < signed(b) then
                    res <= x"00000001";
                else
                    res <= x"00000000";
                end if;
            when "1001" =>
                if unsigned(a) < unsigned(b) then
                    res <= x"00000001";
                else
                    res <= x"00000000";
                end if;
            when others =>
                res <= (others => '0');
        end case;
    end process;

    result <= res;
    zero   <= '1' when res = x"00000000" else '0';
    less   <= '1' when signed(a) < signed(b) else '0';
    lessu  <= '1' when unsigned(a) < unsigned(b) else '0';
end behavioral;
