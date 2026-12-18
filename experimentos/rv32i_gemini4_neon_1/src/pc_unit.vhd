library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity pc_unit is
    port(
        clk          : in  std_logic;
        rst          : in  std_logic;
        is_jal       : in  std_logic;
        is_jalr      : in  std_logic;
        branch_taken : in  std_logic;
        imm          : in  std_logic_vector(31 downto 0);
        rs1_data     : in  std_logic_vector(31 downto 0);
        pc           : out std_logic_vector(31 downto 0);
        pc_plus4     : out std_logic_vector(31 downto 0)
    );
end pc_unit;

architecture rtl of pc_unit is
    signal pc_reg        : unsigned(31 downto 0) := (others => '0');
    signal pc_plus4_u    : unsigned(31 downto 0);
    signal pc_imm_target : unsigned(31 downto 0);
    signal jalr_sum      : unsigned(31 downto 0);
    signal jalr_target   : unsigned(31 downto 0);
    signal next_pc       : unsigned(31 downto 0);
begin
    -- Combinational target address calculations (32-bit modular arithmetic)
    pc_plus4_u    <= pc_reg + to_unsigned(4, 32);
    pc_imm_target <= pc_reg + unsigned(imm);
    jalr_sum      <= unsigned(rs1_data) + unsigned(imm);
    jalr_target   <= jalr_sum(31 downto 1) & '0';

    -- Next-PC selection with priority: JAL > JALR > taken branch > PC + 4
    next_pc_proc : process(is_jal, is_jalr, branch_taken, pc_plus4_u, pc_imm_target, jalr_target)
    begin
        next_pc <= pc_plus4_u;
        if is_jal = '1' then
            next_pc <= pc_imm_target;
        elsif is_jalr = '1' then
            next_pc <= jalr_target;
        elsif branch_taken = '1' then
            next_pc <= pc_imm_target;
        else
            next_pc <= pc_plus4_u;
        end if;
    end process next_pc_proc;

    -- Program counter register with asynchronous active-high reset
    pc_reg_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process pc_reg_proc;

    pc       <= std_logic_vector(pc_reg);
    pc_plus4 <= std_logic_vector(pc_plus4_u);
end rtl;
