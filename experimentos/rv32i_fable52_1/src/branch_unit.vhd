library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        is_branch : in std_logic;
        taken : out std_logic
    );
end branch_unit;

architecture rtl of branch_unit is
begin

    -- Combinational branch condition evaluation.
    eval_proc : process(rs1_data, rs2_data, funct3, is_branch)
        variable cond : boolean;
    begin
        cond := false;

        case funct3 is
            when "000" =>
                -- BEQ
                cond := rs1_data = rs2_data;
            when "001" =>
                -- BNE
                cond := rs1_data /= rs2_data;
            when "100" =>
                -- BLT (signed)
                cond := signed(rs1_data) < signed(rs2_data);
            when "101" =>
                -- BGE (signed)
                cond := signed(rs1_data) >= signed(rs2_data);
            when "110" =>
                -- BLTU (unsigned)
                cond := unsigned(rs1_data) < unsigned(rs2_data);
            when "111" =>
                -- BGEU (unsigned)
                cond := unsigned(rs1_data) >= unsigned(rs2_data);
            when others =>
                -- Reserved selectors: never taken
                cond := false;
        end case;

        if is_branch = '1' and cond then
            taken <= '1';
        else
            taken <= '0';
        end if;
    end process eval_proc;

end architecture rtl;
