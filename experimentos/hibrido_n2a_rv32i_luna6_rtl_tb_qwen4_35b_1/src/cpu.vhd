-- Single-cycle RV32I CPU top level.
-- Composes the register file and the ALU; owns the PC register, the
-- instruction decoder, the immediate generator, the write-back mux and the
-- byte-addressed load/store transaction outputs.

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

    -- RV32I opcodes
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";

    -- rv32_alu operation encodings
    constant ALU_ADD  : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SUB  : std_logic_vector(3 downto 0) := "0001";
    constant ALU_AND  : std_logic_vector(3 downto 0) := "0010";
    constant ALU_OR   : std_logic_vector(3 downto 0) := "0011";
    constant ALU_XOR  : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SLL  : std_logic_vector(3 downto 0) := "0101";
    constant ALU_SRL  : std_logic_vector(3 downto 0) := "0110";
    constant ALU_SRA  : std_logic_vector(3 downto 0) := "0111";
    constant ALU_SLT  : std_logic_vector(3 downto 0) := "1000";
    constant ALU_SLTU : std_logic_vector(3 downto 0) := "1001";

    -- Architectural state
    signal pc        : std_logic_vector(31 downto 0) := (others => '0');
    signal next_pc   : std_logic_vector(31 downto 0);
    signal pc_plus_4 : std_logic_vector(31 downto 0);

    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);
    signal funct7 : std_logic_vector(6 downto 0);

    -- Immediates
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Register file interface
    signal rs1_data  : std_logic_vector(31 downto 0);
    signal rs2_data  : std_logic_vector(31 downto 0);
    signal reg_write : std_logic;
    signal reg_wdata : std_logic_vector(31 downto 0);

    -- ALU interface
    signal alu_a      : std_logic_vector(31 downto 0);
    signal alu_b      : std_logic_vector(31 downto 0);
    signal alu_op     : std_logic_vector(3 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal alu_equal  : std_logic;
    signal alu_less_s : std_logic;
    signal alu_less_u : std_logic;

    -- Decoded instruction class
    signal is_load   : std_logic;
    signal is_store  : std_logic;
    signal is_opimm  : std_logic;
    signal is_op     : std_logic;
    signal is_branch : std_logic;
    signal is_jalr   : std_logic;
    signal is_jal    : std_logic;
    signal is_lui    : std_logic;
    signal is_auipc  : std_logic;

    -- Control flow
    signal branch_taken  : std_logic;
    signal branch_target : std_logic_vector(31 downto 0);
    signal jalr_target   : std_logic_vector(31 downto 0);

    -- Memory transaction
    signal eff_addr  : std_logic_vector(31 downto 0);
    signal load_data : std_logic_vector(31 downto 0);

begin

    --------------------------------------------------------------------
    -- Instruction field extraction and PC exposure
    --------------------------------------------------------------------
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);
    funct7 <= instr_data(31 downto 25);

    instr_addr <= pc;

    --------------------------------------------------------------------
    -- Immediate generation
    --------------------------------------------------------------------
    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));

    imm_s <= std_logic_vector(resize(
                signed(instr_data(31 downto 25) & instr_data(11 downto 7)), 32));

    imm_b <= std_logic_vector(resize(
                signed(instr_data(31) & instr_data(7) & instr_data(30 downto 25)
                       & instr_data(11 downto 8) & "0"), 32));

    imm_u <= instr_data(31 downto 12) & "000000000000";

    imm_j <= std_logic_vector(resize(
                signed(instr_data(31) & instr_data(19 downto 12) & instr_data(20)
                       & instr_data(30 downto 21) & "0"), 32));

    --------------------------------------------------------------------
    -- Instruction class decoding
    --------------------------------------------------------------------
    is_load   <= '1' when opcode = OPC_LOAD   else '0';
    is_store  <= '1' when opcode = OPC_STORE  else '0';
    is_opimm  <= '1' when opcode = OPC_OPIMM  else '0';
    is_op     <= '1' when opcode = OPC_OP     else '0';
    is_branch <= '1' when opcode = OPC_BRANCH else '0';
    is_jalr   <= '1' when (opcode = OPC_JALR and funct3 = "000") else '0';
    is_jal    <= '1' when opcode = OPC_JAL    else '0';
    is_lui    <= '1' when opcode = OPC_LUI    else '0';
    is_auipc  <= '1' when opcode = OPC_AUIPC  else '0';

    --------------------------------------------------------------------
    -- ALU operand and operation selection
    --------------------------------------------------------------------
    process(opcode, funct3, funct7, pc, rs1_data, rs2_data,
            imm_i, imm_s, imm_u, imm_j)
    begin
        alu_a  <= rs1_data;
        alu_b  <= (others => '0');
        alu_op <= ALU_ADD;

        case opcode is
            when OPC_OP =>
                alu_b <= rs2_data;
                case funct3 is
                    when "000" =>
                        if funct7(5) = '1' then
                            alu_op <= ALU_SUB;
                        else
                            alu_op <= ALU_ADD;
                        end if;
                    when "001"  => alu_op <= ALU_SLL;
                    when "010"  => alu_op <= ALU_SLT;
                    when "011"  => alu_op <= ALU_SLTU;
                    when "100"  => alu_op <= ALU_XOR;
                    when "101"  =>
                        if funct7(5) = '1' then
                            alu_op <= ALU_SRA;
                        else
                            alu_op <= ALU_SRL;
                        end if;
                    when "110"  => alu_op <= ALU_OR;
                    when others => alu_op <= ALU_AND;
                end case;

            when OPC_OPIMM =>
                alu_b <= imm_i;
                case funct3 is
                    when "000"  => alu_op <= ALU_ADD;
                    when "001"  => alu_op <= ALU_SLL;
                    when "010"  => alu_op <= ALU_SLT;
                    when "011"  => alu_op <= ALU_SLTU;
                    when "100"  => alu_op <= ALU_XOR;
                    when "101"  =>
                        if funct7(5) = '1' then
                            alu_op <= ALU_SRA;
                        else
                            alu_op <= ALU_SRL;
                        end if;
                    when "110"  => alu_op <= ALU_OR;
                    when others => alu_op <= ALU_AND;
                end case;

            when OPC_LOAD =>
                alu_b  <= imm_i;
                alu_op <= ALU_ADD;

            when OPC_STORE =>
                alu_b  <= imm_s;
                alu_op <= ALU_ADD;

            when OPC_JALR =>
                alu_b  <= imm_i;
                alu_op <= ALU_ADD;

            when OPC_JAL =>
                alu_a  <= pc;
                alu_b  <= imm_j;
                alu_op <= ALU_ADD;

            when OPC_AUIPC =>
                alu_a  <= pc;
                alu_b  <= imm_u;
                alu_op <= ALU_ADD;

            when OPC_BRANCH =>
                alu_b  <= rs2_data;
                alu_op <= ALU_ADD;

            when others =>
                alu_b  <= (others => '0');
                alu_op <= ALU_ADD;
        end case;
    end process;

    --------------------------------------------------------------------
    -- Branch condition
    --------------------------------------------------------------------
    process(opcode, funct3, alu_equal, alu_less_s, alu_less_u)
        variable cond : std_logic;
    begin
        cond := '0';
        if opcode = OPC_BRANCH then
            case funct3 is
                when "000"  => cond := alu_equal;
                when "001"  => cond := not alu_equal;
                when "100"  => cond := alu_less_s;
                when "101"  => cond := not alu_less_s;
                when "110"  => cond := alu_less_u;
                when "111"  => cond := not alu_less_u;
                when others => cond := '0';
            end case;
        end if;
        branch_taken <= cond;
    end process;

    --------------------------------------------------------------------
    -- Next PC computation (JAL/JALR, taken branch, otherwise PC + 4)
    --------------------------------------------------------------------
    pc_plus_4     <= std_logic_vector(unsigned(pc) + 4);
    branch_target <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
    jalr_target   <= alu_result(31 downto 1) & "0";

    next_pc <= jalr_target   when is_jalr = '1' else
               alu_result    when is_jal = '1'  else
               branch_target when branch_taken = '1' else
               pc_plus_4;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    --------------------------------------------------------------------
    -- Load data selection and sign/zero extension
    --------------------------------------------------------------------
    eff_addr <= alu_result;

    process(funct3, eff_addr, data_read_data)
    begin
        load_data <= (others => '0');
        case funct3 is
            when "000" =>  -- LB
                case eff_addr(1 downto 0) is
                    when "00"   => load_data <= std_logic_vector(resize(signed(data_read_data(7 downto 0)), 32));
                    when "01"   => load_data <= std_logic_vector(resize(signed(data_read_data(15 downto 8)), 32));
                    when "10"   => load_data <= std_logic_vector(resize(signed(data_read_data(23 downto 16)), 32));
                    when others => load_data <= std_logic_vector(resize(signed(data_read_data(31 downto 24)), 32));
                end case;
            when "001" =>  -- LH
                case eff_addr(1 downto 0) is
                    when "10"   => load_data <= std_logic_vector(resize(signed(data_read_data(31 downto 16)), 32));
                    when others => load_data <= std_logic_vector(resize(signed(data_read_data(15 downto 0)), 32));
                end case;
            when "010" =>  -- LW
                load_data <= data_read_data;
            when "100" =>  -- LBU
                case eff_addr(1 downto 0) is
                    when "00"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(7 downto 0)), 32));
                    when "01"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(15 downto 8)), 32));
                    when "10"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(23 downto 16)), 32));
                    when others => load_data <= std_logic_vector(resize(unsigned(data_read_data(31 downto 24)), 32));
                end case;
            when "101" =>  -- LHU
                case eff_addr(1 downto 0) is
                    when "10"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(31 downto 16)), 32));
                    when others => load_data <= std_logic_vector(resize(unsigned(data_read_data(15 downto 0)), 32));
                end case;
            when others =>
                load_data <= (others => '0');
        end case;
    end process;

    --------------------------------------------------------------------
    -- Write-back selection and register write enable
    --------------------------------------------------------------------
    process(opcode, alu_result, imm_u, pc_plus_4, load_data)
    begin
        case opcode is
            when OPC_LOAD  => reg_wdata <= load_data;
            when OPC_LUI   => reg_wdata <= imm_u;
            when OPC_AUIPC => reg_wdata <= alu_result;
            when OPC_JAL   => reg_wdata <= pc_plus_4;
            when OPC_JALR  => reg_wdata <= pc_plus_4;
            when others    => reg_wdata <= alu_result;
        end case;
    end process;

    reg_write <= '1' when (is_load = '1' or is_op = '1' or is_opimm = '1' or
                           is_lui = '1' or is_auipc = '1' or is_jal = '1' or
                           is_jalr = '1')
                 else '0';

    --------------------------------------------------------------------
    -- Memory transaction outputs
    --------------------------------------------------------------------
    data_addr       <= alu_result;
    data_write_data <= rs2_data;

    process(opcode, funct3)
    begin
        data_write <= '0';
        data_width <= "00";

        if opcode = OPC_STORE then
            case funct3 is
                when "000"  => data_write <= '1'; data_width <= "00";
                when "001"  => data_write <= '1'; data_width <= "01";
                when "010"  => data_write <= '1'; data_width <= "10";
                when others => data_write <= '0'; data_width <= "00";
            end case;
        elsif opcode = OPC_LOAD then
            case funct3 is
                when "000" | "100" => data_width <= "00";
                when "001" | "101" => data_width <= "01";
                when "010"         => data_width <= "10";
                when others        => data_width <= "00";
            end case;
        end if;
    end process;

    --------------------------------------------------------------------
    -- Component instances
    --------------------------------------------------------------------
    u_register_file : entity work.register_file
        port map (
            clk          => clk,
            rst          => rst,
            read_addr1   => rs1,
            read_addr2   => rs2,
            read_data1   => rs1_data,
            read_data2   => rs2_data,
            write_enable => reg_write,
            write_addr   => rd,
            write_data   => reg_wdata
        );

    u_rv32_alu : entity work.rv32_alu
        port map (
            operand_a     => alu_a,
            operand_b     => alu_b,
            operation     => alu_op,
            result        => alu_result,
            equal         => alu_equal,
            less_signed   => alu_less_s,
            less_unsigned => alu_less_u
        );

end rtl;
