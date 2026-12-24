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
    subtype word_t is std_logic_vector(31 downto 0);
    type reg_array_t is array (0 to 31) of word_t;

    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG    : std_logic_vector(6 downto 0) := "0110011";

    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : word_t := (others => '0');

    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);

    signal imm_i, imm_s, imm_b, imm_u, imm_j : word_t;
    signal rs1_value, rs2_value : word_t;
    signal mem_addr     : word_t;
    signal load_value   : word_t;
    signal alu_result   : word_t;
    signal pc_plus4     : word_t;
    signal next_pc      : word_t;
    signal rd_value     : word_t;
    signal reg_write    : std_logic;
    signal branch_taken : std_logic;
begin
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);

    -- Immediate generation
    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(
                 std_logic_vector'(instr_data(31 downto 25) & instr_data(11 downto 7))), 32));
    imm_b <= std_logic_vector(resize(signed(
                 std_logic_vector'(instr_data(31) & instr_data(7) &
                 instr_data(30 downto 25) & instr_data(11 downto 8) & '0')), 32));
    imm_u <= instr_data(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(
                 std_logic_vector'(instr_data(31) & instr_data(19 downto 12) &
                 instr_data(20) & instr_data(30 downto 21) & '0')), 32));

    -- Register file read; x0 is never written and always reads as zero
    rs1_value <= (others => '0') when rs1 = "00000"
                 else regs(to_integer(unsigned(rs1)));
    rs2_value <= (others => '0') when rs2 = "00000"
                 else regs(to_integer(unsigned(rs2)));

    -- Integer ALU for OP and OP-IMM
    alu_process : process(all)
        variable operand_b : word_t;
        variable shamt     : natural range 0 to 31;
    begin
        if opcode = OP_REG then
            operand_b := rs2_value;
        else
            operand_b := imm_i;
        end if;
        shamt := to_integer(unsigned(operand_b(4 downto 0)));
        alu_result <= (others => '0');

        case funct3 is
            when "000" =>
                if opcode = OP_REG and instr_data(30) = '1' then
                    alu_result <= std_logic_vector(unsigned(rs1_value) - unsigned(operand_b));
                else
                    alu_result <= std_logic_vector(unsigned(rs1_value) + unsigned(operand_b));
                end if;
            when "001" =>
                alu_result <= std_logic_vector(shift_left(unsigned(rs1_value), shamt));
            when "010" =>
                if signed(rs1_value) < signed(operand_b) then
                    alu_result <= x"00000001";
                end if;
            when "011" =>
                if unsigned(rs1_value) < unsigned(operand_b) then
                    alu_result <= x"00000001";
                end if;
            when "100" =>
                alu_result <= rs1_value xor operand_b;
            when "101" =>
                if instr_data(30) = '1' then
                    alu_result <= std_logic_vector(shift_right(signed(rs1_value), shamt));
                else
                    alu_result <= std_logic_vector(shift_right(unsigned(rs1_value), shamt));
                end if;
            when "110" =>
                alu_result <= rs1_value or operand_b;
            when "111" =>
                alu_result <= rs1_value and operand_b;
            when others =>
                null;
        end case;
    end process;

    -- Branch condition
    branch_process : process(all)
    begin
        branch_taken <= '0';
        case funct3 is
            when "000" =>
                if rs1_value = rs2_value then
                    branch_taken <= '1';
                end if;
            when "001" =>
                if rs1_value /= rs2_value then
                    branch_taken <= '1';
                end if;
            when "100" =>
                if signed(rs1_value) < signed(rs2_value) then
                    branch_taken <= '1';
                end if;
            when "101" =>
                if signed(rs1_value) >= signed(rs2_value) then
                    branch_taken <= '1';
                end if;
            when "110" =>
                if unsigned(rs1_value) < unsigned(rs2_value) then
                    branch_taken <= '1';
                end if;
            when "111" =>
                if unsigned(rs1_value) >= unsigned(rs2_value) then
                    branch_taken <= '1';
                end if;
            when others =>
                null;
        end case;
    end process;

    -- Effective address
    mem_addr <= std_logic_vector(unsigned(rs1_value) + unsigned(imm_s))
                when opcode = OP_STORE
                else std_logic_vector(unsigned(rs1_value) + unsigned(imm_i));

    -- Load data selection and extension
    load_process : process(all)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case mem_addr(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;

        if mem_addr(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;

        case funct3 is
            when "000"  => load_value <= std_logic_vector(resize(signed(byte_v), 32));
            when "001"  => load_value <= std_logic_vector(resize(signed(half_v), 32));
            when "100"  => load_value <= std_logic_vector(resize(unsigned(byte_v), 32));
            when "101"  => load_value <= std_logic_vector(resize(unsigned(half_v), 32));
            when others => load_value <= data_read_data;
        end case;
    end process;

    pc_plus4 <= std_logic_vector(unsigned(pc) + 4);

    -- Writeback and next PC selection
    control_process : process(all)
        variable jalr_target : word_t;
    begin
        reg_write <= '0';
        rd_value  <= (others => '0');
        next_pc   <= pc_plus4;
        jalr_target := std_logic_vector(unsigned(rs1_value) + unsigned(imm_i));
        jalr_target(0) := '0';

        case opcode is
            when OP_LUI =>
                reg_write <= '1';
                rd_value  <= imm_u;
            when OP_AUIPC =>
                reg_write <= '1';
                rd_value  <= std_logic_vector(unsigned(pc) + unsigned(imm_u));
            when OP_JAL =>
                reg_write <= '1';
                rd_value  <= pc_plus4;
                next_pc   <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
            when OP_JALR =>
                reg_write <= '1';
                rd_value  <= pc_plus4;
                next_pc   <= jalr_target;
            when OP_BRANCH =>
                if branch_taken = '1' then
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;
            when OP_LOAD =>
                reg_write <= '1';
                rd_value  <= load_value;
            when OP_IMM | OP_REG =>
                reg_write <= '1';
                rd_value  <= alu_result;
            when others =>
                null;
        end case;
    end process;

    -- Architectural state with asynchronous reset
    state_process : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if reg_write = '1' and rd /= "00000" then
                regs(to_integer(unsigned(rd))) <= rd_value;
            end if;
        end if;
    end process;

    -- External interface
    instr_addr      <= pc;
    data_addr       <= mem_addr;
    data_write      <= '1' when opcode = OP_STORE and rst = '0' else '0';
    data_width      <= funct3(1 downto 0);
    data_write_data <= rs2_value;
end rtl;
