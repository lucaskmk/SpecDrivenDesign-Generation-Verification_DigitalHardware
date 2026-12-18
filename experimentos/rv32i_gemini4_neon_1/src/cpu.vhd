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

architecture rtl of cpu is
    -- Extracted RV32I instruction fields
    signal opcode   : std_logic_vector(6 downto 0);
    signal rd_addr  : std_logic_vector(4 downto 0);
    signal funct3   : std_logic_vector(2 downto 0);
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);
    signal funct7   : std_logic_vector(6 downto 0);

    -- Control signals from control_unit
    signal imm_sel   : std_logic_vector(2 downto 0);
    signal alu_op    : std_logic_vector(3 downto 0);
    signal alu_src_a : std_logic;
    signal alu_src_b : std_logic;
    signal reg_write : std_logic;
    signal wb_sel    : std_logic_vector(1 downto 0);
    signal mem_write : std_logic;
    signal mem_width : std_logic_vector(1 downto 0);
    signal is_branch : std_logic;
    signal is_jal    : std_logic;
    signal is_jalr   : std_logic;

    -- Datapath interconnecting signals
    signal pc           : std_logic_vector(31 downto 0);
    signal pc_plus4     : std_logic_vector(31 downto 0);
    signal rs1_data     : std_logic_vector(31 downto 0);
    signal rs2_data     : std_logic_vector(31 downto 0);
    signal imm          : std_logic_vector(31 downto 0);
    signal alu_op_a     : std_logic_vector(31 downto 0);
    signal alu_op_b     : std_logic_vector(31 downto 0);
    signal alu_result   : std_logic_vector(31 downto 0);
    signal branch_cond  : std_logic;
    signal branch_taken : std_logic;
    signal load_data    : std_logic_vector(31 downto 0);
    signal wb_data      : std_logic_vector(31 downto 0);
begin
    -- Instruction field slicing
    opcode   <= instr_data(6 downto 0);
    rd_addr  <= instr_data(11 downto 7);
    funct3   <= instr_data(14 downto 12);
    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);
    funct7   <= instr_data(31 downto 25);

    -- Qualify conditional branch outcome with decoded branch instruction
    branch_taken <= is_branch and branch_cond;

    -- Program counter unit
    u_pc_unit : entity work.pc_unit
        port map(
            clk          => clk,
            rst          => rst,
            is_jal       => is_jal,
            is_jalr      => is_jalr,
            branch_taken => branch_taken,
            imm          => imm,
            rs1_data     => rs1_data,
            pc           => pc,
            pc_plus4     => pc_plus4
        );

    -- Architectural integer register file (x0..x31)
    u_reg_file : entity work.reg_file
        port map(
            clk      => clk,
            rst      => rst,
            we       => reg_write,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rd_addr  => rd_addr,
            rd_data  => wb_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    -- Immediate extraction and sign-extension unit
    u_imm_gen : entity work.imm_gen
        port map(
            instr   => instr_data,
            imm_sel => imm_sel,
            imm     => imm
        );

    -- Main RV32I instruction decoder and control unit
    u_control_unit : entity work.control_unit
        port map(
            opcode    => opcode,
            funct3    => funct3,
            funct7    => funct7,
            imm_sel   => imm_sel,
            alu_op    => alu_op,
            alu_src_a => alu_src_a,
            alu_src_b => alu_src_b,
            reg_write => reg_write,
            wb_sel    => wb_sel,
            mem_write => mem_write,
            mem_width => mem_width,
            is_branch => is_branch,
            is_jal    => is_jal,
            is_jalr   => is_jalr
        );

    -- ALU operand multiplexers
    alu_op_a <= pc when alu_src_a = '1' else rs1_data;
    alu_op_b <= imm when alu_src_b = '1' else rs2_data;

    -- Arithmetic and logic unit
    u_alu : entity work.alu
        port map(
            op_a   => alu_op_a,
            op_b   => alu_op_b,
            alu_op => alu_op,
            result => alu_result
        );

    -- Conditional branch comparator
    u_branch_comp : entity work.branch_comp
        port map(
            rs1_data    => rs1_data,
            rs2_data    => rs2_data,
            funct3      => funct3,
            branch_cond => branch_cond
        );

    -- Little-endian load data extraction and extension unit
    u_load_unit : entity work.load_unit
        port map(
            mem_data    => data_read_data,
            addr_offset => alu_result(1 downto 0),
            funct3      => funct3,
            load_data   => load_data
        );

    -- Register writeback multiplexer
    p_wb_mux : process(wb_sel, alu_result, load_data, pc_plus4, imm)
    begin
        wb_data <= (others => '0');
        case wb_sel is
            when "00" =>
                wb_data <= alu_result;
            when "01" =>
                wb_data <= load_data;
            when "10" =>
                wb_data <= pc_plus4;
            when "11" =>
                wb_data <= imm;
            when others =>
                wb_data <= (others => '0');
        end case;
    end process p_wb_mux;

    -- Top-level instruction and data memory bus outputs
    instr_addr      <= pc;
    data_addr       <= alu_result;
    data_write      <= mem_write and (not rst);
    data_width      <= mem_width;
    data_write_data <= rs2_data;
end architecture rtl;
