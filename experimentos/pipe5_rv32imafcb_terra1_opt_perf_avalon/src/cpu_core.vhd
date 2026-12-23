library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu_core is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        core_en         : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_read       : out std_logic;
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0);
        data_amo_valid  : out std_logic;
        data_amo_op     : out std_logic_vector(3 downto 0);
        trap_flush      : out std_logic;
        irq_timer       : in  std_logic := '0';
        irq_software    : in  std_logic := '0';
        irq_external    : in  std_logic := '0'
    );
end entity cpu_core;

architecture rtl of cpu_core is
    subtype word_t is std_logic_vector(31 downto 0);
    subtype index_t is std_logic_vector(4 downto 0);
    subtype kind_t is std_logic_vector(1 downto 0);
    subtype operation_t is std_logic_vector(7 downto 0);

    constant KIND_NONE : kind_t := "00";
    constant KIND_INT  : kind_t := "01";
    constant KIND_FP   : kind_t := "10";

    type if_id_t is record
        valid         : std_logic;
        pc            : word_t;
        sequential_pc : word_t;
        instr         : word_t;
        original      : word_t;
        illegal       : std_logic;
    end record;

    constant IF_ID_BUBBLE : if_id_t := (
        valid         => '0',
        pc            => (others => '0'),
        sequential_pc => (others => '0'),
        instr         => (others => '0'),
        original      => (others => '0'),
        illegal       => '0'
    );

    type id_ex_t is record
        valid         : std_logic;
        pc            : word_t;
        sequential_pc : word_t;
        instr         : word_t;
        original      : word_t;
        illegal       : std_logic;
        immediate     : word_t;
        operation     : operation_t;
        rs1_index     : index_t;
        rs2_index     : index_t;
        rs3_index     : index_t;
        rd_index      : index_t;
        src1_kind     : kind_t;
        src2_kind     : kind_t;
        src3_kind     : kind_t;
        dst_kind      : kind_t;
        operand1      : word_t;
        operand2      : word_t;
        operand3      : word_t;
        mem_read      : std_logic;
        mem_write     : std_logic;
        mem_width     : std_logic_vector(1 downto 0);
        load_unsigned : std_logic;
        uses_rm       : std_logic;
        serializing   : std_logic;
    end record;

    constant ID_EX_BUBBLE : id_ex_t := (
        valid         => '0',
        pc            => (others => '0'),
        sequential_pc => (others => '0'),
        instr         => (others => '0'),
        original      => (others => '0'),
        illegal       => '0',
        immediate     => (others => '0'),
        operation     => (others => '0'),
        rs1_index     => (others => '0'),
        rs2_index     => (others => '0'),
        rs3_index     => (others => '0'),
        rd_index      => (others => '0'),
        src1_kind     => KIND_NONE,
        src2_kind     => KIND_NONE,
        src3_kind     => KIND_NONE,
        dst_kind      => KIND_NONE,
        operand1      => (others => '0'),
        operand2      => (others => '0'),
        operand3      => (others => '0'),
        mem_read      => '0',
        mem_write     => '0',
        mem_width     => (others => '0'),
        load_unsigned => '0',
        uses_rm       => '0',
        serializing   => '0'
    );

    type ex_mem_t is record
        valid         : std_logic;
        operation     : operation_t;
        result        : word_t;
        store_data    : word_t;
        rd_index      : index_t;
        dst_kind      : kind_t;
        mem_read      : std_logic;
        mem_write     : std_logic;
        mem_width     : std_logic_vector(1 downto 0);
        load_unsigned : std_logic;
        flags         : std_logic_vector(4 downto 0);
        serializing   : std_logic;
    end record;

    constant EX_MEM_BUBBLE : ex_mem_t := (
        valid         => '0',
        operation     => (others => '0'),
        result        => (others => '0'),
        store_data    => (others => '0'),
        rd_index      => (others => '0'),
        dst_kind      => KIND_NONE,
        mem_read      => '0',
        mem_write     => '0',
        mem_width     => (others => '0'),
        load_unsigned => '0',
        flags         => (others => '0'),
        serializing   => '0'
    );

    type mem_wb_t is record
        valid       : std_logic;
        result      : word_t;
        rd_index    : index_t;
        dst_kind    : kind_t;
        flags       : std_logic_vector(4 downto 0);
        serializing : std_logic;
    end record;

    constant MEM_WB_BUBBLE : mem_wb_t := (
        valid       => '0',
        result      => (others => '0'),
        rd_index    => (others => '0'),
        dst_kind    => KIND_NONE,
        flags       => (others => '0'),
        serializing => '0'
    );

    signal pc     : word_t;
    signal if_id  : if_id_t;
    signal id_ex  : id_ex_t;
    signal ex_mem : ex_mem_t;
    signal mem_wb : mem_wb_t;

    signal fetch_instr      : word_t;
    signal fetch_compressed : std_logic;
    signal fetch_illegal    : std_logic;
    signal fetch_sequential : word_t;
    signal fetch_original   : word_t;

    signal id_rs1_index     : index_t;
    signal id_rs2_index     : index_t;
    signal id_rs3_index     : index_t;
    signal id_rd_index      : index_t;
    signal id_src1_kind     : kind_t;
    signal id_src2_kind     : kind_t;
    signal id_src3_kind     : kind_t;
    signal id_dst_kind      : kind_t;
    signal id_immediate     : word_t;
    signal id_operation     : operation_t;
    signal id_mem_read      : std_logic;
    signal id_mem_write     : std_logic;
    signal id_mem_width     : std_logic_vector(1 downto 0);
    signal id_load_unsigned : std_logic;
    signal id_uses_rm       : std_logic;
    signal id_serializing   : std_logic;
    signal id_illegal       : std_logic;

    signal int_data1, int_data2 : word_t;
    signal fp_data1, fp_data2, fp_data3 : word_t;
    signal id_data1, id_data2, id_data3 : word_t;
    signal id_operand1, id_operand2, id_operand3 : word_t;
    signal ex_operand1, ex_operand2, ex_operand3 : word_t;
    signal int_write_enable, fp_write_enable : std_logic;

    signal alu_result : word_t;
    signal control_result : word_t;
    signal control_redirect : std_logic;
    signal control_target : word_t;

    signal div_start, div_ready, div_busy, div_done : std_logic;
    signal div_result : word_t;
    signal fp_div_start, fp_div_consume : std_logic;
    signal fp_div_ready, fp_div_busy, fp_div_done : std_logic;
    signal fp_div_operation : operation_t;
    signal fp_div_result : word_t;
    signal fp_div_flags : std_logic_vector(4 downto 0);

    signal fp_arith_start, fp_arith_consume : std_logic;
    signal fp_arith_ready, fp_arith_done : std_logic;
    signal fp_arith_operation : operation_t;
    signal fp_arith_result : word_t;
    signal fp_arith_flags : std_logic_vector(4 downto 0);
    signal fp_misc_operation : operation_t;
    signal fp_misc_result : word_t;
    signal fp_misc_flags : std_logic_vector(4 downto 0);
    signal effective_rm : std_logic_vector(2 downto 0);

    signal csr_valid, csr_commit, csr_illegal : std_logic;
    signal csr_source : word_t;
    signal csr_source_is_zero, csr_rd_is_zero : std_logic;
    signal csr_read_data : word_t;
    signal csr_frm : std_logic_vector(2 downto 0);
    signal csr_fs : std_logic_vector(1 downto 0);
    signal trap_target, return_target : word_t;
    signal csr_trap_valid, csr_mret_valid : std_logic;
    signal irq_pending, irq_take, priv_mode_m : std_logic;
    signal irq_cause, eff_trap_cause, eff_trap_pc, eff_trap_value : word_t;
    signal ex_is_amo, mem_is_amo : std_logic;
    signal retire_valid, retire_fp_dirty : std_logic;

    signal ex_is_int_div, ex_is_fp_div, ex_is_fp_arith : std_logic;
    signal ex_multicycle, ex_done : std_logic;
    signal ex_trap : std_logic;
    signal ex_trap_cause, ex_trap_value : word_t;
    signal ex_redirect : std_logic;
    signal ex_redirect_target : word_t;
    signal ex_result : word_t;
    signal ex_flags : std_logic_vector(4 downto 0);

    signal serialize_hold : std_logic;
    signal pc_hold, pc_redirect : std_logic;
    signal if_id_hold, if_id_flush : std_logic;
    signal id_ex_hold, id_ex_flush, ex_mem_flush : std_logic;

    signal load_result, wb_input : word_t;
begin
    u_register_file : entity work.register_file
        port map (
            clk          => clk,
            rst          => rst,
            rs1_index    => id_rs1_index,
            rs2_index    => id_rs2_index,
            rd_index     => mem_wb.rd_index,
            write_enable => int_write_enable and core_en,
            write_data   => mem_wb.result,
            rs1_data     => int_data1,
            rs2_data     => int_data2
        );

    u_integer_alu : entity work.integer_alu
        port map (
            instr    => id_ex.instr,
            rs1_data => ex_operand1,
            rs2_data => ex_operand2,
            result   => alu_result
        );

    u_iterative_divider : entity work.iterative_divider
        port map (
            clk      => clk,
            rst      => rst,
            en       => core_en,
            start    => div_start,
            funct3   => id_ex.instr(14 downto 12),
            dividend => ex_operand1,
            divisor  => ex_operand2,
            ready    => div_ready,
            busy     => div_busy,
            done     => div_done,
            result   => div_result
        );

    u_load_formatter : entity work.load_formatter
        port map (
            read_data     => data_read_data,
            address_low   => ex_mem.result(1 downto 0),
            width         => ex_mem.mem_width,
            load_unsigned => ex_mem.load_unsigned,
            result        => load_result
        );

    u_compressed_decoder : entity work.compressed_decoder
        port map (
            instr_data     => instr_data,
            expanded_instr => fetch_instr,
            is_compressed  => fetch_compressed,
            illegal        => fetch_illegal
        );

    u_fp_register_file : entity work.fp_register_file
        port map (
            clk          => clk,
            rst          => rst,
            rs1_index    => id_rs1_index,
            rs2_index    => id_rs2_index,
            rs3_index    => id_rs3_index,
            rd_index     => mem_wb.rd_index,
            write_enable => fp_write_enable and core_en,
            write_data   => mem_wb.result,
            rs1_data     => fp_data1,
            rs2_data     => fp_data2,
            rs3_data     => fp_data3
        );

    u_instruction_decoder : entity work.instruction_decoder
        port map (
            valid         => if_id.valid,
            instr         => if_id.instr,
            rs1_index     => id_rs1_index,
            rs2_index     => id_rs2_index,
            rs3_index     => id_rs3_index,
            rd_index      => id_rd_index,
            src1_kind     => id_src1_kind,
            src2_kind     => id_src2_kind,
            src3_kind     => id_src3_kind,
            dst_kind      => id_dst_kind,
            immediate     => id_immediate,
            operation     => id_operation,
            mem_read      => id_mem_read,
            mem_write     => id_mem_write,
            mem_width     => id_mem_width,
            load_unsigned => id_load_unsigned,
            uses_rm       => id_uses_rm,
            serializing   => id_serializing,
            illegal       => id_illegal
        );

    u_forwarding_unit : entity work.forwarding_unit
        port map (
            id_index1       => id_rs1_index,
            id_index2       => id_rs2_index,
            id_index3       => id_rs3_index,
            ex_index1       => id_ex.rs1_index,
            ex_index2       => id_ex.rs2_index,
            ex_index3       => id_ex.rs3_index,
            id_kind1        => id_src1_kind,
            id_kind2        => id_src2_kind,
            id_kind3        => id_src3_kind,
            ex_kind1        => id_ex.src1_kind,
            ex_kind2        => id_ex.src2_kind,
            ex_kind3        => id_ex.src3_kind,
            id_data1        => id_data1,
            id_data2        => id_data2,
            id_data3        => id_data3,
            ex_data1        => id_ex.operand1,
            ex_data2        => id_ex.operand2,
            ex_data3        => id_ex.operand3,
            ex_mem_valid    => ex_mem.valid,
            ex_mem_mem_read => ex_mem.mem_read,
            ex_mem_kind     => ex_mem.dst_kind,
            ex_mem_rd       => ex_mem.rd_index,
            ex_mem_value    => ex_mem.result,
            mem_wb_valid    => mem_wb.valid,
            mem_wb_kind     => mem_wb.dst_kind,
            mem_wb_rd       => mem_wb.rd_index,
            mem_wb_value    => mem_wb.result,
            id_operand1     => id_operand1,
            id_operand2     => id_operand2,
            id_operand3     => id_operand3,
            ex_operand1     => ex_operand1,
            ex_operand2     => ex_operand2,
            ex_operand3     => ex_operand3
        );

    u_hazard_control : entity work.hazard_control
        port map (
            id_valid       => if_id.valid,
            ex_valid       => id_ex.valid,
            id_index1      => id_rs1_index,
            id_index2      => id_rs2_index,
            id_index3      => id_rs3_index,
            ex_rd          => id_ex.rd_index,
            id_kind1       => id_src1_kind,
            id_kind2       => id_src2_kind,
            id_kind3       => id_src3_kind,
            ex_dst_kind    => id_ex.dst_kind,
            ex_mem_read    => id_ex.mem_read,
            ex_multicycle  => ex_multicycle,
            ex_done        => ex_done,
            ex_trap        => ex_trap or irq_take,
            ex_redirect    => ex_redirect,
            serialize_hold => serialize_hold,
            pc_hold        => pc_hold,
            pc_redirect    => pc_redirect,
            if_id_hold     => if_id_hold,
            if_id_flush    => if_id_flush,
            id_ex_hold     => id_ex_hold,
            id_ex_flush    => id_ex_flush,
            ex_mem_flush   => ex_mem_flush
        );

    u_execute_control : entity work.execute_control
        port map (
            valid           => id_ex.valid,
            instr           => id_ex.instr,
            pc              => id_ex.pc,
            sequential_pc   => id_ex.sequential_pc,
            immediate       => id_ex.immediate,
            operand1        => ex_operand1,
            operand2        => ex_operand2,
            result          => control_result,
            redirect        => control_redirect,
            redirect_target => control_target
        );

    u_fp_arithmetic : entity work.fp_arithmetic
        port map (
            clk           => clk,
            rst           => rst,
            en            => core_en,
            flush         => csr_trap_valid,
            start         => fp_arith_start,
            consume       => fp_arith_consume,
            operation     => fp_arith_operation,
            operand1      => ex_operand1,
            operand2      => ex_operand2,
            operand3      => ex_operand3,
            rounding_mode => effective_rm,
            ready         => fp_arith_ready,
            done          => fp_arith_done,
            result        => fp_arith_result,
            flags         => fp_arith_flags
        );

    u_fp_div_sqrt : entity work.fp_div_sqrt
        port map (
            clk           => clk,
            rst           => rst,
            en            => core_en,
            start         => fp_div_start,
            consume       => fp_div_consume,
            operation     => fp_div_operation,
            operand1      => ex_operand1,
            operand2      => ex_operand2,
            rounding_mode => effective_rm,
            ready         => fp_div_ready,
            busy          => fp_div_busy,
            done          => fp_div_done,
            result        => fp_div_result,
            flags         => fp_div_flags
        );

    u_fp_misc : entity work.fp_misc
        port map (
            operation     => fp_misc_operation,
            operand1      => ex_operand1,
            operand2      => ex_operand2,
            rounding_mode => effective_rm,
            result        => fp_misc_result,
            flags         => fp_misc_flags
        );

    u_csr_unit : entity work.csr_unit
        port map (
            clk                => clk,
            rst                => rst,
            en                 => core_en,
            csr_valid          => csr_valid,
            csr_addr           => id_ex.instr(31 downto 20),
            csr_funct3         => id_ex.instr(14 downto 12),
            csr_source         => csr_source,
            csr_source_is_zero => csr_source_is_zero,
            csr_rd_is_zero     => csr_rd_is_zero,
            csr_commit         => csr_commit,
            csr_read_data      => csr_read_data,
            csr_illegal        => csr_illegal,
            trap_valid         => csr_trap_valid,
            trap_pc            => eff_trap_pc,
            trap_cause         => eff_trap_cause,
            trap_value         => eff_trap_value,
            mret_valid         => csr_mret_valid,
            retire_valid       => retire_valid,
            fp_dirty           => retire_fp_dirty,
            retire_fp_flags    => mem_wb.flags,
            frm                => csr_frm,
            fs                 => csr_fs,
            trap_target        => trap_target,
            return_target      => return_target,
            irq_timer          => irq_timer,
            irq_software       => irq_software,
            irq_external       => irq_external,
            irq_pending        => irq_pending,
            irq_cause          => irq_cause,
            priv_mode_m        => priv_mode_m
        );

    instr_addr <= pc;

    fetch_sequential <= std_logic_vector(unsigned(pc) + to_unsigned(2, 32))
                        when fetch_compressed = '1' else
                        std_logic_vector(unsigned(pc) + to_unsigned(4, 32));

    fetch_original <= x"0000" & instr_data(15 downto 0)
                      when fetch_compressed = '1' else instr_data;

    data_addr       <= ex_mem.result;
    data_width      <= ex_mem.mem_width;
    data_write_data <= ex_mem.store_data;
    ex_is_amo <= '1' when
        id_ex.valid = '1' and
        unsigned(id_ex.operation) >= unsigned'(x"B0") and
        unsigned(id_ex.operation) <= unsigned'(x"BA")
        else '0';
    mem_is_amo <= '1' when
        ex_mem.valid = '1' and
        unsigned(ex_mem.operation) >= unsigned'(x"B0") and
        unsigned(ex_mem.operation) <= unsigned'(x"BA")
        else '0';

    data_read       <= ex_mem.valid and ex_mem.mem_read and not rst;
    data_write      <= ex_mem.valid and ex_mem.mem_write and not rst;
    data_amo_valid  <= mem_is_amo and not rst;
    data_amo_op     <= ex_mem.operation(3 downto 0);
    trap_flush      <= csr_trap_valid or csr_mret_valid;

    int_write_enable <= '1' when
        rst = '0' and mem_wb.valid = '1' and
        mem_wb.dst_kind = KIND_INT and mem_wb.rd_index /= "00000"
        else '0';

    fp_write_enable <= '1' when
        rst = '0' and mem_wb.valid = '1' and
        mem_wb.dst_kind = KIND_FP
        else '0';

    retire_valid <= mem_wb.valid and not rst;
    retire_fp_dirty <= '1' when mem_wb.dst_kind = KIND_FP else '0';

    id_data1 <= fp_data1 when id_src1_kind = KIND_FP else int_data1;
    id_data2 <= fp_data2 when id_src2_kind = KIND_FP else int_data2;
    id_data3 <= fp_data3;

    wb_input <= data_read_data when mem_is_amo = '1' else
                load_result when ex_mem.mem_read = '1' else
                ex_mem.result;

    effective_rm <= csr_frm when id_ex.instr(14 downto 12) = "111"
                    else id_ex.instr(14 downto 12);

    ex_is_int_div <= '1' when
        unsigned(id_ex.operation) >= unsigned'(x"31") and
        unsigned(id_ex.operation) <= unsigned'(x"34")
        else '0';

    ex_is_fp_div <= '1' when
        id_ex.operation = x"79" or id_ex.operation = x"7A"
        else '0';

    ex_is_fp_arith <= '1' when
        unsigned(id_ex.operation) >= unsigned'(x"72") and
        unsigned(id_ex.operation) <= unsigned'(x"78")
        else '0';

    ex_multicycle <= ex_is_int_div or ex_is_fp_div or ex_is_fp_arith;
    ex_done <= div_done when ex_is_int_div = '1' else
               fp_div_done when ex_is_fp_div = '1' else
               fp_arith_done when ex_is_fp_arith = '1' else
               '1';

    div_start <= '1' when
        rst = '0' and id_ex.valid = '1' and ex_is_int_div = '1' and
        ex_trap = '0' and div_ready = '1'
        else '0';

    fp_div_start <= '1' when
        rst = '0' and id_ex.valid = '1' and ex_is_fp_div = '1' and
        ex_trap = '0' and fp_div_ready = '1'
        else '0';

    fp_div_consume <= '1' when
        rst = '0' and id_ex.valid = '1' and ex_is_fp_div = '1' and
        ex_trap = '0' and fp_div_done = '1'
        else '0';

    fp_arith_start <= '1' when
        rst = '0' and id_ex.valid = '1' and ex_is_fp_arith = '1' and
        ex_trap = '0' and fp_arith_ready = '1'
        else '0';

    fp_arith_consume <= '1' when
        rst = '0' and id_ex.valid = '1' and ex_is_fp_arith = '1' and
        ex_trap = '0' and fp_arith_done = '1' and ex_mem_flush = '0'
        else '0';

    fp_div_operation <= x"2C" when id_ex.operation = x"7A" else x"0C";

    process(all)
    begin
        fp_arith_operation <= x"FF";
        case id_ex.operation is
            when x"72" => fp_arith_operation <= x"03";
            when x"73" => fp_arith_operation <= x"04";
            when x"74" => fp_arith_operation <= x"05";
            when x"75" => fp_arith_operation <= x"06";
            when x"76" => fp_arith_operation <= x"00";
            when x"77" => fp_arith_operation <= x"01";
            when x"78" => fp_arith_operation <= x"02";
            when others => null;
        end case;
    end process;

    process(all)
    begin
        fp_misc_operation <= x"FF";
        case id_ex.operation is
            when x"7B" => fp_misc_operation <= x"00";
            when x"7C" => fp_misc_operation <= x"01";
            when x"7D" => fp_misc_operation <= x"02";
            when x"7E" => fp_misc_operation <= x"03";
            when x"7F" => fp_misc_operation <= x"04";
            when x"80" => fp_misc_operation <= x"05";
            when x"81" => fp_misc_operation <= x"06";
            when x"82" => fp_misc_operation <= x"07";
            when x"83" => fp_misc_operation <= x"0B";
            when x"84" => fp_misc_operation <= x"0C";
            when x"85" => fp_misc_operation <= x"0D";
            when x"86" => fp_misc_operation <= x"0E";
            when x"87" => fp_misc_operation <= x"09";
            when x"88" => fp_misc_operation <= x"08";
            when x"89" => fp_misc_operation <= x"0A";
            when others => null;
        end case;
    end process;

    csr_valid <= '1' when
        id_ex.valid = '1' and
        unsigned(id_ex.operation) >= unsigned'(x"A0") and
        unsigned(id_ex.operation) <= unsigned'(x"A5")
        else '0';

    csr_source <= id_ex.immediate when id_ex.instr(14) = '1'
                  else ex_operand1;

    csr_source_is_zero <= '1' when id_ex.instr(19 downto 15) = "00000"
                          else '0';

    csr_rd_is_zero <= '1' when id_ex.rd_index = "00000" else '0';

    csr_commit <= '1' when
        rst = '0' and csr_valid = '1' and ex_trap = '0' and irq_take = '0'
        else '0';

    csr_trap_valid <= id_ex.valid and (ex_trap or irq_take) and not rst;

    csr_mret_valid <= '1' when
        rst = '0' and id_ex.valid = '1' and
        id_ex.operation = x"A8" and ex_trap = '0'
        else '0';

    process(all)
        variable is_fp_instruction : boolean;
        variable misaligned : boolean;
    begin
        ex_trap       <= '0';
        ex_trap_cause <= (others => '0');
        ex_trap_value <= (others => '0');

        is_fp_instruction :=
            unsigned(id_ex.operation) >= unsigned'(x"70") and
            unsigned(id_ex.operation) <= unsigned'(x"89");

        misaligned := false;
        if ex_is_amo = '1' and ex_operand1(1 downto 0) /= "00" then
            misaligned := true;
        elsif id_ex.mem_read = '1' or id_ex.mem_write = '1' then
            if id_ex.mem_width = "01" and control_result(0) = '1' then
                misaligned := true;
            elsif id_ex.mem_width = "10" and control_result(1 downto 0) /= "00" then
                misaligned := true;
            end if;
        end if;

        if id_ex.valid = '1' then
            if id_ex.illegal = '1' or csr_illegal = '1' or
               (is_fp_instruction and csr_fs = "00") or
               (id_ex.uses_rm = '1' and
                unsigned(effective_rm) > to_unsigned(4, 3)) then
                ex_trap       <= '1';
                ex_trap_cause <= x"00000002";
                ex_trap_value <= id_ex.original;
            elsif id_ex.operation = x"A6" then
                ex_trap       <= '1';
                if priv_mode_m = '1' then
                    ex_trap_cause <= x"0000000B"; -- ECALL from M-mode
                else
                    ex_trap_cause <= x"00000008"; -- ECALL from U-mode
                end if;
                ex_trap_value <= x"00000000";
            elsif id_ex.operation = x"A7" then
                ex_trap       <= '1';
                ex_trap_cause <= x"00000003";
                ex_trap_value <= id_ex.pc;
            elsif misaligned then
                ex_trap <= '1';
                if id_ex.mem_write = '1' then
                    ex_trap_cause <= x"00000006";
                else
                    ex_trap_cause <= x"00000004";
                end if;
                ex_trap_value <= control_result;
            end if;
        end if;
    end process;

    ex_redirect <= '1' when
        control_redirect = '1' or
        (id_ex.valid = '1' and (id_ex.operation = x"A8" or id_ex.operation = x"A9"))
        else '0';

    ex_redirect_target <= return_target when id_ex.operation = x"A8" else
                          id_ex.sequential_pc when id_ex.operation = x"A9" else
                          control_target;

    -- Take asynchronous IRQ cleanly when EX has a normal valid non-multicycle/non-AMO instruction
    -- and no synchronous trap/redirect/MRET/MEM-pending is active.
    irq_take <= '1' when
        rst = '0' and irq_pending = '1' and ex_trap = '0' and ex_redirect = '0' and
        id_ex.valid = '1' and ex_multicycle = '0' and ex_is_amo = '0' and
        mem_is_amo = '0' and ex_mem.valid = '0'
        else '0';

    eff_trap_cause <= ex_trap_cause when ex_trap = '1' else irq_cause;
    eff_trap_pc    <= id_ex.pc;
    eff_trap_value <= ex_trap_value when ex_trap = '1' else (others => '0');

    process(all)
    begin
        ex_result <= control_result;
        ex_flags  <= (others => '0');

        if ex_is_int_div = '1' then
            ex_result <= div_result;
        elsif id_ex.instr(6 downto 0) = "0110011" or
              id_ex.instr(6 downto 0) = "0010011" then
            ex_result <= alu_result;
        elsif ex_is_fp_div = '1' then
            ex_result <= fp_div_result;
            ex_flags  <= fp_div_flags;
        elsif ex_is_fp_arith = '1' then
            ex_result <= fp_arith_result;
            ex_flags  <= fp_arith_flags;
        elsif unsigned(id_ex.operation) >= unsigned'(x"7B") and
              unsigned(id_ex.operation) <= unsigned'(x"89") then
            ex_result <= fp_misc_result;
            ex_flags  <= fp_misc_flags;
        elsif ex_is_amo = '1' then
            ex_result <= ex_operand1;
        elsif csr_valid = '1' then
            ex_result <= csr_read_data;
        end if;
    end process;

    serialize_hold <= '1' when
        (if_id.valid = '1' and id_serializing = '1' and
         (id_ex.valid = '1' or ex_mem.valid = '1' or mem_wb.valid = '1')) or
        (id_ex.valid = '1' and id_ex.serializing = '1') or
        (ex_mem.valid = '1' and ex_mem.serializing = '1') or
        (mem_wb.valid = '1' and mem_wb.serializing = '1')
        else '0';

    process(clk, rst)
    begin
        if rst = '1' then
            pc     <= (others => '0');
            if_id  <= IF_ID_BUBBLE;
            id_ex  <= ID_EX_BUBBLE;
            ex_mem <= EX_MEM_BUBBLE;
            mem_wb <= MEM_WB_BUBBLE;
        elsif rising_edge(clk) then
            if core_en = '1' then
            if pc_hold = '0' then
                if pc_redirect = '1' then
                    if (ex_trap = '1' or irq_take = '1') and id_ex.valid = '1' then
                        pc <= trap_target;
                    else
                        pc <= ex_redirect_target;
                    end if;
                else
                    pc <= fetch_sequential;
                end if;
            end if;

            if if_id_flush = '1' then
                if_id <= IF_ID_BUBBLE;
            elsif if_id_hold = '0' then
                if_id.valid         <= '1';
                if_id.pc            <= pc;
                if_id.sequential_pc <= fetch_sequential;
                if_id.instr         <= fetch_instr;
                if_id.original      <= fetch_original;
                if_id.illegal       <= fetch_illegal;
            end if;

            if id_ex_flush = '1' then
                id_ex <= ID_EX_BUBBLE;
            elsif id_ex_hold = '0' then
                id_ex.valid         <= if_id.valid;
                id_ex.pc            <= if_id.pc;
                id_ex.sequential_pc <= if_id.sequential_pc;
                id_ex.instr         <= if_id.instr;
                id_ex.original      <= if_id.original;
                id_ex.illegal       <= if_id.illegal or id_illegal;
                id_ex.immediate     <= id_immediate;
                id_ex.operation     <= id_operation;
                id_ex.rs1_index     <= id_rs1_index;
                id_ex.rs2_index     <= id_rs2_index;
                id_ex.rs3_index     <= id_rs3_index;
                id_ex.rd_index      <= id_rd_index;
                id_ex.src1_kind     <= id_src1_kind;
                id_ex.src2_kind     <= id_src2_kind;
                id_ex.src3_kind     <= id_src3_kind;
                id_ex.dst_kind      <= id_dst_kind;
                id_ex.operand1      <= id_operand1;
                id_ex.operand2      <= id_operand2;
                id_ex.operand3      <= id_operand3;
                id_ex.mem_read      <= id_mem_read;
                id_ex.mem_write     <= id_mem_write;
                id_ex.mem_width     <= id_mem_width;
                id_ex.load_unsigned <= id_load_unsigned;
                id_ex.uses_rm       <= id_uses_rm;
                id_ex.serializing   <= id_serializing;
            end if;

            if ex_mem_flush = '1' then
                ex_mem <= EX_MEM_BUBBLE;
            else
                ex_mem.valid         <= id_ex.valid;
                ex_mem.result        <= ex_result;
                ex_mem.store_data    <= ex_operand2;
                ex_mem.rd_index      <= id_ex.rd_index;
                ex_mem.dst_kind      <= id_ex.dst_kind;
                ex_mem.operation     <= id_ex.operation;
                ex_mem.mem_read      <= id_ex.mem_read;
                ex_mem.mem_write     <= id_ex.mem_write;
                ex_mem.mem_width     <= id_ex.mem_width;
                ex_mem.load_unsigned <= id_ex.load_unsigned;
                ex_mem.flags         <= ex_flags;
                ex_mem.serializing   <= id_ex.serializing;
            end if;

            mem_wb.valid       <= ex_mem.valid;
            mem_wb.result      <= wb_input;
            mem_wb.rd_index    <= ex_mem.rd_index;
            mem_wb.dst_kind    <= ex_mem.dst_kind;
            mem_wb.flags       <= ex_mem.flags;
            mem_wb.serializing <= ex_mem.serializing;
            end if;
        end if;
    end process;
end architecture rtl;
