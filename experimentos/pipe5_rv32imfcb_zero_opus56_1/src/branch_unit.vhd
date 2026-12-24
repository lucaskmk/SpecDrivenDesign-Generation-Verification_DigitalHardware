library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        valid : in std_logic;
        is_branch : in std_logic;
        is_jal : in std_logic;
        is_jalr : in std_logic;
        is_compressed : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        pc : in std_logic_vector(31 downto 0);
        imm : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        redirect : out std_logic;
        target : out std_logic_vector(31 downto 0);
        link : out std_logic_vector(31 downto 0)
    );
end branch_unit;

architecture rtl of branch_unit is
    signal condition : std_logic;
begin

    -- Branch condition evaluation; reserved funct3 encodings are never taken.
    condition_proc : process(funct3, rs1_data, rs2_data)
        variable eq  : boolean;
        variable lt  : boolean;
        variable ltu : boolean;
    begin
        eq  := rs1_data = rs2_data;
        lt  := signed(rs1_data) < signed(rs2_data);
        ltu := unsigned(rs1_data) < unsigned(rs2_data);

        condition <= '0';
        case funct3 is
            when "000" => -- BEQ
                if eq then
                    condition <= '1';
                end if;
            when "001" => -- BNE
                if not eq then
                    condition <= '1';
                end if;
            when "100" => -- BLT
                if lt then
                    condition <= '1';
                end if;
            when "101" => -- BGE
                if not lt then
                    condition <= '1';
                end if;
            when "110" => -- BLTU
                if ltu then
                    condition <= '1';
                end if;
            when "111" => -- BGEU
                if not ltu then
                    condition <= '1';
                end if;
            when others =>
                condition <= '0';
        end case;
    end process condition_proc;

    redirect <= valid and (is_jal or is_jalr or (is_branch and condition));

    -- Only JALR uses rs1 as base and clears bit 0 after the addition.
    target_proc : process(is_jalr, pc, imm, rs1_data)
        variable sum : unsigned(31 downto 0);
    begin
        if is_jalr = '1' then
            sum := unsigned(rs1_data) + unsigned(imm);
            sum(0) := '0';
        else
            sum := unsigned(pc) + unsigned(imm);
        end if;
        target <= std_logic_vector(sum);
    end process target_proc;

    -- Return address depends on the original instruction length.
    link_proc : process(is_compressed, pc)
    begin
        if is_compressed = '1' then
            link <= std_logic_vector(unsigned(pc) + to_unsigned(2, 32));
        else
            link <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        end if;
    end process link_proc;

end rtl;
