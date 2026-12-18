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

architecture structural of cpu is
    -- PC and next-PC wiring
    signal pc          : std_logic_vector(31 downto 0);
    signal next_pc     : std_logic_vector(31 downto 0);
    signal pc_plus4    : std_logic_vector(31 downto 0);
    signal branch_target : std_logic_vector(31 downto 0);
    signal jal_target  : std_logic_vector(31 downto 0);
    signal jalr_target : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;

    -- Register file wiring
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);
    signal rd_addr  : std_logic_vector(4 downto 0);
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal wb_data  : std_logic_vector(31 downto 0);

    -- Immediate generation and selection
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);
    signal imm_selected : std_logic_vector(31 downto 0);

    -- Control outputs
    signal ctrl_reg_write   : std_logic;
    signal ctrl_alu_a_src   : std_logic;
    signal ctrl_alu_b_src   : std_logic;
    signal ctrl_alu_ctrl    : std_logic_vector(3 downto 0);
    signal ctrl_imm_sel     : std_logic_vector(2 downto 0);
    signal ctrl_mem_write   : std_logic;
    signal ctrl_mem_width   : std_logic_vector(1 downto 0);
    signal ctrl_load_en     : std_logic;
    signal ctrl_load_signed : std_logic;
    signal ctrl_branch      : std_logic;
    signal ctrl_jump        : std_logic;
    signal ctrl_jalr        : std_logic;
    signal ctrl_wb_src      : std_logic_vector(1 downto 0);

    -- ALU wiring
    signal alu_a          : std_logic_vector(31 downto 0);
    signal alu_b          : std_logic_vector(31 downto 0);
    signal alu_result     : std_logic_vector(31 downto 0);
    signal alu_zero       : std_logic;
    signal alu_lt_signed  : std_logic;
    signal alu_lt_unsigned: std_logic;

    -- Memory interface wiring
    signal mem_data_addr       : std_logic_vector(31 downto 0);
    signal mem_data_write      : std_logic;
    signal mem_data_width      : std_logic_vector(1 downto 0);
    signal mem_data_write_data : std_logic_vector(31 downto 0);
    signal load_data           : std_logic_vector(31 downto 0);

    -- Instruction fields used by the top-level next-PC logic
    signal funct3 : std_logic_vector(2 downto 0);
    signal eq     : std_logic;
begin
    -- Field extraction for register-file addresses and branch decode
    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);
    rd_addr  <= instr_data(11 downto 7);
    funct3   <= instr_data(14 downto 12);

    -- PC + 4 and control-flow targets
    pc_plus4      <= std_logic_vector(unsigned(pc) + 4);
    branch_target <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
    jal_target    <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
    jalr_target   <= alu_result(31 downto 1) & '0';

    -- Branch taken decision: BEQ/BNE use register equality; signed/unsigned
    -- comparisons come from the ALU flags, which compare rs1 and rs2.
    eq <= '1' when rs1_data = rs2_data else '0';
    branch_taken <= '1' when ctrl_branch = '1' and (
            (funct3 = "000" and eq = '1') or
            (funct3 = "001" and eq = '0') or
            (funct3 = "100" and alu_lt_signed = '1') or
            (funct3 = "101" and alu_lt_signed = '0') or
            (funct3 = "110" and alu_lt_unsigned = '1') or
            (funct3 = "111" and alu_lt_unsigned = '0')
        ) else '0';

    -- Next-PC priority: JAL/JALR target, then taken branch, then pc + 4
    next_pc <= jalr_target when ctrl_jalr = '1' else
               jal_target  when ctrl_jump = '1' else
               branch_target when branch_taken = '1' else
               pc_plus4;

    -- Immediate selection for the ALU B operand
    with ctrl_imm_sel select
        imm_selected <= imm_i when "000",
                        imm_s when "001",
                        imm_b when "010",
                        imm_u when "011",
                        imm_j when "100",
                        (others => '0') when others;

    -- ALU operand selection
    alu_a <= pc when ctrl_alu_a_src = '1' else rs1_data;
    alu_b <= imm_selected when ctrl_alu_b_src = '1' else rs2_data;

    -- Writeback selection
    with ctrl_wb_src select
        wb_data <= alu_result when "00",
                   load_data  when "01",
                   pc_plus4   when "10",
                   (others => '0') when others;

    -- External port wiring
    instr_addr      <= pc;
    data_addr       <= mem_data_addr;
    data_width      <= mem_data_width;
    data_write_data <= mem_data_write_data;
    data_write      <= '0' when rst = '1' else mem_data_write;

    -- Component instances
    u_pc_reg : entity work.pc_reg
        port map (
            clk     => clk,
            rst     => rst,
            next_pc => next_pc,
            pc      => pc
        );

    u_regfile : entity work.regfile
        port map (
            clk        => clk,
            rst        => rst,
            rs1_addr   => rs1_addr,
            rs2_addr   => rs2_addr,
            rd_addr    => rd_addr,
            write_data => wb_data,
            write_en   => ctrl_reg_write,
            rs1_data   => rs1_data,
            rs2_data   => rs2_data
        );

    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_alu : entity work.alu
        port map (
            a           => alu_a,
            b           => alu_b,
            alu_ctrl    => ctrl_alu_ctrl,
            result      => alu_result,
            zero        => alu_zero,
            lt_signed   => alu_lt_signed,
            lt_unsigned => alu_lt_unsigned
        );

    u_control : entity work.control
        port map (
            instr        => instr_data,
            reg_write    => ctrl_reg_write,
            alu_a_src    => ctrl_alu_a_src,
            alu_b_src    => ctrl_alu_b_src,
            alu_ctrl     => ctrl_alu_ctrl,
            imm_sel      => ctrl_imm_sel,
            mem_write    => ctrl_mem_write,
            mem_width    => ctrl_mem_width,
            load_en      => ctrl_load_en,
            load_signed  => ctrl_load_signed,
            branch       => ctrl_branch,
            jump         => ctrl_jump,
            jalr         => ctrl_jalr,
            wb_src       => ctrl_wb_src
        );

    u_mem_if : entity work.mem_if
        port map (
            alu_result      => alu_result,
            rs2_data        => rs2_data,
            mem_write       => ctrl_mem_write,
            mem_width       => ctrl_mem_width,
            load_en         => ctrl_load_en,
            load_signed     => ctrl_load_signed,
            data_read_data  => data_read_data,
            data_addr       => mem_data_addr,
            data_write      => mem_data_write,
            data_width      => mem_data_width,
            data_write_data => mem_data_write_data,
            load_data       => load_data
        );

end architecture structural;
