library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        is_branch : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        branch_taken : out std_logic
    );
end branch_unit;

architecture rtl of branch_unit is
begin

    -- Evaluate the condition selected by funct3, qualified by is_branch.
    process(is_branch, funct3, rs1_data, rs2_data)
    begin
        -- Default: not taken (also covers reserved encodings 010 and 011).
        branch_taken <= '0';

        if is_branch = '1' then
            case funct3 is
                when "000" => -- BEQ
                    if rs1_data = rs2_data then
                        branch_taken <= '1';
                    end if;
                when "001" => -- BNE
                    if rs1_data /= rs2_data then
                        branch_taken <= '1';
                    end if;
                when "100" => -- BLT
                    if signed(rs1_data) < signed(rs2_data) then
                        branch_taken <= '1';
                    end if;
                when "101" => -- BGE
                    if signed(rs1_data) >= signed(rs2_data) then
                        branch_taken <= '1';
                    end if;
                when "110" => -- BLTU
                    if unsigned(rs1_data) < unsigned(rs2_data) then
                        branch_taken <= '1';
                    end if;
                when "111" => -- BGEU
                    if unsigned(rs1_data) >= unsigned(rs2_data) then
                        branch_taken <= '1';
                    end if;
                when others =>
                    branch_taken <= '0';
            end case;
        end if;
    end process;

end rtl;
