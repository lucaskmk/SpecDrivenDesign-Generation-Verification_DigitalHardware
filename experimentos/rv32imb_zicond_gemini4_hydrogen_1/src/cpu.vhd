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
    signal pc_reg          : std_logic_vector(31 downto 0) := (others => '0');
    signal next_pc         : std_logic_vector(31 downto 0);
    signal pc_plus_4       : std_logic_vector(31 downto 0);
    signal pc_plus_imm_b   : std_logic_vector(31 downto 0);
    signal pc_plus_imm_j   : std_logic_vector(31 downto 0);

    -- Immediate generator outputs
    signal imm_i           : std_logic_vector(31 downto 0);
    signal imm_s           : std_logic_vector(31 downto 0);
    signal imm_b           : std_logic_vector(31 downto 0);
    signal imm_u           : std_logic_vector(31 downto 0);
    signal imm_j           : std_logic_vector(31 downto 0);

    -- Register file signals
    signal rs1_data        : std_logic_vector(31 downto 0);
    signal rs2_data        : std_logic_vector(31 downto 0);
    signal rd_data         : std_logic_vector(31 downto 0);

    -- Control unit signals
    signal alu_op          : std_logic_vector(5 downto 0);
    signal alu_src_a       : std_logic;
    signal alu_src_b       : std_logic_vector(1 downto 0);
    signal reg_write       : std_logic;
    signal wb_sel          : std_logic_vector(1 downto 0);
    signal ctrl_data_write : std_logic;
    signal ctrl_data_width : std_logic_vector(1 downto 0);
    signal load_unsigned   : std_logic;
    signal branch_op       : std_logic_vector(2 downto 0);
    signal is_branch       : std_logic;
    signal is_jal          : std_logic;
    signal is_jalr         : std_logic;

    -- ALU signals
    signal alu_a           : std_logic_vector(31 downto 0);
    signal alu_b           : std_logic_vector(31 downto 0);
    signal alu_result      : std_logic_vector(31 downto 0);

    -- Branch and LSU signals
    signal branch_taken    : std_logic;
    signal load_data       : std_logic_vector(31 downto 0);
begin
    -- Program Counter register with asynchronous active-high reset
    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process;

    -- Immediate extraction
    u_imm_gen : entity work.imm_gen
        port map(
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    -- General-purpose register file
    u_reg_file : entity work.reg_file
        port map(
            clk       => clk,
            rst       => rst,
            rs1_addr  => instr_data(19 downto 15),
            rs2_addr  => instr_data(24 downto 20),
            rd_addr   => instr_data(11 downto 7),
            rd_data   => rd_data,
            reg_write => reg_write,
            rs1_data  => rs1_data,
            rs2_data  => rs2_data
        );

    -- Instruction decoder and control unit
    u_control_unit : entity work.control_unit
        port map(
            instr         => instr_data,
            alu_op        => alu_op,
            alu_src_a     => alu_src_a,
            alu_src_b     => alu_src_b,
            reg_write     => reg_write,
            wb_sel        => wb_sel,
            data_write    => ctrl_data_write,
            data_width    => ctrl_data_width,
            load_unsigned => load_unsigned,
            branch_op     => branch_op,
            is_branch     => is_branch,
            is_jal        => is_jal,
            is_jalr       => is_jalr
        );

    -- ALU operand A multiplexer
    alu_a <= pc_reg when alu_src_a = '1' else rs1_data;

    -- ALU operand B multiplexer
    with alu_src_b select
        alu_b <= rs2_data when "00",
                 imm_i    when "01",
                 imm_s    when "10",
                 imm_u    when others;

    -- Arithmetic Logic Unit
    u_alu : entity work.alu
        port map(
            a      => alu_a,
            b      => alu_b,
            alu_op => alu_op,
            result => alu_result
        );

    -- Branch comparator
    u_branch_unit : entity work.branch_unit
        port map(
            rs1_data     => rs1_data,
            rs2_data     => rs2_data,
            branch_op    => branch_op,
            is_branch    => is_branch,
            branch_taken => branch_taken
        );

    -- Load alignment and sign/zero extension unit
    u_lsu : entity work.lsu
        port map(
            addr_low      => alu_result(1 downto 0),
            data_width    => ctrl_data_width,
            load_unsigned => load_unsigned,
            mem_read_data => data_read_data,
            load_data     => load_data
        );

    -- PC target calculations
    pc_plus_4     <= std_logic_vector(unsigned(pc_reg) + to_unsigned(4, 32));
    pc_plus_imm_b <= std_logic_vector(unsigned(pc_reg) + unsigned(imm_b));
    pc_plus_imm_j <= std_logic_vector(unsigned(pc_reg) + unsigned(imm_j));

    -- Next-PC priority multiplexer: JAL/JALR -> taken branch -> PC + 4
    next_pc <= pc_plus_imm_j                 when is_jal = '1' else
               alu_result(31 downto 1) & '0' when is_jalr = '1' else
               pc_plus_imm_b                 when branch_taken = '1' else
               pc_plus_4;

    -- Register writeback multiplexer
    with wb_sel select
        rd_data <= alu_result when "00",
                   load_data  when "01",
                   pc_plus_4  when "10",
                   alu_result when others;

    -- External bus outputs
    instr_addr      <= pc_reg;
    data_addr       <= alu_result;
    data_write      <= ctrl_data_write when rst = '0' else '0';
    data_width      <= ctrl_data_width;
    data_write_data <= rs2_data;
end rtl;
