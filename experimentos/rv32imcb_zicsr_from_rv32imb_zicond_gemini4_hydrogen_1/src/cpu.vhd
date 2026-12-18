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
    -- Program Counter and target calculation signals
    signal pc_reg           : std_logic_vector(31 downto 0) := (others => '0');
    signal next_pc          : std_logic_vector(31 downto 0);
    signal seq_pc           : std_logic_vector(31 downto 0);
    signal pc_plus_imm_b    : std_logic_vector(31 downto 0);
    signal pc_plus_imm_j    : std_logic_vector(31 downto 0);

    -- Compressed instruction decoder signals
    signal instr_32         : std_logic_vector(31 downto 0);
    signal is_compressed    : std_logic;
    signal c_illegal        : std_logic;

    -- Immediate generator outputs
    signal imm_i            : std_logic_vector(31 downto 0);
    signal imm_s            : std_logic_vector(31 downto 0);
    signal imm_b            : std_logic_vector(31 downto 0);
    signal imm_u            : std_logic_vector(31 downto 0);
    signal imm_j            : std_logic_vector(31 downto 0);

    -- Register file signals
    signal rs1_data         : std_logic_vector(31 downto 0);
    signal rs2_data         : std_logic_vector(31 downto 0);
    signal rd_data          : std_logic_vector(31 downto 0);
    signal gated_reg_write  : std_logic;

    -- Control unit signals
    signal alu_op           : std_logic_vector(5 downto 0);
    signal alu_src_a        : std_logic;
    signal alu_src_b        : std_logic_vector(1 downto 0);
    signal ctrl_reg_write   : std_logic;
    signal wb_sel           : std_logic_vector(1 downto 0);
    signal ctrl_data_write  : std_logic;
    signal ctrl_data_width  : std_logic_vector(1 downto 0);
    signal load_unsigned    : std_logic;
    signal branch_op        : std_logic_vector(2 downto 0);
    signal is_branch        : std_logic;
    signal is_jal           : std_logic;
    signal is_jalr          : std_logic;
    signal is_load          : std_logic;
    signal ctrl_is_csr      : std_logic;
    signal csr_op           : std_logic_vector(2 downto 0);
    signal is_ecall         : std_logic;
    signal is_ebreak        : std_logic;
    signal ctrl_is_mret     : std_logic;
    signal ctrl_is_illegal  : std_logic;

    -- ALU signals
    signal alu_a            : std_logic_vector(31 downto 0);
    signal alu_b            : std_logic_vector(31 downto 0);
    signal alu_result       : std_logic_vector(31 downto 0);

    -- Branch and LSU signals
    signal branch_taken     : std_logic;
    signal load_data        : std_logic_vector(31 downto 0);

    -- CSR unit and trap signals
    signal csr_valid        : std_logic;
    signal mret_valid       : std_logic;
    signal instret_inc      : std_logic;
    signal csr_rdata        : std_logic_vector(31 downto 0);
    signal csr_illegal      : std_logic;
    signal mtvec_out        : std_logic_vector(31 downto 0);
    signal mepc_out         : std_logic_vector(31 downto 0);

    signal addr_misaligned  : std_logic;
    signal illegal_trap     : std_logic;
    signal load_misaligned  : std_logic;
    signal store_misaligned : std_logic;
    signal ebreak_trap      : std_logic;
    signal ecall_trap       : std_logic;
    signal trap_enter       : std_logic;
    signal trap_cause       : std_logic_vector(31 downto 0);
    signal trap_val         : std_logic_vector(31 downto 0);
begin
    -- Program Counter register (IALIGN = 16) with asynchronous active-high reset
    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process;

    -- Front-end 16-bit RV32C (Zca) decompression
    u_c_decoder : entity work.c_decoder
        port map(
            instr_raw     => instr_data,
            instr_32      => instr_32,
            is_compressed => is_compressed,
            c_illegal     => c_illegal
        );

    -- Immediate extraction from canonical 32-bit instruction
    u_imm_gen : entity work.imm_gen
        port map(
            instr => instr_32,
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
            rs1_addr  => instr_32(19 downto 15),
            rs2_addr  => instr_32(24 downto 20),
            rd_addr   => instr_32(11 downto 7),
            rd_data   => rd_data,
            reg_write => gated_reg_write,
            rs1_data  => rs1_data,
            rs2_data  => rs2_data
        );

    -- Full 32-bit instruction decoder and control unit
    u_control_unit : entity work.control_unit
        port map(
            instr         => instr_32,
            alu_op        => alu_op,
            alu_src_a     => alu_src_a,
            alu_src_b     => alu_src_b,
            reg_write     => ctrl_reg_write,
            wb_sel        => wb_sel,
            data_write    => ctrl_data_write,
            data_width    => ctrl_data_width,
            load_unsigned => load_unsigned,
            branch_op     => branch_op,
            is_branch     => is_branch,
            is_jal        => is_jal,
            is_jalr       => is_jalr,
            is_load       => is_load,
            is_csr        => ctrl_is_csr,
            csr_op        => csr_op,
            is_ecall      => is_ecall,
            is_ebreak     => is_ebreak,
            is_mret       => ctrl_is_mret,
            is_illegal    => ctrl_is_illegal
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

    -- Gate CSR and MRET qualifiers against front-end compressed illegal flag
    csr_valid   <= ctrl_is_csr and (not c_illegal);
    mret_valid  <= ctrl_is_mret and (not c_illegal);
    instret_inc <= '1' when (rst = '0' and trap_enter = '0') else '0';

    -- Control and Status Register unit (minimal M-mode)
    u_csr_unit : entity work.csr_unit
        port map(
            clk         => clk,
            rst         => rst,
            csr_addr    => instr_32(31 downto 20),
            csr_op      => csr_op,
            is_csr      => csr_valid,
            rs1_addr    => instr_32(19 downto 15),
            rs1_data    => rs1_data,
            trap_enter  => trap_enter,
            trap_cause  => trap_cause,
            trap_pc     => pc_reg,
            trap_val    => trap_val,
            is_mret     => mret_valid,
            instret_inc => instret_inc,
            csr_rdata   => csr_rdata,
            csr_illegal => csr_illegal,
            mtvec_out   => mtvec_out,
            mepc_out    => mepc_out
        );

    -- Synchronous trap detection
    addr_misaligned  <= '1' when (ctrl_data_width = "01" and alu_result(0) = '1') or
                                 (ctrl_data_width = "10" and alu_result(1 downto 0) /= "00")
                        else '0';
    illegal_trap     <= c_illegal or ctrl_is_illegal or csr_illegal;
    load_misaligned  <= (not illegal_trap) and is_load and addr_misaligned;
    store_misaligned <= (not illegal_trap) and ctrl_data_write and addr_misaligned;
    ebreak_trap      <= (not illegal_trap) and is_ebreak;
    ecall_trap       <= (not illegal_trap) and is_ecall;
    trap_enter       <= illegal_trap or load_misaligned or store_misaligned or ebreak_trap or ecall_trap;

    trap_cause <= x"00000002" when illegal_trap = '1' else
                  x"00000003" when ebreak_trap = '1' else
                  x"00000004" when load_misaligned = '1' else
                  x"00000006" when store_misaligned = '1' else
                  x"0000000B" when ecall_trap = '1' else
                  (others => '0');

    trap_val <= instr_data when illegal_trap = '1' else
                pc_reg     when ebreak_trap = '1' else
                alu_result when (load_misaligned = '1' or store_misaligned = '1') else
                (others => '0');

    -- Side-effect suppression on reset or synchronous trap
    gated_reg_write <= ctrl_reg_write when (rst = '0' and trap_enter = '0') else '0';

    -- Sequential/link PC and branch/jump target calculations
    seq_pc <= std_logic_vector(unsigned(pc_reg) + to_unsigned(2, 32)) when is_compressed = '1' else
              std_logic_vector(unsigned(pc_reg) + to_unsigned(4, 32));
    pc_plus_imm_b <= std_logic_vector(unsigned(pc_reg) + unsigned(imm_b));
    pc_plus_imm_j <= std_logic_vector(unsigned(pc_reg) + unsigned(imm_j));

    -- Next-PC priority multiplexer: Trap -> MRET -> JAL/JALR -> Taken Branch -> Sequential
    next_pc <= mtvec_out                     when trap_enter = '1' else
               mepc_out                      when mret_valid = '1' else
               pc_plus_imm_j                 when is_jal = '1' else
               alu_result(31 downto 1) & '0' when is_jalr = '1' else
               pc_plus_imm_b                 when branch_taken = '1' else
               seq_pc;

    -- Register writeback multiplexer
    with wb_sel select
        rd_data <= alu_result when "00",
                   load_data  when "01",
                   seq_pc     when "10",
                   csr_rdata  when others;

    -- External bus outputs
    instr_addr      <= pc_reg;
    data_addr       <= alu_result;
    data_write      <= ctrl_data_write when (rst = '0' and trap_enter = '0') else '0';
    data_width      <= ctrl_data_width;
    data_write_data <= rs2_data;
end rtl;
