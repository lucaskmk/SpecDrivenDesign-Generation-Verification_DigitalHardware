library ieee;
use ieee.std_logic_1164.all;

entity control_unit is
    port(
        opcode    : in  std_logic_vector(6 downto 0);
        funct3    : in  std_logic_vector(2 downto 0);
        funct7    : in  std_logic_vector(6 downto 0);
        imm_sel   : out std_logic_vector(2 downto 0);
        alu_op    : out std_logic_vector(3 downto 0);
        alu_src_a : out std_logic;
        alu_src_b : out std_logic;
        reg_write : out std_logic;
        wb_sel    : out std_logic_vector(1 downto 0);
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        is_branch : out std_logic;
        is_jal    : out std_logic;
        is_jalr   : out std_logic
    );
end entity control_unit;

architecture rtl of control_unit is
    -- RV32I opcodes
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG    : std_logic_vector(6 downto 0) := "0110011";

    -- Immediate format selectors
    constant IMM_I : std_logic_vector(2 downto 0) := "000";
    constant IMM_S : std_logic_vector(2 downto 0) := "001";
    constant IMM_B : std_logic_vector(2 downto 0) := "010";
    constant IMM_U : std_logic_vector(2 downto 0) := "011";
    constant IMM_J : std_logic_vector(2 downto 0) := "100";

    -- ALU operation encodings
    constant ALU_ADD  : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SLL  : std_logic_vector(3 downto 0) := "0001";
    constant ALU_SLT  : std_logic_vector(3 downto 0) := "0010";
    constant ALU_SLTU : std_logic_vector(3 downto 0) := "0011";
    constant ALU_XOR  : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SRL  : std_logic_vector(3 downto 0) := "0101";
    constant ALU_OR   : std_logic_vector(3 downto 0) := "0110";
    constant ALU_AND  : std_logic_vector(3 downto 0) := "0111";
    constant ALU_SUB  : std_logic_vector(3 downto 0) := "1000";
    constant ALU_SRA  : std_logic_vector(3 downto 0) := "1101";

    -- Writeback source selectors
    constant WB_ALU : std_logic_vector(1 downto 0) := "00";
    constant WB_MEM : std_logic_vector(1 downto 0) := "01";
    constant WB_PC4 : std_logic_vector(1 downto 0) := "10";
    constant WB_IMM : std_logic_vector(1 downto 0) := "11";

    -- Data memory access widths
    constant WIDTH_BYTE : std_logic_vector(1 downto 0) := "00";
    constant WIDTH_HALF : std_logic_vector(1 downto 0) := "01";
    constant WIDTH_WORD : std_logic_vector(1 downto 0) := "10";

    -- Valid funct7 encodings
    constant FUNCT7_BASE : std_logic_vector(6 downto 0) := "0000000";
    constant FUNCT7_ALT  : std_logic_vector(6 downto 0) := "0100000";
begin
    decode_proc : process(opcode, funct3, funct7)
    begin
        -- Safe all-zero default state for unrecognized or invalid encodings
        imm_sel   <= IMM_I;
        alu_op    <= ALU_ADD;
        alu_src_a <= '0';
        alu_src_b <= '0';
        reg_write <= '0';
        wb_sel    <= WB_ALU;
        mem_write <= '0';
        mem_width <= WIDTH_BYTE;
        is_branch <= '0';
        is_jal    <= '0';
        is_jalr   <= '0';

        case opcode is
            when OP_LUI =>
                imm_sel   <= IMM_U;
                reg_write <= '1';
                wb_sel    <= WB_IMM;

            when OP_AUIPC =>
                imm_sel   <= IMM_U;
                alu_op    <= ALU_ADD;
                alu_src_a <= '1';
                alu_src_b <= '1';
                reg_write <= '1';
                wb_sel    <= WB_ALU;

            when OP_JAL =>
                imm_sel   <= IMM_J;
                alu_op    <= ALU_ADD;
                alu_src_a <= '1';
                alu_src_b <= '1';
                reg_write <= '1';
                wb_sel    <= WB_PC4;
                is_jal    <= '1';

            when OP_JALR =>
                if funct3 = "000" then
                    imm_sel   <= IMM_I;
                    alu_op    <= ALU_ADD;
                    alu_src_a <= '0';
                    alu_src_b <= '1';
                    reg_write <= '1';
                    wb_sel    <= WB_PC4;
                    is_jalr   <= '1';
                end if;

            when OP_BRANCH =>
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        imm_sel   <= IMM_B;
                        alu_op    <= ALU_ADD;
                        alu_src_a <= '1';
                        alu_src_b <= '1';
                        is_branch <= '1';
                    when others =>
                        null;
                end case;

            when OP_LOAD =>
                case funct3 is
                    when "000" | "100" =>
                        imm_sel   <= IMM_I;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        reg_write <= '1';
                        wb_sel    <= WB_MEM;
                        mem_width <= WIDTH_BYTE;
                    when "001" | "101" =>
                        imm_sel   <= IMM_I;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        reg_write <= '1';
                        wb_sel    <= WB_MEM;
                        mem_width <= WIDTH_HALF;
                    when "010" =>
                        imm_sel   <= IMM_I;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        reg_write <= '1';
                        wb_sel    <= WB_MEM;
                        mem_width <= WIDTH_WORD;
                    when others =>
                        null;
                end case;

            when OP_STORE =>
                case funct3 is
                    when "000" =>
                        imm_sel   <= IMM_S;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        mem_write <= '1';
                        mem_width <= WIDTH_BYTE;
                    when "001" =>
                        imm_sel   <= IMM_S;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        mem_write <= '1';
                        mem_width <= WIDTH_HALF;
                    when "010" =>
                        imm_sel   <= IMM_S;
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        mem_write <= '1';
                        mem_width <= WIDTH_WORD;
                    when others =>
                        null;
                end case;

            when OP_IMM =>
                case funct3 is
                    when "000" =>
                        alu_op    <= ALU_ADD;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when "001" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SLL;
                            alu_src_b <= '1';
                            reg_write <= '1';
                        end if;
                    when "010" =>
                        alu_op    <= ALU_SLT;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when "011" =>
                        alu_op    <= ALU_SLTU;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when "100" =>
                        alu_op    <= ALU_XOR;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when "101" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SRL;
                            alu_src_b <= '1';
                            reg_write <= '1';
                        elsif funct7 = FUNCT7_ALT then
                            alu_op    <= ALU_SRA;
                            alu_src_b <= '1';
                            reg_write <= '1';
                        end if;
                    when "110" =>
                        alu_op    <= ALU_OR;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when "111" =>
                        alu_op    <= ALU_AND;
                        alu_src_b <= '1';
                        reg_write <= '1';
                    when others =>
                        null;
                end case;

            when OP_REG =>
                case funct3 is
                    when "000" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_ADD;
                            reg_write <= '1';
                        elsif funct7 = FUNCT7_ALT then
                            alu_op    <= ALU_SUB;
                            reg_write <= '1';
                        end if;
                    when "001" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SLL;
                            reg_write <= '1';
                        end if;
                    when "010" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SLT;
                            reg_write <= '1';
                        end if;
                    when "011" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SLTU;
                            reg_write <= '1';
                        end if;
                    when "100" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_XOR;
                            reg_write <= '1';
                        end if;
                    when "101" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_SRL;
                            reg_write <= '1';
                        elsif funct7 = FUNCT7_ALT then
                            alu_op    <= ALU_SRA;
                            reg_write <= '1';
                        end if;
                    when "110" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_OR;
                            reg_write <= '1';
                        end if;
                    when "111" =>
                        if funct7 = FUNCT7_BASE then
                            alu_op    <= ALU_AND;
                            reg_write <= '1';
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;
    end process decode_proc;
end architecture rtl;
