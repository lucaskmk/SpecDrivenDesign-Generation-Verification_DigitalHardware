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

    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : unsigned(31 downto 0) := (others => '0');

    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);

    signal imm_i : word_t;
    signal imm_s : word_t;
    signal imm_b : word_t;
    signal imm_u : word_t;
    signal imm_j : word_t;

    signal rs1_data : word_t;
    signal rs2_data : word_t;

    signal alu_b      : word_t;
    signal alu_result : word_t;
    signal load_data  : word_t;
    signal mem_addr   : word_t;

    signal branch_taken : std_logic;
    signal reg_write    : std_logic;
    signal rd_data      : word_t;
    signal pc_plus4     : unsigned(31 downto 0);
    signal next_pc      : unsigned(31 downto 0);

begin

    -- Instruction fields
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);

    -- Immediate generator
    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr_data(31 downto 25) & instr_data(11 downto 7))), 32));
    imm_b <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr_data(31) & instr_data(7) & instr_data(30 downto 25) &
                 instr_data(11 downto 8) & '0')), 32));
    imm_u <= instr_data(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr_data(31) & instr_data(19 downto 12) & instr_data(20) &
                 instr_data(30 downto 21) & '0')), 32));

    -- Register file read (x0 always reads as zero)
    rs1_data <= (others => '0') when rs1 = "00000"
                else regs(to_integer(unsigned(rs1)));
    rs2_data <= (others => '0') when rs2 = "00000"
                else regs(to_integer(unsigned(rs2)));

    -- ALU
    alu_b <= rs2_data when opcode = OPC_OP else imm_i;

    alu_process : process(all)
        variable shamt : natural range 0 to 31;
    begin
        shamt := to_integer(unsigned(alu_b(4 downto 0)));
        alu_result <= (others => '0');

        case funct3 is
            when "000" =>
                if opcode = OPC_OP and instr_data(30) = '1' then
                    alu_result <= std_logic_vector(unsigned(rs1_data) - unsigned(alu_b));
                else
                    alu_result <= std_logic_vector(unsigned(rs1_data) + unsigned(alu_b));
                end if;
            when "001" =>
                alu_result <= std_logic_vector(shift_left(unsigned(rs1_data), shamt));
            when "010" =>
                if signed(rs1_data) < signed(alu_b) then
                    alu_result(0) <= '1';
                end if;
            when "011" =>
                if unsigned(rs1_data) < unsigned(alu_b) then
                    alu_result(0) <= '1';
                end if;
            when "100" =>
                alu_result <= rs1_data xor alu_b;
            when "101" =>
                if instr_data(30) = '1' then
                    alu_result <= std_logic_vector(shift_right(signed(rs1_data), shamt));
                else
                    alu_result <= std_logic_vector(shift_right(unsigned(rs1_data), shamt));
                end if;
            when "110" =>
                alu_result <= rs1_data or alu_b;
            when "111" =>
                alu_result <= rs1_data and alu_b;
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
                if rs1_data = rs2_data then
                    branch_taken <= '1';
                end if;
            when "001" =>
                if rs1_data /= rs2_data then
                    branch_taken <= '1';
                end if;
            when "100" =>
                if signed(rs1_data) < signed(rs2_data) then
                    branch_taken <= '1';
                end if;
            when "101" =>
                if signed(rs1_data) >= signed(rs2_data) then
                    branch_taken <= '1';
                end if;
            when "110" =>
                if unsigned(rs1_data) < unsigned(rs2_data) then
                    branch_taken <= '1';
                end if;
            when "111" =>
                if unsigned(rs1_data) >= unsigned(rs2_data) then
                    branch_taken <= '1';
                end if;
            when others =>
                null;
        end case;
    end process;

    -- Data memory interface
    mem_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_s))
                when opcode = OPC_STORE
                else std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));

    data_addr       <= mem_addr;
    data_write      <= '1' when opcode = OPC_STORE and rst = '0' else '0';
    data_width      <= funct3(1 downto 0)
                       when opcode = OPC_STORE or opcode = OPC_LOAD
                       else "10";
    data_write_data <= rs2_data;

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
            when "000" =>
                load_data <= std_logic_vector(resize(signed(byte_v), 32));
            when "001" =>
                load_data <= std_logic_vector(resize(signed(half_v), 32));
            when "100" =>
                load_data <= std_logic_vector(resize(unsigned(byte_v), 32));
            when "101" =>
                load_data <= std_logic_vector(resize(unsigned(half_v), 32));
            when others =>
                load_data <= data_read_data;
        end case;
    end process;

    pc_plus4 <= pc + 4;

    -- Write-back selection
    writeback_process : process(all)
    begin
        reg_write <= '0';
        rd_data   <= (others => '0');

        case opcode is
            when OPC_LUI =>
                reg_write <= '1';
                rd_data   <= imm_u;
            when OPC_AUIPC =>
                reg_write <= '1';
                rd_data   <= std_logic_vector(pc + unsigned(imm_u));
            when OPC_JAL | OPC_JALR =>
                reg_write <= '1';
                rd_data   <= std_logic_vector(pc_plus4);
            when OPC_LOAD =>
                reg_write <= '1';
                rd_data   <= load_data;
            when OPC_OP_IMM | OPC_OP =>
                reg_write <= '1';
                rd_data   <= alu_result;
            when others =>
                null;
        end case;
    end process;

    -- Next PC selection
    next_pc_process : process(all)
        variable jalr_target : unsigned(31 downto 0);
    begin
        jalr_target := unsigned(rs1_data) + unsigned(imm_i);
        jalr_target(0) := '0';

        if opcode = OPC_JAL then
            next_pc <= pc + unsigned(imm_j);
        elsif opcode = OPC_JALR then
            next_pc <= jalr_target;
        elsif opcode = OPC_BRANCH and branch_taken = '1' then
            next_pc <= pc + unsigned(imm_b);
        else
            next_pc <= pc_plus4;
        end if;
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
                regs(to_integer(unsigned(rd))) <= rd_data;
            end if;
        end if;
    end process;

    instr_addr <= std_logic_vector(pc);

end rtl;
