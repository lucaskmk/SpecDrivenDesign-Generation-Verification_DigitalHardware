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
    -- Decoder outputs
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);
    signal rd_addr : std_logic_vector(4 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal imm : std_logic_vector(31 downto 0);
    signal alu_op : std_logic_vector(3 downto 0);
    signal alu_a_sel : std_logic_vector(1 downto 0);
    signal alu_b_sel : std_logic;
    signal wb_sel : std_logic_vector(1 downto 0);
    signal reg_write : std_logic;
    signal mem_write : std_logic;
    signal is_mem : std_logic;
    signal is_branch : std_logic;
    signal is_jal : std_logic;
    signal is_jalr : std_logic;

    -- Datapath
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal rd_data : std_logic_vector(31 downto 0);
    signal alu_a : std_logic_vector(31 downto 0);
    signal alu_b : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal pc : std_logic_vector(31 downto 0);
    signal pc_plus4 : std_logic_vector(31 downto 0);
    signal load_data : std_logic_vector(31 downto 0);
begin
    u_decoder : entity work.decoder
        port map (
            instr => instr_data,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rd_addr => rd_addr,
            funct3 => funct3,
            imm => imm,
            alu_op => alu_op,
            alu_a_sel => alu_a_sel,
            alu_b_sel => alu_b_sel,
            wb_sel => wb_sel,
            reg_write => reg_write,
            mem_write => mem_write,
            is_mem => is_mem,
            is_branch => is_branch,
            is_jal => is_jal,
            is_jalr => is_jalr
        );

    u_regfile : entity work.regfile
        port map (
            clk => clk,
            rst => rst,
            we => reg_write,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rd_addr => rd_addr,
            rd_data => rd_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    u_alu : entity work.alu
        port map (
            a => alu_a,
            b => alu_b,
            alu_op => alu_op,
            result => alu_result
        );

    u_pc_unit : entity work.pc_unit
        port map (
            clk => clk,
            rst => rst,
            is_branch => is_branch,
            is_jal => is_jal,
            is_jalr => is_jalr,
            funct3 => funct3,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            imm => imm,
            pc => pc,
            pc_plus4 => pc_plus4
        );

    u_load_store_unit : entity work.load_store_unit
        port map (
            funct3 => funct3,
            is_mem => is_mem,
            addr_low => alu_result(1 downto 0),
            data_read_data => data_read_data,
            data_width => data_width,
            load_data => load_data
        );

    -- ALU operand selection
    with alu_a_sel select
        alu_a <= pc              when "01",
                 (others => '0') when "10",
                 rs1_data        when others;

    alu_b <= rs2_data when alu_b_sel = '0' else imm;

    -- Write-back selection
    with wb_sel select
        rd_data <= load_data  when "01",
                   pc_plus4   when "10",
                   alu_result when others;

    -- External interface
    instr_addr <= pc;
    data_addr <= alu_result;
    data_write_data <= rs2_data;
    data_write <= mem_write and not rst;
end rtl;
