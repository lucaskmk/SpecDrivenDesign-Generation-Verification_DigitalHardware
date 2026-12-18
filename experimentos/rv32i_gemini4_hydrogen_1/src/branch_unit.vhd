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
    begin
        taken <= '0';

        case funct3 is
            when "000" => -- BEQ
                if rs1_data = rs2_data then
                    taken <= '1';
                end if;
            when "001" => -- BNE
                if rs1_data /= rs2_data then
                    taken <= '1';
                end if;
            when "100" => -- BLT
                if signed(rs1_data) < signed(rs2_data) then
                    taken <= '1';
                end if;
            when "101" => -- BGE
                if signed(rs1_data) >= signed(rs2_data) then
                    taken <= '1';
                end if;
            when "110" => -- BLTU
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    taken <= '1';
                end if;
            when "111" => -- BGEU
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    taken <= '1';
                end if;
            when others => -- Reserved encodings ("010", "011")
                taken <= '0';
        end case;
    end process;
end rtl;
