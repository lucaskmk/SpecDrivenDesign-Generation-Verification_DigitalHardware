library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Combinational 32-bit integer ALU.
-- alu_op encoding (private to this entity):
--   0000 ADD, 0001 SUB, 0010 SLL, 0011 SLT, 0100 SLTU,
--   0101 XOR, 0110 SRL, 0111 SRA, 1000 OR, 1001 AND,
--   1010..1111 undefined -> result is all zeros.
entity alu is
    port(
        a : in std_logic_vector(31 downto 0);
        b : in std_logic_vector(31 downto 0);
        alu_op : in std_logic_vector(3 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
    constant ONE32  : std_logic_vector(31 downto 0) := x"00000001";
begin

    process(a, b, alu_op)
        variable ua     : unsigned(31 downto 0);
        variable ub     : unsigned(31 downto 0);
        variable sa     : signed(31 downto 0);
        variable sb     : signed(31 downto 0);
        variable shamt  : natural range 0 to 31;
        variable res    : std_logic_vector(31 downto 0);
    begin
        ua    := unsigned(a);
        ub    := unsigned(b);
        sa    := signed(a);
        sb    := signed(b);
        shamt := to_integer(unsigned(b(4 downto 0)));
        res   := ZERO32;

        case alu_op is
            when "0000" =>
                res := std_logic_vector(ua + ub);
            when "0001" =>
                res := std_logic_vector(ua - ub);
            when "0010" =>
                res := std_logic_vector(shift_left(ua, shamt));
            when "0011" =>
                if sa < sb then
                    res := ONE32;
                else
                    res := ZERO32;
                end if;
            when "0100" =>
                if ua < ub then
                    res := ONE32;
                else
                    res := ZERO32;
                end if;
            when "0101" =>
                res := a xor b;
            when "0110" =>
                res := std_logic_vector(shift_right(ua, shamt));
            when "0111" =>
                res := std_logic_vector(shift_right(sa, shamt));
            when "1000" =>
                res := a or b;
            when "1001" =>
                res := a and b;
            when others =>
                res := ZERO32;
        end case;

        result <= res;
    end process;

end rtl;
