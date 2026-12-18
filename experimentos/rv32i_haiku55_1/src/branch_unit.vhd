-- src/branch_unit.vhd
-- Branch condition evaluator for RV32I conditional branches.
-- Purely combinational: taken depends only on rs1_data, rs2_data and funct3.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        taken : out std_logic
    );
end branch_unit;

architecture rtl of branch_unit is
begin

    process(rs1_data, rs2_data, funct3)
        variable a_u : unsigned(31 downto 0);
        variable b_u : unsigned(31 downto 0);
        variable a_s : signed(31 downto 0);
        variable b_s : signed(31 downto 0);
        variable cond : std_logic;
    begin
        a_u := unsigned(rs1_data);
        b_u := unsigned(rs2_data);
        a_s := signed(rs1_data);
        b_s := signed(rs2_data);

        cond := '0';
        case funct3 is
            when "000" =>  -- BEQ
                if a_u = b_u then
                    cond := '1';
                end if;
            when "001" =>  -- BNE
                if a_u /= b_u then
                    cond := '1';
                end if;
            when "100" =>  -- BLT (signed)
                if a_s < b_s then
                    cond := '1';
                end if;
            when "101" =>  -- BGE (signed)
                if a_s >= b_s then
                    cond := '1';
                end if;
            when "110" =>  -- BLTU (unsigned)
                if a_u < b_u then
                    cond := '1';
                end if;
            when "111" =>  -- BGEU (unsigned)
                if a_u >= b_u then
                    cond := '1';
                end if;
            when others =>  -- reserved encodings 010, 011
                cond := '0';
        end case;

        taken <= cond;
    end process;

end rtl;
