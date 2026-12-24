library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_unit is
    port(
        clk : in std_logic;
        rst : in std_logic;
        is_branch : in std_logic;
        is_jal : in std_logic;
        is_jalr : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        imm : in std_logic_vector(31 downto 0);
        pc : out std_logic_vector(31 downto 0);
        pc_plus4 : out std_logic_vector(31 downto 0)
    );
end pc_unit;

architecture rtl of pc_unit is
    signal pc_reg : std_logic_vector(31 downto 0) := (others => '0');
    signal seq_pc : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);
    signal branch_cond : std_logic;
begin

    seq_pc <= std_logic_vector(unsigned(pc_reg) + 4);

    -- Branch condition evaluation
    condition_proc : process(funct3, rs1_data, rs2_data)
    begin
        branch_cond <= '0';
        case funct3 is
            when "000" =>
                if rs1_data = rs2_data then
                    branch_cond <= '1';
                end if;
            when "001" =>
                if rs1_data /= rs2_data then
                    branch_cond <= '1';
                end if;
            when "100" =>
                if signed(rs1_data) < signed(rs2_data) then
                    branch_cond <= '1';
                end if;
            when "101" =>
                if signed(rs1_data) >= signed(rs2_data) then
                    branch_cond <= '1';
                end if;
            when "110" =>
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    branch_cond <= '1';
                end if;
            when "111" =>
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    branch_cond <= '1';
                end if;
            when others =>
                branch_cond <= '0';
        end case;
    end process;

    -- Next PC selection by priority
    next_pc_proc : process(is_jalr, is_jal, is_branch, branch_cond,
                           pc_reg, seq_pc, rs1_data, imm)
        variable jalr_target : unsigned(31 downto 0);
    begin
        next_pc <= seq_pc;
        if is_jalr = '1' then
            jalr_target := unsigned(rs1_data) + unsigned(imm);
            jalr_target(0) := '0';
            next_pc <= std_logic_vector(jalr_target);
        elsif is_jal = '1' or (is_branch = '1' and branch_cond = '1') then
            next_pc <= std_logic_vector(unsigned(pc_reg) + unsigned(imm));
        end if;
    end process;

    -- PC register with asynchronous reset
    pc_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process;

    pc <= pc_reg;
    pc_plus4 <= seq_pc;

end rtl;
