library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0)
    );
end cpu;

architecture structural of cpu is
    signal pc              : std_logic_vector(31 downto 0);
    signal next_pc         : std_logic_vector(31 downto 0);
    signal pc_plus_4       : std_logic_vector(31 downto 0);
    signal jal_target      : std_logic_vector(31 downto 0);
    signal jalr_target     : std_logic_vector(31 downto 0);
    signal branch_target   : std_logic_vector(31 downto 0);

    signal imm_i           : std_logic_vector(31 downto 0);
    signal imm_s           : std_logic_vector(31 downto 0);
    signal imm_b           : std_logic_vector(31 downto 0);
    signal imm_u           : std_logic_vector(31 downto 0);
    signal imm_j           : std_logic_vector(31 downto 0);

    signal reg_write       : std_logic;
    signal alu_src_a       : std_logic;
    signal alu_src_b       : std_logic_vector(1 downto 0);
    signal ctrl_alu_op     : std_logic_vector(3 downto 0);
    signal alu_op_mapped   : std_logic_vector(3 downto 0);
    signal wb_sel          : std_logic_vector(1 downto 0);
    signal is_branch       : std_logic;
    signal is_jal          : std_logic;
    signal is_jalr         : std_logic;
    signal mem_write       : std_logic;
    signal ctrl_data_width : std_logic_vector(1 downto 0);
    signal load_unsigned   : std_logic;

    signal rs1_data        : std_logic_vector(31 downto 0);
    signal rs2_data        : std_logic_vector(31 downto 0);
    signal wb_data         : std_logic_vector(31 downto 0);

    signal alu_a           : std_logic_vector(31 downto 0);
    signal alu_b           : std_logic_vector(31 downto 0);
    signal alu_result      : std_logic_vector(31 downto 0);

    signal branch_taken    : std_logic;
    signal load_data       : std_logic_vector(31 downto 0);
begin
    u_pc_reg : entity work.pc_reg
        port map(
            clk     => clk,
            rst     => rst,
            next_pc => next_pc,
            pc      => pc
        );

    u_reg_file : entity work.reg_file
        port map(
            clk      => clk,
            rst      => rst,
            we       => reg_write,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rd_addr  => instr_data(11 downto 7),
            rd_data  => wb_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    u_imm_gen : entity work.imm_gen
        port map(
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_control_unit : entity work.control_unit
        port map(
            opcode        => instr_data(6 downto 0),
            funct3        => instr_data(14 downto 12),
            funct7        => instr_data(31 downto 25),
            reg_write     => reg_write,
            alu_src_a     => alu_src_a,
            alu_src_b     => alu_src_b,
            alu_op        => ctrl_alu_op,
            wb_sel        => wb_sel,
            is_branch     => is_branch,
            is_jal        => is_jal,
            is_jalr       => is_jalr,
            mem_write     => mem_write,
            data_width    => ctrl_data_width,
            load_unsigned => load_unsigned
        );

    u_alu : entity work.alu
        port map(
            a      => alu_a,
            b      => alu_b,
            alu_op => alu_op_mapped,
            result => alu_result
        );

    u_branch_unit : entity work.branch_unit
        port map(
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            funct3   => instr_data(14 downto 12),
            taken    => branch_taken
        );

    u_load_unit : entity work.load_unit
        port map(
            raw_data    => data_read_data,
            addr_offset => alu_result(1 downto 0),
            width       => ctrl_data_width,
            is_unsigned => load_unsigned,
            load_data   => load_data
        );

    -- ALU input operand multiplexers
    alu_a <= pc when alu_src_a = '1' else rs1_data;

    with alu_src_b select alu_b <=
        rs2_data when "00",
        imm_i    when "01",
        imm_s    when "10",
        imm_u    when "11",
        rs2_data when others;

    -- Map control_unit.alu_op encoding to alu.alu_op encoding
    with ctrl_alu_op select alu_op_mapped <=
        "0000" when "0000", -- ADD
        "1000" when "0001", -- SUB
        "0001" when "0010", -- SLL
        "0010" when "0011", -- SLT
        "0011" when "0100", -- SLTU
        "0100" when "0101", -- XOR
        "0101" when "0110", -- SRL
        "1101" when "0111", -- SRA
        "0110" when "1000", -- OR
        "0111" when "1001", -- AND
        "1111" when "1010", -- PASS_B
        "0000" when others;

    -- PC and jump/branch target calculations (32-bit wrapping arithmetic)
    pc_plus_4     <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
    jal_target    <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
    jalr_target   <= alu_result(31 downto 1) & '0';
    branch_target <= std_logic_vector(unsigned(pc) + unsigned(imm_b));

    -- Next-PC priority: JAL/JALR > taken branch > PC + 4
    next_pc <= jal_target    when is_jal = '1' else
               jalr_target   when is_jalr = '1' else
               branch_target when (is_branch = '1' and branch_taken = '1') else
               pc_plus_4;

    -- Register writeback multiplexer
    with wb_sel select wb_data <=
        alu_result      when "00",
        load_data       when "01",
        pc_plus_4       when "10",
        (others => '0') when others;

    -- External instruction and data bus outputs
    instr_addr      <= pc;
    data_addr       <= alu_result;
    data_write      <= mem_write when rst = '0' else '0';
    data_width      <= ctrl_data_width;
    data_write_data <= rs2_data;
end structural;
