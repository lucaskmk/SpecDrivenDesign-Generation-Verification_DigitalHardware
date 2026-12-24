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

    constant UNIT_MULDIV : std_logic_vector(2 downto 0) := "001";
    constant UNIT_ADDMUL : std_logic_vector(2 downto 0) := "010";
    constant UNIT_DIVSQRT : std_logic_vector(2 downto 0) := "011";
    constant UNIT_MISC : std_logic_vector(2 downto 0) := "100";
    constant UNIT_CSR : std_logic_vector(2 downto 0) := "101";

    type id_ex_t is record
        valid : std_logic;
        pc : std_logic_vector(31 downto 0);
        raw : std_logic_vector(31 downto 0);
        is_compressed : std_logic;
        illegal : std_logic;
        rs1 : std_logic_vector(4 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs3 : std_logic_vector(4 downto 0);
        rd : std_logic_vector(4 downto 0);
        imm : std_logic_vector(31 downto 0);
        op1 : std_logic_vector(31 downto 0);
        op2 : std_logic_vector(31 downto 0);
        op3 : std_logic_vector(31 downto 0);
        use_frs1 : std_logic;
        use_frs2 : std_logic;
        x_we : std_logic;
        f_we : std_logic;
        ex_unit : std_logic_vector(2 downto 0);
        alu_op : std_logic_vector(5 downto 0);
        alu_a_pc : std_logic;
        alu_b_imm : std_logic;
        md_op : std_logic_vector(2 downto 0);
        fp_op : std_logic_vector(4 downto 0);
        is_fp : std_logic;
        uses_rm : std_logic;
        rm : std_logic_vector(2 downto 0);
        is_load : std_logic;
        is_store : std_logic;
        mem_funct3 : std_logic_vector(2 downto 0);
        is_branch : std_logic;
        is_jal : std_logic;
        is_jalr : std_logic;
        csr_op : std_logic_vector(1 downto 0);
        csr_imm : std_logic;
        csr_addr : std_logic_vector(11 downto 0);
        sys_op : std_logic_vector(1 downto 0);
    end record;

    constant ID_EX_BUBBLE : id_ex_t := (
        valid => '0',
        pc => (others => '0'),
        raw => (others => '0'),
        is_compressed => '0',
        illegal => '0',
        rs1 => (others => '0'),
        rs2 => (others => '0'),
        rs3 => (others => '0'),
        rd => (others => '0'),
        imm => (others => '0'),
        op1 => (others => '0'),
        op2 => (others => '0'),
        op3 => (others => '0'),
        use_frs1 => '0',
        use_frs2 => '0',
        x_we => '0',
        f_we => '0',
        ex_unit => (others => '0'),
        alu_op => (others => '0'),
        alu_a_pc => '0',
        alu_b_imm => '0',
        md_op => (others => '0'),
        fp_op => (others => '0'),
        is_fp => '0',
        uses_rm => '0',
        rm => (others => '0'),
        is_load => '0',
        is_store => '0',
        mem_funct3 => (others => '0'),
        is_branch => '0',
        is_jal => '0',
        is_jalr => '0',
        csr_op => (others => '0'),
        csr_imm => '0',
        csr_addr => (others => '0'),
        sys_op => (others => '0')
    );

    signal idex : id_ex_t := ID_EX_BUBBLE;

    -- EX/MEM register
    signal exmem_result : std_logic_vector(31 downto 0);
    signal exmem_store : std_logic_vector(31 downto 0);
    signal exmem_rd : std_logic_vector(4 downto 0);
    signal exmem_funct3 : std_logic_vector(2 downto 0);
    signal exmem_x_we : std_logic;
    signal exmem_f_we : std_logic;
    signal exmem_is_load : std_logic;
    signal exmem_is_store : std_logic;

    -- MEM/WB register
    signal memwb_data : std_logic_vector(31 downto 0);
    signal memwb_rd : std_logic_vector(4 downto 0);
    signal memwb_x_we : std_logic;
    signal memwb_f_we : std_logic;

    -- IF and ID
    signal id_valid : std_logic;
    signal id_pc : std_logic_vector(31 downto 0);
    signal id_raw : std_logic_vector(31 downto 0);
    signal id_instr : std_logic_vector(31 downto 0);
    signal id_is_compressed : std_logic;
    signal dc_illegal : std_logic;
    signal id_raw_saved : std_logic_vector(31 downto 0);

    signal dec_rs1, dec_rs2, dec_rs3, dec_rd : std_logic_vector(4 downto 0);
    signal dec_imm : std_logic_vector(31 downto 0);
    signal dec_use_rs1, dec_use_rs2 : std_logic;
    signal dec_use_frs1, dec_use_frs2, dec_use_frs3 : std_logic;
    signal dec_x_we, dec_f_we : std_logic;
    signal dec_ex_unit : std_logic_vector(2 downto 0);
    signal dec_alu_op : std_logic_vector(5 downto 0);
    signal dec_alu_a_pc, dec_alu_b_imm : std_logic;
    signal dec_md_op : std_logic_vector(2 downto 0);
    signal dec_fp_op : std_logic_vector(4 downto 0);
    signal dec_is_fp, dec_uses_rm : std_logic;
    signal dec_rm : std_logic_vector(2 downto 0);
    signal dec_is_load, dec_is_store : std_logic;
    signal dec_mem_funct3 : std_logic_vector(2 downto 0);
    signal dec_is_branch, dec_is_jal, dec_is_jalr : std_logic;
    signal dec_csr_op : std_logic_vector(1 downto 0);
    signal dec_csr_imm : std_logic;
    signal dec_csr_addr : std_logic_vector(11 downto 0);
    signal dec_sys_op : std_logic_vector(1 downto 0);
    signal dec_illegal : std_logic;

    signal x_rdata1, x_rdata2 : std_logic_vector(31 downto 0);
    signal f_rdata1, f_rdata2, f_rdata3 : std_logic_vector(31 downto 0);
    signal id_op1, id_op2 : std_logic_vector(31 downto 0);

    -- Hazards
    signal hz_id_use_rs1, hz_id_use_rs2 : std_logic;
    signal hz_id_use_frs1, hz_id_use_frs2, hz_id_use_frs3 : std_logic;
    signal hz_ex_is_load, hz_ex_x_we, hz_ex_f_we : std_logic;
    signal fwd_a, fwd_b, fwd_c : std_logic_vector(1 downto 0);
    signal load_use_stall : std_logic;
    signal a_val, b_val, c_val : std_logic_vector(31 downto 0);

    -- EX
    signal alu_sel : std_logic_vector(5 downto 0);
    signal alu_a, alu_b, alu_result : std_logic_vector(31 downto 0);
    signal br_is_branch, br_is_jal, br_is_jalr : std_logic;
    signal br_taken : std_logic;
    signal br_target, br_link : std_logic_vector(31 downto 0);

    signal is_md, is_am, is_ds : std_logic;
    signal md_start, md_busy, md_done : std_logic;
    signal md_result : std_logic_vector(31 downto 0);

    signal am_start, am_busy, am_done, am_sign, am_special : std_logic;
    signal am_exp : signed(11 downto 0);
    signal am_mant : std_logic_vector(26 downto 0);
    signal am_special_result : std_logic_vector(31 downto 0);
    signal am_special_flags : std_logic_vector(4 downto 0);

    signal ds_start, ds_busy, ds_done, ds_sign, ds_special : std_logic;
    signal ds_exp : signed(11 downto 0);
    signal ds_mant : std_logic_vector(26 downto 0);
    signal ds_special_result : std_logic_vector(31 downto 0);
    signal ds_special_flags : std_logic_vector(4 downto 0);

    signal misc_op : std_logic_vector(4 downto 0);
    signal misc_result : std_logic_vector(31 downto 0);
    signal misc_flags : std_logic_vector(4 downto 0);
    signal misc_to_round, misc_sign, misc_special : std_logic;
    signal misc_exp : signed(11 downto 0);
    signal misc_mant : std_logic_vector(26 downto 0);
    signal misc_special_result : std_logic_vector(31 downto 0);
    signal misc_special_flags : std_logic_vector(4 downto 0);

    signal fr_sign, fr_special : std_logic;
    signal fr_exp : signed(11 downto 0);
    signal fr_mant : std_logic_vector(26 downto 0);
    signal fr_special_result : std_logic_vector(31 downto 0);
    signal fr_special_flags : std_logic_vector(4 downto 0);
    signal fr_result : std_logic_vector(31 downto 0);
    signal fr_flags : std_logic_vector(4 downto 0);
    signal eff_rm : std_logic_vector(2 downto 0);

    signal ex_misaligned : std_logic;
    signal lsu_width : std_logic_vector(1 downto 0);
    signal lsu_write_data : std_logic_vector(31 downto 0);
    signal load_result : std_logic_vector(31 downto 0);

    signal csr_valid, csr_src_nonzero, csr_illegal : std_logic;
    signal csr_wdata, csr_rdata : std_logic_vector(31 downto 0);
    signal trap_take, mret_take : std_logic;
    signal trap_cause : std_logic_vector(3 downto 0);
    signal trap_tval : std_logic_vector(31 downto 0);
    signal fflags_we, fp_dirty, retire : std_logic;
    signal fflags_in : std_logic_vector(4 downto 0);
    signal trap_vector, mepc_value : std_logic_vector(31 downto 0);
    signal frm_value : std_logic_vector(2 downto 0);
    signal fs_off : std_logic;

    signal unit_done, ex_stall, ex_commit : std_logic;
    signal pipe_stall, redirect : std_logic;
    signal redirect_pc : std_logic_vector(31 downto 0);
    signal ex_result : std_logic_vector(31 downto 0);
    signal mem_value : std_logic_vector(31 downto 0);

begin

    ---------------------------------------------------------------------------
    -- IF
    ---------------------------------------------------------------------------
    pipe_stall <= ex_stall or load_use_stall;

    u_fetch_unit : entity work.fetch_unit
        port map (
            clk => clk,
            rst => rst,
            stall => pipe_stall,
            redirect => redirect,
            redirect_pc => redirect_pc,
            instr_data => instr_data,
            instr_addr => instr_addr,
            id_valid => id_valid,
            id_pc => id_pc,
            id_raw => id_raw
        );

    ---------------------------------------------------------------------------
    -- ID
    ---------------------------------------------------------------------------
    u_decompressor : entity work.decompressor
        port map (
            raw => id_raw,
            instr_out => id_instr,
            is_compressed => id_is_compressed,
            illegal => dc_illegal
        );

    u_decoder : entity work.decoder
        port map (
            instr => id_instr,
            rs1 => dec_rs1,
            rs2 => dec_rs2,
            rs3 => dec_rs3,
            rd => dec_rd,
            imm => dec_imm,
            use_rs1 => dec_use_rs1,
            use_rs2 => dec_use_rs2,
            use_frs1 => dec_use_frs1,
            use_frs2 => dec_use_frs2,
            use_frs3 => dec_use_frs3,
            x_we => dec_x_we,
            f_we => dec_f_we,
            ex_unit => dec_ex_unit,
            alu_op => dec_alu_op,
            alu_a_pc => dec_alu_a_pc,
            alu_b_imm => dec_alu_b_imm,
            md_op => dec_md_op,
            fp_op => dec_fp_op,
            is_fp => dec_is_fp,
            uses_rm => dec_uses_rm,
            rm => dec_rm,
            is_load => dec_is_load,
            is_store => dec_is_store,
            mem_funct3 => dec_mem_funct3,
            is_branch => dec_is_branch,
            is_jal => dec_is_jal,
            is_jalr => dec_is_jalr,
            csr_op => dec_csr_op,
            csr_imm => dec_csr_imm,
            csr_addr => dec_csr_addr,
            sys_op => dec_sys_op,
            illegal => dec_illegal
        );

    u_int_regfile : entity work.int_regfile
        port map (
            clk => clk,
            rst => rst,
            we => memwb_x_we,
            waddr => memwb_rd,
            wdata => memwb_data,
            raddr1 => dec_rs1,
            raddr2 => dec_rs2,
            rdata1 => x_rdata1,
            rdata2 => x_rdata2
        );

    u_fp_regfile : entity work.fp_regfile
        port map (
            clk => clk,
            rst => rst,
            we => memwb_f_we,
            waddr => memwb_rd,
            wdata => memwb_data,
            raddr1 => dec_rs1,
            raddr2 => dec_rs2,
            raddr3 => dec_rs3,
            rdata1 => f_rdata1,
            rdata2 => f_rdata2,
            rdata3 => f_rdata3
        );

    id_op1 <= f_rdata1 when dec_use_frs1 = '1' else x_rdata1;
    id_op2 <= f_rdata2 when dec_use_frs2 = '1' else x_rdata2;
    id_raw_saved <= x"0000" & id_raw(15 downto 0) when id_is_compressed = '1' else id_raw;

    hz_id_use_rs1 <= dec_use_rs1 and id_valid;
    hz_id_use_rs2 <= dec_use_rs2 and id_valid;
    hz_id_use_frs1 <= dec_use_frs1 and id_valid;
    hz_id_use_frs2 <= dec_use_frs2 and id_valid;
    hz_id_use_frs3 <= dec_use_frs3 and id_valid;
    hz_ex_is_load <= idex.is_load and idex.valid;
    hz_ex_x_we <= idex.x_we and idex.valid;
    hz_ex_f_we <= idex.f_we and idex.valid;

    u_hazard_unit : entity work.hazard_unit
        port map (
            id_rs1 => dec_rs1,
            id_rs2 => dec_rs2,
            id_rs3 => dec_rs3,
            id_use_rs1 => hz_id_use_rs1,
            id_use_rs2 => hz_id_use_rs2,
            id_use_frs1 => hz_id_use_frs1,
            id_use_frs2 => hz_id_use_frs2,
            id_use_frs3 => hz_id_use_frs3,
            ex_rs1 => idex.rs1,
            ex_rs2 => idex.rs2,
            ex_rs3 => idex.rs3,
            ex_use_frs1 => idex.use_frs1,
            ex_use_frs2 => idex.use_frs2,
            ex_rd => idex.rd,
            ex_is_load => hz_ex_is_load,
            ex_x_we => hz_ex_x_we,
            ex_f_we => hz_ex_f_we,
            mem_rd => exmem_rd,
            mem_x_we => exmem_x_we,
            mem_f_we => exmem_f_we,
            wb_rd => memwb_rd,
            wb_x_we => memwb_x_we,
            wb_f_we => memwb_f_we,
            fwd_a => fwd_a,
            fwd_b => fwd_b,
            fwd_c => fwd_c,
            load_use_stall => load_use_stall
        );

    ---------------------------------------------------------------------------
    -- ID/EX register
    ---------------------------------------------------------------------------
    p_id_ex : process(clk, rst)
    begin
        if rst = '1' then
            idex <= ID_EX_BUBBLE;
        elsif rising_edge(clk) then
            if redirect = '1' then
                idex <= ID_EX_BUBBLE;
            elsif ex_stall = '1' then
                -- Keep forwarded operands while older producers drain
                idex.op1 <= a_val;
                idex.op2 <= b_val;
                idex.op3 <= c_val;
            elsif load_use_stall = '1' or id_valid = '0' then
                idex <= ID_EX_BUBBLE;
            else
                idex.valid <= '1';
                idex.pc <= id_pc;
                idex.raw <= id_raw_saved;
                idex.is_compressed <= id_is_compressed;
                idex.illegal <= dec_illegal or dc_illegal;
                idex.rs1 <= dec_rs1;
                idex.rs2 <= dec_rs2;
                idex.rs3 <= dec_rs3;
                idex.rd <= dec_rd;
                idex.imm <= dec_imm;
                idex.op1 <= id_op1;
                idex.op2 <= id_op2;
                idex.op3 <= f_rdata3;
                idex.use_frs1 <= dec_use_frs1;
                idex.use_frs2 <= dec_use_frs2;
                idex.x_we <= dec_x_we;
                idex.f_we <= dec_f_we;
                idex.ex_unit <= dec_ex_unit;
                idex.alu_op <= dec_alu_op;
                idex.alu_a_pc <= dec_alu_a_pc;
                idex.alu_b_imm <= dec_alu_b_imm;
                idex.md_op <= dec_md_op;
                idex.fp_op <= dec_fp_op;
                idex.is_fp <= dec_is_fp;
                idex.uses_rm <= dec_uses_rm;
                idex.rm <= dec_rm;
                idex.is_load <= dec_is_load;
                idex.is_store <= dec_is_store;
                idex.mem_funct3 <= dec_mem_funct3;
                idex.is_branch <= dec_is_branch;
                idex.is_jal <= dec_is_jal;
                idex.is_jalr <= dec_is_jalr;
                idex.csr_op <= dec_csr_op;
                idex.csr_imm <= dec_csr_imm;
                idex.csr_addr <= dec_csr_addr;
                idex.sys_op <= dec_sys_op;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- EX
    ---------------------------------------------------------------------------
    with fwd_a select
        a_val <= exmem_result when "01",
                 memwb_data when "10",
                 idex.op1 when others;

    with fwd_b select
        b_val <= exmem_result when "01",
                 memwb_data when "10",
                 idex.op2 when others;

    with fwd_c select
        c_val <= exmem_result when "01",
                 memwb_data when "10",
                 idex.op3 when others;

    -- Translate decoder ALU codes to alu codes
    p_alu_sel : process(all)
        variable code : natural range 0 to 63;
    begin
        code := to_integer(unsigned(idex.alu_op));
        if code = 36 then
            alu_sel <= std_logic_vector(to_unsigned(10, 6));
        elsif code >= 10 and code <= 35 then
            alu_sel <= std_logic_vector(to_unsigned(code + 1, 6));
        else
            alu_sel <= idex.alu_op;
        end if;
    end process;

    alu_a <= idex.pc when idex.alu_a_pc = '1' else a_val;
    alu_b <= idex.imm when idex.alu_b_imm = '1' else b_val;

    u_alu : entity work.alu
        port map (
            op => alu_sel,
            a => alu_a,
            b => alu_b,
            result => alu_result
        );

    br_is_branch <= idex.is_branch and idex.valid;
    br_is_jal <= idex.is_jal and idex.valid;
    br_is_jalr <= idex.is_jalr and idex.valid;

    u_branch_unit : entity work.branch_unit
        port map (
            is_branch => br_is_branch,
            is_jal => br_is_jal,
            is_jalr => br_is_jalr,
            funct3 => idex.mem_funct3,
            pc => idex.pc,
            imm => idex.imm,
            rs1_val => a_val,
            rs2_val => b_val,
            is_compressed => idex.is_compressed,
            taken => br_taken,
            target => br_target,
            link => br_link
        );

    is_md <= '1' when idex.valid = '1' and idex.ex_unit = UNIT_MULDIV else '0';
    is_am <= '1' when idex.valid = '1' and idex.ex_unit = UNIT_ADDMUL else '0';
    is_ds <= '1' when idex.valid = '1' and idex.ex_unit = UNIT_DIVSQRT else '0';

    md_start <= is_md and (not trap_take) and (not md_done);
    am_start <= is_am and (not trap_take) and (not am_done);
    ds_start <= is_ds and (not trap_take) and (not ds_done);

    unit_done <= (is_md and md_done) or (is_am and am_done) or (is_ds and ds_done);
    ex_stall <= (is_md or is_am or is_ds) and (not trap_take) and (not unit_done);

    eff_rm <= frm_value when idex.rm = "111" else idex.rm;

    u_muldiv : entity work.muldiv
        port map (
            clk => clk,
            rst => rst,
            start => md_start,
            op => idex.md_op,
            a => a_val,
            b => b_val,
            busy => md_busy,
            done => md_done,
            result => md_result
        );

    u_fpu_addmul : entity work.fpu_addmul
        port map (
            clk => clk,
            rst => rst,
            start => am_start,
            fp_op => idex.fp_op,
            rm => eff_rm,
            a => a_val,
            b => b_val,
            c => c_val,
            busy => am_busy,
            done => am_done,
            sign => am_sign,
            exp => am_exp,
            mant => am_mant,
            special => am_special,
            special_result => am_special_result,
            special_flags => am_special_flags
        );

    u_fpu_divsqrt : entity work.fpu_divsqrt
        port map (
            clk => clk,
            rst => rst,
            start => ds_start,
            fp_op => idex.fp_op,
            a => a_val,
            b => b_val,
            busy => ds_busy,
            done => ds_done,
            sign => ds_sign,
            exp => ds_exp,
            mant => ds_mant,
            special => ds_special,
            special_result => ds_special_result,
            special_flags => ds_special_flags
        );

    -- Translate decoder FP codes to fpu_misc codes
    p_misc_op : process(all)
    begin
        case to_integer(unsigned(idex.fp_op)) is
            when 17 => misc_op <= std_logic_vector(to_unsigned(20, 5));
            when 18 => misc_op <= std_logic_vector(to_unsigned(21, 5));
            when 19 => misc_op <= std_logic_vector(to_unsigned(22, 5));
            when 20 => misc_op <= std_logic_vector(to_unsigned(23, 5));
            when 21 => misc_op <= std_logic_vector(to_unsigned(18, 5));
            when 22 => misc_op <= std_logic_vector(to_unsigned(19, 5));
            when 23 => misc_op <= std_logic_vector(to_unsigned(17, 5));
            when others => misc_op <= idex.fp_op;
        end case;
    end process;

    u_fpu_misc : entity work.fpu_misc
        port map (
            fp_op => misc_op,
            rm => eff_rm,
            a => a_val,
            b => b_val,
            x_src => a_val,
            result => misc_result,
            flags => misc_flags,
            to_round => misc_to_round,
            sign => misc_sign,
            exp => misc_exp,
            mant => misc_mant,
            special => misc_special,
            special_result => misc_special_result,
            special_flags => misc_special_flags
        );

    p_round_mux : process(all)
    begin
        if idex.ex_unit = UNIT_ADDMUL then
            fr_sign <= am_sign;
            fr_exp <= am_exp;
            fr_mant <= am_mant;
            fr_special <= am_special;
            fr_special_result <= am_special_result;
            fr_special_flags <= am_special_flags;
        elsif idex.ex_unit = UNIT_DIVSQRT then
            fr_sign <= ds_sign;
            fr_exp <= ds_exp;
            fr_mant <= ds_mant;
            fr_special <= ds_special;
            fr_special_result <= ds_special_result;
            fr_special_flags <= ds_special_flags;
        else
            fr_sign <= misc_sign;
            -- fpu_misc uses an unbiased exponent
            fr_exp <= misc_exp + to_signed(127, 12);
            fr_mant <= misc_mant;
            fr_special <= misc_special;
            fr_special_result <= misc_special_result;
            fr_special_flags <= misc_special_flags;
        end if;
    end process;

    u_fp_round : entity work.fp_round
        port map (
            sign => fr_sign,
            exp => fr_exp,
            mant => fr_mant,
            rm => eff_rm,
            special => fr_special,
            special_result => fr_special_result,
            special_flags => fr_special_flags,
            result => fr_result,
            flags => fr_flags
        );

    u_lsu : entity work.lsu
        port map (
            ex_funct3 => idex.mem_funct3,
            ex_addr_lo => alu_result(1 downto 0),
            ex_misaligned => ex_misaligned,
            mem_funct3 => exmem_funct3,
            mem_addr_lo => exmem_result(1 downto 0),
            mem_store_value => exmem_store,
            data_read_data => data_read_data,
            data_width => lsu_width,
            data_write_data => lsu_write_data,
            load_result => load_result
        );

    csr_valid <= '1' when idex.valid = '1' and idex.ex_unit = UNIT_CSR and idex.illegal = '0' else '0';
    csr_wdata <= x"000000" & "000" & idex.rs1 when idex.csr_imm = '1' else a_val;
    csr_src_nonzero <= '0' when idex.rs1 = "00000" else '1';

    -- Precise synchronous trap decision
    p_trap : process(all)
        variable bad_rm : boolean;
    begin
        bad_rm := idex.uses_rm = '1' and
                  (eff_rm = "101" or eff_rm = "110" or eff_rm = "111");
        trap_take <= '0';
        trap_cause <= "0000";
        trap_tval <= (others => '0');
        if idex.valid = '1' then
            if idex.illegal = '1' or csr_illegal = '1' or
               (idex.is_fp = '1' and fs_off = '1') or bad_rm then
                trap_take <= '1';
                trap_cause <= "0010";
                trap_tval <= idex.raw;
            elsif idex.sys_op = "01" then
                trap_take <= '1';
                trap_cause <= "1011";
            elsif idex.sys_op = "10" then
                trap_take <= '1';
                trap_cause <= "0011";
                trap_tval <= idex.pc;
            elsif idex.is_load = '1' and ex_misaligned = '1' then
                trap_take <= '1';
                trap_cause <= "0100";
                trap_tval <= alu_result;
            elsif idex.is_store = '1' and ex_misaligned = '1' then
                trap_take <= '1';
                trap_cause <= "0110";
                trap_tval <= alu_result;
            end if;
        end if;
    end process;

    mret_take <= '1' when idex.valid = '1' and idex.sys_op = "11" and trap_take = '0' else '0';

    ex_commit <= idex.valid and (not trap_take) and (not ex_stall);
    retire <= ex_commit;
    fp_dirty <= ex_commit and idex.f_we and idex.is_fp;

    fflags_we <= '1' when ex_commit = '1' and idex.is_fp = '1' and
                          (idex.ex_unit = UNIT_ADDMUL or idex.ex_unit = UNIT_DIVSQRT or
                           idex.ex_unit = UNIT_MISC)
                 else '0';
    fflags_in <= misc_flags when idex.ex_unit = UNIT_MISC and misc_to_round = '0' else fr_flags;

    u_csr_unit : entity work.csr_unit
        port map (
            clk => clk,
            rst => rst,
            csr_valid => csr_valid,
            csr_op => idex.csr_op,
            csr_addr => idex.csr_addr,
            csr_wdata => csr_wdata,
            csr_src_nonzero => csr_src_nonzero,
            csr_rdata => csr_rdata,
            csr_illegal => csr_illegal,
            trap_take => trap_take,
            trap_cause => trap_cause,
            trap_pc => idex.pc,
            trap_tval => trap_tval,
            mret_take => mret_take,
            fflags_we => fflags_we,
            fflags_in => fflags_in,
            fp_dirty => fp_dirty,
            retire => retire,
            trap_vector => trap_vector,
            mepc_out => mepc_value,
            frm_out => frm_value,
            fs_off => fs_off
        );

    -- Redirect priority: trap, then MRET, then jumps and taken branches
    redirect <= trap_take or mret_take or br_taken;
    redirect_pc <= trap_vector when trap_take = '1' else
                   mepc_value when mret_take = '1' else
                   br_target;

    p_ex_result : process(all)
    begin
        if idex.is_jal = '1' or idex.is_jalr = '1' then
            ex_result <= br_link;
        else
            case idex.ex_unit is
                when UNIT_MULDIV =>
                    ex_result <= md_result;
                when UNIT_ADDMUL | UNIT_DIVSQRT =>
                    ex_result <= fr_result;
                when UNIT_MISC =>
                    if misc_to_round = '1' then
                        ex_result <= fr_result;
                    else
                        ex_result <= misc_result;
                    end if;
                when UNIT_CSR =>
                    ex_result <= csr_rdata;
                when others =>
                    ex_result <= alu_result;
            end case;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- EX/MEM register
    ---------------------------------------------------------------------------
    p_ex_mem : process(clk, rst)
    begin
        if rst = '1' then
            exmem_result <= (others => '0');
            exmem_store <= (others => '0');
            exmem_rd <= (others => '0');
            exmem_funct3 <= (others => '0');
            exmem_x_we <= '0';
            exmem_f_we <= '0';
            exmem_is_load <= '0';
            exmem_is_store <= '0';
        elsif rising_edge(clk) then
            exmem_result <= ex_result;
            exmem_store <= b_val;
            exmem_rd <= idex.rd;
            exmem_funct3 <= idex.mem_funct3;
            exmem_x_we <= ex_commit and idex.x_we;
            exmem_f_we <= ex_commit and idex.f_we;
            exmem_is_load <= ex_commit and idex.is_load;
            exmem_is_store <= ex_commit and idex.is_store;
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- MEM
    ---------------------------------------------------------------------------
    data_addr <= exmem_result;
    data_write <= exmem_is_store and (not rst);
    data_width <= lsu_width;
    data_write_data <= lsu_write_data;

    mem_value <= load_result when exmem_is_load = '1' else exmem_result;

    ---------------------------------------------------------------------------
    -- MEM/WB register
    ---------------------------------------------------------------------------
    p_mem_wb : process(clk, rst)
    begin
        if rst = '1' then
            memwb_data <= (others => '0');
            memwb_rd <= (others => '0');
            memwb_x_we <= '0';
            memwb_f_we <= '0';
        elsif rising_edge(clk) then
            memwb_data <= mem_value;
            memwb_rd <= exmem_rd;
            memwb_x_we <= exmem_x_we;
            memwb_f_we <= exmem_f_we;
        end if;
    end process;

end rtl;
