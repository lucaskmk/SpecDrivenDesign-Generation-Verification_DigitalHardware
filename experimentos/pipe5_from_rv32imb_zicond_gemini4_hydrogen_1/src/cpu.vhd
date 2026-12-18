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
    signal pc_reg    : std_logic_vector(31 downto 0) := (others => '0');
    signal next_pc   : std_logic_vector(31 downto 0);
    signal pc_plus_4 : std_logic_vector(31 downto 0);

    -- IF/ID pipeline registers
    signal if_id_pc        : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_pc_plus_4 : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_instr     : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id_valid     : std_logic := '0';

    -- ID stage decoded fields and control signals
    signal id_rs1_addr     : std_logic_vector(4 downto 0);
    signal id_rs2_addr     : std_logic_vector(4 downto 0);
    signal id_rd_addr      : std_logic_vector(4 downto 0);
    signal id_opcode       : std_logic_vector(6 downto 0);
    signal id_imm_i        : std_logic_vector(31 downto 0);
    signal id_imm_s        : std_logic_vector(31 downto 0);
    signal id_imm_b        : std_logic_vector(31 downto 0);
    signal id_imm_u        : std_logic_vector(31 downto 0);
    signal id_imm_j        : std_logic_vector(31 downto 0);
    signal rf_rs1_data     : std_logic_vector(31 downto 0);
    signal rf_rs2_data     : std_logic_vector(31 downto 0);
    signal id_rs1_data     : std_logic_vector(31 downto 0);
    signal id_rs2_data     : std_logic_vector(31 downto 0);
    signal ctrl_alu_op     : std_logic_vector(5 downto 0);
    signal ctrl_alu_src_a  : std_logic;
    signal ctrl_alu_src_b  : std_logic_vector(1 downto 0);
    signal ctrl_reg_write  : std_logic;
    signal ctrl_wb_sel     : std_logic_vector(1 downto 0);
    signal ctrl_data_write : std_logic;
    signal ctrl_data_width : std_logic_vector(1 downto 0);
    signal ctrl_load_unsig : std_logic;
    signal ctrl_branch_op  : std_logic_vector(2 downto 0);
    signal ctrl_is_branch  : std_logic;
    signal ctrl_is_jal     : std_logic;
    signal ctrl_is_jalr    : std_logic;
    signal id_reg_write    : std_logic;
    signal id_mem_read     : std_logic;
    signal id_mem_write    : std_logic;
    signal id_is_branch    : std_logic;
    signal id_is_jal       : std_logic;
    signal id_is_jalr      : std_logic;
    signal id_is_div       : std_logic;

    -- ID/EX pipeline registers
    signal id_ex_pc            : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_pc_plus_4     : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_rs1_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_rs2_data      : std_logic_vector(31 downto 0) := (others => '0');
    signal id_ex_rs1_addr      : std_logic_vector(4 downto 0) := (others => '0');
    signal id_ex_rs2_addr      : std_logic_vector(4 downto 0) := (others => '0');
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
    signal id_ex_mem_write     : std_logic := '0';
    signal id_ex_data_width    : std_logic_vector(1 downto 0) := (others => '0');
    signal id_ex_load_unsigned : std_logic := '0';
    signal id_ex_branch_op     : std_logic_vector(2 downto 0) := (others => '0');
    signal id_ex_is_branch     : std_logic := '0';
    signal id_ex_is_jal        : std_logic := '0';
    signal id_ex_is_jalr       : std_logic := '0';
    signal id_ex_is_div        : std_logic := '0';
    signal id_ex_valid         : std_logic := '0';

    -- EX stage signals
    signal fwd_a               : std_logic_vector(1 downto 0);
    signal fwd_b               : std_logic_vector(1 downto 0);
    signal wb_bypass_a         : std_logic;
    signal wb_bypass_b         : std_logic;
    signal fwd_rs1             : std_logic_vector(31 downto 0);
    signal fwd_rs2             : std_logic_vector(31 downto 0);
    signal alu_a               : std_logic_vector(31 downto 0);
    signal alu_b               : std_logic_vector(31 downto 0);
    signal alu_result          : std_logic_vector(31 downto 0);
    signal div_start           : std_logic;
    signal div_op_sel          : std_logic_vector(1 downto 0);
    signal div_result          : std_logic_vector(31 downto 0);
    signal div_unit_busy       : std_logic;
    signal div_unit_done       : std_logic;
    signal div_stall           : std_logic;
    signal ex_result           : std_logic_vector(31 downto 0);
    signal ex_branch_enable    : std_logic;
    signal branch_taken        : std_logic;
    signal ex_redirect         : std_logic;
    signal jalr_sum            : std_logic_vector(31 downto 0);
    signal pc_plus_imm_b       : std_logic_vector(31 downto 0);
    signal pc_plus_imm_j       : std_logic_vector(31 downto 0);
    signal ex_target_pc        : std_logic_vector(31 downto 0);
    signal ex_mem_read_hazard  : std_logic;
    signal ex_reg_write_eff    : std_logic;
    signal ex_mem_read_eff     : std_logic;
    signal ex_mem_write_eff    : std_logic;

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
    signal ex_mem_wb_sel        : std_logic_vector(1 downto 0) := (others => '0');
    signal ex_mem_mem_read      : std_logic := '0';
    signal ex_mem_mem_write     : std_logic := '0';
    signal ex_mem_data_width    : std_logic_vector(1 downto 0) := (others => '0');
    signal ex_mem_load_unsigned : std_logic := '0';
    signal ex_mem_valid         : std_logic := '0';

    -- MEM stage signals
    signal ex_mem_reg_write_eff : std_logic;
    signal ex_mem_mem_read_eff  : std_logic;
    signal lsu_load_data        : std_logic_vector(31 downto 0);
    signal mem_wb_next_data     : std_logic_vector(31 downto 0);

    -- MEM/WB pipeline registers
    signal mem_wb_wb_data   : std_logic_vector(31 downto 0) := (others => '0');
    signal mem_wb_rd_addr   : std_logic_vector(4 downto 0) := (others => '0');
    signal mem_wb_reg_write : std_logic := '0';
    signal mem_wb_valid     : std_logic := '0';

    -- WB stage signals
    signal wb_reg_write : std_logic;
begin
    -- IF stage: Program Counter and next-PC selection
    pc_plus_4 <= std_logic_vector(unsigned(pc_reg) + to_unsigned(4, 32));
    next_pc   <= ex_target_pc when ex_redirect = '1' else pc_plus_4;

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

    instr_addr <= pc_reg;

    -- IF/ID pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            if_id_pc        <= (others => '0');
            if_id_pc_plus_4 <= (others => '0');
            if_id_instr     <= (others => '0');
            if_id_valid     <= '0';
        elsif rising_edge(clk) then
            if if_id_en = '1' then
                if if_id_flush = '1' then
                    if_id_pc        <= (others => '0');
                    if_id_pc_plus_4 <= (others => '0');
                    if_id_instr     <= (others => '0');
                    if_id_valid     <= '0';
                else
                    if_id_pc        <= pc_reg;
                    if_id_pc_plus_4 <= pc_plus_4;
                    if_id_instr     <= instr_data;
                    if_id_valid     <= '1';
                end if;
            end if;
        end if;
    end process;

    -- ID stage: Instruction decode, immediate extraction, register read, and WB-to-ID bypass
    id_rs1_addr <= if_id_instr(19 downto 15);
    id_rs2_addr <= if_id_instr(24 downto 20);
    id_rd_addr  <= if_id_instr(11 downto 7);
    id_opcode   <= if_id_instr(6 downto 0) when if_id_valid = '1' else (others => '0');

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
            is_jalr       => ctrl_is_jalr
        );

    wb_reg_write <= mem_wb_reg_write and mem_wb_valid;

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

    id_rs1_data <= mem_wb_wb_data when wb_bypass_a = '1' else rf_rs1_data;
    id_rs2_data <= mem_wb_wb_data when wb_bypass_b = '1' else rf_rs2_data;

    id_reg_write <= ctrl_reg_write and if_id_valid;
    id_mem_read  <= '1' when (if_id_valid = '1' and ctrl_wb_sel = "01") else '0';
    id_mem_write <= ctrl_data_write and if_id_valid;
    id_is_branch <= ctrl_is_branch and if_id_valid;
    id_is_jal    <= ctrl_is_jal and if_id_valid;
    id_is_jalr   <= ctrl_is_jalr and if_id_valid;
    id_is_div    <= '1' when (if_id_valid = '1' and (ctrl_alu_op = "001111" or ctrl_alu_op = "010000" or ctrl_alu_op = "010001" or ctrl_alu_op = "010010")) else '0';

    -- ID/EX pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            id_ex_pc            <= (others => '0');
            id_ex_pc_plus_4     <= (others => '0');
            id_ex_rs1_data      <= (others => '0');
            id_ex_rs2_data      <= (others => '0');
            id_ex_rs1_addr      <= (others => '0');
            id_ex_rs2_addr      <= (others => '0');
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
            id_ex_mem_write     <= '0';
            id_ex_data_width    <= (others => '0');
            id_ex_load_unsigned <= '0';
            id_ex_branch_op     <= (others => '0');
            id_ex_is_branch     <= '0';
            id_ex_is_jal        <= '0';
            id_ex_is_jalr       <= '0';
            id_ex_is_div        <= '0';
            id_ex_valid         <= '0';
        elsif rising_edge(clk) then
            if id_ex_en = '1' then
                if id_ex_flush = '1' then
                    id_ex_pc            <= (others => '0');
                    id_ex_pc_plus_4     <= (others => '0');
                    id_ex_rs1_data      <= (others => '0');
                    id_ex_rs2_data      <= (others => '0');
                    id_ex_rs1_addr      <= (others => '0');
                    id_ex_rs2_addr      <= (others => '0');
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
                    id_ex_mem_write     <= '0';
                    id_ex_data_width    <= (others => '0');
                    id_ex_load_unsigned <= '0';
                    id_ex_branch_op     <= (others => '0');
                    id_ex_is_branch     <= '0';
                    id_ex_is_jal        <= '0';
                    id_ex_is_jalr       <= '0';
                    id_ex_is_div        <= '0';
                    id_ex_valid         <= '0';
                else
                    id_ex_pc            <= if_id_pc;
                    id_ex_pc_plus_4     <= if_id_pc_plus_4;
                    id_ex_rs1_data      <= id_rs1_data;
                    id_ex_rs2_data      <= id_rs2_data;
                    id_ex_rs1_addr      <= id_rs1_addr;
                    id_ex_rs2_addr      <= id_rs2_addr;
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
                    id_ex_mem_write     <= id_mem_write;
                    id_ex_data_width    <= ctrl_data_width;
                    id_ex_load_unsigned <= ctrl_load_unsig;
                    id_ex_branch_op     <= ctrl_branch_op;
                    id_ex_is_branch     <= id_is_branch;
                    id_ex_is_jal        <= id_is_jal;
                    id_ex_is_jalr       <= id_is_jalr;
                    id_ex_is_div        <= id_is_div;
                    id_ex_valid         <= if_id_valid;
                end if;
            end if;
        end if;
    end process;

    -- Forwarding and hazard control units
    ex_mem_reg_write_eff <= ex_mem_reg_write and ex_mem_valid;
    ex_mem_mem_read_eff  <= ex_mem_mem_read and ex_mem_valid;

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

    ex_mem_read_hazard <= id_ex_mem_read and id_ex_valid;

    u_hazard_unit : entity work.hazard_unit
        port map(
            id_rs1_addr    => id_rs1_addr,
            id_rs2_addr    => id_rs2_addr,
            id_opcode      => id_opcode,
            id_ex_mem_read => ex_mem_read_hazard,
            id_ex_rd_addr  => id_ex_rd_addr,
            div_busy       => div_stall,
            ex_redirect    => ex_redirect,
            pc_en          => pc_en,
            if_id_en       => if_id_en,
            if_id_flush    => if_id_flush,
            id_ex_en       => id_ex_en,
            id_ex_flush    => id_ex_flush,
            ex_mem_flush   => ex_mem_flush
        );

    -- EX stage: Operand forwarding multiplexers
    with fwd_a select
        fwd_rs1 <= ex_mem_alu_result when "10",
                   mem_wb_wb_data    when "01",
                   id_ex_rs1_data    when others;

    with fwd_b select
        fwd_rs2 <= ex_mem_alu_result when "10",
                   mem_wb_wb_data    when "01",
                   id_ex_rs2_data    when others;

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

    -- Multi-cycle iterative division/remainder unit
    with id_ex_alu_op select
        div_op_sel <= "00" when "001111",
                      "01" when "010000",
                      "10" when "010001",
                      "11" when "010010",
                      "00" when others;

    div_start <= id_ex_valid and id_ex_is_div and (not div_unit_busy) and (not div_unit_done);
    div_stall <= id_ex_valid and id_ex_is_div and (not div_unit_done);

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

    -- EX stage result selection
    ex_result <= id_ex_pc_plus_4 when id_ex_wb_sel = "10" else
                 div_result      when id_ex_is_div = '1' else
                 alu_result;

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

    ex_redirect <= id_ex_valid and (id_ex_is_jal or id_ex_is_jalr or (id_ex_is_branch and branch_taken));

    jalr_sum      <= std_logic_vector(unsigned(fwd_rs1) + unsigned(id_ex_imm_i));
    pc_plus_imm_b <= std_logic_vector(unsigned(id_ex_pc) + unsigned(id_ex_imm_b));
    pc_plus_imm_j <= std_logic_vector(unsigned(id_ex_pc) + unsigned(id_ex_imm_j));

    ex_target_pc <= jalr_sum(31 downto 1) & '0' when id_ex_is_jalr = '1' else
                    pc_plus_imm_j               when id_ex_is_jal = '1' else
                    pc_plus_imm_b;

    ex_reg_write_eff <= id_ex_reg_write and id_ex_valid;
    ex_mem_read_eff  <= id_ex_mem_read and id_ex_valid;
    ex_mem_write_eff <= id_ex_mem_write and id_ex_valid;

    -- EX/MEM pipeline register
    process(clk, rst)
    begin
        if rst = '1' then
            ex_mem_alu_result    <= (others => '0');
            ex_mem_write_data    <= (others => '0');
            ex_mem_rd_addr       <= (others => '0');
            ex_mem_reg_write     <= '0';
            ex_mem_wb_sel        <= (others => '0');
            ex_mem_mem_read      <= '0';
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
                ex_mem_wb_sel        <= (others => '0');
                ex_mem_mem_read      <= '0';
                ex_mem_mem_write     <= '0';
                ex_mem_data_width    <= (others => '0');
                ex_mem_load_unsigned <= '0';
                ex_mem_valid         <= '0';
            else
                ex_mem_alu_result    <= ex_result;
                ex_mem_write_data    <= fwd_rs2;
                ex_mem_rd_addr       <= id_ex_rd_addr;
                ex_mem_reg_write     <= ex_reg_write_eff;
                ex_mem_wb_sel        <= id_ex_wb_sel;
                ex_mem_mem_read      <= ex_mem_read_eff;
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
            mem_wb_wb_data   <= (others => '0');
            mem_wb_rd_addr   <= (others => '0');
            mem_wb_reg_write <= '0';
            mem_wb_valid     <= '0';
        elsif rising_edge(clk) then
            mem_wb_wb_data   <= mem_wb_next_data;
            mem_wb_rd_addr   <= ex_mem_rd_addr;
            mem_wb_reg_write <= ex_mem_reg_write_eff;
            mem_wb_valid     <= ex_mem_valid;
        end if;
    end process;
end rtl;
