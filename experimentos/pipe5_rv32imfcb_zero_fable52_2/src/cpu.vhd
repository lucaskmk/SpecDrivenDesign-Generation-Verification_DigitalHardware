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

    constant NOP_INSTR : std_logic_vector(31 downto 0) := x"00000013";
    constant ZERO32    : std_logic_vector(31 downto 0) := (others => '0');

    -- IF/ID pipeline register
    type ifid_t is record
        valid : std_logic;
        pc    : std_logic_vector(31 downto 0);
        instr : std_logic_vector(31 downto 0);
        raw   : std_logic_vector(31 downto 0);
        is_c  : std_logic;
        c_ill : std_logic;
    end record;

    constant IFID_BUBBLE : ifid_t := (
        valid => '0',
        pc    => (others => '0'),
        instr => NOP_INSTR,
        raw   => NOP_INSTR,
        is_c  => '0',
        c_ill => '0'
    );

    -- ID/EX pipeline register
    type idex_t is record
        valid     : std_logic;
        pc        : std_logic_vector(31 downto 0);
        instr     : std_logic_vector(31 downto 0);
        raw       : std_logic_vector(31 downto 0);
        is_c      : std_logic;
        illegal   : std_logic;
        rs1       : std_logic_vector(4 downto 0);
        rs2       : std_logic_vector(4 downto 0);
        rs3       : std_logic_vector(4 downto 0);
        rd        : std_logic_vector(4 downto 0);
        a         : std_logic_vector(31 downto 0);
        b         : std_logic_vector(31 downto 0);
        c         : std_logic_vector(31 downto 0);
        imm       : std_logic_vector(31 downto 0);
        rm        : std_logic_vector(2 downto 0);
        rs1_fp    : std_logic;
        rs2_fp    : std_logic;
        reg_write : std_logic;
        fp_write  : std_logic;
        mem_read  : std_logic;
        mem_write : std_logic;
        src_a_pc  : std_logic;
        src_b_imm : std_logic;
        is_branch : std_logic;
        is_jal    : std_logic;
        is_jalr   : std_logic;
        use_div   : std_logic;
        use_am    : std_logic;
        use_ds    : std_logic;
        use_cc    : std_logic;
        is_csr    : std_logic;
        is_ecall  : std_logic;
        is_ebreak : std_logic;
        is_mret   : std_logic;
        serial    : std_logic;
    end record;

    constant IDEX_BUBBLE : idex_t := (
        valid     => '0',
        pc        => (others => '0'),
        instr     => NOP_INSTR,
        raw       => NOP_INSTR,
        is_c      => '0',
        illegal   => '0',
        rs1       => (others => '0'),
        rs2       => (others => '0'),
        rs3       => (others => '0'),
        rd        => (others => '0'),
        a         => (others => '0'),
        b         => (others => '0'),
        c         => (others => '0'),
        imm       => (others => '0'),
        rm        => (others => '0'),
        rs1_fp    => '0',
        rs2_fp    => '0',
        reg_write => '0',
        fp_write  => '0',
        mem_read  => '0',
        mem_write => '0',
        src_a_pc  => '0',
        src_b_imm => '0',
        is_branch => '0',
        is_jal    => '0',
        is_jalr   => '0',
        use_div   => '0',
        use_am    => '0',
        use_ds    => '0',
        use_cc    => '0',
        is_csr    => '0',
        is_ecall  => '0',
        is_ebreak => '0',
        is_mret   => '0',
        serial    => '0'
    );

    -- EX/MEM pipeline register
    type exmem_t is record
        valid          : std_logic;
        pc             : std_logic_vector(31 downto 0);
        instr          : std_logic_vector(31 downto 0);
        raw            : std_logic_vector(31 downto 0);
        is_c           : std_logic;
        illegal        : std_logic;
        rd             : std_logic_vector(4 downto 0);
        result         : std_logic_vector(31 downto 0);
        store_data     : std_logic_vector(31 downto 0);
        reg_write      : std_logic;
        fp_write       : std_logic;
        mem_read       : std_logic;
        mem_write      : std_logic;
        is_csr         : std_logic;
        is_ecall       : std_logic;
        is_ebreak      : std_logic;
        is_mret        : std_logic;
        serial         : std_logic;
        fp_flags_valid : std_logic;
        fp_flags       : std_logic_vector(4 downto 0);
    end record;

    constant EXMEM_BUBBLE : exmem_t := (
        valid          => '0',
        pc             => (others => '0'),
        instr          => NOP_INSTR,
        raw            => NOP_INSTR,
        is_c           => '0',
        illegal        => '0',
        rd             => (others => '0'),
        result         => (others => '0'),
        store_data     => (others => '0'),
        reg_write      => '0',
        fp_write       => '0',
        mem_read       => '0',
        mem_write      => '0',
        is_csr         => '0',
        is_ecall       => '0',
        is_ebreak      => '0',
        is_mret        => '0',
        serial         => '0',
        fp_flags_valid => '0',
        fp_flags       => (others => '0')
    );

    -- MEM/WB pipeline register
    type memwb_t is record
        valid     : std_logic;
        pc        : std_logic_vector(31 downto 0);
        raw       : std_logic_vector(31 downto 0);
        is_c      : std_logic;
        rd        : std_logic_vector(4 downto 0);
        wdata     : std_logic_vector(31 downto 0);
        reg_write : std_logic;
        fp_write  : std_logic;
    end record;

    constant MEMWB_BUBBLE : memwb_t := (
        valid     => '0',
        pc        => (others => '0'),
        raw       => NOP_INSTR,
        is_c      => '0',
        rd        => (others => '0'),
        wdata     => (others => '0'),
        reg_write => '0',
        fp_write  => '0'
    );

    signal pc_reg  : std_logic_vector(31 downto 0);
    signal pc_next : std_logic_vector(31 downto 0);

    signal ifid  : ifid_t;
    signal idex  : idex_t;
    signal exmem : exmem_t;
    signal memwb : memwb_t;

    -- IF
    signal if_instr  : std_logic_vector(31 downto 0);
    signal if_is_c   : std_logic;
    signal if_c_ill  : std_logic;
    signal if_raw    : std_logic_vector(31 downto 0);

    -- ID / decoder
    signal dec_rs1, dec_rs2, dec_rs3, dec_rd : std_logic_vector(4 downto 0);
    signal dec_imm : std_logic_vector(31 downto 0);
    signal dec_rm  : std_logic_vector(2 downto 0);
    signal dec_rs1_int_used, dec_rs2_int_used : std_logic;
    signal dec_rs1_fp_used, dec_rs2_fp_used, dec_rs3_fp_used : std_logic;
    signal dec_reg_write, dec_fp_write, dec_mem_read, dec_mem_write : std_logic;
    signal dec_src_a_pc, dec_src_b_imm : std_logic;
    signal dec_is_branch, dec_is_jal, dec_is_jalr : std_logic;
    signal dec_use_div, dec_use_am, dec_use_ds, dec_use_cc : std_logic;
    signal dec_is_csr, dec_is_ecall, dec_is_ebreak, dec_is_mret : std_logic;
    signal dec_serial, dec_illegal : std_logic;

    signal int_rdata1, int_rdata2 : std_logic_vector(31 downto 0);
    signal fp_rdata1, fp_rdata2, fp_rdata3 : std_logic_vector(31 downto 0);
    signal id_a, id_b : std_logic_vector(31 downto 0);

    -- EX
    signal fwd_a, fwd_b, fwd_c : std_logic_vector(1 downto 0);
    signal op_a, op_b, op_c : std_logic_vector(31 downto 0);
    signal alu_a, alu_b, alu_result : std_logic_vector(31 downto 0);
    signal ex_funct3 : std_logic_vector(2 downto 0);
    signal ex_funct7 : std_logic_vector(6 downto 0);
    signal ex_opcode : std_logic_vector(6 downto 0);
    signal ex_rs2_field : std_logic_vector(4 downto 0);
    signal br_taken : std_logic;
    signal br_target, br_link : std_logic_vector(31 downto 0);
    signal ex_redirect : std_logic;
    signal ex_redirect_eff : std_logic;

    signal div_start, div_busy, div_done : std_logic;
    signal div_result : std_logic_vector(31 downto 0);
    signal am_start, am_busy, am_done : std_logic;
    signal am_result : std_logic_vector(31 downto 0);
    signal am_flags : std_logic_vector(4 downto 0);
    signal ds_start, ds_busy, ds_done, ds_is_sqrt : std_logic;
    signal ds_result : std_logic_vector(31 downto 0);
    signal ds_flags : std_logic_vector(4 downto 0);
    signal cc_result : std_logic_vector(31 downto 0);
    signal cc_flags : std_logic_vector(4 downto 0);
    signal exec_busy : std_logic;
    signal ex_csr_wdata : std_logic_vector(31 downto 0);
    signal ex_result : std_logic_vector(31 downto 0);
    signal ex_fp_flags : std_logic_vector(4 downto 0);
    signal ex_fp_flags_valid : std_logic;

    -- Stand-alone fp_round instance (structural requirement)
    signal fpr_sign : std_logic;
    signal fpr_exp : signed(11 downto 0);
    signal fpr_sig : std_logic_vector(26 downto 0);
    signal fpr_result : std_logic_vector(31 downto 0);
    signal fpr_flags : std_logic_vector(4 downto 0);

    -- MEM
    signal mem_funct3 : std_logic_vector(2 downto 0);
    signal mem_read_q, mem_write_q : std_logic;
    signal lsu_width : std_logic_vector(1 downto 0);
    signal lsu_store_data, lsu_load_data : std_logic_vector(31 downto 0);
    signal mis_load, mis_store : std_logic;
    signal exc_valid : std_logic;
    signal exc_cause : std_logic_vector(4 downto 0);
    signal exc_tval : std_logic_vector(31 downto 0);
    signal csr_op : std_logic_vector(2 downto 0);
    signal csr_addr : std_logic_vector(11 downto 0);
    signal csr_src_zero : std_logic;
    signal csr_rdata : std_logic_vector(31 downto 0);
    signal trap_taken : std_logic;
    signal mem_redirect : std_logic;
    signal redirect_pc : std_logic_vector(31 downto 0);
    signal csr_frm : std_logic_vector(2 downto 0);
    signal csr_fs_off : std_logic;
    signal mem_wdata : std_logic_vector(31 downto 0);
    signal mem_reg_write_h, mem_fp_write_h : std_logic;

    -- Hazard outputs
    signal stall_pc, stall_if_id, stall_id_ex : std_logic;
    signal flush_if_id, flush_id_ex, flush_ex_mem, unit_flush : std_logic;

begin

    ------------------------------------------------------------------
    -- IF
    ------------------------------------------------------------------
    instr_addr <= pc_reg;

    u_c_decompress : entity work.c_decompress
        port map (
            instr_in      => instr_data,
            instr_out     => if_instr,
            is_compressed => if_is_c,
            illegal       => if_c_ill
        );

    if_raw <= (x"0000" & instr_data(15 downto 0)) when if_is_c = '1' else instr_data;

    ex_redirect_eff <= ex_redirect and not exec_busy;

    pc_next_proc : process(pc_reg, mem_redirect, redirect_pc, ex_redirect_eff,
                           br_target, stall_pc, if_is_c)
    begin
        if mem_redirect = '1' then
            pc_next <= redirect_pc;
        elsif ex_redirect_eff = '1' then
            pc_next <= br_target;
        elsif stall_pc = '1' then
            pc_next <= pc_reg;
        elsif if_is_c = '1' then
            pc_next <= std_logic_vector(unsigned(pc_reg) + 2);
        else
            pc_next <= std_logic_vector(unsigned(pc_reg) + 4);
        end if;
    end process;

    ------------------------------------------------------------------
    -- ID
    ------------------------------------------------------------------
    u_decoder : entity work.decoder
        port map (
            instr            => ifid.instr,
            c_illegal        => ifid.c_ill,
            frm              => csr_frm,
            fs_off           => csr_fs_off,
            rs1              => dec_rs1,
            rs2              => dec_rs2,
            rs3              => dec_rs3,
            rd               => dec_rd,
            imm              => dec_imm,
            rm               => dec_rm,
            rs1_int_used     => dec_rs1_int_used,
            rs2_int_used     => dec_rs2_int_used,
            rs1_fp_used      => dec_rs1_fp_used,
            rs2_fp_used      => dec_rs2_fp_used,
            rs3_fp_used      => dec_rs3_fp_used,
            reg_write        => dec_reg_write,
            fp_write         => dec_fp_write,
            mem_read         => dec_mem_read,
            mem_write        => dec_mem_write,
            src_a_pc         => dec_src_a_pc,
            src_b_imm        => dec_src_b_imm,
            is_branch        => dec_is_branch,
            is_jal           => dec_is_jal,
            is_jalr          => dec_is_jalr,
            use_div          => dec_use_div,
            use_fpu_addmul   => dec_use_am,
            use_fpu_divsqrt  => dec_use_ds,
            use_fpu_convcmp  => dec_use_cc,
            is_csr           => dec_is_csr,
            is_ecall         => dec_is_ecall,
            is_ebreak        => dec_is_ebreak,
            is_mret          => dec_is_mret,
            is_system_serial => dec_serial,
            illegal          => dec_illegal
        );

    u_regfile : entity work.regfile
        port map (
            clk    => clk,
            rst    => rst,
            raddr1 => dec_rs1,
            raddr2 => dec_rs2,
            rdata1 => int_rdata1,
            rdata2 => int_rdata2,
            we     => memwb.reg_write,
            waddr  => memwb.rd,
            wdata  => memwb.wdata
        );

    u_fp_regfile : entity work.fp_regfile
        port map (
            clk    => clk,
            rst    => rst,
            raddr1 => dec_rs1,
            raddr2 => dec_rs2,
            raddr3 => dec_rs3,
            rdata1 => fp_rdata1,
            rdata2 => fp_rdata2,
            rdata3 => fp_rdata3,
            we     => memwb.fp_write,
            waddr  => memwb.rd,
            wdata  => memwb.wdata
        );

    id_a <= fp_rdata1 when dec_rs1_fp_used = '1' else int_rdata1;
    id_b <= fp_rdata2 when dec_rs2_fp_used = '1' else int_rdata2;

    ------------------------------------------------------------------
    -- Hazard / forwarding control
    ------------------------------------------------------------------
    mem_reg_write_h <= exmem.valid and exmem.reg_write;
    mem_fp_write_h  <= exmem.valid and exmem.fp_write;

    u_hazard_unit : entity work.hazard_unit
        port map (
            id_rs1          => dec_rs1,
            id_rs2          => dec_rs2,
            id_rs3          => dec_rs3,
            id_rs1_int_used => dec_rs1_int_used,
            id_rs2_int_used => dec_rs2_int_used,
            id_rs1_fp_used  => dec_rs1_fp_used,
            id_rs2_fp_used  => dec_rs2_fp_used,
            id_rs3_fp_used  => dec_rs3_fp_used,
            id_valid        => ifid.valid,
            id_serial       => dec_serial,
            ex_rs1          => idex.rs1,
            ex_rs2          => idex.rs2,
            ex_rs3          => idex.rs3,
            ex_rs1_fp       => idex.rs1_fp,
            ex_rs2_fp       => idex.rs2_fp,
            ex_rd           => idex.rd,
            ex_reg_write    => idex.reg_write,
            ex_fp_write     => idex.fp_write,
            ex_mem_read     => idex.mem_read,
            ex_valid        => idex.valid,
            ex_serial       => idex.serial,
            mem_rd          => exmem.rd,
            mem_reg_write   => mem_reg_write_h,
            mem_fp_write    => mem_fp_write_h,
            mem_valid       => exmem.valid,
            mem_serial      => exmem.serial,
            wb_rd           => memwb.rd,
            wb_reg_write    => memwb.reg_write,
            wb_fp_write     => memwb.fp_write,
            exec_busy       => exec_busy,
            ex_redirect     => ex_redirect,
            mem_redirect    => mem_redirect,
            fwd_a           => fwd_a,
            fwd_b           => fwd_b,
            fwd_c           => fwd_c,
            stall_pc        => stall_pc,
            stall_if_id     => stall_if_id,
            stall_id_ex     => stall_id_ex,
            flush_if_id     => flush_if_id,
            flush_id_ex     => flush_id_ex,
            flush_ex_mem    => flush_ex_mem,
            unit_flush      => unit_flush
        );

    ------------------------------------------------------------------
    -- EX
    ------------------------------------------------------------------
    with fwd_a select op_a <=
        exmem.result when "01",
        memwb.wdata  when "10",
        idex.a       when others;

    with fwd_b select op_b <=
        exmem.result when "01",
        memwb.wdata  when "10",
        idex.b       when others;

    with fwd_c select op_c <=
        exmem.result when "01",
        memwb.wdata  when "10",
        idex.c       when others;

    alu_a <= idex.pc  when idex.src_a_pc = '1'  else op_a;
    alu_b <= idex.imm when idex.src_b_imm = '1' else op_b;

    ex_opcode    <= idex.instr(6 downto 0);
    ex_funct3    <= idex.instr(14 downto 12);
    ex_funct7    <= idex.instr(31 downto 25);
    ex_rs2_field <= idex.instr(24 downto 20);

    u_alu : entity work.alu
        port map (
            instr  => idex.instr,
            a      => alu_a,
            b      => alu_b,
            result => alu_result
        );

    u_branch_unit : entity work.branch_unit
        port map (
            pc            => idex.pc,
            imm           => idex.imm,
            rs1_data      => op_a,
            rs2_data      => op_b,
            funct3        => ex_funct3,
            is_branch     => idex.is_branch,
            is_jal        => idex.is_jal,
            is_jalr       => idex.is_jalr,
            is_compressed => idex.is_c,
            taken         => br_taken,
            target        => br_target,
            link          => br_link
        );

    ex_redirect <= idex.valid and br_taken;

    div_start <= idex.valid and idex.use_div and (not div_busy) and (not div_done);
    am_start  <= idex.valid and idex.use_am and (not am_busy) and (not am_done);
    ds_start  <= idex.valid and idex.use_ds and (not ds_busy) and (not ds_done);
    ds_is_sqrt <= '1' when ex_funct7 = "0101100" else '0';

    exec_busy <= idex.valid and
                 ((idex.use_div and not div_done) or
                  (idex.use_am and not am_done) or
                  (idex.use_ds and not ds_done));

    u_divider : entity work.divider
        port map (
            clk    => clk,
            rst    => rst,
            flush  => unit_flush,
            start  => div_start,
            funct3 => ex_funct3,
            a      => op_a,
            b      => op_b,
            busy   => div_busy,
            done   => div_done,
            result => div_result
        );

    u_fpu_addmul : entity work.fpu_addmul
        port map (
            clk    => clk,
            rst    => rst,
            flush  => unit_flush,
            start  => am_start,
            opcode => ex_opcode,
            funct7 => ex_funct7,
            rm     => idex.rm,
            a      => op_a,
            b      => op_b,
            c      => op_c,
            busy   => am_busy,
            done   => am_done,
            result => am_result,
            flags  => am_flags
        );

    u_fpu_divsqrt : entity work.fpu_divsqrt
        port map (
            clk     => clk,
            rst     => rst,
            flush   => unit_flush,
            start   => ds_start,
            is_sqrt => ds_is_sqrt,
            rm      => idex.rm,
            a       => op_a,
            b       => op_b,
            busy    => ds_busy,
            done    => ds_done,
            result  => ds_result,
            flags   => ds_flags
        );

    u_fpu_convcmp : entity work.fpu_convcmp
        port map (
            funct7    => ex_funct7,
            funct3    => ex_funct3,
            rs2_field => ex_rs2_field,
            rm        => idex.rm,
            a         => op_a,
            b         => op_b,
            int_in    => op_a,
            result    => cc_result,
            flags     => cc_flags
        );

    -- Top-level fp_round instance required by the fixed decomposition.
    -- It is driven with a zero magnitude; its outputs are not consumed.
    fpr_sign <= '0';
    fpr_exp  <= (others => '0');
    fpr_sig  <= (others => '0');

    u_fp_round : entity work.fp_round
        port map (
            sign   => fpr_sign,
            exp    => fpr_exp,
            sig    => fpr_sig,
            rm     => idex.rm,
            result => fpr_result,
            flags  => fpr_flags
        );

    ex_csr_wdata <= op_a when idex.instr(14) = '0'
                    else (x"000000" & "000" & idex.instr(19 downto 15));

    ex_result_proc : process(idex, br_link, div_result, am_result, ds_result,
                             cc_result, ex_csr_wdata, alu_result, am_flags,
                             ds_flags, cc_flags)
    begin
        ex_fp_flags <= (others => '0');
        ex_fp_flags_valid <= '0';
        if idex.is_jal = '1' or idex.is_jalr = '1' then
            ex_result <= br_link;
        elsif idex.use_div = '1' then
            ex_result <= div_result;
        elsif idex.use_am = '1' then
            ex_result <= am_result;
            ex_fp_flags <= am_flags;
            ex_fp_flags_valid <= '1';
        elsif idex.use_ds = '1' then
            ex_result <= ds_result;
            ex_fp_flags <= ds_flags;
            ex_fp_flags_valid <= '1';
        elsif idex.use_cc = '1' then
            ex_result <= cc_result;
            ex_fp_flags <= cc_flags;
            ex_fp_flags_valid <= '1';
        elsif idex.is_csr = '1' then
            ex_result <= ex_csr_wdata;
        else
            ex_result <= alu_result;
        end if;
    end process;

    ------------------------------------------------------------------
    -- MEM
    ------------------------------------------------------------------
    mem_funct3  <= exmem.instr(14 downto 12);
    mem_read_q  <= exmem.valid and exmem.mem_read;
    mem_write_q <= exmem.valid and exmem.mem_write;

    u_load_store_unit : entity work.load_store_unit
        port map (
            funct3           => mem_funct3,
            addr             => exmem.result,
            mem_read         => mem_read_q,
            mem_write        => mem_write_q,
            store_data_in    => exmem.store_data,
            read_data        => data_read_data,
            data_width       => lsu_width,
            store_data_out   => lsu_store_data,
            load_data        => lsu_load_data,
            misaligned_load  => mis_load,
            misaligned_store => mis_store
        );

    data_addr       <= exmem.result;
    data_width      <= lsu_width;
    data_write_data <= lsu_store_data;
    data_write      <= exmem.valid and exmem.mem_write and (not trap_taken) and (not rst);

    exc_proc : process(exmem, mis_load, mis_store)
    begin
        exc_valid <= '0';
        exc_cause <= "00010";
        exc_tval  <= (others => '0');
        if exmem.illegal = '1' then
            exc_valid <= '1';
            exc_cause <= "00010";
            exc_tval  <= exmem.raw;
        elsif exmem.is_ebreak = '1' then
            exc_valid <= '1';
            exc_cause <= "00011";
            exc_tval  <= exmem.pc;
        elsif exmem.is_ecall = '1' then
            exc_valid <= '1';
            exc_cause <= "01011";
            exc_tval  <= (others => '0');
        elsif mis_load = '1' then
            exc_valid <= '1';
            exc_cause <= "00100";
            exc_tval  <= exmem.result;
        elsif mis_store = '1' then
            exc_valid <= '1';
            exc_cause <= "00110";
            exc_tval  <= exmem.result;
        elsif exmem.is_csr = '1' then
            -- CSR-illegal traps are detected inside csr_unit; supply mtval.
            exc_tval  <= exmem.raw;
        end if;
    end process;

    csr_op       <= exmem.instr(14 downto 12);
    csr_addr     <= exmem.instr(31 downto 20);
    csr_src_zero <= '1' when exmem.instr(19 downto 15) = "00000" else '0';

    u_csr_unit : entity work.csr_unit
        port map (
            clk            => clk,
            rst            => rst,
            valid          => exmem.valid,
            pc             => exmem.pc,
            exc_valid      => exc_valid,
            exc_cause      => exc_cause,
            exc_tval       => exc_tval,
            mret           => exmem.is_mret,
            csr_en         => exmem.is_csr,
            csr_op         => csr_op,
            csr_addr       => csr_addr,
            csr_wdata      => exmem.result,
            csr_src_zero   => csr_src_zero,
            fp_flags_valid => exmem.fp_flags_valid,
            fp_flags       => exmem.fp_flags,
            fp_dirty       => exmem.fp_write,
            csr_rdata      => csr_rdata,
            trap_taken     => trap_taken,
            redirect       => mem_redirect,
            redirect_pc    => redirect_pc,
            frm            => csr_frm,
            fs_off         => csr_fs_off
        );

    mem_wdata <= csr_rdata     when exmem.is_csr = '1' else
                 lsu_load_data when exmem.mem_read = '1' else
                 exmem.result;

    ------------------------------------------------------------------
    -- Pipeline registers and PC
    ------------------------------------------------------------------
    seq_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
            ifid   <= IFID_BUBBLE;
            idex   <= IDEX_BUBBLE;
            exmem  <= EXMEM_BUBBLE;
            memwb  <= MEMWB_BUBBLE;
        elsif rising_edge(clk) then
            pc_reg <= pc_next;

            -- IF/ID
            if flush_if_id = '1' then
                ifid <= IFID_BUBBLE;
            elsif stall_if_id = '0' then
                ifid.valid <= '1';
                ifid.pc    <= pc_reg;
                ifid.instr <= if_instr;
                ifid.raw   <= if_raw;
                ifid.is_c  <= if_is_c;
                ifid.c_ill <= if_c_ill;
            end if;

            -- ID/EX
            if flush_id_ex = '1' then
                idex <= IDEX_BUBBLE;
            elsif stall_id_ex = '0' then
                if ifid.valid = '1' then
                    idex.valid     <= '1';
                    idex.pc        <= ifid.pc;
                    idex.instr     <= ifid.instr;
                    idex.raw       <= ifid.raw;
                    idex.is_c      <= ifid.is_c;
                    idex.illegal   <= dec_illegal;
                    idex.rs1       <= dec_rs1;
                    idex.rs2       <= dec_rs2;
                    idex.rs3       <= dec_rs3;
                    idex.rd        <= dec_rd;
                    idex.a         <= id_a;
                    idex.b         <= id_b;
                    idex.c         <= fp_rdata3;
                    idex.imm       <= dec_imm;
                    idex.rm        <= dec_rm;
                    idex.rs1_fp    <= dec_rs1_fp_used;
                    idex.rs2_fp    <= dec_rs2_fp_used;
                    idex.reg_write <= dec_reg_write;
                    idex.fp_write  <= dec_fp_write;
                    idex.mem_read  <= dec_mem_read;
                    idex.mem_write <= dec_mem_write;
                    idex.src_a_pc  <= dec_src_a_pc;
                    idex.src_b_imm <= dec_src_b_imm;
                    idex.is_branch <= dec_is_branch;
                    idex.is_jal    <= dec_is_jal;
                    idex.is_jalr   <= dec_is_jalr;
                    idex.use_div   <= dec_use_div;
                    idex.use_am    <= dec_use_am;
                    idex.use_ds    <= dec_use_ds;
                    idex.use_cc    <= dec_use_cc;
                    idex.is_csr    <= dec_is_csr;
                    idex.is_ecall  <= dec_is_ecall;
                    idex.is_ebreak <= dec_is_ebreak;
                    idex.is_mret   <= dec_is_mret;
                    idex.serial    <= dec_serial;
                else
                    idex <= IDEX_BUBBLE;
                end if;
            end if;

            -- EX/MEM
            if flush_ex_mem = '1' or idex.valid = '0' then
                exmem <= EXMEM_BUBBLE;
            else
                exmem.valid          <= '1';
                exmem.pc             <= idex.pc;
                exmem.instr          <= idex.instr;
                exmem.raw            <= idex.raw;
                exmem.is_c           <= idex.is_c;
                exmem.illegal        <= idex.illegal;
                exmem.rd             <= idex.rd;
                exmem.result         <= ex_result;
                exmem.store_data     <= op_b;
                exmem.reg_write      <= idex.reg_write;
                exmem.fp_write       <= idex.fp_write;
                exmem.mem_read       <= idex.mem_read;
                exmem.mem_write      <= idex.mem_write;
                exmem.is_csr         <= idex.is_csr;
                exmem.is_ecall       <= idex.is_ecall;
                exmem.is_ebreak      <= idex.is_ebreak;
                exmem.is_mret        <= idex.is_mret;
                exmem.serial         <= idex.serial;
                exmem.fp_flags_valid <= ex_fp_flags_valid;
                exmem.fp_flags       <= ex_fp_flags;
            end if;

            -- MEM/WB
            if exmem.valid = '1' then
                memwb.valid     <= not trap_taken;
                memwb.pc        <= exmem.pc;
                memwb.raw       <= exmem.raw;
                memwb.is_c      <= exmem.is_c;
                memwb.rd        <= exmem.rd;
                memwb.wdata     <= mem_wdata;
                memwb.reg_write <= exmem.reg_write and not trap_taken;
                memwb.fp_write  <= exmem.fp_write and not trap_taken;
            else
                memwb <= MEMWB_BUBBLE;
            end if;
        end if;
    end process;

end rtl;
