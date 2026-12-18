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
end entity cpu;

architecture rtl of cpu is
    subtype word_t is std_logic_vector(31 downto 0);
    subtype reg_index_t is std_logic_vector(4 downto 0);

    type if_id_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
    end record;

    constant IF_ID_BUBBLE : if_id_t := (
        valid => '0',
        pc    => (others => '0'),
        instr => (others => '0')
    );

    type id_ex_t is record
        valid         : std_logic;
        pc            : word_t;
        instr         : word_t;
        immediate     : word_t;
        rs1_index     : reg_index_t;
        rs2_index     : reg_index_t;
        rd_index      : reg_index_t;
        operand1      : word_t;
        operand2      : word_t;
        reg_write     : std_logic;
        mem_read      : std_logic;
        mem_write     : std_logic;
        mem_width     : std_logic_vector(1 downto 0);
        load_unsigned : std_logic;
        is_div        : std_logic;
    end record;

    constant ID_EX_BUBBLE : id_ex_t := (
        valid         => '0',
        pc            => (others => '0'),
        instr         => (others => '0'),
        immediate     => (others => '0'),
        rs1_index     => (others => '0'),
        rs2_index     => (others => '0'),
        rd_index      => (others => '0'),
        operand1      => (others => '0'),
        operand2      => (others => '0'),
        reg_write     => '0',
        mem_read      => '0',
        mem_write     => '0',
        mem_width     => (others => '0'),
        load_unsigned => '0',
        is_div        => '0'
    );

    type ex_mem_t is record
        valid         : std_logic;
        result        : word_t;
        store_data    : word_t;
        rd_index      : reg_index_t;
        reg_write     : std_logic;
        mem_read      : std_logic;
        mem_write     : std_logic;
        mem_width     : std_logic_vector(1 downto 0);
        load_unsigned : std_logic;
    end record;

    constant EX_MEM_BUBBLE : ex_mem_t := (
        valid         => '0',
        result        => (others => '0'),
        store_data    => (others => '0'),
        rd_index      => (others => '0'),
        reg_write     => '0',
        mem_read      => '0',
        mem_write     => '0',
        mem_width     => (others => '0'),
        load_unsigned => '0'
    );

    type mem_wb_t is record
        valid     : std_logic;
        result    : word_t;
        rd_index  : reg_index_t;
        reg_write : std_logic;
    end record;

    constant MEM_WB_BUBBLE : mem_wb_t := (
        valid     => '0',
        result    => (others => '0'),
        rd_index  => (others => '0'),
        reg_write => '0'
    );

    signal pc     : word_t;
    signal if_id  : if_id_t;
    signal id_ex  : id_ex_t;
    signal ex_mem : ex_mem_t;
    signal mem_wb : mem_wb_t;

    signal id_rs1_index     : reg_index_t;
    signal id_rs2_index     : reg_index_t;
    signal id_rd_index      : reg_index_t;
    signal id_uses_rs1      : std_logic;
    signal id_uses_rs2      : std_logic;
    signal id_immediate     : word_t;
    signal id_reg_write     : std_logic;
    signal id_mem_read      : std_logic;
    signal id_mem_write     : std_logic;
    signal id_mem_width     : std_logic_vector(1 downto 0);
    signal id_load_unsigned : std_logic;
    signal id_is_div        : std_logic;

    signal rf_rs1_data : word_t;
    signal rf_rs2_data : word_t;
    signal rf_write_enable : std_logic;

    signal id_operand1 : word_t;
    signal id_operand2 : word_t;
    signal ex_operand1 : word_t;
    signal ex_operand2 : word_t;

    signal alu_result       : word_t;
    signal control_result   : word_t;
    signal ex_result        : word_t;
    signal ex_redirect      : std_logic;
    signal redirect_target  : word_t;

    signal div_start  : std_logic;
    signal div_ready  : std_logic;
    signal div_busy   : std_logic;
    signal div_done   : std_logic;
    signal div_result : word_t;

    signal pc_hold      : std_logic;
    signal pc_redirect  : std_logic;
    signal if_id_hold   : std_logic;
    signal if_id_flush  : std_logic;
    signal id_ex_hold   : std_logic;
    signal id_ex_flush  : std_logic;
    signal ex_mem_flush : std_logic;

    signal load_result : word_t;
    signal wb_input    : word_t;
begin
    u_register_file : entity work.register_file
        port map (
            clk          => clk,
            rst          => rst,
            rs1_index    => id_rs1_index,
            rs2_index    => id_rs2_index,
            rd_index     => mem_wb.rd_index,
            write_enable => rf_write_enable,
            write_data   => mem_wb.result,
            rs1_data     => rf_rs1_data,
            rs2_data     => rf_rs2_data
        );

    u_integer_alu : entity work.integer_alu
        port map (
            instr    => id_ex.instr,
            rs1_data => ex_operand1,
            rs2_data => ex_operand2,
            result   => alu_result
        );

    u_instruction_decoder : entity work.instruction_decoder
        port map (
            valid         => if_id.valid,
            instr         => if_id.instr,
            rs1_index     => id_rs1_index,
            rs2_index     => id_rs2_index,
            rd_index      => id_rd_index,
            uses_rs1      => id_uses_rs1,
            uses_rs2      => id_uses_rs2,
            immediate     => id_immediate,
            reg_write     => id_reg_write,
            mem_read      => id_mem_read,
            mem_write     => id_mem_write,
            mem_width     => id_mem_width,
            load_unsigned => id_load_unsigned,
            is_div        => id_is_div
        );

    u_forwarding_unit : entity work.forwarding_unit
        port map (
            id_rs1_index     => id_rs1_index,
            id_rs2_index     => id_rs2_index,
            id_rs1_data      => rf_rs1_data,
            id_rs2_data      => rf_rs2_data,
            ex_rs1_index     => id_ex.rs1_index,
            ex_rs2_index     => id_ex.rs2_index,
            ex_rs1_data      => id_ex.operand1,
            ex_rs2_data      => id_ex.operand2,
            ex_mem_valid     => ex_mem.valid,
            ex_mem_reg_write => ex_mem.reg_write,
            ex_mem_mem_read  => ex_mem.mem_read,
            ex_mem_rd        => ex_mem.rd_index,
            ex_mem_value     => ex_mem.result,
            mem_wb_valid     => mem_wb.valid,
            mem_wb_reg_write => mem_wb.reg_write,
            mem_wb_rd        => mem_wb.rd_index,
            mem_wb_value     => mem_wb.result,
            id_operand1      => id_operand1,
            id_operand2      => id_operand2,
            ex_operand1      => ex_operand1,
            ex_operand2      => ex_operand2
        );

    u_hazard_control : entity work.hazard_control
        port map (
            id_valid     => if_id.valid,
            id_rs1_index => id_rs1_index,
            id_rs2_index => id_rs2_index,
            id_uses_rs1  => id_uses_rs1,
            id_uses_rs2  => id_uses_rs2,
            ex_valid     => id_ex.valid,
            ex_rd        => id_ex.rd_index,
            ex_mem_read  => id_ex.mem_read,
            ex_is_div    => id_ex.is_div,
            div_done     => div_done,
            ex_redirect  => ex_redirect,
            pc_hold      => pc_hold,
            pc_redirect  => pc_redirect,
            if_id_hold   => if_id_hold,
            if_id_flush  => if_id_flush,
            id_ex_hold   => id_ex_hold,
            id_ex_flush  => id_ex_flush,
            ex_mem_flush => ex_mem_flush
        );

    u_iterative_divider : entity work.iterative_divider
        port map (
            clk      => clk,
            rst      => rst,
            start    => div_start,
            funct3   => id_ex.instr(14 downto 12),
            dividend => ex_operand1,
            divisor  => ex_operand2,
            ready    => div_ready,
            busy     => div_busy,
            done     => div_done,
            result   => div_result
        );

    u_execute_control : entity work.execute_control
        port map (
            valid           => id_ex.valid,
            instr           => id_ex.instr,
            pc              => id_ex.pc,
            immediate       => id_ex.immediate,
            operand1        => ex_operand1,
            operand2        => ex_operand2,
            result          => control_result,
            redirect        => ex_redirect,
            redirect_target => redirect_target
        );

    u_load_formatter : entity work.load_formatter
        port map (
            read_data     => data_read_data,
            address_low   => ex_mem.result(1 downto 0),
            width         => ex_mem.mem_width,
            load_unsigned => ex_mem.load_unsigned,
            result        => load_result
        );

    instr_addr      <= pc;
    data_addr       <= ex_mem.result;
    data_width      <= ex_mem.mem_width;
    data_write_data <= ex_mem.store_data;
    data_write      <= ex_mem.valid and ex_mem.mem_write and not rst;

    rf_write_enable <= mem_wb.valid and mem_wb.reg_write and not rst;

    div_start <= id_ex.valid and id_ex.is_div and div_ready and not rst;

    ex_result <= div_result when id_ex.is_div = '1' else
                 alu_result when id_ex.instr(6 downto 0) = "0110011" or
                                 id_ex.instr(6 downto 0) = "0010011" else
                 control_result;

    wb_input <= load_result when ex_mem.mem_read = '1' else ex_mem.result;

    process(clk, rst)
    begin
        if rst = '1' then
            pc     <= (others => '0');
            if_id  <= IF_ID_BUBBLE;
            id_ex  <= ID_EX_BUBBLE;
            ex_mem <= EX_MEM_BUBBLE;
            mem_wb <= MEM_WB_BUBBLE;
        elsif rising_edge(clk) then
            if pc_hold = '0' then
                if pc_redirect = '1' then
                    pc <= redirect_target;
                else
                    pc <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
                end if;
            end if;

            if if_id_flush = '1' then
                if_id <= IF_ID_BUBBLE;
            elsif if_id_hold = '0' then
                if_id.valid <= '1';
                if_id.pc    <= pc;
                if_id.instr <= instr_data;
            end if;

            if id_ex_flush = '1' then
                id_ex <= ID_EX_BUBBLE;
            elsif id_ex_hold = '0' then
                id_ex.valid         <= if_id.valid;
                id_ex.pc            <= if_id.pc;
                id_ex.instr         <= if_id.instr;
                id_ex.immediate     <= id_immediate;
                id_ex.rs1_index     <= id_rs1_index;
                id_ex.rs2_index     <= id_rs2_index;
                id_ex.rd_index      <= id_rd_index;
                id_ex.operand1      <= id_operand1;
                id_ex.operand2      <= id_operand2;
                id_ex.reg_write     <= id_reg_write;
                id_ex.mem_read      <= id_mem_read;
                id_ex.mem_write     <= id_mem_write;
                id_ex.mem_width     <= id_mem_width;
                id_ex.load_unsigned <= id_load_unsigned;
                id_ex.is_div        <= id_is_div;
            end if;

            if ex_mem_flush = '1' then
                ex_mem <= EX_MEM_BUBBLE;
            else
                ex_mem.valid         <= id_ex.valid;
                ex_mem.result        <= ex_result;
                ex_mem.store_data    <= ex_operand2;
                ex_mem.rd_index      <= id_ex.rd_index;
                ex_mem.reg_write     <= id_ex.reg_write;
                ex_mem.mem_read      <= id_ex.mem_read;
                ex_mem.mem_write     <= id_ex.mem_write;
                ex_mem.mem_width     <= id_ex.mem_width;
                ex_mem.load_unsigned <= id_ex.load_unsigned;
            end if;

            mem_wb.valid     <= ex_mem.valid;
            mem_wb.result    <= wb_input;
            mem_wb.rd_index  <= ex_mem.rd_index;
            mem_wb.reg_write <= ex_mem.reg_write;
        end if;
    end process;
end architecture rtl;
