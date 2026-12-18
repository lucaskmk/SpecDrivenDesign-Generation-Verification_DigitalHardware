library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        rs1_data     : in  std_logic_vector(31 downto 0);
        rs2_data     : in  std_logic_vector(31 downto 0);
        branch_op    : in  std_logic_vector(2 downto 0);
        is_branch    : in  std_logic;
        branch_taken : out std_logic
    );
end branch_unit;

architecture rtl of branch_unit is
begin
    process(rs1_data, rs2_data, branch_op, is_branch)
        variable cond : std_logic;
    begin
        cond := '0';

        case branch_op is
            when "000" => -- BEQ
                if rs1_data = rs2_data then
                    cond := '1';
                end if;
            when "001" => -- BNE
                if rs1_data /= rs2_data then
                    cond := '1';
                end if;
            when "100" => -- BLT
                if signed(rs1_data) < signed(rs2_data) then
                    cond := '1';
                end if;
            when "101" => -- BGE
                if signed(rs1_data) >= signed(rs2_data) then
                    cond := '1';
                end if;
            when "110" => -- BLTU
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    cond := '1';
                end if;
            when "111" => -- BGEU
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    cond := '1';
                end if;
            when others => -- Reserved ("010", "011", etc.)
                cond := '0';
        end case;

        if is_branch = '1' then
            branch_taken <= cond;
        else
            branch_taken <= '0';
        end if;
    end process;
end rtl;
