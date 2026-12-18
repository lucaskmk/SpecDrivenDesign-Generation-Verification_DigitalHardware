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
    process(rs1_data, rs2_data, funct3, is_branch)
        variable result : std_logic;
    begin
        result := '0';
        if is_branch = '1' then
            case funct3 is
                when "000" =>
                    if unsigned(rs1_data) = unsigned(rs2_data) then
                        result := '1';
                    end if;
                when "001" =>
                    if unsigned(rs1_data) /= unsigned(rs2_data) then
                        result := '1';
                    end if;
                when "100" =>
                    if signed(rs1_data) < signed(rs2_data) then
                        result := '1';
                    end if;
                when "101" =>
                    if signed(rs1_data) >= signed(rs2_data) then
                        result := '1';
                    end if;
                when "110" =>
                    if unsigned(rs1_data) < unsigned(rs2_data) then
                        result := '1';
                    end if;
                when "111" =>
                    if unsigned(rs1_data) >= unsigned(rs2_data) then
                        result := '1';
                    end if;
                when others =>
                    result := '0';
            end case;
        end if;
        taken <= result;
    end process;
end rtl;
