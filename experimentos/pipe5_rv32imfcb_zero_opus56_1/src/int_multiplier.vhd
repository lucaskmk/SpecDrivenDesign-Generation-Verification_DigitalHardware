library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Combinational RV32M multiplier: MUL, MULH, MULHSU, MULHU.
-- Only funct3(1 downto 0) is significant.
entity int_multiplier is
    port(
        funct3 : in std_logic_vector(2 downto 0);
        op_a : in std_logic_vector(31 downto 0);
        op_b : in std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end int_multiplier;

architecture rtl of int_multiplier is
    signal sel : std_logic_vector(1 downto 0);
    signal ext_a : signed(32 downto 0);
    signal ext_b : signed(32 downto 0);
    signal product : signed(65 downto 0);
begin

    sel <= funct3(1 downto 0);

    -- op_a is unsigned only for MULHU.
    ext_a <= signed(resize(unsigned(op_a), 33)) when sel = "11" else
             resize(signed(op_a), 33);

    -- op_b is unsigned for MULHSU and MULHU.
    ext_b <= signed(resize(unsigned(op_b), 33)) when sel(1) = '1' else
             resize(signed(op_b), 33);

    -- Single exact signed 33x33 multiplication.
    product <= ext_a * ext_b;

    -- MUL returns the low half; all other operations return the high half.
    result <= std_logic_vector(product(31 downto 0)) when sel = "00" else
              std_logic_vector(product(63 downto 32));

end rtl;
