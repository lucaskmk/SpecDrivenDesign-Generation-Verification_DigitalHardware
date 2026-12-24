library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity branch_unit is
    port(
        pc : in std_logic_vector(31 downto 0);
        imm : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        is_branch : in std_logic;
        is_jal : in std_logic;
        is_jalr : in std_logic;
        is_compressed : in std_logic;
        taken : out std_logic;
        target : out std_logic_vector(31 downto 0);
        link : out std_logic_vector(31 downto 0)
    );
end branch_unit;

architecture rtl of branch_unit is
    signal cond : std_logic;
begin

    -- Branch condition evaluation
    cond_proc : process(funct3, rs1_data, rs2_data)
        variable c : std_logic;
    begin
        c := '0';
        case funct3 is
            when "000" =>
                if rs1_data = rs2_data then
                    c := '1';
                end if;
            when "001" =>
                if rs1_data /= rs2_data then
                    c := '1';
                end if;
            when "100" =>
                if signed(rs1_data) < signed(rs2_data) then
                    c := '1';
                end if;
            when "101" =>
                if signed(rs1_data) >= signed(rs2_data) then
                    c := '1';
                end if;
            when "110" =>
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    c := '1';
                end if;
            when "111" =>
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    c := '1';
                end if;
            when others =>
                c := '0';
        end case;
        cond <= c;
    end process cond_proc;

    -- Taken decision
    taken_proc : process(is_branch, is_jal, is_jalr, cond)
    begin
        if is_jal = '1' or is_jalr = '1' then
            taken <= '1';
        elsif is_branch = '1' and cond = '1' then
            taken <= '1';
        else
            taken <= '0';
        end if;
    end process taken_proc;

    -- Target computation
    target_proc : process(pc, imm, rs1_data, is_jalr)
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

    -- Link / sequential next pc
    link_proc : process(pc, is_compressed)
    begin
        if is_compressed = '1' then
            link <= std_logic_vector(unsigned(pc) + to_unsigned(2, 32));
        else
            link <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        end if;
    end process link_proc;

end rtl;
