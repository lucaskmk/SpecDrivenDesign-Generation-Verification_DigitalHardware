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
    -- Program counter state
    signal pc_reg       : std_logic_vector(31 downto 0);
    signal pc_cur       : std_logic_vector(31 downto 0);
    signal pc_plus4     : std_logic_vector(31 downto 0);
    signal pc_next      : std_logic_vector(31 downto 0);

    -- Decoder outputs
    signal rs1_addr      : std_logic_vector(4 downto 0);
    signal rs2_addr      : std_logic_vector(4 downto 0);
    signal rd_addr       : std_logic_vector(4 downto 0);
    signal imm           : std_logic_vector(31 downto 0);
    signal dec_alu_op    : std_logic_vector(3 downto 0);
    signal alu_a_sel     : std_logic;
    signal alu_b_sel     : std_logic;
    signal reg_write     : std_logic;
    signal wb_sel        : std_logic_vector(1 downto 0);
    signal mem_write     : std_logic;
    signal mem_width     : std_logic_vector(1 downto 0);
    signal load_unsigned : std_logic;
    signal is_branch     : std_logic;
    signal is_jal        : std_logic;
    signal is_jalr       : std_logic;
    signal funct3        : std_logic_vector(2 downto 0);

    -- Register file
    signal rs1_data     : std_logic_vector(31 downto 0);
    signal rs2_data     : std_logic_vector(31 downto 0);
    signal wb_data      : std_logic_vector(31 downto 0);

    -- ALU
    signal alu_a        : std_logic_vector(31 downto 0);
    signal alu_b        : std_logic_vector(31 downto 0);
    signal alu_op       : std_logic_vector(3 downto 0);
    signal alu_result   : std_logic_vector(31 downto 0);

    -- Branch and load
    signal taken        : std_logic;
    signal load_data    : std_logic_vector(31 downto 0);
begin

    -- PC register: asynchronous active-high reset, rising-edge update
    pc_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= pc_next;
        end if;
    end process pc_proc;

    -- PC reads as zero during reset, without waiting for any edge
    pc_cur <= (others => '0') when rst = '1' else pc_reg;

    instr_addr <= pc_cur;

    pc_plus4 <= std_logic_vector(unsigned(pc_cur) + 4);

    u_decoder : entity work.decoder
        port map (
            instr         => instr_data,
            rs1_addr      => rs1_addr,
            rs2_addr      => rs2_addr,
            rd_addr       => rd_addr,
            imm           => imm,
            alu_op        => dec_alu_op,
            alu_a_sel     => alu_a_sel,
            alu_b_sel     => alu_b_sel,
            reg_write     => reg_write,
            wb_sel        => wb_sel,
            mem_write     => mem_write,
            mem_width     => mem_width,
            load_unsigned => load_unsigned,
            is_branch     => is_branch,
            is_jal        => is_jal,
            is_jalr       => is_jalr,
            funct3        => funct3
        );

    u_regfile : entity work.regfile
        port map (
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

    -- Decoder and ALU share the same operation encoding: direct connection
    alu_op <= dec_alu_op;

    -- ALU operand selection
    alu_a <= pc_cur when alu_a_sel = '1' else rs1_data;
    alu_b <= imm when alu_b_sel = '1' else rs2_data;

    u_alu : entity work.alu
        port map (
            a      => alu_a,
            b      => alu_b,
            alu_op => alu_op,
            result => alu_result
        );

    u_branch_unit : entity work.branch_unit
        port map (
            rs1_data  => rs1_data,
            rs2_data  => rs2_data,
            funct3    => funct3,
            is_branch => is_branch,
            taken     => taken
        );

    u_load_unit : entity work.load_unit
        port map (
            data_read_data => data_read_data,
            addr_low       => alu_result(1 downto 0),
            mem_width      => mem_width,
            load_unsigned  => load_unsigned,
            load_data      => load_data
        );

    -- Write-back source selection ("11" is treated as the ALU result)
    with wb_sel select
        wb_data <= load_data  when "01",
                   pc_plus4   when "10",
                   alu_result when others;

    -- Next PC: JAL / JALR first, then taken branch, then pc + 4
    next_pc_proc : process(is_jal, is_jalr, taken, alu_result, pc_plus4)
    begin
        pc_next <= pc_plus4;
        if is_jal = '1' then
            pc_next <= alu_result;
        elsif is_jalr = '1' then
            pc_next <= alu_result(31 downto 1) & '0';
        elsif taken = '1' then
            pc_next <= alu_result;
        end if;
    end process next_pc_proc;

    -- Data bus outputs
    data_addr       <= alu_result;
    data_write      <= mem_write;
    data_width      <= mem_width;
    data_write_data <= rs2_data;

end architecture rtl;
