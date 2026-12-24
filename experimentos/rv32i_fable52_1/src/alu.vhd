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

    -- Purely combinational ALU: result depends only on a, b and alu_op.
    alu_comb : process(a, b, alu_op)
        variable shamt : natural range 0 to 31;
        variable res   : std_logic_vector(31 downto 0);
    begin
        -- Default value avoids latches and covers unassigned codes.
        res := (others => '0');
        shamt := to_integer(unsigned(b(4 downto 0)));

        case alu_op is
            when "0000" =>
                -- ADD
                res := std_logic_vector(unsigned(a) + unsigned(b));
            when "0001" =>
                -- SUB
                res := std_logic_vector(unsigned(a) - unsigned(b));
            when "0010" =>
                -- SLL
                res := std_logic_vector(shift_left(unsigned(a), shamt));
            when "0011" =>
                -- SLT (signed comparison)
                if signed(a) < signed(b) then
                    res := x"00000001";
                else
                    res := x"00000000";
                end if;
            when "0100" =>
                -- SLTU (unsigned comparison)
                if unsigned(a) < unsigned(b) then
                    res := x"00000001";
                else
                    res := x"00000000";
                end if;
            when "0101" =>
                -- XOR
                res := a xor b;
            when "0110" =>
                -- SRL
                res := std_logic_vector(shift_right(unsigned(a), shamt));
            when "0111" =>
                -- SRA
                res := std_logic_vector(shift_right(signed(a), shamt));
            when "1000" =>
                -- OR
                res := a or b;
            when "1001" =>
                -- AND
                res := a and b;
            when "1010" =>
                -- PASS_B (LUI)
                res := b;
            when others =>
                res := (others => '0');
        end case;

        result <= res;
    end process alu_comb;

end rtl;
