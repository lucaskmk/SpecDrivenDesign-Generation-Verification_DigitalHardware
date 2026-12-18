library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_comp is
    port(
        rs1_data    : in  std_logic_vector(31 downto 0);
        rs2_data    : in  std_logic_vector(31 downto 0);
        funct3      : in  std_logic_vector(2 downto 0);
        branch_cond : out std_logic
    );
end entity branch_comp;

architecture rtl of branch_comp is
begin
    -- Combinational evaluation of RV32I conditional branch predicates
    comp_proc : process(rs1_data, rs2_data, funct3)
    begin
        branch_cond <= '0';

        case funct3 is
            when "000" => -- BEQ
                if rs1_data = rs2_data then
                    branch_cond <= '1';
                end if;

            when "001" => -- BNE
                if rs1_data /= rs2_data then
                    branch_cond <= '1';
                end if;

            when "100" => -- BLT (signed)
                if signed(rs1_data) < signed(rs2_data) then
                    branch_cond <= '1';
                end if;

            when "101" => -- BGE (signed)
                if signed(rs1_data) >= signed(rs2_data) then
                    branch_cond <= '1';
                end if;

            when "110" => -- BLTU (unsigned)
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    branch_cond <= '1';
                end if;

            when "111" => -- BGEU (unsigned)
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    branch_cond <= '1';
                end if;

            when others => -- Reserved funct3 encodings ("010", "011", etc.)
                branch_cond <= '0';
        end case;
    end process comp_proc;
end architecture rtl;
