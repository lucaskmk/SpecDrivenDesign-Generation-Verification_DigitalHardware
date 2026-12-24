library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Single-cycle RV32I CPU with asynchronous instruction and data reads.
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

    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    -- Architectural state
    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : unsigned(31 downto 0) := (others => '0');

    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);

    -- Raw immediates before sign extension
    signal raw_s : std_logic_vector(11 downto 0);
    signal raw_b : std_logic_vector(12 downto 0);
    signal raw_j : std_logic_vector(20 downto 0);

    -- Extended immediates
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Datapath
    signal rs1_data     : std_logic_vector(31 downto 0);
    signal rs2_data     : std_logic_vector(31 downto 0);
    signal alu_b        : std_logic_vector(31 downto 0);
    signal alu_result   : std_logic_vector(31 downto 0);
    signal mem_addr     : std_logic_vector(31 downto 0);
    signal load_byte    : std_logic_vector(7 downto 0);
    signal load_half    : std_logic_vector(15 downto 0);
    signal load_result  : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;
    signal pc_plus4     : unsigned(31 downto 0);
    signal jalr_sum     : unsigned(31 downto 0);
    signal next_pc      : unsigned(31 downto 0);
    signal reg_write    : std_logic;
    signal wb_data      : std_logic_vector(31 downto 0);

begin

    ---------------------------------------------------------------------------
    -- Field extraction
    ---------------------------------------------------------------------------
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);

    ---------------------------------------------------------------------------
    -- Immediate generation
    ---------------------------------------------------------------------------
    raw_s(11 downto 5) <= instr_data(31 downto 25);
    raw_s(4 downto 0)  <= instr_data(11 downto 7);

    raw_b(12)          <= instr_data(31);
    raw_b(11)          <= instr_data(7);
    raw_b(10 downto 5) <= instr_data(30 downto 25);
    raw_b(4 downto 1)  <= instr_data(11 downto 8);
    raw_b(0)           <= '0';

    raw_j(20)           <= instr_data(31);
    raw_j(19 downto 12) <= instr_data(19 downto 12);
    raw_j(11)           <= instr_data(20);
    raw_j(10 downto 1)  <= instr_data(30 downto 21);
    raw_j(0)            <= '0';

    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(raw_s), 32));
    imm_b <= std_logic_vector(resize(signed(raw_b), 32));
    imm_j <= std_logic_vector(resize(signed(raw_j), 32));

    imm_u(31 downto 12) <= instr_data(31 downto 12);
    imm_u(11 downto 0)  <= (others => '0');

    ---------------------------------------------------------------------------
    -- Register file read ports (x0 is never written, so it stays zero)
    ---------------------------------------------------------------------------
    rs1_data <= regs(to_integer(unsigned(rs1)));
    rs2_data <= regs(to_integer(unsigned(rs2)));

    ---------------------------------------------------------------------------
    -- ALU for OP and OP-IMM
    ---------------------------------------------------------------------------
    alu_b <= rs2_data when opcode = OPC_OP else imm_i;

    alu_proc : process(all)
        variable shamt : natural range 0 to 31;
    begin
        shamt := to_integer(unsigned(alu_b(4 downto 0)));
        alu_result <= (others => '0');

        case funct3 is
            when "000" =>
                -- instr(30) selects SUB only for register-register operations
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
                alu_result <= (others => '0');
        end case;
    end process alu_proc;

    ---------------------------------------------------------------------------
    -- Branch comparison
    ---------------------------------------------------------------------------
    branch_proc : process(all)
    begin
        branch_taken <= '0';

        if opcode = OPC_BRANCH then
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
                    branch_taken <= '0';
            end case;
        end if;
    end process branch_proc;

    ---------------------------------------------------------------------------
    -- Next PC selection
    ---------------------------------------------------------------------------
    pc_plus4 <= pc + 4;
    jalr_sum <= unsigned(rs1_data) + unsigned(imm_i);

    next_pc_proc : process(all)
    begin
        next_pc <= pc_plus4;

        if opcode = OPC_JAL then
            next_pc <= pc + unsigned(imm_j);
        elsif opcode = OPC_JALR then
            next_pc    <= jalr_sum;
            next_pc(0) <= '0';
        elsif branch_taken = '1' then
            next_pc <= pc + unsigned(imm_b);
        end if;
    end process next_pc_proc;

    ---------------------------------------------------------------------------
    -- Data memory interface
    ---------------------------------------------------------------------------
    mem_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_s))
                when opcode = OPC_STORE else
                std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));

    instr_addr      <= std_logic_vector(pc);
    data_addr       <= mem_addr;
    data_write_data <= rs2_data;
    data_write      <= '1' when opcode = OPC_STORE and rst = '0' else '0';
    data_width      <= funct3(1 downto 0)
                       when opcode = OPC_STORE or opcode = OPC_LOAD else
                       "10";

    ---------------------------------------------------------------------------
    -- Load data selection and extension
    ---------------------------------------------------------------------------
    with mem_addr(1 downto 0) select load_byte <=
        data_read_data(7 downto 0)   when "00",
        data_read_data(15 downto 8)  when "01",
        data_read_data(23 downto 16) when "10",
        data_read_data(31 downto 24) when others;

    load_half <= data_read_data(31 downto 16) when mem_addr(1) = '1' else
                 data_read_data(15 downto 0);

    load_proc : process(all)
    begin
        case funct3 is
            when "000" =>
                load_result <= std_logic_vector(resize(signed(load_byte), 32));
            when "001" =>
                load_result <= std_logic_vector(resize(signed(load_half), 32));
            when "100" =>
                load_result <= std_logic_vector(resize(unsigned(load_byte), 32));
            when "101" =>
                load_result <= std_logic_vector(resize(unsigned(load_half), 32));
            when others =>
                load_result <= data_read_data;
        end case;
    end process load_proc;

    ---------------------------------------------------------------------------
    -- Write-back selection
    ---------------------------------------------------------------------------
    writeback_proc : process(all)
    begin
        reg_write <= '0';
        wb_data   <= alu_result;

        case opcode is
            when OPC_LUI =>
                reg_write <= '1';
                wb_data   <= imm_u;
            when OPC_AUIPC =>
                reg_write <= '1';
                wb_data   <= std_logic_vector(pc + unsigned(imm_u));
            when OPC_JAL | OPC_JALR =>
                reg_write <= '1';
                wb_data   <= std_logic_vector(pc_plus4);
            when OPC_LOAD =>
                reg_write <= '1';
                wb_data   <= load_result;
            when OPC_OP | OPC_OP_IMM =>
                reg_write <= '1';
                wb_data   <= alu_result;
            when others =>
                reg_write <= '0';
        end case;
    end process writeback_proc;

    ---------------------------------------------------------------------------
    -- Architectural state update
    ---------------------------------------------------------------------------
    state_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if reg_write = '1' and rd /= "00000" then
                regs(to_integer(unsigned(rd))) <= wb_data;
            end if;
        end if;
    end process state_proc;

end architecture rtl;
