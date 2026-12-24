library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Combinational EX-stage control transfer unit.
entity branch_unit is
    port(
        is_branch : in std_logic;
        is_jal : in std_logic;
        is_jalr : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        pc : in std_logic_vector(31 downto 0);
        imm : in std_logic_vector(31 downto 0);
        rs1_val : in std_logic_vector(31 downto 0);
        rs2_val : in std_logic_vector(31 downto 0);
        is_compressed : in std_logic;
        taken : out std_logic;
        target : out std_logic_vector(31 downto 0);
        link : out std_logic_vector(31 downto 0)
    );
end branch_unit;

architecture rtl of branch_unit is
    signal condition : std_logic;
begin

    -- Branch condition selected by funct3; reserved codes are never taken.
    condition_proc : process(funct3, rs1_val, rs2_val)
    begin
        condition <= '0';
        case funct3 is
            when "000" =>  -- BEQ
                if rs1_val = rs2_val then
                    condition <= '1';
                end if;
            when "001" =>  -- BNE
                if rs1_val /= rs2_val then
                    condition <= '1';
                end if;
            when "100" =>  -- BLT
                if signed(rs1_val) < signed(rs2_val) then
                    condition <= '1';
                end if;
            when "101" =>  -- BGE
                if signed(rs1_val) >= signed(rs2_val) then
                    condition <= '1';
                end if;
            when "110" =>  -- BLTU
                if unsigned(rs1_val) < unsigned(rs2_val) then
                    condition <= '1';
                end if;
            when "111" =>  -- BGEU
                if unsigned(rs1_val) >= unsigned(rs2_val) then
                    condition <= '1';
                end if;
            when others =>
                condition <= '0';
        end case;
    end process condition_proc;

    taken <= is_jal or is_jalr or (is_branch and condition);

    -- JALR uses rs1 as base and clears bit 0; all other cases are PC-relative.
    target_proc : process(is_jalr, pc, imm, rs1_val)
        variable sum : unsigned(31 downto 0);
    begin
        if is_jalr = '1' then
            sum := unsigned(rs1_val) + unsigned(imm);
            sum(0) := '0';
        else
            sum := unsigned(pc) + unsigned(imm);
        end if;
        target <= std_logic_vector(sum);
    end process target_proc;

    -- Return address depends on the instruction length.
    link <= std_logic_vector(unsigned(pc) + 2) when is_compressed = '1'
            else std_logic_vector(unsigned(pc) + 4);

end rtl;
