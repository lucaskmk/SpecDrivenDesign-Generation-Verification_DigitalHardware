library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is
    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal funct7 : std_logic_vector(6 downto 0);
    signal rd_addr : std_logic_vector(4 downto 0);
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);

    -- Control signals
    signal imm_sel : std_logic_vector(2 downto 0);
    signal alu_op : std_logic_vector(3 downto 0);
    signal alu_src_imm : std_logic;
    signal wb_sel : std_logic_vector(2 downto 0);
    signal reg_write : std_logic;
    signal mem_write : std_logic;
    signal mem_width : std_logic_vector(1 downto 0);
    signal is_branch : std_logic;
    signal is_jal : std_logic;
    signal is_jalr : std_logic;
    signal branch_taken : std_logic;

    -- Datapath signals
    signal imm : std_logic_vector(31 downto 0);
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal alu_operand_b : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal addr_low : std_logic_vector(1 downto 0);
    signal load_data : std_logic_vector(31 downto 0);
    signal wb_data : std_logic_vector(31 downto 0);
    signal pc : std_logic_vector(31 downto 0);
    signal pc_plus4 : std_logic_vector(31 downto 0);
    signal pc_target : std_logic_vector(31 downto 0);
begin
    -- Instruction field extraction
    opcode <= instr_data(6 downto 0);
    rd_addr <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);
    funct7 <= instr_data(31 downto 25);

    -- Second ALU operand selection
    alu_operand_b <= imm when alu_src_imm = '1' else rs2_data;

    -- Byte offset taken from the complete effective address
    addr_low <= alu_result(1 downto 0);

    -- Write-back source selection
    with wb_sel select
        wb_data <= alu_result when "000",
                   load_data when "001",
                   pc_plus4 when "010",
                   imm when "011",
                   pc_target when "100",
                   x"00000000" when others;

    -- External interface
    instr_addr <= pc;
    data_addr <= alu_result;
    data_width <= mem_width;
    data_write_data <= rs2_data;
    data_write <= mem_write when rst = '0' else '0';

    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr_data,
            imm_sel => imm_sel,
            imm => imm
        );

    u_control_unit : entity work.control_unit
        port map (
            opcode => opcode,
            funct3 => funct3,
            funct7 => funct7,
            imm_sel => imm_sel,
            alu_op => alu_op,
            alu_src_imm => alu_src_imm,
            wb_sel => wb_sel,
            reg_write => reg_write,
            mem_write => mem_write,
            data_width => mem_width,
            is_branch => is_branch,
            is_jal => is_jal,
            is_jalr => is_jalr
        );

    u_reg_file : entity work.reg_file
        port map (
            clk => clk,
            rst => rst,
            we => reg_write,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rd_addr => rd_addr,
            rd_data => wb_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    u_alu : entity work.alu
        port map (
            operand_a => rs1_data,
            operand_b => alu_operand_b,
            alu_op => alu_op,
            result => alu_result
        );

    u_branch_unit : entity work.branch_unit
        port map (
            is_branch => is_branch,
            funct3 => funct3,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            branch_taken => branch_taken
        );

    u_load_unit : entity work.load_unit
        port map (
            mem_data => data_read_data,
            addr_low => addr_low,
            funct3 => funct3,
            load_data => load_data
        );

    u_pc_unit : entity work.pc_unit
        port map (
            clk => clk,
            rst => rst,
            is_jal => is_jal,
            is_jalr => is_jalr,
            branch_taken => branch_taken,
            imm => imm,
            jalr_sum => alu_result,
            pc => pc,
            pc_plus4 => pc_plus4,
            pc_target => pc_target
        );
end rtl;
