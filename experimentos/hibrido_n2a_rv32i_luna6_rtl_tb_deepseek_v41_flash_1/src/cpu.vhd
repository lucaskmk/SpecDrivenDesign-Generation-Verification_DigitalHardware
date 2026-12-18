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

    -- program counter
    signal pc : std_logic_vector(31 downto 0);

    -- instruction fields
    signal opcode   : std_logic_vector(6 downto 0);
    signal funct3   : std_logic_vector(2 downto 0);
    signal funct7   : std_logic_vector(6 downto 0);
    signal rd_addr  : std_logic_vector(4 downto 0);
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);

    -- immediates
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- register file
    signal rs1_data    : std_logic_vector(31 downto 0);
    signal rs2_data    : std_logic_vector(31 downto 0);
    signal rf_rd_data  : std_logic_vector(31 downto 0);
    signal rf_rd_write : std_logic;

    -- alu
    signal alu_a           : std_logic_vector(31 downto 0);
    signal alu_b           : std_logic_vector(31 downto 0);
    signal alu_op          : std_logic_vector(3 downto 0);
    signal alu_result      : std_logic_vector(31 downto 0);
    signal alu_equal       : std_logic;
    signal alu_signed_less : std_logic;
    signal alu_unsigned_less : std_logic;

    -- memory access
    signal mem_is_store       : std_logic;
    signal mem_funct3         : std_logic_vector(2 downto 0);
    signal mem_effective_addr : std_logic_vector(31 downto 0);
    signal mem_store_data     : std_logic_vector(31 downto 0);
    signal mem_load_data      : std_logic_vector(31 downto 0);

    -- decode
    signal is_lui    : std_logic;
    signal is_auipc  : std_logic;
    signal is_jal    : std_logic;
    signal is_jalr   : std_logic;
    signal is_branch : std_logic;
    signal is_load   : std_logic;
    signal is_store  : std_logic;
    signal is_op_imm : std_logic;
    signal is_op     : std_logic;

    -- validity
    signal jalr_valid    : std_logic;
    signal branch_valid  : std_logic;
    signal load_valid    : std_logic;
    signal store_valid   : std_logic;
    signal op_valid      : std_logic;
    signal op_imm_valid  : std_logic;

    -- control
    signal branch_taken : std_logic;
    signal next_pc      : std_logic_vector(31 downto 0);
    signal mem_op       : std_logic;

begin

    ------------------------------------------------------------------
    -- Instruction field extraction
    ------------------------------------------------------------------
    opcode   <= instr_data(6 downto 0);
    funct3   <= instr_data(14 downto 12);
    funct7   <= instr_data(31 downto 25);
    rd_addr  <= instr_data(11 downto 7);
    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);

    -- The PC is always presented on the instruction address bus.
    instr_addr <= pc;

    ------------------------------------------------------------------
    -- Generated component instances
    ------------------------------------------------------------------
    u_immediate_generator : entity work.immediate_generator
        port map(
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_register_file : entity work.register_file
        port map(
            clk      => clk,
            rst      => rst,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rd_addr  => rd_addr,
            rd_data  => rf_rd_data,
            rd_write => rf_rd_write,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    u_alu : entity work.alu
        port map(
            operand_a     => alu_a,
            operand_b     => alu_b,
            operation     => alu_op,
            result        => alu_result,
            equal         => alu_equal,
            signed_less   => alu_signed_less,
            unsigned_less => alu_unsigned_less
        );

    u_memory_access : entity work.memory_access
        port map(
            is_store       => mem_is_store,
            funct3         => mem_funct3,
            effective_addr => mem_effective_addr,
            store_data     => mem_store_data,
            read_data      => data_read_data,
            data_addr      => data_addr,
            data_write     => data_write,
            data_width     => data_width,
            data_write_data => data_write_data,
            load_data      => mem_load_data
        );

    ------------------------------------------------------------------
    -- Opcode decode
    ------------------------------------------------------------------
    is_lui    <= '1' when opcode = "0110111" else '0';
    is_auipc  <= '1' when opcode = "0010111" else '0';
    is_jal    <= '1' when opcode = "1101111" else '0';
    is_jalr   <= '1' when opcode = "1100111" else '0';
    is_branch <= '1' when opcode = "1100011" else '0';
    is_load   <= '1' when opcode = "0000011" else '0';
    is_store  <= '1' when opcode = "0100011" else '0';
    is_op_imm <= '1' when opcode = "0010011" else '0';
    is_op     <= '1' when opcode = "0110011" else '0';

    ------------------------------------------------------------------
    -- Encoding validity
    ------------------------------------------------------------------
    jalr_valid <= '1' when (is_jalr = '1' and funct3 = "000") else '0';

    branch_valid <= '1' when (is_branch = '1' and
                              (funct3 = "000" or funct3 = "001" or
                               funct3 = "100" or funct3 = "101" or
                               funct3 = "110" or funct3 = "111")) else '0';

    load_valid <= '1' when (is_load = '1' and
                            (funct3 = "000" or funct3 = "001" or
                             funct3 = "010" or funct3 = "100" or
                             funct3 = "101")) else '0';

    store_valid <= '1' when (is_store = '1' and
                             (funct3 = "000" or funct3 = "001" or
                              funct3 = "010")) else '0';

    op_valid <= '1' when (is_op = '1' and
                          ((funct7 = "0000000") or
                           (funct7 = "0100000" and
                            (funct3 = "000" or funct3 = "101")))) else '0';

    op_imm_valid <= '1' when (is_op_imm = '1' and
                              ((funct3 = "001" and funct7 = "0000000") or
                               (funct3 = "101" and
                                (funct7 = "0000000" or funct7 = "0100000")) or
                               (funct3 = "000" or funct3 = "010" or
                                funct3 = "011" or funct3 = "100" or
                                funct3 = "110" or funct3 = "111"))) else '0';

    ------------------------------------------------------------------
    -- ALU operation selection
    ------------------------------------------------------------------
    process(all)
    begin
        alu_op <= "0000";
        if is_op = '1' then
            case funct3 is
                when "000" =>
                    if funct7 = "0100000" then
                        alu_op <= "0001"; -- SUB
                    else
                        alu_op <= "0000"; -- ADD
                    end if;
                when "001" =>
                    alu_op <= "0010"; -- SLL
                when "010" =>
                    alu_op <= "0011"; -- SLT
                when "011" =>
                    alu_op <= "0100"; -- SLTU
                when "100" =>
                    alu_op <= "0101"; -- XOR
                when "101" =>
                    if funct7 = "0100000" then
                        alu_op <= "0111"; -- SRA
                    else
                        alu_op <= "0110"; -- SRL
                    end if;
                when "110" =>
                    alu_op <= "1000"; -- OR
                when "111" =>
                    alu_op <= "1001"; -- AND
                when others =>
                    alu_op <= "0000";
            end case;
        elsif is_op_imm = '1' then
            case funct3 is
                when "000" =>
                    alu_op <= "0000"; -- ADDI
                when "001" =>
                    alu_op <= "0010"; -- SLLI
                when "010" =>
                    alu_op <= "0011"; -- SLTI
                when "011" =>
                    alu_op <= "0100"; -- SLTIU
                when "100" =>
                    alu_op <= "0101"; -- XORI
                when "101" =>
                    if funct7 = "0100000" then
                        alu_op <= "0111"; -- SRAI
                    else
                        alu_op <= "0110"; -- SRLI
                    end if;
                when "110" =>
                    alu_op <= "1000"; -- ORI
                when "111" =>
                    alu_op <= "1001"; -- ANDI
                when others =>
                    alu_op <= "0000";
            end case;
        elsif is_branch = '1' then
            alu_op <= "0001"; -- SUB for comparison flags
        else
            alu_op <= "0000"; -- ADD for LUI/AUIPC/JAL/JALR
        end if;
    end process;

    ------------------------------------------------------------------
    -- ALU operand selection
    ------------------------------------------------------------------
    process(all)
    begin
        alu_a <= rs1_data;
        alu_b <= rs2_data;
        if is_lui = '1' then
            alu_a <= (others => '0');
            alu_b <= imm_u;
        elsif is_auipc = '1' then
            alu_a <= pc;
            alu_b <= imm_u;
        elsif is_jal = '1' or is_jalr = '1' then
            alu_a <= pc;
            alu_b <= std_logic_vector(to_unsigned(4, 32));
        elsif is_op_imm = '1' then
            alu_a <= rs1_data;
            alu_b <= imm_i;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Branch decision
    ------------------------------------------------------------------
    process(all)
    begin
        branch_taken <= '0';
        if branch_valid = '1' then
            case funct3 is
                when "000" =>
                    branch_taken <= alu_equal;
                when "001" =>
                    branch_taken <= not alu_equal;
                when "100" =>
                    branch_taken <= alu_signed_less;
                when "101" =>
                    branch_taken <= not alu_signed_less;
                when "110" =>
                    branch_taken <= alu_unsigned_less;
                when "111" =>
                    branch_taken <= not alu_unsigned_less;
                when others =>
                    branch_taken <= '0';
            end case;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Next PC selection
    ------------------------------------------------------------------
    process(all)
        variable jalr_target : std_logic_vector(31 downto 0);
    begin
        next_pc <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        if is_jal = '1' then
            next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
        elsif jalr_valid = '1' then
            jalr_target := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
            next_pc <= jalr_target(31 downto 1) & '0';
        elsif branch_taken = '1' then
            next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
        end if;
    end process;

    ------------------------------------------------------------------
    -- PC register (asynchronous reset)
    ------------------------------------------------------------------
    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Register write data selection
    ------------------------------------------------------------------
    process(all)
    begin
        if is_load = '1' and load_valid = '1' then
            rf_rd_data <= mem_load_data;
        else
            rf_rd_data <= alu_result;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Register write enable
    ------------------------------------------------------------------
    rf_rd_write <= '1' when (is_lui = '1' or
                             is_auipc = '1' or
                             is_jal = '1' or
                             jalr_valid = '1' or
                             (is_load = '1' and load_valid = '1') or
                             (is_op = '1' and op_valid = '1') or
                             (is_op_imm = '1' and op_imm_valid = '1'))
                   else '0';

    ------------------------------------------------------------------
    -- Memory access control
    ------------------------------------------------------------------
    mem_op <= '1' when ((is_load = '1' and load_valid = '1') or
                        (is_store = '1' and store_valid = '1'))
              else '0';

    mem_is_store <= '1' when (is_store = '1' and store_valid = '1') else '0';

    -- For non-memory instructions, present an invalid selector so that
    -- memory_access produces the specified non-memory defaults.
    mem_funct3 <= funct3 when mem_op = '1' else "011";

    process(all)
    begin
        if mem_op = '1' then
            if is_store = '1' then
                mem_effective_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
            else
                mem_effective_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
            end if;
        else
            mem_effective_addr <= (others => '0');
        end if;
    end process;

    mem_store_data <= rs2_data when (is_store = '1' and store_valid = '1')
                      else (others => '0');

end rtl;
