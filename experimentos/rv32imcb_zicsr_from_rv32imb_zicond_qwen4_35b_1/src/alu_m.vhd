library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- RV32M multiply/divide unit, fully combinational.
entity alu_m is
    port(
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        funct3 : in  std_logic_vector(2 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu_m;

architecture rtl of alu_m is
begin

    process(a, b, funct3)
        variable prod_uu : unsigned(63 downto 0);  -- unsigned x unsigned
        variable prod_ss : signed(63 downto 0);    -- signed x signed
        variable prod_hsu : signed(65 downto 0);   -- sext(a) x zext(b)
    begin
        -- Default assignment: no latch, output always driven.
        result <= (others => '0');

        case funct3 is

            when "000" =>  -- MUL: low 32 bits of the 32x32 product
                prod_uu := unsigned(a) * unsigned(b);
                result <= std_logic_vector(prod_uu(31 downto 0));

            when "001" =>  -- MULH: bits [63:32] of signed(a) * signed(b)
                prod_ss := signed(a) * signed(b);
                result <= std_logic_vector(prod_ss(63 downto 32));

            when "010" =>  -- MULHSU: a sign-extended, b zero-extended
                prod_hsu := resize(signed(a), 33) * signed(resize(unsigned(b), 33));
                result <= std_logic_vector(prod_hsu(63 downto 32));

            when "011" =>  -- MULHU: bits [63:32] of unsigned(a) * unsigned(b)
                prod_uu := unsigned(a) * unsigned(b);
                result <= std_logic_vector(prod_uu(63 downto 32));

            when "100" =>  -- DIV: signed quotient, truncated toward zero
                if b = x"00000000" then
                    -- divisor zero
                    result <= x"FFFFFFFF";
                elsif a = x"80000000" and b = x"FFFFFFFF" then
                    -- signed overflow
                    result <= x"80000000";
                else
                    result <= std_logic_vector(signed(a) / signed(b));
                end if;

            when "101" =>  -- DIVU: unsigned quotient
                if b = x"00000000" then
                    result <= x"FFFFFFFF";
                else
                    result <= std_logic_vector(unsigned(a) / unsigned(b));
                end if;

            when "110" =>  -- REM: signed remainder, sign of the dividend
                if b = x"00000000" then
                    result <= a;
                elsif a = x"80000000" and b = x"FFFFFFFF" then
                    result <= x"00000000";
                else
                    result <= std_logic_vector(signed(a) rem signed(b));
                end if;

            when "111" =>  -- REMU: unsigned remainder
                if b = x"00000000" then
                    result <= a;
                else
                    result <= std_logic_vector(unsigned(a) rem unsigned(b));
                end if;

            when others =>
                result <= (others => '0');

        end case;
    end process;

end rtl;
