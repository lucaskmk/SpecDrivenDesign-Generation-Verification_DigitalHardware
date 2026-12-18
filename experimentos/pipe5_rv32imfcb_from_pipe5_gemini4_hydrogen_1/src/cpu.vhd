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
    -- IF stage signals
    signal pc_reg           : std_logic_vector(31 downto 0) := (others => '0');
    signal next_pc          : std_logic_vector(31 downto 0);
    signal if_instr_32      : std_logic_vector(31 downto 0);
    signal if_is_compressed : std_logic;
    signal if_illegal_c     : std_logic;
    signal if_pc_next_seq   : std_logic_vector(31 downto 0);

    -- IF/ID pipeline registers
    signal if_id_pc            : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_pc_next_seq   : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_instr         : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_instr_raw     : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_is_compressed : std_logic := '0';
    signal if_id_illegal_c     : std_logic := '0';
    signal if_id_valid         : std_logic := '0';

    -- ID stage decoded fields and control signals
    signal id_rs1_addr        : std_logic_vector(4 downto 0);
    signal id_rs2_addr        : std_logic_vector(4 downto 0);
    signal id_rd_addr         : std_logic_vector(4 downto 0);
    signal id_fs1_addr        : std_logic_vector(4 downto 0);
    signal id_fs2_addr        : std_logic_vector(4 downto 0);
    signal id_fs3_addr        : std_logic_vector(4 downto 0);
    signal id_imm_i           : std_logic_vector(31 downto 0);
    signal id_imm_s           : std_logic_vector(31 downto 0);
    signal id_imm_b           : std_logic_vector(31 downto 0);
    signal id_imm_u           : std_logic_vector(31 downto 0);
    signal id_imm_j           : std_logic_vector(31 downto 0);
    signal rf_rs1_data        : std_logic_vector(31 downto 0);
    signal rf_rs2_data        : std_logic_vector(31 downto 0);
    signal id_rs1_data        : std_logic_vector(31 downto 0);
    signal id_rs2_data        : std_logic_vector(31 downto 0);
    signal fp_rf_fs1_data     : std_logic_vector(31 downto 0);
    signal fp_rf_fs2_data     : std_logic_vector(31 downto 0);
    signal fp_rf_fs3_data     : std_logic_vector(31 downto 0);
    signal id_fs1_data        : std_logic_vector(31 downto 0);
    signal id_fs2_data        : std_logic_vector(31 downto 0);
    signal id_fs3_data        : std_logic_vector(31 downto 0);
    signal ctrl_alu_op        : std_logic_vector(5 downto 0);
    signal ctrl_alu_src_a     : std_logic;
    signal ctrl_alu_src_b     : std_logic_vector(1 downto 0);
    signal ctrl_reg_write     : std_logic;
    signal ctrl_wb_sel        : std_logic_vector(1 downto 0);
    signal ctrl_data_write    : std_logic;
    signal ctrl_data_width    : std_logic_vector(1 downto 0);
    signal ctrl_load_unsig    : std_logic;
    signal ctrl_branch_op     : std_logic_vector(2 downto 0);
    signal ctrl_is_branch     : std_logic;
    signal ctrl_is_jal        : std_logic;
    signal ctrl_is_jalr       : std_logic;
    signal ctrl_fp_reg_write  : std_logic;
    signal ctrl_is_fp         : std_logic;
    signal ctrl_fpu_unit_sel  : std_logic_vector(1 downto 0);
    signal ctrl_fpu_op        : std_logic_vector(3 downto 0);
    signal ctrl_fp_uses_rm    : std_logic;
    signal ctrl_fp_sets_flags : std_logic;
    signal ctrl_uses_rs1      : std_logic;
    signal ctrl_uses_rs2      : std_logic;
    signal ctrl_uses_fs1      : std_logic;
    signal ctrl_uses_fs2      : std_logic;
    signal ctrl_uses_fs3      : std_logic;
    signal ctrl_is_csr        : std_logic;
    signal ctrl_csr_op        : std_logic_vector(2 downto 0);
    signal ctrl_is_ecall      : std_logic;
    signal ctrl_is_ebreak     : std_logic;
    signal ctrl_is_mret       : std_logic;
    signal ctrl_is_illegal    : std_logic;
    signal id_reg_write       : std_logic;
    signal id_fp_reg_write    : std_logic;
    signal id_mem_read        : std_logic;
    signal id_fp_mem_read     : std_logic;
    signal id_mem_write       : std_logic;
    signal id_is_branch       : std_logic;
    signal id_is_jal          : std_logic;
    signal id_is_jalr         : std_logic;
    signal id_is_div          : std_logic;
    signal id_is_fp           : std_logic;
    signal id_fp_uses_rm      : std_logic;
    signal id_fp_sets_flags   : std_logic;
    signal id_uses_rs1        : std_logic;
    signal id_uses_rs2        : std_logic;
    signal id_uses_fs1        : std_logic;
    signal id_uses_fs2        : std_logic;
    signal id_uses_fs3        : std_logic;
    signal id_is_csr          : std_logic;
    signal id_is_ecall        : std_logic;
    signal id_is_ebreak       : std_logic;
    signal id_is_mret         : std_logic;
    signal id_is_illegal      : std_logic;
    signal id_is_csr_or_mret  : std_logic;

    -- ID/EX pipeline registers
    signal id_ex_pc            : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_pc_next_seq   : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_instr         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_instr_raw     : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_is_compressed : std_logic := '0';
    signal id_ex_illegal_c     : std_logic := '0';
    signal id_ex_rs1_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_rs2_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_fs1_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_fs2_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_fs3_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_rs1_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_rs2_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_fs1_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_fs2_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_fs3_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_rd_addr       : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_imm_i         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_imm_s         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_imm_b         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_imm_u         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_imm_j         : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_alu_op        : std_logic_vector(5 downto 0) := (others => '0');
    signal id_ex_alu_src_a     : std_logic := '0';
    signal id_ex_alu_src_b     : std_logic_vector(1 downto 0) := (others => '0');
    signal id_ex_reg_write     : std_logic := '0';
    signal id_ex_wb_sel        : std_logic_vector(1 downto 0) := (others => '0');
    signal id_ex_mem_read      : std_logic := '0';
    signal id_ex_fp_mem_read   : std_logic := '0';
    signal id_ex_mem_write     : std_logic := '0';
    signal id_ex_data_width    : std_logic_vector(1 downto 0) := (others => '0');
    signal id_ex_load_unsigned : std_logic := '0';
    signal id_ex_branch_op     : std_logic_vector(2 downto 0) := (others => '0');
    signal id_ex_is_branch     : std_logic := '0';
    signal id_ex_is_jal        : std_logic := '0';
    signal id_ex_is_jalr       : std_logic := '0';
    signal id_ex_is_div        : std_logic := '0';
    signal id_ex_fp_reg_write  : std_logic := '0';
    signal id_ex_is_fp         : std_logic := '0';
    signal id_ex_fpu_unit_sel  : std_logic_vector(1 downto 0) := (others => '0');
    signal id_ex_fpu_op        : std_logic_vector(3 downto 0) := (others => '0');
    signal id_ex_fp_uses_rm    : std_logic := '0';
    signal id_ex_fp_sets_flags : std_logic := '0';
    signal id_ex_uses_rs1      : std_logic := '0';
    signal id_ex_is_csr        : std_logic := '0';
    signal id_ex_csr_op        : std_logic_vector(2 downto 0) := (others => '0');
    signal id_ex_is_ecall      : std_logic := '0';
    signal id_ex_is_ebreak     : std_logic := '0';
    signal id_ex_is_mret       : std_logic := '0';
    signal id_ex_is_illegal    : std_logic := '0';
    signal id_ex_valid         : std_logic := '0';

    -- EX stage signals
    signal fwd_a                   : std_logic_vector(1 downto 0);
    signal fwd_b                   : std_logic_vector(1 downto 0);
    signal wb_bypass_a             : std_logic;
    signal wb_bypass_b             : std_logic;
    signal fp_fwd_a                : std_logic_vector(1 downto 0);
    signal fp_fwd_b                : std_logic_vector(1 downto 0);
    signal fp_fwd_c                : std_logic_vector(1 downto 0);
    signal fp_wb_bypass_a          : std_logic;
    signal fp_wb_bypass_b          : std_logic;
    signal fp_wb_bypass_c          : std_logic;
    signal fwd_rs1                 : std_logic_vector(31 downto 0);
    signal fwd_rs2                 : std_logic_vector(31 downto 0);
    signal fp_fwd_fs1              : std_logic_vector(31 downto 0);
    signal fp_fwd_fs2              : std_logic_vector(31 downto 0);
    signal fp_fwd_fs3              : std_logic_vector(31 downto 0);
    signal alu_a                   : std_logic_vector(31 downto 0);
    signal alu_b                   : std_logic_vector(31 downto 0);
    signal alu_result              : std_logic_vector(31 downto 0);
    signal div_start               : std_logic;
    signal div_op_sel              : std_logic_vector(1 downto 0);
    signal div_result              : std_logic_vector(31 downto 0);
    signal div_unit_busy           : std_logic;
    signal div_unit_done           : std_logic;
    signal div_stall               : std_logic;
    signal instr_rm                : std_logic_vector(2 downto 0);
    signal effective_rm            : std_logic_vector(2 downto 0);
    signal rm_illegal              : std_logic;
    signal fpu_fma_result          : std_logic_vector(31 downto 0);
    signal fpu_fma_fflags          : std_logic_vector(4 downto 0);
    signal fpu_div_start           : std_logic;
    signal fpu_div_result          : std_logic_vector(31 downto 0);
    signal fpu_div_fflags          : std_logic_vector(4 downto 0);
    signal fpu_div_busy            : std_logic;
    signal fpu_div_done            : std_logic;
    signal fpu_stall               : std_logic;
    signal fpu_conv_cmp_op         : std_logic_vector(3 downto 0);
    signal fpu_conv_a              : std_logic_vector(31 downto 0);
    signal fpu_conv_result         : std_logic_vector(31 downto 0);
    signal fpu_conv_fflags         : std_logic_vector(4 downto 0);
    signal fpu_result              : std_logic_vector(31 downto 0);
    signal fpu_fflags              : std_logic_vector(4 downto 0);
    signal ex_csr_addr             : std_logic_vector(11 downto 0);
    signal ex_csr_wdata            : std_logic_vector(31 downto 0);
    signal ex_csr_we_req           : std_logic;
    signal ex_csr_commit           : std_logic;
    signal ex_fp_commit            : std_logic;
    signal ex_fp_dirty             : std_logic;
    signal ex_mret_exec            : std_logic;
    signal ex_instret_inc          : std_logic;
    signal csr_rdata               : std_logic_vector(31 downto 0);
    signal csr_illegal             : std_logic;
    signal csr_frm_out             : std_logic_vector(2 downto 0);
    signal csr_fs_off_out          : std_logic;
    signal csr_mtvec_out           : std_logic_vector(31 downto 0);
    signal csr_mepc_out            : std_logic_vector(31 downto 0);
    signal fp_disabled_trap        : std_logic;
    signal load_misaligned         : std_logic;
    signal store_misaligned        : std_logic;
    signal illegal_ex              : std_logic;
    signal ex_trap                 : std_logic;
    signal trap_cause_sig          : std_logic_vector(31 downto 0);
    signal trap_val_sig            : std_logic_vector(31 downto 0);
    signal ex_busy                 : std_logic;
    signal ex_result               : std_logic_vector(31 downto 0);
    signal ex_store_data           : std_logic_vector(31 downto 0);
    signal ex_branch_enable        : std_logic;
    signal branch_taken            : std_logic;
    signal ex_redirect             : std_logic;
    signal jalr_sum                : std_logic_vector(31 downto 0);
    signal pc_plus_imm_b           : std_logic_vector(31 downto 0);
    signal pc_plus_imm_j           : std_logic_vector(31 downto 0);
    signal ex_target_pc            : std_logic_vector(31 downto 0);
    signal ex_mem_read_hazard      : std_logic;
    signal ex_fp_mem_read_hazard   : std_logic;
    signal ex_reg_write_eff        : std_logic;
    signal ex_fp_reg_write_eff     : std_logic;
    signal ex_mem_read_eff         : std_logic;
    signal ex_fp_mem_read_eff      : std_logic;
    signal ex_mem_write_eff        : std_logic;

    -- Hazard control signals
    signal pc_en        : std_logic;
    signal if_id_en     : std_logic;
    signal if_id_flush  : std_logic;
    signal id_ex_en     : std_logic;
    signal id_ex_flush  : std_logic;
    signal ex_mem_flush : std_logic;

    -- EX/MEM pipeline registers
    signal ex_mem_alu_result    : std_logic_vector(31 downto 0) := (others => '0');
    signal ex_mem_write_data    : std_logic_vector(31 downto 0) := (others => '0');
    signal ex_mem_rd_addr       : std_logic_vector(4 downto 0) := (others => '0');
    signal ex_mem_reg_write     : std_logic := '0';
    signal ex_mem_fp_reg_write  : std_logic := '0';
    signal ex_mem_wb_sel        : std_logic_vector(1 downto 0) := (others => '0');
    signal ex_mem_mem_read      : std_logic := '0';
    signal ex_mem_fp_mem_read   : std_logic := '0';
    signal ex_mem_mem_write     : std_logic := '0';
    signal ex_mem_data_width    : std_logic_vector(1 downto 0) := (others => '0');
    signal ex_mem_load_unsigned : std_logic := '0';
    signal ex_mem_valid         : std_logic := '0';

    -- MEM stage signals
    signal ex_mem_reg_write_eff    : std_logic;
    signal ex_mem_mem_read_eff     : std_logic;
    signal ex_mem_fp_reg_write_eff : std_logic;
    signal ex_mem_fp_mem_read_eff  : std_logic;
    signal lsu_load_data           : std_logic_vector(31 downto 0);
    signal mem_wb_next_data        : std_logic_vector(31 downto 0);

    -- MEM/WB pipeline registers
    signal mem_wb_wb_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal mem_wb_rd_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal mem_wb_reg_write    : std_logic := '0';
    signal mem_wb_fp_reg_write : std_logic := '0';
    signal mem_wb_valid        : std_logic := '0';

    -- WB stage signals
    signal wb_reg_write    : std_logic;
    signal wb_fp_reg_write : std_logic;
begin
    -- IF stage: Program Counter, RV32C decompression, and next-PC selection
    instr_addr <= pc_reg;

    u_rvc_decompressor : entity work.rvc_decompressor
        port map(
            instr_raw     => instr_data,
            instr_32      => if_instr_32,
            is_compressed => if_is_compressed,
            illegal_c     => if_illegal_c
        );

    if_pc_next_seq <= std_logic_vector(unsigned(pc_reg) + to_unsigned(2, 32)) when if_is_compressed = '1' else
                      std_logic_vector(unsigned(pc_reg) + to_unsigned(4, 32));

    next_pc <= csr_mtvec_out when ex_trap = '1' else
               ex_target_pc  when ex_redirect = '1' else
               if_pc_next_seq;

    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            if pc_en = '1' then
                pc_reg <= next_pc;
            end if;
        end if;
    end process;

    -- IF/ID pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            if_id_pc            <= (others => '0');
            if_id_pc_next_seq   <= (others => '0');
            if_id_instr         <= (others => '0');
            if_id_instr_raw     <= (others => '0');
            if_id_is_compressed <= '0';
            if_id_illegal_c     <= '0';
            if_id_valid         <= '0';
        elsif rising_edge(clk) then
            if if_id_en = '1' then
                if if_id_flush = '1' then
                    if_id_pc            <= (others => '0');
                    if_id_pc_next_seq   <= (others => '0');
                    if_id_instr         <= (others => '0');
                    if_id_instr_raw     <= (others => '0');
                    if_id_is_compressed <= '0';
                    if_id_illegal_c     <= '0';
                    if_id_valid         <= '0';
                else
                    if_id_pc            <= pc_reg;
                    if_id_pc_next_seq   <= if_pc_next_seq;
                    if_id_instr         <= if_instr_32;
                    if_id_instr_raw     <= instr_data;
                    if_id_is_compressed <= if_is_compressed;
                    if_id_illegal_c     <= if_illegal_c;
                    if_id_valid         <= '1';
                end if;
            end if;
        end if;
    end process;

    -- ID stage: Decode, immediate extraction, GPR/FPR reads, and WB-to-ID bypass
    id_rs1_addr <= if_id_instr(19 downto 15);
    id_rs2_addr <= if_id_instr(24 downto 20);
    id_rd_addr  <= if_id_instr(11 downto 7);
    id_fs1_addr <= if_id_instr(19 downto 15);
    id_fs2_addr <= if_id_instr(24 downto 20);
    id_fs3_addr <= if_id_instr(31 downto 27);

    u_imm_gen : entity work.imm_gen
        port map(
            instr => if_id_instr,
            imm_i => id_imm_i,
            imm_s => id_imm_s,
            imm_b => id_imm_b,
            imm_u => id_imm_u,
            imm_j => id_imm_j
        );

    u_control_unit : entity work.control_unit
        port map(
            instr         => if_id_instr,
            alu_op        => ctrl_alu_op,
            alu_src_a     => ctrl_alu_src_a,
            alu_src_b     => ctrl_alu_src_b,
            reg_write     => ctrl_reg_write,
            wb_sel        => ctrl_wb_sel,
            data_write    => ctrl_data_write,
            data_width    => ctrl_data_width,
            load_unsigned => ctrl_load_unsig,
            branch_op     => ctrl_branch_op,
            is_branch     => ctrl_is_branch,
            is_jal        => ctrl_is_jal,
            is_jalr       => ctrl_is_jalr,
            fp_reg_write  => ctrl_fp_reg_write,
            is_fp         => ctrl_is_fp,
            fpu_unit_sel  => ctrl_fpu_unit_sel,
            fpu_op        => ctrl_fpu_op,
            fp_uses_rm    => ctrl_fp_uses_rm,
            fp_sets_flags => ctrl_fp_sets_flags,
            uses_rs1      => ctrl_uses_rs1,
            uses_rs2      => ctrl_uses_rs2,
            uses_fs1      => ctrl_uses_fs1,
            uses_fs2      => ctrl_uses_fs2,
            uses_fs3      => ctrl_uses_fs3,
            is_csr        => ctrl_is_csr,
            csr_op        => ctrl_csr_op,
            is_ecall      => ctrl_is_ecall,
            is_ebreak     => ctrl_is_ebreak,
            is_mret       => ctrl_is_mret,
            is_illegal    => ctrl_is_illegal
        );

    wb_reg_write    <= mem_wb_reg_write and mem_wb_valid;
    wb_fp_reg_write <= mem_wb_fp_reg_write and mem_wb_valid;

    u_reg_file : entity work.reg_file
        port map(
            clk       => clk,
            rst       => rst,
            rs1_addr  => id_rs1_addr,
            rs2_addr  => id_rs2_addr,
            rd_addr   => mem_wb_rd_addr,
            rd_data   => mem_wb_wb_data,
            reg_write => wb_reg_write,
            rs1_data  => rf_rs1_data,
            rs2_data  => rf_rs2_data
        );

    u_fp_reg_file : entity work.fp_reg_file
        port map(
            clk          => clk,
            rst          => rst,
            fs1_addr     => id_fs1_addr,
            fs2_addr     => id_fs2_addr,
            fs3_addr     => id_fs3_addr,
            fd_addr      => mem_wb_rd_addr,
            fd_data      => mem_wb_wb_data,
            fp_reg_write => wb_fp_reg_write,
            fs1_data     => fp_rf_fs1_data,
            fs2_data     => fp_rf_fs2_data,
            fs3_data     => fp_rf_fs3_data
        );

    id_rs1_data <= mem_wb_wb_data when wb_bypass_a = '1' else rf_rs1_data;
    id_rs2_data <= mem_wb_wb_data when wb_bypass_b = '1' else rf_rs2_data;

    id_fs1_data <= mem_wb_wb_data when fp_wb_bypass_a = '1' else fp_rf_fs1_data;
    id_fs2_data <= mem_wb_wb_data when fp_wb_bypass_b = '1' else fp_rf_fs2_data;
    id_fs3_data <= mem_wb_wb_data when fp_wb_bypass_c = '1' else fp_rf_fs3_data;

    id_reg_write     <= ctrl_reg_write and if_id_valid;
    id_fp_reg_write  <= ctrl_fp_reg_write and if_id_valid;
    id_mem_read      <= '1' when (if_id_valid = '1' and ctrl_wb_sel = "01" and ctrl_reg_write = '1') else '0';
    id_fp_mem_read   <= '1' when (if_id_valid = '1' and ctrl_wb_sel = "01" and ctrl_fp_reg_write = '1') else '0';
    id_mem_write     <= ctrl_data_write and if_id_valid;
    id_is_branch     <= ctrl_is_branch and if_id_valid;
    id_is_jal        <= ctrl_is_jal and if_id_valid;
    id_is_jalr       <= ctrl_is_jalr and if_id_valid;
    id_is_div        <= '1' when (if_id_valid = '1' and (ctrl_alu_op = "001111" or ctrl_alu_op = "010000" or ctrl_alu_op = "010001" or ctrl_alu_op = "010010")) else '0';
    id_is_fp         <= ctrl_is_fp and if_id_valid;
    id_fp_uses_rm    <= ctrl_fp_uses_rm and if_id_valid;
    id_fp_sets_flags <= ctrl_fp_sets_flags and if_id_valid;
    id_uses_rs1      <= ctrl_uses_rs1 and if_id_valid;
    id_uses_rs2      <= ctrl_uses_rs2 and if_id_valid;
    id_uses_fs1      <= ctrl_uses_fs1 and if_id_valid;
    id_uses_fs2      <= ctrl_uses_fs2 and if_id_valid;
    id_uses_fs3      <= ctrl_uses_fs3 and if_id_valid;
    id_is_csr        <= ctrl_is_csr and if_id_valid;
    id_is_ecall      <= ctrl_is_ecall and if_id_valid;
    id_is_ebreak     <= ctrl_is_ebreak and if_id_valid;
    id_is_mret       <= ctrl_is_mret and if_id_valid;
    id_is_illegal    <= ctrl_is_illegal and if_id_valid;
    id_is_csr_or_mret <= id_is_csr or id_is_mret;

    -- ID/EX pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            id_ex_pc            <= (others => '0');
            id_ex_pc_next_seq   <= (others => '0');
            id_ex_instr         <= (others => '0');
            id_ex_instr_raw     <= (others => '0');
            id_ex_is_compressed <= '0';
            id_ex_illegal_c     <= '0';
            id_ex_rs1_data      <= (others => '0');
            id_ex_rs2_data      <= (others => '0');
            id_ex_fs1_data      <= (others => '0');
            id_ex_fs2_data      <= (others => '0');
            id_ex_fs3_data      <= (others => '0');
            id_ex_rs1_addr      <= (others => '0');
            id_ex_rs2_addr      <= (others => '0');
            id_ex_fs1_addr      <= (others => '0');
            id_ex_fs2_addr      <= (others => '0');
            id_ex_fs3_addr      <= (others => '0');
            id_ex_rd_addr       <= (others => '0');
            id_ex_imm_i         <= (others => '0');
            id_ex_imm_s         <= (others => '0');
            id_ex_imm_b         <= (others => '0');
            id_ex_imm_u         <= (others => '0');
            id_ex_imm_j         <= (others => '0');
            id_ex_alu_op        <= (others => '0');
            id_ex_alu_src_a     <= '0';
            id_ex_alu_src_b     <= (others => '0');
            id_ex_reg_write     <= '0';
            id_ex_wb_sel        <= (others => '0');
            id_ex_mem_read      <= '0';
            id_ex_fp_mem_read   <= '0';
            id_ex_mem_write     <= '0';
            id_ex_data_width    <= (others => '0');
            id_ex_load_unsigned <= '0';
            id_ex_branch_op     <= (others => '0');
            id_ex_is_branch     <= '0';
            id_ex_is_jal        <= '0';
            id_ex_is_jalr       <= '0';
            id_ex_is_div        <= '0';
            id_ex_fp_reg_write  <= '0';
            id_ex_is_fp         <= '0';
            id_ex_fpu_unit_sel  <= (others => '0');
            id_ex_fpu_op        <= (others => '0');
            id_ex_fp_uses_rm    <= '0';
            id_ex_fp_sets_flags <= '0';
            id_ex_uses_rs1      <= '0';
            id_ex_is_csr        <= '0';
            id_ex_csr_op        <= (others => '0');
            id_ex_is_ecall      <= '0';
            id_ex_is_ebreak     <= '0';
            id_ex_is_mret       <= '0';
            id_ex_is_illegal    <= '0';
            id_ex_valid         <= '0';
        elsif rising_edge(clk) then
            if id_ex_en = '1' then
                if id_ex_flush = '1' then
                    id_ex_pc            <= (others => '0');
                    id_ex_pc_next_seq   <= (others => '0');
                    id_ex_instr         <= (others => '0');
                    id_ex_instr_raw     <= (others => '0');
                    id_ex_is_compressed <= '0';
                    id_ex_illegal_c     <= '0';
                    id_ex_rs1_data      <= (others => '0');
                    id_ex_rs2_data      <= (others => '0');
                    id_ex_fs1_data      <= (others => '0');
                    id_ex_fs2_data      <= (others => '0');
                    id_ex_fs3_data      <= (others => '0');
                    id_ex_rs1_addr      <= (others => '0');
                    id_ex_rs2_addr      <= (others => '0');
                    id_ex_fs1_addr      <= (others => '0');
                    id_ex_fs2_addr      <= (others => '0');
                    id_ex_fs3_addr      <= (others => '0');
                    id_ex_rd_addr       <= (others => '0');
                    id_ex_imm_i         <= (others => '0');
                    id_ex_imm_s         <= (others => '0');
                    id_ex_imm_b         <= (others => '0');
                    id_ex_imm_u         <= (others => '0');
                    id_ex_imm_j         <= (others => '0');
                    id_ex_alu_op        <= (others => '0');
                    id_ex_alu_src_a     <= '0';
                    id_ex_alu_src_b     <= (others => '0');
                    id_ex_reg_write     <= '0';
                    id_ex_wb_sel        <= (others => '0');
                    id_ex_mem_read      <= '0';
                    id_ex_fp_mem_read   <= '0';
                    id_ex_mem_write     <= '0';
                    id_ex_data_width    <= (others => '0');
                    id_ex_load_unsigned <= '0';
                    id_ex_branch_op     <= (others => '0');
                    id_ex_is_branch     <= '0';
                    id_ex_is_jal        <= '0';
                    id_ex_is_jalr       <= '0';
                    id_ex_is_div        <= '0';
                    id_ex_fp_reg_write  <= '0';
                    id_ex_is_fp         <= '0';
                    id_ex_fpu_unit_sel  <= (others => '0');
                    id_ex_fpu_op        <= (others => '0');
                    id_ex_fp_uses_rm    <= '0';
                    id_ex_fp_sets_flags <= '0';
                    id_ex_uses_rs1      <= '0';
                    id_ex_is_csr        <= '0';
                    id_ex_csr_op        <= (others => '0');
                    id_ex_is_ecall      <= '0';
                    id_ex_is_ebreak     <= '0';
                    id_ex_is_mret       <= '0';
                    id_ex_is_illegal    <= '0';
                    id_ex_valid         <= '0';
                else
                    id_ex_pc            <= if_id_pc;
                    id_ex_pc_next_seq   <= if_id_pc_next_seq;
                    id_ex_instr         <= if_id_instr;
                    id_ex_instr_raw     <= if_id_instr_raw;
                    id_ex_is_compressed <= if_id_is_compressed;
                    id_ex_illegal_c     <= if_id_illegal_c;
                    id_ex_rs1_data      <= id_rs1_data;
                    id_ex_rs2_data      <= id_rs2_data;
                    id_ex_fs1_data      <= id_fs1_data;
                    id_ex_fs2_data      <= id_fs2_data;
                    id_ex_fs3_data      <= id_fs3_data;
                    id_ex_rs1_addr      <= id_rs1_addr;
                    id_ex_rs2_addr      <= id_rs2_addr;
                    id_ex_fs1_addr      <= id_fs1_addr;
                    id_ex_fs2_addr      <= id_fs2_addr;
                    id_ex_fs3_addr      <= id_fs3_addr;
                    id_ex_rd_addr       <= id_rd_addr;
                    id_ex_imm_i         <= id_imm_i;
                    id_ex_imm_s         <= id_imm_s;
                    id_ex_imm_b         <= id_imm_b;
                    id_ex_imm_u         <= id_imm_u;
                    id_ex_imm_j         <= id_imm_j;
                    id_ex_alu_op        <= ctrl_alu_op;
                    id_ex_alu_src_a     <= ctrl_alu_src_a;
                    id_ex_alu_src_b     <= ctrl_alu_src_b;
                    id_ex_reg_write     <= id_reg_write;
                    id_ex_wb_sel        <= ctrl_wb_sel;
                    id_ex_mem_read      <= id_mem_read;
                    id_ex_fp_mem_read   <= id_fp_mem_read;
                    id_ex_mem_write     <= id_mem_write;
                    id_ex_data_width    <= ctrl_data_width;
                    id_ex_load_unsigned <= ctrl_load_unsig;
                    id_ex_branch_op     <= ctrl_branch_op;
                    id_ex_is_branch     <= id_is_branch;
                    id_ex_is_jal        <= id_is_jal;
                    id_ex_is_jalr       <= id_is_jalr;
                    id_ex_is_div        <= id_is_div;
                    id_ex_fp_reg_write  <= id_fp_reg_write;
                    id_ex_is_fp         <= id_is_fp;
                    id_ex_fpu_unit_sel  <= ctrl_fpu_unit_sel;
                    id_ex_fpu_op        <= ctrl_fpu_op;
                    id_ex_fp_uses_rm    <= id_fp_uses_rm;
                    id_ex_fp_sets_flags <= id_fp_sets_flags;
                    id_ex_uses_rs1      <= id_uses_rs1;
                    id_ex_is_csr        <= id_is_csr;
                    id_ex_csr_op        <= ctrl_csr_op;
                    id_ex_is_ecall      <= id_is_ecall;
                    id_ex_is_ebreak     <= id_is_ebreak;
                    id_ex_is_mret       <= id_is_mret;
                    id_ex_is_illegal    <= id_is_illegal;
                    id_ex_valid         <= if_id_valid;
                end if;
            end if;
        end if;
    end process;

    -- Forwarding and hazard control units
    ex_mem_reg_write_eff    <= ex_mem_reg_write and ex_mem_valid;
    ex_mem_mem_read_eff     <= ex_mem_mem_read and ex_mem_valid;
    ex_mem_fp_reg_write_eff <= ex_mem_fp_reg_write and ex_mem_valid;
    ex_mem_fp_mem_read_eff  <= ex_mem_fp_mem_read and ex_mem_valid;

    u_forwarding_unit : entity work.forwarding_unit
        port map(
            id_rs1_addr      => id_rs1_addr,
            id_rs2_addr      => id_rs2_addr,
            ex_rs1_addr      => id_ex_rs1_addr,
            ex_rs2_addr      => id_ex_rs2_addr,
            ex_mem_reg_write => ex_mem_reg_write_eff,
            ex_mem_mem_read  => ex_mem_mem_read_eff,
            ex_mem_rd_addr   => ex_mem_rd_addr,
            mem_wb_reg_write => wb_reg_write,
            mem_wb_rd_addr   => mem_wb_rd_addr,
            fwd_a            => fwd_a,
            fwd_b            => fwd_b,
            wb_bypass_a      => wb_bypass_a,
            wb_bypass_b      => wb_bypass_b
        );

    u_fp_forwarding_unit : entity work.fp_forwarding_unit
        port map(
            id_fs1_addr         => id_fs1_addr,
            id_fs2_addr         => id_fs2_addr,
            id_fs3_addr         => id_fs3_addr,
            ex_fs1_addr         => id_ex_fs1_addr,
            ex_fs2_addr         => id_ex_fs2_addr,
            ex_fs3_addr         => id_ex_fs3_addr,
            ex_mem_fp_reg_write => ex_mem_fp_reg_write_eff,
            ex_mem_fp_mem_read  => ex_mem_fp_mem_read_eff,
            ex_mem_fd_addr      => ex_mem_rd_addr,
            mem_wb_fp_reg_write => wb_fp_reg_write,
            mem_wb_fd_addr      => mem_wb_rd_addr,
            fp_fwd_a            => fp_fwd_a,
            fp_fwd_b            => fp_fwd_b,
            fp_fwd_c            => fp_fwd_c,
            fp_wb_bypass_a      => fp_wb_bypass_a,
            fp_wb_bypass_b      => fp_wb_bypass_b,
            fp_wb_bypass_c      => fp_wb_bypass_c
        );

    ex_mem_read_hazard    <= id_ex_mem_read and id_ex_valid;
    ex_fp_mem_read_hazard <= id_ex_fp_mem_read and id_ex_valid;

    u_hazard_unit : entity work.hazard_unit
        port map(
            id_rs1_addr       => id_rs1_addr,
            id_rs2_addr       => id_rs2_addr,
            id_uses_rs1       => id_uses_rs1,
            id_uses_rs2       => id_uses_rs2,
            id_fs1_addr       => id_fs1_addr,
            id_fs2_addr       => id_fs2_addr,
            id_fs3_addr       => id_fs3_addr,
            id_uses_fs1       => id_uses_fs1,
            id_uses_fs2       => id_uses_fs2,
            id_uses_fs3       => id_uses_fs3,
            id_is_csr_or_mret => id_is_csr_or_mret,
            id_ex_valid       => id_ex_valid,
            id_ex_mem_read    => ex_mem_read_hazard,
            id_ex_fp_mem_read => ex_fp_mem_read_hazard,
            id_ex_rd_addr     => id_ex_rd_addr,
            ex_mem_valid      => ex_mem_valid,
            div_busy          => div_stall,
            fpu_busy          => fpu_stall,
            ex_redirect       => ex_redirect,
            ex_trap           => ex_trap,
            pc_en             => pc_en,
            if_id_en          => if_id_en,
            if_id_flush       => if_id_flush,
            id_ex_en          => id_ex_en,
            id_ex_flush       => id_ex_flush,
            ex_mem_flush      => ex_mem_flush
        );

    -- EX stage: Integer and FP operand forwarding multiplexers
    with fwd_a select
        fwd_rs1 <= ex_mem_alu_result when "10",
                   mem_wb_wb_data    when "01",
                   id_ex_rs1_data    when others;

    with fwd_b select
        fwd_rs2 <= ex_mem_alu_result when "10",
                   mem_wb_wb_data    when "01",
                   id_ex_rs2_data    when others;

    with fp_fwd_a select
        fp_fwd_fs1 <= ex_mem_alu_result when "10",
                      mem_wb_wb_data    when "01",
                      id_ex_fs1_data    when others;

    with fp_fwd_b select
        fp_fwd_fs2 <= ex_mem_alu_result when "10",
                      mem_wb_wb_data    when "01",
                      id_ex_fs2_data    when others;

    with fp_fwd_c select
        fp_fwd_fs3 <= ex_mem_alu_result when "10",
                      mem_wb_wb_data    when "01",
                      id_ex_fs3_data    when others;

    -- ALU operand multiplexers and execution unit
    alu_a <= id_ex_pc when id_ex_alu_src_a = '1' else fwd_rs1;

    with id_ex_alu_src_b select
        alu_b <= fwd_rs2     when "00",
                 id_ex_imm_i when "01",
                 id_ex_imm_s when "10",
                 id_ex_imm_u when others;

    u_alu : entity work.alu
        port map(
            a      => alu_a,
            b      => alu_b,
            alu_op => id_ex_alu_op,
            result => alu_result
        );

    -- Rounding mode resolution and FPU execution units
    instr_rm     <= id_ex_instr(14 downto 12);
    effective_rm <= csr_frm_out when instr_rm = "111" else instr_rm;
    rm_illegal   <= '1' when (id_ex_valid = '1' and id_ex_is_fp = '1' and id_ex_fp_uses_rm = '1' and
                              (effective_rm = "101" or effective_rm = "110" or effective_rm = "111")) else '0';

    u_fpu_fma : entity work.fpu_fma
        port map(
            a      => fp_fwd_fs1,
            b      => fp_fwd_fs2,
            c      => fp_fwd_fs3,
            op     => id_ex_fpu_op(2 downto 0),
            rm     => effective_rm,
            result => fpu_fma_result,
            fflags => fpu_fma_fflags
        );

    with id_ex_fpu_op select
        fpu_conv_cmp_op <= "1101"       when "1100",
                           "1110"       when "1101",
                           "1100"       when "1110",
                           id_ex_fpu_op when others;

    fpu_conv_a <= fwd_rs1 when id_ex_uses_rs1 = '1' else fp_fwd_fs1;

    u_fpu_conv_cmp : entity work.fpu_conv_cmp
        port map(
            a      => fpu_conv_a,
            b      => fp_fwd_fs2,
            op     => fpu_conv_cmp_op,
            rm     => effective_rm,
            result => fpu_conv_result,
            fflags => fpu_conv_fflags
        );

    -- CSR unit, misalignment detection, and precise synchronous trap resolution
    ex_csr_addr   <= id_ex_instr(31 downto 20);
    ex_csr_we_req <= '1' when (id_ex_is_csr = '1' and (id_ex_csr_op(1 downto 0) = "01" or id_ex_rs1_addr /= "00000")) else '0';
    ex_csr_wdata  <= std_logic_vector(resize(unsigned(id_ex_rs1_addr), 32)) when id_ex_csr_op(2) = '1' else fwd_rs1;

    fp_disabled_trap <= id_ex_is_fp and csr_fs_off_out;

    load_misaligned <= '1' when ((id_ex_mem_read = '1' or id_ex_fp_mem_read = '1') and fp_disabled_trap = '0' and
                                 ((id_ex_data_width = "01" and alu_result(0) = '1') or
                                  (id_ex_data_width = "10" and alu_result(1 downto 0) /= "00"))) else '0';

    store_misaligned <= '1' when (id_ex_mem_write = '1' and fp_disabled_trap = '0' and
                                  ((id_ex_data_width = "01" and alu_result(0) = '1') or
                                   (id_ex_data_width = "10" and alu_result(1 downto 0) /= "00"))) else '0';

    illegal_ex <= id_ex_illegal_c or id_ex_is_illegal or (id_ex_is_csr and csr_illegal) or fp_disabled_trap or rm_illegal;

    ex_trap <= id_ex_valid and (illegal_ex or id_ex_is_ebreak or id_ex_is_ecall or load_misaligned or store_misaligned);

    process(illegal_ex, id_ex_is_ebreak, id_ex_is_ecall, load_misaligned, store_misaligned,
            id_ex_is_compressed, id_ex_instr_raw, id_ex_pc, alu_result)
    begin
        if illegal_ex = '1' then
            trap_cause_sig <= x"00000002";
            if id_ex_is_compressed = '1' then
                trap_val_sig <= x"0000" & id_ex_instr_raw(15 downto 0);
            else
                trap_val_sig <= id_ex_instr_raw;
            end if;
        elsif id_ex_is_ebreak = '1' then
            trap_cause_sig <= x"00000003";
            trap_val_sig   <= id_ex_pc;
        elsif id_ex_is_ecall = '1' then
            trap_cause_sig <= x"0000000B";
            trap_val_sig   <= (others => '0');
        elsif load_misaligned = '1' then
            trap_cause_sig <= x"00000004";
            trap_val_sig   <= alu_result;
        elsif store_misaligned = '1' then
            trap_cause_sig <= x"00000006";
            trap_val_sig   <= alu_result;
        else
            trap_cause_sig <= (others => '0');
            trap_val_sig   <= (others => '0');
        end if;
    end process;

    -- Multi-cycle iterative division/remainder and FP div/sqrt units
    with id_ex_alu_op select
        div_op_sel <= "00" when "001111",
                      "01" when "010000",
                      "10" when "010001",
                      "11" when "010010",
                      "00" when others;

    div_start <= id_ex_valid and id_ex_is_div and (not ex_trap) and (not div_unit_busy) and (not div_unit_done);
    div_stall <= id_ex_valid and id_ex_is_div and (not ex_trap) and (not div_unit_done);

    u_div_unit : entity work.div_unit
        port map(
            clk      => clk,
            rst      => rst,
            start    => div_start,
            div_op   => div_op_sel,
            dividend => fwd_rs1,
            divisor  => fwd_rs2,
            result   => div_result,
            busy     => div_unit_busy,
            done     => div_unit_done
        );

    fpu_div_start <= '1' when (id_ex_valid = '1' and id_ex_fpu_unit_sel = "10" and ex_trap = '0' and fpu_div_busy = '0' and fpu_div_done = '0') else '0';
    fpu_stall     <= '1' when (id_ex_valid = '1' and id_ex_fpu_unit_sel = "10" and ex_trap = '0' and fpu_div_done = '0') else '0';

    u_fpu_div_sqrt : entity work.fpu_div_sqrt
        port map(
            clk     => clk,
            rst     => rst,
            start   => fpu_div_start,
            is_sqrt => id_ex_fpu_op(0),
            a       => fp_fwd_fs1,
            b       => fp_fwd_fs2,
            rm      => effective_rm,
            result  => fpu_div_result,
            fflags  => fpu_div_fflags,
            busy    => fpu_div_busy,
            done    => fpu_div_done
        );

    with id_ex_fpu_unit_sel select
        fpu_result <= fpu_fma_result  when "01",
                      fpu_div_result  when "10",
                      fpu_conv_result when "11",
                      (others => '0') when others;

    with id_ex_fpu_unit_sel select
        fpu_fflags <= fpu_fma_fflags  when "01",
                      fpu_div_fflags  when "10",
                      fpu_conv_fflags when "11",
                      (others => '0') when others;

    ex_busy <= div_stall or fpu_stall;

    ex_mret_exec   <= id_ex_valid and id_ex_is_mret and (not ex_trap) and (not ex_busy);
    ex_csr_commit  <= id_ex_valid and id_ex_is_csr and (not ex_trap) and (not ex_busy);
    ex_fp_commit   <= id_ex_valid and id_ex_is_fp and id_ex_fp_sets_flags and (not ex_trap) and (not ex_busy);
    ex_fp_dirty    <= id_ex_valid and id_ex_fp_reg_write and (not ex_trap) and (not ex_busy);
    ex_instret_inc <= id_ex_valid and (not ex_trap) and (not ex_busy);

    u_csr_unit : entity work.csr_unit
        port map(
            clk         => clk,
            rst         => rst,
            csr_addr    => ex_csr_addr,
            csr_op      => id_ex_csr_op,
            csr_wdata   => ex_csr_wdata,
            csr_we_req  => ex_csr_we_req,
            csr_commit  => ex_csr_commit,
            fp_commit   => ex_fp_commit,
            fp_flags_in => fpu_fflags,
            fp_dirty    => ex_fp_dirty,
            trap_enter  => ex_trap,
            trap_pc     => id_ex_pc,
            trap_cause  => trap_cause_sig,
            trap_val    => trap_val_sig,
            mret_exec   => ex_mret_exec,
            instret_inc => ex_instret_inc,
            csr_rdata   => csr_rdata,
            csr_illegal => csr_illegal,
            frm_out     => csr_frm_out,
            fs_off_out  => csr_fs_off_out,
            mtvec_out   => csr_mtvec_out,
            mepc_out    => csr_mepc_out
        );

    -- EX stage result and store-data selection
    ex_result <= id_ex_pc_next_seq when id_ex_wb_sel = "10" else
                 csr_rdata         when id_ex_wb_sel = "11" else
                 div_result        when id_ex_is_div = '1' else
                 fpu_result        when (id_ex_is_fp = '1' and id_ex_mem_read = '0' and id_ex_fp_mem_read = '0' and id_ex_mem_write = '0') else
                 alu_result;

    ex_store_data <= fp_fwd_fs2 when id_ex_is_fp = '1' else fwd_rs2;

    -- Branch comparator and control redirect target resolution
    ex_branch_enable <= id_ex_is_branch and id_ex_valid;

    u_branch_unit : entity work.branch_unit
        port map(
            rs1_data     => fwd_rs1,
            rs2_data     => fwd_rs2,
            branch_op    => id_ex_branch_op,
            is_branch    => ex_branch_enable,
            branch_taken => branch_taken
        );

    ex_redirect <= id_ex_valid and (not ex_trap) and (id_ex_is_mret or id_ex_is_jal or id_ex_is_jalr or (id_ex_is_branch and branch_taken));

    jalr_sum      <= std_logic_vector(unsigned(fwd_rs1) + unsigned(id_ex_imm_i));
    pc_plus_imm_b <= std_logic_vector(unsigned(id_ex_pc) + unsigned(id_ex_imm_b));
    pc_plus_imm_j <= std_logic_vector(unsigned(id_ex_pc) + unsigned(id_ex_imm_j));

    ex_target_pc <= csr_mepc_out                when id_ex_is_mret = '1' else
                    jalr_sum(31 downto 1) & '0' when id_ex_is_jalr = '1' else
                    pc_plus_imm_j               when id_ex_is_jal = '1' else
                    pc_plus_imm_b;

    ex_reg_write_eff    <= id_ex_reg_write and id_ex_valid;
    ex_fp_reg_write_eff <= id_ex_fp_reg_write and id_ex_valid;
    ex_mem_read_eff     <= id_ex_mem_read and id_ex_valid;
    ex_fp_mem_read_eff  <= id_ex_fp_mem_read and id_ex_valid;
    ex_mem_write_eff    <= id_ex_mem_write and id_ex_valid;

    -- EX/MEM pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            ex_mem_alu_result    <= (others => '0');
            ex_mem_write_data    <= (others => '0');
            ex_mem_rd_addr       <= (others => '0');
            ex_mem_reg_write     <= '0';
            ex_mem_fp_reg_write  <= '0';
            ex_mem_wb_sel        <= (others => '0');
            ex_mem_mem_read      <= '0';
            ex_mem_fp_mem_read   <= '0';
            ex_mem_mem_write     <= '0';
            ex_mem_data_width    <= (others => '0');
            ex_mem_load_unsigned <= '0';
            ex_mem_valid         <= '0';
        elsif rising_edge(clk) then
            if ex_mem_flush = '1' then
                ex_mem_alu_result    <= (others => '0');
                ex_mem_write_data    <= (others => '0');
                ex_mem_rd_addr       <= (others => '0');
                ex_mem_reg_write     <= '0';
                ex_mem_fp_reg_write  <= '0';
                ex_mem_wb_sel        <= (others => '0');
                ex_mem_mem_read      <= '0';
                ex_mem_fp_mem_read   <= '0';
                ex_mem_mem_write     <= '0';
                ex_mem_data_width    <= (others => '0');
                ex_mem_load_unsigned <= '0';
                ex_mem_valid         <= '0';
            else
                ex_mem_alu_result    <= ex_result;
                ex_mem_write_data    <= ex_store_data;
                ex_mem_rd_addr       <= id_ex_rd_addr;
                ex_mem_reg_write     <= ex_reg_write_eff;
                ex_mem_fp_reg_write  <= ex_fp_reg_write_eff;
                ex_mem_wb_sel        <= id_ex_wb_sel;
                ex_mem_mem_read      <= ex_mem_read_eff;
                ex_mem_fp_mem_read   <= ex_fp_mem_read_eff;
                ex_mem_mem_write     <= ex_mem_write_eff;
                ex_mem_data_width    <= id_ex_data_width;
                ex_mem_load_unsigned <= id_ex_load_unsigned;
                ex_mem_valid         <= id_ex_valid;
            end if;
        end if;
    end process;

    -- MEM stage: Registered external data bus and load alignment unit
    data_addr       <= ex_mem_alu_result;
    data_write      <= (ex_mem_mem_write and ex_mem_valid) when rst = '0' else '0';
    data_width      <= ex_mem_data_width;
    data_write_data <= ex_mem_write_data;

    u_lsu : entity work.lsu
        port map(
            addr_low      => ex_mem_alu_result(1 downto 0),
            data_width    => ex_mem_data_width,
            load_unsigned => ex_mem_load_unsigned,
            mem_read_data => data_read_data,
            load_data     => lsu_load_data
        );

    mem_wb_next_data <= lsu_load_data when ex_mem_wb_sel = "01" else ex_mem_alu_result;

    -- MEM/WB pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            mem_wb_wb_data      <= (others => '0');
            mem_wb_rd_addr      <= (others => '0');
            mem_wb_reg_write    <= '0';
            mem_wb_fp_reg_write <= '0';
            mem_wb_valid        <= '0';
        elsif rising_edge(clk) then
            mem_wb_wb_data      <= mem_wb_next_data;
            mem_wb_rd_addr      <= ex_mem_rd_addr;
            mem_wb_reg_write    <= ex_mem_reg_write_eff;
            mem_wb_fp_reg_write <= ex_mem_fp_reg_write_eff;
            mem_wb_valid        <= ex_mem_valid;
        end if;
    end process;
end rtl;
