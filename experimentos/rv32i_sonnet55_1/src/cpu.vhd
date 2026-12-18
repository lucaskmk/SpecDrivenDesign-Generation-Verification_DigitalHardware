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
    signal pc_s          : std_logic_vector(31 downto 0);
    signal pc_plus4_s    : std_logic_vector(31 downto 0);
    signal imm_s         : std_logic_vector(31 downto 0);
    signal rs1_data_s    : std_logic_vector(31 downto 0);
    signal rs2_data_s    : std_logic_vector(31 downto 0);
    signal wb_data_s     : std_logic_vector(31 downto 0);
    signal alu_a_s       : std_logic_vector(31 downto 0);
    signal alu_b_s       : std_logic_vector(31 downto 0);
    signal alu_result_s  : std_logic_vector(31 downto 0);
    signal alu_op_alu_s  : std_logic_vector(3 downto 0);
    signal load_data_s   : std_logic_vector(31 downto 0);
    signal jalr_target_s : std_logic_vector(31 downto 0);

    signal reg_write_s     : std_logic;
    signal mem_write_s     : std_logic;
    signal mem_write_g_s   : std_logic;
    signal mem_read_s      : std_logic;
    signal alu_src_a_pc_s  : std_logic;
    signal alu_src_b_imm_s : std_logic;
    signal alu_op_ctl_s    : std_logic_vector(3 downto 0);
    signal result_sel_s    : std_logic_vector(1 downto 0);
    signal is_jal_s        : std_logic;
    signal is_jalr_s       : std_logic;
    signal is_branch_s     : std_logic;
    signal width_ctl_s     : std_logic_vector(1 downto 0);
    signal branch_taken_s  : std_logic;
begin
    instr_addr <= pc_s;

    mem_write_g_s <= mem_write_s and (not rst);

    -- explicit adaptation of control_unit alu_op to alu alu_op, by operation name
    process(alu_op_ctl_s)
    begin
        case alu_op_ctl_s is
            when "0000" => alu_op_alu_s <= "0000"; -- ADD
            when "0001" => alu_op_alu_s <= "0001"; -- SUB
            when "0010" => alu_op_alu_s <= "0010"; -- SLL
            when "0011" => alu_op_alu_s <= "0011"; -- SLT
            when "0100" => alu_op_alu_s <= "0100"; -- SLTU
            when "0101" => alu_op_alu_s <= "0101"; -- XOR
            when "0110" => alu_op_alu_s <= "0110"; -- SRL
            when "0111" => alu_op_alu_s <= "0111"; -- SRA
            when "1000" => alu_op_alu_s <= "1000"; -- OR
            when "1001" => alu_op_alu_s <= "1001"; -- AND
            when others => alu_op_alu_s <= "0000";
        end case;
    end process;

    alu_a_s <= pc_s when alu_src_a_pc_s = '1' else rs1_data_s;
    alu_b_s <= imm_s when alu_src_b_imm_s = '1' else rs2_data_s;

    jalr_target_s <= alu_result_s(31 downto 1) & '0';

    -- writeback mux
    process(result_sel_s, alu_result_s, load_data_s, pc_plus4_s, imm_s)
    begin
        case result_sel_s is
            when "00"   => wb_data_s <= alu_result_s;
            when "01"   => wb_data_s <= load_data_s;
            when "10"   => wb_data_s <= pc_plus4_s;
            when others => wb_data_s <= imm_s;
        end case;
    end process;

    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr_data,
            imm   => imm_s
        );

    u_reg_file : entity work.reg_file
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rd_addr  => instr_data(11 downto 7),
            rd_data  => wb_data_s,
            rd_we    => reg_write_s,
            rs1_data => rs1_data_s,
            rs2_data => rs2_data_s
        );

    u_control_unit : entity work.control_unit
        port map (
            instr         => instr_data,
            reg_write     => reg_write_s,
            mem_write     => mem_write_s,
            mem_read      => mem_read_s,
            alu_src_a_pc  => alu_src_a_pc_s,
            alu_src_b_imm => alu_src_b_imm_s,
            alu_op        => alu_op_ctl_s,
            result_sel    => result_sel_s,
            is_jal        => is_jal_s,
            is_jalr       => is_jalr_s,
            is_branch     => is_branch_s,
            data_width    => width_ctl_s
        );

    u_alu : entity work.alu
        port map (
            a      => alu_a_s,
            b      => alu_b_s,
            alu_op => alu_op_alu_s,
            result => alu_result_s
        );

    u_branch_unit : entity work.branch_unit
        port map (
            rs1_data  => rs1_data_s,
            rs2_data  => rs2_data_s,
            funct3    => instr_data(14 downto 12),
            is_branch => is_branch_s,
            taken     => branch_taken_s
        );

    u_load_store_unit : entity work.load_store_unit
        port map (
            addr            => alu_result_s,
            store_data      => rs2_data_s,
            funct3          => instr_data(14 downto 12),
            mem_write       => mem_write_g_s,
            width_in        => width_ctl_s,
            data_read_data  => data_read_data,
            data_addr       => data_addr,
            data_write      => data_write,
            data_width      => data_width,
            data_write_data => data_write_data,
            load_data       => load_data_s
        );

    u_pc_unit : entity work.pc_unit
        port map (
            clk          => clk,
            rst          => rst,
            imm          => imm_s,
            is_jal       => is_jal_s,
            is_jalr      => is_jalr_s,
            branch_taken => branch_taken_s,
            jalr_target  => jalr_target_s,
            pc           => pc_s,
            pc_plus4     => pc_plus4_s
        );
end rtl;
