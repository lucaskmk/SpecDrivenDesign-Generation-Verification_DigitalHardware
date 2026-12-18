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

    ---------------------------------------------------------------------------
    -- Immediates produced by immediate_generator
    ---------------------------------------------------------------------------
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Zero extended shift amount for shift-immediate operations
    signal shamt_ext : std_logic_vector(31 downto 0);

    ---------------------------------------------------------------------------
    -- Register file interface
    ---------------------------------------------------------------------------
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal wb_data  : std_logic_vector(31 downto 0);
    signal rd_write : std_logic;

    ---------------------------------------------------------------------------
    -- ALU interface
    ---------------------------------------------------------------------------
    signal alu_a          : std_logic_vector(31 downto 0);
    signal alu_b          : std_logic_vector(31 downto 0);
    signal alu_op         : std_logic_vector(3 downto 0);
    signal alu_result     : std_logic_vector(31 downto 0);
    signal alu_equal      : std_logic;
    signal alu_less_s     : std_logic;
    signal alu_less_u     : std_logic;

    ---------------------------------------------------------------------------
    -- Program counter (all PC arithmetic is 32-bit wraparound)
    ---------------------------------------------------------------------------
    signal pc          : std_logic_vector(31 downto 0);
    signal pc_plus_4   : std_logic_vector(31 downto 0);
    signal pc_plus_j   : std_logic_vector(31 downto 0);
    signal pc_plus_b   : std_logic_vector(31 downto 0);
    signal pc_next     : std_logic_vector(31 downto 0);
    signal jalr_target : std_logic_vector(31 downto 0);

    ---------------------------------------------------------------------------
    -- Decoded instruction enables (only supported encodings)
    ---------------------------------------------------------------------------
    signal en_lui    : std_logic;
    signal en_auipc  : std_logic;
    signal en_jal    : std_logic;
    signal en_jalr   : std_logic;
    signal en_branch : std_logic;
    signal en_load   : std_logic;
    signal en_store  : std_logic;
    signal en_op_imm : std_logic;
    signal en_op     : std_logic;

    signal branch_taken : std_logic;
    signal load_result  : std_logic_vector(31 downto 0);

begin

    ---------------------------------------------------------------------------
    -- Immediates
    ---------------------------------------------------------------------------
    u_immediate_generator : entity work.immediate_generator
        port map (
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    -- Shift amount is the zero extended instr_data(24 downto 20)
    shamt_ext <= std_logic_vector(resize(unsigned(instr_data(24 downto 20)), 32));

    ---------------------------------------------------------------------------
    -- Instruction decode: only encodings listed as supported are enabled.
    -- Instruction fields are extracted locally from instr_data so the decode
    -- never observes a stale derived field value.
    ---------------------------------------------------------------------------
    process (instr_data)
        variable v_opcode : std_logic_vector(6 downto 0);
        variable v_funct3 : std_logic_vector(2 downto 0);
        variable v_funct7 : std_logic_vector(6 downto 0);
    begin
        v_opcode := instr_data(6 downto 0);
        v_funct3 := instr_data(14 downto 12);
        v_funct7 := instr_data(31 downto 25);

        en_lui    <= '0';
        en_auipc  <= '0';
        en_jal    <= '0';
        en_jalr   <= '0';
        en_branch <= '0';
        en_load   <= '0';
        en_store  <= '0';
        en_op_imm <= '0';
        en_op     <= '0';

        case v_opcode is
            when "0110111" =>                        -- LUI
                en_lui <= '1';

            when "0010111" =>                        -- AUIPC
                en_auipc <= '1';

            when "1101111" =>                        -- JAL
                en_jal <= '1';

            when "1100111" =>                        -- JALR
                if v_funct3 = "000" then
                    en_jalr <= '1';
                end if;

            when "1100011" =>                        -- Branches
                case v_funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        en_branch <= '1';
                    when others =>
                        en_branch <= '0';
                end case;

            when "0000011" =>                        -- Loads
                case v_funct3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        en_load <= '1';
                    when others =>
                        en_load <= '0';
                end case;

            when "0100011" =>                        -- Stores
                case v_funct3 is
                    when "000" | "001" | "010" =>
                        en_store <= '1';
                    when others =>
                        en_store <= '0';
                end case;

            when "0010011" =>                        -- OP-IMM
                case v_funct3 is
                    when "000" | "010" | "011" | "100" | "110" | "111" =>
                        en_op_imm <= '1';
                    when "001" =>                    -- SLLI
                        if v_funct7 = "0000000" then
                            en_op_imm <= '1';
                        end if;
                    when "101" =>                    -- SRLI / SRAI
                        if v_funct7 = "0000000" or v_funct7 = "0100000" then
                            en_op_imm <= '1';
                        end if;
                    when others =>
                        en_op_imm <= '0';
                end case;

            when "0110011" =>                        -- OP (R-type)
                case v_funct3 is
                    when "000" | "101" =>            -- ADD/SUB and SRL/SRA
                        if v_funct7 = "0000000" or v_funct7 = "0100000" then
                            en_op <= '1';
                        end if;
                    when "001" | "010" | "011" | "100" | "110" | "111" =>
                        if v_funct7 = "0000000" then
                            en_op <= '1';
                        end if;
                    when others =>
                        en_op <= '0';
                end case;

            when others =>
                null;
        end case;
    end process;

    ---------------------------------------------------------------------------
    -- ALU operation selector (private encoding of rv32_alu)
    ---------------------------------------------------------------------------
    process (instr_data)
        variable v_opcode : std_logic_vector(6 downto 0);
        variable v_funct3 : std_logic_vector(2 downto 0);
        variable v_funct7 : std_logic_vector(6 downto 0);
    begin
        v_opcode := instr_data(6 downto 0);
        v_funct3 := instr_data(14 downto 12);
        v_funct7 := instr_data(31 downto 25);

        alu_op <= "0000";
        case v_opcode is
            when "0110011" =>                        -- OP
                case v_funct3 is
                    when "000" =>
                        if v_funct7(5) = '1' then
                            alu_op <= "0001";        -- SUB
                        else
                            alu_op <= "0000";        -- ADD
                        end if;
                    when "001" => alu_op <= "0010";  -- SLL
                    when "010" => alu_op <= "1000";  -- SLT
                    when "011" => alu_op <= "1001";  -- SLTU
                    when "100" => alu_op <= "0111";  -- XOR
                    when "101" =>
                        if v_funct7(5) = '1' then
                            alu_op <= "0100";        -- SRA
                        else
                            alu_op <= "0011";        -- SRL
                        end if;
                    when "110" => alu_op <= "0110";  -- OR
                    when "111" => alu_op <= "0101";  -- AND
                    when others => alu_op <= "0000";
                end case;

            when "0010011" =>                        -- OP-IMM
                case v_funct3 is
                    when "000" => alu_op <= "0000";  -- ADDI
                    when "001" => alu_op <= "0010";  -- SLLI
                    when "010" => alu_op <= "1000";  -- SLTI
                    when "011" => alu_op <= "1001";  -- SLTIU
                    when "100" => alu_op <= "0111";  -- XORI
                    when "101" =>
                        if instr_data(30) = '1' then
                            alu_op <= "0100";        -- SRAI
                        else
                            alu_op <= "0011";        -- SRLI
                        end if;
                    when "110" => alu_op <= "0110";  -- ORI
                    when "111" => alu_op <= "0101";  -- ANDI
                    when others => alu_op <= "0000";
                end case;

            when others =>
                alu_op <= "0000";
        end case;
    end process;

    ---------------------------------------------------------------------------
    -- ALU operand selection
    ---------------------------------------------------------------------------
    -- AUIPC uses the program counter as the left operand
    alu_a <= pc when en_auipc = '1' else rs1_data;

    alu_b <= imm_u     when (en_lui = '1' or en_auipc = '1') else
             shamt_ext when (en_op_imm = '1' and
                             (instr_data(14 downto 12) = "001" or
                              instr_data(14 downto 12) = "101")) else
             imm_s     when en_store = '1' else
             imm_i     when (en_load = '1' or en_jalr = '1' or en_op_imm = '1') else
             rs2_data;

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

    ---------------------------------------------------------------------------
    -- Branch condition evaluation (uses ALU comparison flags only)
    ---------------------------------------------------------------------------
    branch_taken <= '1' when (en_branch = '1' and instr_data(14 downto 12) = "000" and alu_equal = '1') else
                    '1' when (en_branch = '1' and instr_data(14 downto 12) = "001" and alu_equal = '0') else
                    '1' when (en_branch = '1' and instr_data(14 downto 12) = "100" and alu_less_s = '1') else
                    '1' when (en_branch = '1' and instr_data(14 downto 12) = "101" and alu_less_s = '0') else
                    '1' when (en_branch = '1' and instr_data(14 downto 12) = "110" and alu_less_u = '1') else
                    '1' when (en_branch = '1' and instr_data(14 downto 12) = "111" and alu_less_u = '0') else
                    '0';

    ---------------------------------------------------------------------------
    -- Next PC generation: JAL/JALR, then taken branch, then PC + 4.
    -- All PC arithmetic wraps modulo 2^32.
    ---------------------------------------------------------------------------
    pc_plus_4 <= std_logic_vector(unsigned(pc) + 4);
    pc_plus_j <= std_logic_vector(signed(pc) + signed(imm_j));
    pc_plus_b <= std_logic_vector(signed(pc) + signed(imm_b));

    -- JALR target: (rs1 + I) with bit 0 cleared
    jalr_target <= alu_result(31 downto 1) & "0";

    pc_next <= pc_plus_j when en_jal = '1' else
               jalr_target when en_jalr = '1' else
               pc_plus_b when branch_taken = '1' else
               pc_plus_4;

    process (clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= pc_next;
        end if;
    end process;

    instr_addr <= pc;

    ---------------------------------------------------------------------------
    -- Data memory interface
    ---------------------------------------------------------------------------
    data_addr       <= alu_result;
    data_write_data <= rs2_data;

    data_write <= '0' when rst = '1' else
                  '1' when en_store = '1' else
                  '0';

    process (instr_data, en_load, en_store)
        variable v_funct3 : std_logic_vector(2 downto 0);
    begin
        v_funct3 := instr_data(14 downto 12);
        if en_load = '1' or en_store = '1' then
            case v_funct3 is
                when "000" | "100" => data_width <= "00";  -- byte
                when "001" | "101" => data_width <= "01";  -- halfword
                when others       => data_width <= "10";   -- word
            end case;
        else
            data_width <= "10";
        end if;
    end process;

    ---------------------------------------------------------------------------
    -- Load data extraction (little-endian lanes) and sign extension
    ---------------------------------------------------------------------------
    process (data_read_data, alu_result, instr_data)
        variable v_funct3  : std_logic_vector(2 downto 0);
        variable byte_lane : std_logic_vector(7 downto 0);
        variable half_lane : std_logic_vector(15 downto 0);
    begin
        v_funct3 := instr_data(14 downto 12);

        case alu_result(1 downto 0) is
            when "00" =>
                byte_lane := data_read_data(7 downto 0);
                half_lane := data_read_data(15 downto 0);
            when "01" =>
                byte_lane := data_read_data(15 downto 8);
                half_lane := data_read_data(15 downto 0);
            when "10" =>
                byte_lane := data_read_data(23 downto 16);
                half_lane := data_read_data(31 downto 16);
            when others =>
                byte_lane := data_read_data(31 downto 24);
                half_lane := data_read_data(31 downto 16);
        end case;

        case v_funct3 is
            when "000" =>                                        -- LB
                load_result <= std_logic_vector(resize(signed(byte_lane), 32));
            when "001" =>                                        -- LH
                load_result <= std_logic_vector(resize(signed(half_lane), 32));
            when "010" =>                                        -- LW
                load_result <= data_read_data;
            when "100" =>                                        -- LBU
                load_result <= std_logic_vector(resize(unsigned(byte_lane), 32));
            when "101" =>                                        -- LHU
                load_result <= std_logic_vector(resize(unsigned(half_lane), 32));
            when others =>
                load_result <= (others => '0');
        end case;
    end process;

    ---------------------------------------------------------------------------
    -- Writeback selection
    ---------------------------------------------------------------------------
    process (en_lui, en_auipc, en_jal, en_jalr, en_load,
             imm_u, alu_result, load_result, pc_plus_4)
    begin
        if en_lui = '1' then
            wb_data <= imm_u;
        elsif en_auipc = '1' then
            wb_data <= alu_result;          -- PC + U
        elsif en_jal = '1' or en_jalr = '1' then
            wb_data <= pc_plus_4;
        elsif en_load = '1' then
            wb_data <= load_result;
        else
            wb_data <= alu_result;
        end if;
    end process;

    -- Only instructions that own a destination register write; x0 never writes
    rd_write <= '0' when rst = '1' else
                '0' when instr_data(11 downto 7) = "00000" else
                '1' when (en_lui = '1' or en_auipc = '1' or en_jal = '1' or
                          en_jalr = '1' or en_load = '1' or en_op_imm = '1' or
                          en_op = '1') else
                '0';

    u_register_file : entity work.register_file
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_addr  => instr_data(11 downto 7),
            rd_data  => wb_data,
            rd_write => rd_write
        );

end rtl;
