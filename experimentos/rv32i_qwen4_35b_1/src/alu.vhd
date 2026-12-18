library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
    signal sh : integer range 0 to 31;
begin

    -- Only the low five bits of b form the shift amount.
    sh <= to_integer(unsigned(b(4 downto 0)));

    process(a, b, op)
        variable res : std_logic_vector(31 downto 0);
    begin
        -- Default assignment: no latch, defined value for every input.
        res := (others => '0');

        case op(2 downto 0) is
            when "000" =>
                if op(3) = '0' then
                    -- ADD: modular 32-bit sum
                    res := std_logic_vector(unsigned(a) + unsigned(b));
                else
                    -- SUB: modular 32-bit difference
                    res := std_logic_vector(unsigned(a) - unsigned(b));
                end if;

            when "001" =>
                -- SLL (op(3) is a don't-care here)
                res := std_logic_vector(shift_left(unsigned(a), sh));

            when "010" =>
                -- SLT: signed comparison
                if signed(a) < signed(b) then
                    res := x"00000001";
                else
                    res := x"00000000";
                end if;

            when "011" =>
                -- SLTU: unsigned comparison
                if unsigned(a) < unsigned(b) then
                    res := x"00000001";
                else
                    res := x"00000000";
                end if;

            when "100" =>
                -- XOR
                res := a xor b;

            when "101" =>
                if op(3) = '0' then
                    -- SRL: zero fill
                    res := std_logic_vector(shift_right(unsigned(a), sh));
                else
                    -- SRA: sign fill from a(31)
                    res := std_logic_vector(shift_right(signed(a), sh));
                end if;

            when "110" =>
                -- OR
                res := a or b;

            when others =>
                -- "111": AND
                res := a and b;
        end case;

        result <= res;
    end process;

end rtl;
