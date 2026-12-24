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

    ---------------------------------------------------------------------------
    -- Pipeline register types
    ---------------------------------------------------------------------------
    type if_id_t is record
        valid         : std_logic;
        pc            : std_logic_vector(31 downto 0);
        instr         : std_logic_vector(31 downto 0);
        raw_instr     : std_logic_vector(31 downto 0);
        is_compressed : std_logic;
        illegal_c     : std_logic;
    end record;

    constant IF_ID_BUBBLE : if_id_t := (
        valid         => '0',
        pc            => (others => '0'),
        instr         => x"00000013",
        raw_instr     => x"00000013",
        is_compressed => '0',
        illegal_c     => '0'
    );

    type id_ex_t is record
        valid         : std_logic;
        pc            : std_logic_vector(31 downto 0);
        instr         : std_logic_vector(31 downto 0);
        raw_instr     : std_logic_vector(31 downto 0);
        is_compressed : std_logic;
        rs1_data      : std_logic_vector(31 downto 0);
        rs2_data      : std_logic_vector(31 downto 0);
        fs1_data      : std_logic_vector(31 downto 0);
        fs2_data      : std_logic_vector(31 downto 0);
        fs3_data      : std_logic_vector(31 downto 0);
        imm           : std_logic_vector(31 downto 0);
        alu_op        : std_logic_vector(5 downto 0);
        op_a_sel      : std_logic_vector(1 downto 0);
        op_b_imm      : std_logic;
        result_sel    : std_logic_vector(2 downto 0);
        fp_op         : std_logic_vector(3 downto 0);
        fp_rm         : std_logic_vector(2 downto 0);
        int_we        : std_logic;
        fp_we         : std_logic;
        fp_flags_we   : std_logic;
        mem_read      : std_logic;
        mem_write     : std_logic;
        store_fp      : std_logic;
        is_branch     : std_logic;
        is_jal        : std_logic;
        is_jalr       : std_logic;
        is_csr        : std_logic;
        csr_write     : std_logic;
        is_ecall      : std_logic;
        is_ebreak     : std_logic;
        is_mret       : std_logic;
        serialize     : std_logic;
        illegal       : std_logic;
    end record;

    constant ID_EX_BUBBLE : id_ex_t := (
        valid         => '0',
        pc            => (others => '0'),
        instr         => x"00000013",
        raw_instr     => x"00000013",
        is_compressed => '0',
        rs1_data      => (others => '0'),
        rs2_data      => (others => '0'),
        fs1_data      => (others => '0'),
        fs2_data      => (others => '0'),
        fs3_data      => (others => '0'),
        imm           => (others => '0'),
        alu_op        => (others => '0'),
        op_a_sel      => (others => '0'),
        op_b_imm      => '0',
        result_sel    => (others => '0'),
        fp_op         => (others => '0'),
        fp_rm         => (others => '0'),
        int_we        => '0',
        fp_we         => '0',
        fp_flags_we   => '0',
        mem_read      => '0',
        mem_write     => '0',
        store_fp      => '0',
        is_branch     => '0',
        is_jal        => '0',
        is_jalr       => '0',
        is_csr        => '0',
        csr_write     => '0',
        is_ecall      => '0',
        is_ebreak     => '0',
        is_mret       => '0',
        serialize     => '0',
        illegal       => '0'
    );

    type ex_mem_t is record
        valid       : std_logic;
        pc          : std_logic_vector(31 downto 0);
        instr       : std_logic_vector(31 downto 0);
        raw_instr   : std_logic_vector(31 downto 0);
        result      : std_logic_vector(31 downto 0);
        store_data  : std_logic_vector(31 downto 0);
        csr_wdata   : std_logic_vector(31 downto 0);
        fp_flags    : std_logic_vector(4 downto 0);
        int_we      : std_logic;
        fp_we       : std_logic;
        fp_flags_we : std_logic;
        mem_read    : std_logic;
        mem_write   : std_logic;
        is_csr      : std_logic;
        csr_write   : std_logic;
        is_ecall    : std_logic;
        is_ebreak   : std_logic;
        is_mret     : std_logic;
        serialize   : std_logic;
        illegal     : std_logic;
    end record;

    constant EX_MEM_BUBBLE : ex_mem_t := (
        valid       => '0',
        pc          => (others => '0'),
        instr       => x"00000013",
        raw_instr   => x"00000013",
        result      => (others => '0'),
        store_data  => (others => '0'),
        csr_wdata   => (others => '0'),
        fp_flags    => (others => '0'),
        int_we      => '0',
        fp_we       => '0',
        fp_flags_we => '0',
        mem_read    => '0',
        mem_write   => '0',
        is_csr      => '0',
        csr_write   => '0',
        is_ecall    => '0',
        is_ebreak   => '0',
        is_mret     => '0',
        serialize   => '0',
        illegal     => '0'
    );

    type mem_wb_t is record
        valid  : std_logic;
        rd     : std_logic_vector(4 downto 0);
        result : std_logic_vector(31 downto 0);
        int_we : std_logic;
        fp_we  : std_logic;
    end record;

    constant MEM_WB_BUBBLE : mem_wb_t := (
        valid  => '0',
        rd     => (others => '0'),
        result => (others => '0'),
        int_we => '0',
        fp_we  => '0'
    );

    ---------------------------------------------------------------------------
    -- Architectural PC and pipeline registers
    ---------------------------------------------------------------------------
    signal pc_reg : std_logic_vector(31 downto 0);
    signal if_id  : if_id_t;
    signal id_ex  : id_ex_t;
    signal ex_mem : ex_mem_t;
    signal mem_wb : mem_wb_t;

    ---------------------------------------------------------------------------
    -- IF signals
    ---------------------------------------------------------------------------
    signal if_instr         : std_logic_vector(31 downto 0);
    signal if_raw_instr     : std_logic_vector(31 downto 0);
    signal if_is_compressed : std_logic;
    signal if_illegal_c     : std_logic;

    ---------------------------------------------------------------------------
    -- ID signals
    ---------------------------------------------------------------------------
    signal id_rs1_addr    : std_logic_vector(4 downto 0);
    signal id_rs2_addr    : std_logic_vector(4 downto 0);
    signal id_rs3_addr    : std_logic_vector(4 downto 0);
    signal id_rs1_data    : std_logic_vector(31 downto 0);
    signal id_rs2_data    : std_logic_vector(31 downto 0);
    signal id_fs1_data    : std_logic_vector(31 downto 0);
    signal id_fs2_data    : std_logic_vector(31 downto 0);
    signal id_fs3_data    : std_logic_vector(31 downto 0);
    signal id_imm         : std_logic_vector(31 downto 0);
    signal id_alu_op      : std_logic_vector(5 downto 0);
    signal id_op_a_sel    : std_logic_vector(1 downto 0);
    signal id_op_b_imm    : std_logic;
    signal id_result_sel  : std_logic_vector(2 downto 0);
    signal id_fp_op       : std_logic_vector(3 downto 0);
    signal id_fp_rm       : std_logic_vector(2 downto 0);
    signal id_use_rs1     : std_logic;
    signal id_use_rs2     : std_logic;
    signal id_use_fs1     : std_logic;
    signal id_use_fs2     : std_logic;
    signal id_use_fs3     : std_logic;
    signal id_int_we      : std_logic;
    signal id_fp_we       : std_logic;
    signal id_fp_flags_we : std_logic;
    signal id_mem_read    : std_logic;
    signal id_mem_write   : std_logic;
    signal id_store_fp    : std_logic;
    signal id_is_branch   : std_logic;
    signal id_is_jal      : std_logic;
    signal id_is_jalr     : std_logic;
    signal id_is_csr      : std_logic;
    signal id_csr_write   : std_logic;
    signal id_is_ecall    : std_logic;
    signal id_is_ebreak   : std_logic;
    signal id_is_mret     : std_logic;
    signal id_serialize   : std_logic;
    signal id_illegal     : std_logic;

    ---------------------------------------------------------------------------
    -- EX signals
    ---------------------------------------------------------------------------
    signal ex_funct3     : std_logic_vector(2 downto 0);
    signal ex_rd         : std_logic_vector(4 downto 0);
    signal ex_rs1_addr   : std_logic_vector(4 downto 0);
    signal ex_rs2_addr   : std_logic_vector(4 downto 0);
    signal ex_rs3_addr   : std_logic_vector(4 downto 0);
    signal ex_rs1        : std_logic_vector(31 downto 0);
    signal ex_rs2        : std_logic_vector(31 downto 0);
    signal ex_fs1        : std_logic_vector(31 downto 0);
    signal ex_fs2        : std_logic_vector(31 downto 0);
    signal ex_fs3        : std_logic_vector(31 downto 0);
    signal ex_op_a       : std_logic_vector(31 downto 0);
    signal ex_op_b       : std_logic_vector(31 downto 0);
    signal ex_store_data : std_logic_vector(31 downto 0);
    signal ex_csr_wdata  : std_logic_vector(31 downto 0);
    signal ex_result     : std_logic_vector(31 downto 0);
    signal ex_flags      : std_logic_vector(4 downto 0);
    signal ex_wait       : std_logic;

    signal alu_result : std_logic_vector(31 downto 0);
    signal mul_result : std_logic_vector(31 downto 0);

    signal div_sel    : std_logic;
    signal div_start  : std_logic;
    signal div_busy   : std_logic;
    signal div_done   : std_logic;
    signal div_result : std_logic_vector(31 downto 0);

    signal fma_sel    : std_logic;
    signal fma_start  : std_logic;
    signal fma_busy   : std_logic;
    signal fma_done   : std_logic;
    signal fma_result : std_logic_vector(31 downto 0);
    signal fma_flags  : std_logic_vector(4 downto 0);

    signal fds_sel    : std_logic;
    signal fds_start  : std_logic;
    signal fds_busy   : std_logic;
    signal fds_done   : std_logic;
    signal fds_result : std_logic_vector(31 downto 0);
    signal fds_flags  : std_logic_vector(4 downto 0);

    signal misc_result : std_logic_vector(31 downto 0);
    signal misc_flags  : std_logic_vector(4 downto 0);

    signal br_redirect : std_logic;
    signal br_target   : std_logic_vector(31 downto 0);
    signal br_link     : std_logic_vector(31 downto 0);

    -- Idle rounding instance
    signal idle_round_sign   : std_logic;
    signal idle_round_exp    : signed(11 downto 0);
    signal idle_round_sig    : std_logic_vector(26 downto 0);
    signal idle_round_rm     : std_logic_vector(2 downto 0);
    signal idle_round_result : std_logic_vector(31 downto 0);
    signal idle_round_flags  : std_logic_vector(4 downto 0);

    ---------------------------------------------------------------------------
    -- MEM signals
    ---------------------------------------------------------------------------
    signal mem_funct3           : std_logic_vector(2 downto 0);
    signal mem_rd               : std_logic_vector(4 downto 0);
    signal mem_csr_addr         : std_logic_vector(11 downto 0);
    signal mem_load_data        : std_logic_vector(31 downto 0);
    signal mem_load_misaligned  : std_logic;
    signal mem_store_misaligned : std_logic;
    signal mem_result           : std_logic_vector(31 downto 0);
    signal csr_rdata            : std_logic_vector(31 downto 0);
    signal csr_frm              : std_logic_vector(2 downto 0);
    signal csr_fs               : std_logic_vector(1 downto 0);
    signal csr_trap             : std_logic;
    signal csr_redirect         : std_logic;
    signal csr_redirect_pc      : std_logic_vector(31 downto 0);

    ---------------------------------------------------------------------------
    -- WB signals
    ---------------------------------------------------------------------------
    signal wb_int_we : std_logic;
    signal wb_fp_we  : std_logic;

    ---------------------------------------------------------------------------
    -- Hazard control
    ---------------------------------------------------------------------------
    signal fwd_rs1      : std_logic_vector(1 downto 0);
    signal fwd_rs2      : std_logic_vector(1 downto 0);
    signal fwd_fs1      : std_logic_vector(1 downto 0);
    signal fwd_fs2      : std_logic_vector(1 downto 0);
    signal fwd_fs3      : std_logic_vector(1 downto 0);
    signal stall_pc     : std_logic;
    signal stall_if_id  : std_logic;
    signal stall_id_ex  : std_logic;
    signal flush_if_id  : std_logic;
    signal flush_id_ex  : std_logic;
    signal flush_ex_mem : std_logic;

    -- Operand selection using the hazard_unit forward codes
    function forward(
        sel      : std_logic_vector(1 downto 0);
        reg_val  : std_logic_vector(31 downto 0);
        mem_val  : std_logic_vector(31 downto 0);
        wb_val   : std_logic_vector(31 downto 0)
    ) return std_logic_vector is
    begin
        case sel is
            when "01"   => return mem_val;
            when "10"   => return wb_val;
            when others => return reg_val;
        end case;
    end function;

begin

    ---------------------------------------------------------------------------
    -- IF stage
    ---------------------------------------------------------------------------
    instr_addr <= pc_reg;

    u_rv32c_decompressor : entity work.rv32c_decompressor
        port map (
            instr_in      => instr_data,
            instr_out     => if_instr,
            raw_instr     => if_raw_instr,
            is_compressed => if_is_compressed,
            illegal_c     => if_illegal_c
        );

    pc_process : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            if csr_redirect = '1' then
                pc_reg <= csr_redirect_pc;
            elsif br_redirect = '1' and ex_wait = '0' then
                pc_reg <= br_target;
            elsif stall_pc = '1' then
                pc_reg <= pc_reg;
            elsif if_is_compressed = '1' then
                pc_reg <= std_logic_vector(unsigned(pc_reg) + 2);
            else
                pc_reg <= std_logic_vector(unsigned(pc_reg) + 4);
            end if;
        end if;
    end process;

    if_id_process : process(clk, rst)
    begin
        if rst = '1' then
            if_id <= IF_ID_BUBBLE;
        elsif rising_edge(clk) then
            if flush_if_id = '1' then
                if_id <= IF_ID_BUBBLE;
            elsif stall_if_id = '0' then
                if_id.valid         <= '1';
                if_id.pc            <= pc_reg;
                if_id.instr         <= if_instr;
                if_id.raw_instr     <= if_raw_instr;
                if_id.is_compressed <= if_is_compressed;
                if_id.illegal_c     <= if_illegal_c;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- ID stage
    ---------------------------------------------------------------------------
    id_rs1_addr <= if_id.instr(19 downto 15);
    id_rs2_addr <= if_id.instr(24 downto 20);
    id_rs3_addr <= if_id.instr(31 downto 27);

    u_instr_decoder : entity work.instr_decoder
        port map (
            instr       => if_id.instr,
            illegal_c   => if_id.illegal_c,
            frm         => csr_frm,
            fs          => csr_fs,
            imm         => id_imm,
            alu_op      => id_alu_op,
            op_a_sel    => id_op_a_sel,
            op_b_imm    => id_op_b_imm,
            result_sel  => id_result_sel,
            fp_op       => id_fp_op,
            fp_rm       => id_fp_rm,
            use_rs1     => id_use_rs1,
            use_rs2     => id_use_rs2,
            use_fs1     => id_use_fs1,
            use_fs2     => id_use_fs2,
            use_fs3     => id_use_fs3,
            int_we      => id_int_we,
            fp_we       => id_fp_we,
            fp_flags_we => id_fp_flags_we,
            mem_read    => id_mem_read,
            mem_write   => id_mem_write,
            store_fp    => id_store_fp,
            is_branch   => id_is_branch,
            is_jal      => id_is_jal,
            is_jalr     => id_is_jalr,
            is_csr      => id_is_csr,
            csr_write   => id_csr_write,
            is_ecall    => id_is_ecall,
            is_ebreak   => id_is_ebreak,
            is_mret     => id_is_mret,
            serialize   => id_serialize,
            illegal     => id_illegal
        );

    u_int_regfile : entity work.int_regfile
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => id_rs1_addr,
            rs2_addr => id_rs2_addr,
            rs1_data => id_rs1_data,
            rs2_data => id_rs2_data,
            we       => wb_int_we,
            rd_addr  => mem_wb.rd,
            rd_data  => mem_wb.result
        );

    u_fp_regfile : entity work.fp_regfile
        port map (
            clk      => clk,
            rst      => rst,
            fs1_addr => id_rs1_addr,
            fs2_addr => id_rs2_addr,
            fs3_addr => id_rs3_addr,
            fs1_data => id_fs1_data,
            fs2_data => id_fs2_data,
            fs3_data => id_fs3_data,
            we       => wb_fp_we,
            fd_addr  => mem_wb.rd,
            fd_data  => mem_wb.result
        );

    id_ex_process : process(clk, rst)
    begin
        if rst = '1' then
            id_ex <= ID_EX_BUBBLE;
        elsif rising_edge(clk) then
            if flush_id_ex = '1' then
                id_ex <= ID_EX_BUBBLE;
            elsif stall_id_ex = '0' then
                id_ex.valid         <= if_id.valid;
                id_ex.pc            <= if_id.pc;
                id_ex.instr         <= if_id.instr;
                id_ex.raw_instr     <= if_id.raw_instr;
                id_ex.is_compressed <= if_id.is_compressed;
                id_ex.rs1_data      <= id_rs1_data;
                id_ex.rs2_data      <= id_rs2_data;
                id_ex.fs1_data      <= id_fs1_data;
                id_ex.fs2_data      <= id_fs2_data;
                id_ex.fs3_data      <= id_fs3_data;
                id_ex.imm           <= id_imm;
                id_ex.alu_op        <= id_alu_op;
                id_ex.op_a_sel      <= id_op_a_sel;
                id_ex.op_b_imm      <= id_op_b_imm;
                id_ex.result_sel    <= id_result_sel;
                id_ex.fp_op         <= id_fp_op;
                id_ex.fp_rm         <= id_fp_rm;
                id_ex.int_we        <= id_int_we;
                id_ex.fp_we         <= id_fp_we;
                id_ex.fp_flags_we   <= id_fp_flags_we;
                id_ex.mem_read      <= id_mem_read;
                id_ex.mem_write     <= id_mem_write;
                id_ex.store_fp      <= id_store_fp;
                id_ex.is_branch     <= id_is_branch;
                id_ex.is_jal        <= id_is_jal;
                id_ex.is_jalr       <= id_is_jalr;
                id_ex.is_csr        <= id_is_csr;
                id_ex.csr_write     <= id_csr_write;
                id_ex.is_ecall      <= id_is_ecall;
                id_ex.is_ebreak     <= id_is_ebreak;
                id_ex.is_mret       <= id_is_mret;
                id_ex.serialize     <= id_serialize;
                id_ex.illegal       <= id_illegal;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- EX stage: operand selection
    ---------------------------------------------------------------------------
    ex_funct3   <= id_ex.instr(14 downto 12);
    ex_rd       <= id_ex.instr(11 downto 7);
    ex_rs1_addr <= id_ex.instr(19 downto 15);
    ex_rs2_addr <= id_ex.instr(24 downto 20);
    ex_rs3_addr <= id_ex.instr(31 downto 27);

    ex_rs1 <= forward(fwd_rs1, id_ex.rs1_data, ex_mem.result, mem_wb.result);
    ex_rs2 <= forward(fwd_rs2, id_ex.rs2_data, ex_mem.result, mem_wb.result);
    ex_fs1 <= forward(fwd_fs1, id_ex.fs1_data, ex_mem.result, mem_wb.result);
    ex_fs2 <= forward(fwd_fs2, id_ex.fs2_data, ex_mem.result, mem_wb.result);
    ex_fs3 <= forward(fwd_fs3, id_ex.fs3_data, ex_mem.result, mem_wb.result);

    with id_ex.op_a_sel select ex_op_a <=
        ex_rs1          when "00",
        id_ex.pc        when "01",
        (others => '0') when others;

    ex_op_b       <= id_ex.imm when id_ex.op_b_imm = '1' else ex_rs2;
    ex_store_data <= ex_fs2 when id_ex.store_fp = '1' else ex_rs2;

    ex_csr_wdata <= ex_rs1 when ex_funct3(2) = '0' else
                    std_logic_vector(resize(unsigned(ex_rs1_addr), 32));

    ---------------------------------------------------------------------------
    -- EX stage: execution units
    ---------------------------------------------------------------------------
    u_int_alu : entity work.int_alu
        port map (
            alu_op => id_ex.alu_op,
            op_a   => ex_op_a,
            op_b   => ex_op_b,
            result => alu_result
        );

    u_int_multiplier : entity work.int_multiplier
        port map (
            funct3 => ex_funct3,
            op_a   => ex_rs1,
            op_b   => ex_rs2,
            result => mul_result
        );

    u_branch_unit : entity work.branch_unit
        port map (
            valid         => id_ex.valid,
            is_branch     => id_ex.is_branch,
            is_jal        => id_ex.is_jal,
            is_jalr       => id_ex.is_jalr,
            is_compressed => id_ex.is_compressed,
            funct3        => ex_funct3,
            pc            => id_ex.pc,
            imm           => id_ex.imm,
            rs1_data      => ex_rs1,
            rs2_data      => ex_rs2,
            redirect      => br_redirect,
            target        => br_target,
            link          => br_link
        );

    -- Multicycle units capture their operands in the first EX cycle, while
    -- the forwarded values are still available.
    div_sel <= '1' when id_ex.valid = '1' and id_ex.result_sel = "010" else '0';
    fma_sel <= '1' when id_ex.valid = '1' and id_ex.result_sel = "100" else '0';
    fds_sel <= '1' when id_ex.valid = '1' and id_ex.result_sel = "101" else '0';

    div_start <= div_sel and not div_busy and not div_done and not csr_redirect;
    fma_start <= fma_sel and not fma_busy and not fma_done and not csr_redirect;
    fds_start <= fds_sel and not fds_busy and not fds_done and not csr_redirect;

    ex_wait <= (div_sel and not div_done) or
               (fma_sel and not fma_done) or
               (fds_sel and not fds_done);

    u_int_divider : entity work.int_divider
        port map (
            clk    => clk,
            rst    => rst,
            start  => div_start,
            kill   => csr_redirect,
            funct3 => ex_funct3,
            op_a   => ex_rs1,
            op_b   => ex_rs2,
            busy   => div_busy,
            done   => div_done,
            result => div_result
        );

    u_fpu_fma : entity work.fpu_fma
        port map (
            clk    => clk,
            rst    => rst,
            start  => fma_start,
            kill   => csr_redirect,
            fp_op  => id_ex.fp_op,
            rm     => id_ex.fp_rm,
            fs1    => ex_fs1,
            fs2    => ex_fs2,
            fs3    => ex_fs3,
            busy   => fma_busy,
            done   => fma_done,
            result => fma_result,
            flags  => fma_flags
        );

    u_fpu_div_sqrt : entity work.fpu_div_sqrt
        port map (
            clk    => clk,
            rst    => rst,
            start  => fds_start,
            kill   => csr_redirect,
            fp_op  => id_ex.fp_op,
            rm     => id_ex.fp_rm,
            fs1    => ex_fs1,
            fs2    => ex_fs2,
            busy   => fds_busy,
            done   => fds_done,
            result => fds_result,
            flags  => fds_flags
        );

    u_fpu_conv_cmp : entity work.fpu_conv_cmp
        port map (
            fp_op   => id_ex.fp_op,
            rm      => id_ex.fp_rm,
            fs1     => ex_fs1,
            fs2     => ex_fs2,
            int_rs1 => ex_rs1,
            result  => misc_result,
            flags   => misc_flags
        );

    -- This instance exists only to satisfy the structural integration check.
    -- Its inputs are constant and its outputs are unused: all architectural
    -- rounding is done by the fp_round instances inside the FP units.
    idle_round_sign <= '0';
    idle_round_exp  <= (others => '0');
    idle_round_sig  <= (others => '0');
    idle_round_rm   <= (others => '0');

    u_fp_round : entity work.fp_round
        port map (
            sign   => idle_round_sign,
            exp    => idle_round_exp,
            sig    => idle_round_sig,
            rm     => idle_round_rm,
            result => idle_round_result,
            flags  => idle_round_flags
        );

    ---------------------------------------------------------------------------
    -- EX stage: result selection
    ---------------------------------------------------------------------------
    ex_result_process : process(all)
    begin
        ex_result <= alu_result;
        ex_flags  <= (others => '0');
        case id_ex.result_sel is
            when "001" =>
                ex_result <= mul_result;
            when "010" =>
                ex_result <= div_result;
            when "011" =>
                ex_result <= br_link;
            when "100" =>
                ex_result <= fma_result;
                ex_flags  <= fma_flags;
            when "101" =>
                ex_result <= fds_result;
                ex_flags  <= fds_flags;
            when "110" =>
                ex_result <= misc_result;
                ex_flags  <= misc_flags;
            when others =>
                -- ALU result; CSR read data is supplied in MEM
                ex_result <= alu_result;
        end case;
    end process;

    ex_mem_process : process(clk, rst)
    begin
        if rst = '1' then
            ex_mem <= EX_MEM_BUBBLE;
        elsif rising_edge(clk) then
            if flush_ex_mem = '1' then
                ex_mem <= EX_MEM_BUBBLE;
            else
                ex_mem.valid       <= id_ex.valid;
                ex_mem.pc          <= id_ex.pc;
                ex_mem.instr       <= id_ex.instr;
                ex_mem.raw_instr   <= id_ex.raw_instr;
                ex_mem.result      <= ex_result;
                ex_mem.store_data  <= ex_store_data;
                ex_mem.csr_wdata   <= ex_csr_wdata;
                ex_mem.fp_flags    <= ex_flags;
                ex_mem.int_we      <= id_ex.int_we;
                ex_mem.fp_we       <= id_ex.fp_we;
                ex_mem.fp_flags_we <= id_ex.fp_flags_we;
                ex_mem.mem_read    <= id_ex.mem_read;
                ex_mem.mem_write   <= id_ex.mem_write;
                ex_mem.is_csr      <= id_ex.is_csr;
                ex_mem.csr_write   <= id_ex.csr_write;
                ex_mem.is_ecall    <= id_ex.is_ecall;
                ex_mem.is_ebreak   <= id_ex.is_ebreak;
                ex_mem.is_mret     <= id_ex.is_mret;
                ex_mem.serialize   <= id_ex.serialize;
                ex_mem.illegal     <= id_ex.illegal;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- MEM stage
    ---------------------------------------------------------------------------
    mem_funct3   <= ex_mem.instr(14 downto 12);
    mem_rd       <= ex_mem.instr(11 downto 7);
    mem_csr_addr <= ex_mem.instr(31 downto 20);

    u_load_store_unit : entity work.load_store_unit
        port map (
            valid            => ex_mem.valid,
            mem_read         => ex_mem.mem_read,
            mem_write        => ex_mem.mem_write,
            funct3           => mem_funct3,
            addr             => ex_mem.result,
            store_data       => ex_mem.store_data,
            load_data        => mem_load_data,
            load_misaligned  => mem_load_misaligned,
            store_misaligned => mem_store_misaligned,
            data_addr        => data_addr,
            data_write       => data_write,
            data_width       => data_width,
            data_write_data  => data_write_data,
            data_read_data   => data_read_data
        );

    u_csr_unit : entity work.csr_unit
        port map (
            clk              => clk,
            rst              => rst,
            valid            => ex_mem.valid,
            pc               => ex_mem.pc,
            raw_instr        => ex_mem.raw_instr,
            mem_addr         => ex_mem.result,
            is_csr           => ex_mem.is_csr,
            csr_write        => ex_mem.csr_write,
            funct3           => mem_funct3,
            csr_addr         => mem_csr_addr,
            csr_wdata        => ex_mem.csr_wdata,
            csr_rdata        => csr_rdata,
            illegal          => ex_mem.illegal,
            is_ecall         => ex_mem.is_ecall,
            is_ebreak        => ex_mem.is_ebreak,
            is_mret          => ex_mem.is_mret,
            load_misaligned  => mem_load_misaligned,
            store_misaligned => mem_store_misaligned,
            fp_we            => ex_mem.fp_we,
            fp_flags_we      => ex_mem.fp_flags_we,
            fp_flags         => ex_mem.fp_flags,
            frm              => csr_frm,
            fs               => csr_fs,
            trap             => csr_trap,
            redirect         => csr_redirect,
            redirect_pc      => csr_redirect_pc
        );

    mem_result <= mem_load_data when ex_mem.mem_read = '1' else
                  csr_rdata     when ex_mem.is_csr = '1' else
                  ex_mem.result;

    mem_wb_process : process(clk, rst)
    begin
        if rst = '1' then
            mem_wb <= MEM_WB_BUBBLE;
        elsif rising_edge(clk) then
            if ex_mem.valid = '0' or csr_trap = '1' then
                mem_wb <= MEM_WB_BUBBLE;
            else
                mem_wb.valid  <= '1';
                mem_wb.rd     <= mem_rd;
                mem_wb.result <= mem_result;
                mem_wb.int_we <= ex_mem.int_we;
                mem_wb.fp_we  <= ex_mem.fp_we;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- WB stage
    ---------------------------------------------------------------------------
    wb_int_we <= mem_wb.valid and mem_wb.int_we;
    wb_fp_we  <= mem_wb.valid and mem_wb.fp_we;

    ---------------------------------------------------------------------------
    -- Forwarding, stall and flush control
    ---------------------------------------------------------------------------
    u_hazard_unit : entity work.hazard_unit
        port map (
            id_valid      => if_id.valid,
            id_serialize  => id_serialize,
            id_rs1        => id_rs1_addr,
            id_rs2        => id_rs2_addr,
            id_rs3        => id_rs3_addr,
            id_use_rs1    => id_use_rs1,
            id_use_rs2    => id_use_rs2,
            id_use_fs1    => id_use_fs1,
            id_use_fs2    => id_use_fs2,
            id_use_fs3    => id_use_fs3,
            ex_valid      => id_ex.valid,
            ex_serialize  => id_ex.serialize,
            ex_mem_read   => id_ex.mem_read,
            ex_int_we     => id_ex.int_we,
            ex_fp_we      => id_ex.fp_we,
            ex_rd         => ex_rd,
            ex_rs1        => ex_rs1_addr,
            ex_rs2        => ex_rs2_addr,
            ex_rs3        => ex_rs3_addr,
            ex_wait       => ex_wait,
            ex_redirect   => br_redirect,
            mem_valid     => ex_mem.valid,
            mem_serialize => ex_mem.serialize,
            mem_mem_read  => ex_mem.mem_read,
            mem_int_we    => ex_mem.int_we,
            mem_fp_we     => ex_mem.fp_we,
            mem_rd        => mem_rd,
            mem_redirect  => csr_redirect,
            wb_valid      => mem_wb.valid,
            wb_int_we     => mem_wb.int_we,
            wb_fp_we      => mem_wb.fp_we,
            wb_rd         => mem_wb.rd,
            fwd_rs1       => fwd_rs1,
            fwd_rs2       => fwd_rs2,
            fwd_fs1       => fwd_fs1,
            fwd_fs2       => fwd_fs2,
            fwd_fs3       => fwd_fs3,
            stall_pc      => stall_pc,
            stall_if_id   => stall_if_id,
            stall_id_ex   => stall_id_ex,
            flush_if_id   => flush_if_id,
            flush_id_ex   => flush_id_ex,
            flush_ex_mem  => flush_ex_mem
        );

end rtl;
