library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity control_unit is
    port(
        instr         : in  std_logic_vector(31 downto 0);
        alu_op        : out std_logic_vector(5 downto 0);
        alu_src_a     : out std_logic;
        alu_src_b     : out std_logic_vector(1 downto 0);
        reg_write     : out std_logic;
        wb_sel        : out std_logic_vector(1 downto 0);
        data_write    : out std_logic;
        data_width    : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic;
        branch_op     : out std_logic_vector(2 downto 0);
        is_branch     : out std_logic;
        is_jal        : out std_logic;
        is_jalr       : out std_logic;
        fp_reg_write  : out std_logic;
        is_fp         : out std_logic;
        fpu_unit_sel  : out std_logic_vector(1 downto 0);
        fpu_op        : out std_logic_vector(3 downto 0);
        fp_uses_rm    : out std_logic;
        fp_sets_flags : out std_logic;
        uses_rs1      : out std_logic;
        uses_rs2      : out std_logic;
        uses_fs1      : out std_logic;
        uses_fs2      : out std_logic;
        uses_fs3      : out std_logic;
        is_csr        : out std_logic;
        csr_op        : out std_logic_vector(2 downto 0);
        is_ecall      : out std_logic;
        is_ebreak     : out std_logic;
        is_mret       : out std_logic;
        is_illegal    : out std_logic
    );
end control_unit;

architecture behavioral of control_unit is
    constant ALU_ADD       : std_logic_vector(5 downto 0) := "000000";
    constant ALU_SUB       : std_logic_vector(5 downto 0) := "000001";
    constant ALU_SLL       : std_logic_vector(5 downto 0) := "000010";
    constant ALU_SLT       : std_logic_vector(5 downto 0) := "000011";
    constant ALU_SLTU      : std_logic_vector(5 downto 0) := "000100";
    constant ALU_XOR       : std_logic_vector(5 downto 0) := "000101";
    constant ALU_SRL       : std_logic_vector(5 downto 0) := "000110";
    constant ALU_SRA       : std_logic_vector(5 downto 0) := "000111";
    constant ALU_OR        : std_logic_vector(5 downto 0) := "001000";
    constant ALU_AND       : std_logic_vector(5 downto 0) := "001001";
    constant ALU_PASS_B    : std_logic_vector(5 downto 0) := "001010";
    constant ALU_MUL       : std_logic_vector(5 downto 0) := "001011";
    constant ALU_MULH      : std_logic_vector(5 downto 0) := "001100";
    constant ALU_MULHSU    : std_logic_vector(5 downto 0) := "001101";
    constant ALU_MULHU     : std_logic_vector(5 downto 0) := "001110";
    constant ALU_DIV       : std_logic_vector(5 downto 0) := "001111";
    constant ALU_DIVU      : std_logic_vector(5 downto 0) := "010000";
    constant ALU_REM       : std_logic_vector(5 downto 0) := "010001";
    constant ALU_REMU      : std_logic_vector(5 downto 0) := "010010";
    constant ALU_SH1ADD    : std_logic_vector(5 downto 0) := "010011";
    constant ALU_SH2ADD    : std_logic_vector(5 downto 0) := "010100";
    constant ALU_SH3ADD    : std_logic_vector(5 downto 0) := "010101";
    constant ALU_ANDN      : std_logic_vector(5 downto 0) := "010110";
    constant ALU_ORN       : std_logic_vector(5 downto 0) := "010111";
    constant ALU_XNOR      : std_logic_vector(5 downto 0) := "011000";
    constant ALU_MIN       : std_logic_vector(5 downto 0) := "011001";
    constant ALU_MINU      : std_logic_vector(5 downto 0) := "011010";
    constant ALU_MAX       : std_logic_vector(5 downto 0) := "011011";
    constant ALU_MAXU      : std_logic_vector(5 downto 0) := "011100";
    constant ALU_ZEXT_H    : std_logic_vector(5 downto 0) := "011101";
    constant ALU_ROL       : std_logic_vector(5 downto 0) := "011110";
    constant ALU_ROR       : std_logic_vector(5 downto 0) := "011111";
    constant ALU_CLZ       : std_logic_vector(5 downto 0) := "100000";
    constant ALU_CTZ       : std_logic_vector(5 downto 0) := "100001";
    constant ALU_CPOP      : std_logic_vector(5 downto 0) := "100010";
    constant ALU_SEXT_B    : std_logic_vector(5 downto 0) := "100011";
    constant ALU_SEXT_H    : std_logic_vector(5 downto 0) := "100100";
    constant ALU_ORC_B     : std_logic_vector(5 downto 0) := "100101";
    constant ALU_REV8      : std_logic_vector(5 downto 0) := "100110";
    constant ALU_BCLR      : std_logic_vector(5 downto 0) := "100111";
    constant ALU_BEXT      : std_logic_vector(5 downto 0) := "101000";
    constant ALU_BINV      : std_logic_vector(5 downto 0) := "101001";
    constant ALU_BSET      : std_logic_vector(5 downto 0) := "101010";
    constant ALU_CZERO_EQZ : std_logic_vector(5 downto 0) := "101011";
    constant ALU_CZERO_NEZ : std_logic_vector(5 downto 0) := "101100";

    constant OPC_LUI      : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC    : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL      : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR     : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH   : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD     : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE    : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OP_IMM   : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP       : std_logic_vector(6 downto 0) := "0110011";
    constant OPC_MISC_MEM : std_logic_vector(6 downto 0) := "0001111";
    constant OPC_SYSTEM   : std_logic_vector(6 downto 0) := "1110011";
    constant OPC_LOAD_FP  : std_logic_vector(6 downto 0) := "0000111";
    constant OPC_STORE_FP : std_logic_vector(6 downto 0) := "0100111";
    constant OPC_FMADD    : std_logic_vector(6 downto 0) := "1000011";
    constant OPC_FMSUB    : std_logic_vector(6 downto 0) := "1000111";
    constant OPC_FNMSUB   : std_logic_vector(6 downto 0) := "1001011";
    constant OPC_FNMADD   : std_logic_vector(6 downto 0) := "1001111";
    constant OPC_OP_FP    : std_logic_vector(6 downto 0) := "1010011";
begin
    process(instr)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable rs2    : std_logic_vector(4 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);
        variable fmt    : std_logic_vector(1 downto 0);
        variable rm_ok  : boolean;
    begin
        -- Safe default outputs for illegal or unrecognized instructions
        alu_op        <= ALU_ADD;
        alu_src_a     <= '0';
        alu_src_b     <= "00";
        reg_write     <= '0';
        wb_sel        <= "00";
        data_write    <= '0';
        data_width    <= "00";
        load_unsigned <= '0';
        branch_op     <= "000";
        is_branch     <= '0';
        is_jal        <= '0';
        is_jalr       <= '0';
        fp_reg_write  <= '0';
        is_fp         <= '0';
        fpu_unit_sel  <= "00";
        fpu_op        <= "0000";
        fp_uses_rm    <= '0';
        fp_sets_flags <= '0';
        uses_rs1      <= '0';
        uses_rs2      <= '0';
        uses_fs1      <= '0';
        uses_fs2      <= '0';
        uses_fs3      <= '0';
        is_csr        <= '0';
        csr_op        <= "000";
        is_ecall      <= '0';
        is_ebreak     <= '0';
        is_mret       <= '0';
        is_illegal    <= '1';

        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        rs2    := instr(24 downto 20);
        funct7 := instr(31 downto 25);
        fmt    := instr(26 downto 25);
        rm_ok  := (funct3 /= "101") and (funct3 /= "110");

        case opcode is
            when OPC_LUI =>
                alu_op     <= ALU_PASS_B;
                alu_src_b  <= "11";
                reg_write  <= '1';
                is_illegal <= '0';

            when OPC_AUIPC =>
                alu_op     <= ALU_ADD;
                alu_src_a  <= '1';
                alu_src_b  <= "11";
                reg_write  <= '1';
                is_illegal <= '0';

            when OPC_JAL =>
                reg_write  <= '1';
                wb_sel     <= "10";
                is_jal     <= '1';
                is_illegal <= '0';

            when OPC_JALR =>
                if funct3 = "000" then
                    alu_op     <= ALU_ADD;
                    alu_src_b  <= "01";
                    reg_write  <= '1';
                    wb_sel     <= "10";
                    is_jalr    <= '1';
                    uses_rs1   <= '1';
                    is_illegal <= '0';
                end if;

            when OPC_BRANCH =>
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        branch_op  <= funct3;
                        is_branch  <= '1';
                        uses_rs1   <= '1';
                        uses_rs2   <= '1';
                        is_illegal <= '0';
                    when others =>
                        null;
                end case;

            when OPC_LOAD =>
                case funct3 is
                    when "000" => -- LB
                        alu_src_b     <= "01";
                        reg_write     <= '1';
                        wb_sel        <= "01";
                        data_width    <= "00";
                        load_unsigned <= '0';
                        uses_rs1      <= '1';
                        is_illegal    <= '0';
                    when "001" => -- LH
                        alu_src_b     <= "01";
                        reg_write     <= '1';
                        wb_sel        <= "01";
                        data_width    <= "01";
                        load_unsigned <= '0';
                        uses_rs1      <= '1';
                        is_illegal    <= '0';
                    when "010" => -- LW
                        alu_src_b     <= "01";
                        reg_write     <= '1';
                        wb_sel        <= "01";
                        data_width    <= "10";
                        load_unsigned <= '0';
                        uses_rs1      <= '1';
                        is_illegal    <= '0';
                    when "100" => -- LBU
                        alu_src_b     <= "01";
                        reg_write     <= '1';
                        wb_sel        <= "01";
                        data_width    <= "00";
                        load_unsigned <= '1';
                        uses_rs1      <= '1';
                        is_illegal    <= '0';
                    when "101" => -- LHU
                        alu_src_b     <= "01";
                        reg_write     <= '1';
                        wb_sel        <= "01";
                        data_width    <= "01";
                        load_unsigned <= '1';
                        uses_rs1      <= '1';
                        is_illegal    <= '0';
                    when others =>
                        null;
                end case;

            when OPC_STORE =>
                case funct3 is
                    when "000" => -- SB
                        alu_src_b  <= "10";
                        data_write <= '1';
                        data_width <= "00";
                        uses_rs1   <= '1';
                        uses_rs2   <= '1';
                        is_illegal <= '0';
                    when "001" => -- SH
                        alu_src_b  <= "10";
                        data_write <= '1';
                        data_width <= "01";
                        uses_rs1   <= '1';
                        uses_rs2   <= '1';
                        is_illegal <= '0';
                    when "010" => -- SW
                        alu_src_b  <= "10";
                        data_write <= '1';
                        data_width <= "10";
                        uses_rs1   <= '1';
                        uses_rs2   <= '1';
                        is_illegal <= '0';
                    when others =>
                        null;
                end case;

            when OPC_MISC_MEM =>
                if funct3 = "000" then -- FENCE (NOP)
                    is_illegal <= '0';
                end if;

            when OPC_OP_IMM =>
                case funct3 is
                    when "000" => -- ADDI
                        alu_op     <= ALU_ADD;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "010" => -- SLTI
                        alu_op     <= ALU_SLT;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "011" => -- SLTIU
                        alu_op     <= ALU_SLTU;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "100" => -- XORI
                        alu_op     <= ALU_XOR;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "110" => -- ORI
                        alu_op     <= ALU_OR;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "111" => -- ANDI
                        alu_op     <= ALU_AND;
                        alu_src_b  <= "01";
                        reg_write  <= '1';
                        uses_rs1   <= '1';
                        is_illegal <= '0';
                    when "001" =>
                        case funct7 is
                            when "0000000" => -- SLLI
                                alu_op     <= ALU_SLL;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0010100" => -- BSETI
                                alu_op     <= ALU_BSET;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0100100" => -- BCLRI
                                alu_op     <= ALU_BCLR;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0110100" => -- BINVI
                                alu_op     <= ALU_BINV;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0110000" =>
                                case rs2 is
                                    when "00000" => -- CLZ
                                        alu_op     <= ALU_CLZ;
                                        alu_src_b  <= "01";
                                        reg_write  <= '1';
                                        uses_rs1   <= '1';
                                        is_illegal <= '0';
                                    when "00001" => -- CTZ
                                        alu_op     <= ALU_CTZ;
                                        alu_src_b  <= "01";
                                        reg_write  <= '1';
                                        uses_rs1   <= '1';
                                        is_illegal <= '0';
                                    when "00010" => -- CPOP
                                        alu_op     <= ALU_CPOP;
                                        alu_src_b  <= "01";
                                        reg_write  <= '1';
                                        uses_rs1   <= '1';
                                        is_illegal <= '0';
                                    when "00100" => -- SEXT.B
                                        alu_op     <= ALU_SEXT_B;
                                        alu_src_b  <= "01";
                                        reg_write  <= '1';
                                        uses_rs1   <= '1';
                                        is_illegal <= '0';
                                    when "00101" => -- SEXT.H
                                        alu_op     <= ALU_SEXT_H;
                                        alu_src_b  <= "01";
                                        reg_write  <= '1';
                                        uses_rs1   <= '1';
                                        is_illegal <= '0';
                                    when others =>
                                        null;
                                end case;
                            when others =>
                                null;
                        end case;
                    when "101" =>
                        case funct7 is
                            when "0000000" => -- SRLI
                                alu_op     <= ALU_SRL;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0100000" => -- SRAI
                                alu_op     <= ALU_SRA;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0110000" => -- RORI
                                alu_op     <= ALU_ROR;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0100100" => -- BEXTI
                                alu_op     <= ALU_BEXT;
                                alu_src_b  <= "01";
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                is_illegal <= '0';
                            when "0010100" => -- ORC.B
                                if rs2 = "00111" then
                                    alu_op     <= ALU_ORC_B;
                                    alu_src_b  <= "01";
                                    reg_write  <= '1';
                                    uses_rs1   <= '1';
                                    is_illegal <= '0';
                                end if;
                            when "0110100" => -- REV8 (RV32)
                                if rs2 = "11000" then
                                    alu_op     <= ALU_REV8;
                                    alu_src_b  <= "01";
                                    reg_write  <= '1';
                                    uses_rs1   <= '1';
                                    is_illegal <= '0';
                                end if;
                            when others =>
                                null;
                        end case;
                    when others =>
                        null;
                end case;

            when OPC_OP =>
                case funct7 is
                    when "0000000" =>
                        case funct3 is
                            when "000" => -- ADD
                                alu_op     <= ALU_ADD;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "001" => -- SLL
                                alu_op     <= ALU_SLL;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "010" => -- SLT
                                alu_op     <= ALU_SLT;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "011" => -- SLTU
                                alu_op     <= ALU_SLTU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "100" => -- XOR
                                alu_op     <= ALU_XOR;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- SRL
                                alu_op     <= ALU_SRL;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "110" => -- OR
                                alu_op     <= ALU_OR;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "111" => -- AND
                                alu_op     <= ALU_AND;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0100000" =>
                        case funct3 is
                            when "000" => -- SUB
                                alu_op     <= ALU_SUB;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "100" => -- XNOR
                                alu_op     <= ALU_XNOR;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- SRA
                                alu_op     <= ALU_SRA;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "110" => -- ORN
                                alu_op     <= ALU_ORN;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "111" => -- ANDN
                                alu_op     <= ALU_ANDN;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0000001" =>
                        case funct3 is
                            when "000" => -- MUL
                                alu_op     <= ALU_MUL;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "001" => -- MULH
                                alu_op     <= ALU_MULH;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "010" => -- MULHSU
                                alu_op     <= ALU_MULHSU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "011" => -- MULHU
                                alu_op     <= ALU_MULHU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "100" => -- DIV
                                alu_op     <= ALU_DIV;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- DIVU
                                alu_op     <= ALU_DIVU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "110" => -- REM
                                alu_op     <= ALU_REM;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "111" => -- REMU
                                alu_op     <= ALU_REMU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0010000" =>
                        case funct3 is
                            when "010" => -- SH1ADD
                                alu_op     <= ALU_SH1ADD;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "100" => -- SH2ADD
                                alu_op     <= ALU_SH2ADD;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "110" => -- SH3ADD
                                alu_op     <= ALU_SH3ADD;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0000101" =>
                        case funct3 is
                            when "100" => -- MIN
                                alu_op     <= ALU_MIN;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- MINU
                                alu_op     <= ALU_MINU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "110" => -- MAX
                                alu_op     <= ALU_MAX;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "111" => -- MAXU
                                alu_op     <= ALU_MAXU;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0000100" =>
                        if funct3 = "100" and rs2 = "00000" then -- ZEXT.H (RV32)
                            alu_op     <= ALU_ZEXT_H;
                            reg_write  <= '1';
                            uses_rs1   <= '1';
                            uses_rs2   <= '0';
                            is_illegal <= '0';
                        end if;

                    when "0110000" =>
                        case funct3 is
                            when "001" => -- ROL
                                alu_op     <= ALU_ROL;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- ROR
                                alu_op     <= ALU_ROR;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0100100" =>
                        case funct3 is
                            when "001" => -- BCLR
                                alu_op     <= ALU_BCLR;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "101" => -- BEXT
                                alu_op     <= ALU_BEXT;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when "0110100" =>
                        if funct3 = "001" then -- BINV
                            alu_op     <= ALU_BINV;
                            reg_write  <= '1';
                            uses_rs1   <= '1';
                            uses_rs2   <= '1';
                            is_illegal <= '0';
                        end if;

                    when "0010100" =>
                        if funct3 = "001" then -- BSET
                            alu_op     <= ALU_BSET;
                            reg_write  <= '1';
                            uses_rs1   <= '1';
                            uses_rs2   <= '1';
                            is_illegal <= '0';
                        end if;

                    when "0000111" =>
                        case funct3 is
                            when "101" => -- CZERO.EQZ
                                alu_op     <= ALU_CZERO_EQZ;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when "111" => -- CZERO.NEZ
                                alu_op     <= ALU_CZERO_NEZ;
                                reg_write  <= '1';
                                uses_rs1   <= '1';
                                uses_rs2   <= '1';
                                is_illegal <= '0';
                            when others =>
                                null;
                        end case;

                    when others =>
                        null;
                end case;

            when OPC_SYSTEM =>
                case funct3 is
                    when "000" =>
                        if instr = x"00000073" then -- ECALL
                            is_ecall   <= '1';
                            is_illegal <= '0';
                        elsif instr = x"00100073" then -- EBREAK
                            is_ebreak  <= '1';
                            is_illegal <= '0';
                        elsif instr = x"30200073" then -- MRET
                            is_mret    <= '1';
                            is_illegal <= '0';
                        end if;
                    when "001" | "010" | "011" => -- CSRRW, CSRRS, CSRRC
                        reg_write  <= '1';
                        wb_sel     <= "11";
                        uses_rs1   <= '1';
                        is_csr     <= '1';
                        csr_op     <= funct3;
                        is_illegal <= '0';
                    when "101" | "110" | "111" => -- CSRRWI, CSRRSI, CSRRCI
                        reg_write  <= '1';
                        wb_sel     <= "11";
                        uses_rs1   <= '0';
                        is_csr     <= '1';
                        csr_op     <= funct3;
                        is_illegal <= '0';
                    when others =>
                        null;
                end case;

            when OPC_LOAD_FP =>
                if funct3 = "010" then -- FLW
                    alu_src_b    <= "01";
                    wb_sel       <= "01";
                    data_width   <= "10";
                    fp_reg_write <= '1';
                    is_fp        <= '1';
                    uses_rs1     <= '1';
                    is_illegal   <= '0';
                end if;

            when OPC_STORE_FP =>
                if funct3 = "010" then -- FSW
                    alu_src_b  <= "10";
                    data_write <= '1';
                    data_width <= "10";
                    is_fp      <= '1';
                    uses_rs1   <= '1';
                    uses_fs2   <= '1';
                    is_illegal <= '0';
                end if;

            when OPC_FMADD | OPC_FMSUB | OPC_FNMSUB | OPC_FNMADD =>
                if fmt = "00" and rm_ok then
                    fp_reg_write  <= '1';
                    is_fp         <= '1';
                    fpu_unit_sel  <= "01";
                    fp_uses_rm    <= '1';
                    fp_sets_flags <= '1';
                    uses_fs1      <= '1';
                    uses_fs2      <= '1';
                    uses_fs3      <= '1';
                    is_illegal    <= '0';
                    case opcode is
                        when OPC_FMADD  => fpu_op <= "0011";
                        when OPC_FMSUB  => fpu_op <= "0100";
                        when OPC_FNMSUB => fpu_op <= "0101";
                        when others     => fpu_op <= "0110"; -- OPC_FNMADD
                    end case;
                end if;

            when OPC_OP_FP =>
                case funct7 is
                    when "0000000" => -- FADD.S
                        if rm_ok then
                            fp_reg_write  <= '1';
                            is_fp         <= '1';
                            fpu_unit_sel  <= "01";
                            fpu_op        <= "0000";
                            fp_uses_rm    <= '1';
                            fp_sets_flags <= '1';
                            uses_fs1      <= '1';
                            uses_fs2      <= '1';
                            is_illegal    <= '0';
                        end if;

                    when "0000100" => -- FSUB.S
                        if rm_ok then
                            fp_reg_write  <= '1';
                            is_fp         <= '1';
                            fpu_unit_sel  <= "01";
                            fpu_op        <= "0001";
                            fp_uses_rm    <= '1';
                            fp_sets_flags <= '1';
                            uses_fs1      <= '1';
                            uses_fs2      <= '1';
                            is_illegal    <= '0';
                        end if;

                    when "0001000" => -- FMUL.S
                        if rm_ok then
                            fp_reg_write  <= '1';
                            is_fp         <= '1';
                            fpu_unit_sel  <= "01";
                            fpu_op        <= "0010";
                            fp_uses_rm    <= '1';
                            fp_sets_flags <= '1';
                            uses_fs1      <= '1';
                            uses_fs2      <= '1';
                            is_illegal    <= '0';
                        end if;

                    when "0001100" => -- FDIV.S
                        if rm_ok then
                            fp_reg_write  <= '1';
                            is_fp         <= '1';
                            fpu_unit_sel  <= "10";
                            fpu_op        <= "0000";
                            fp_uses_rm    <= '1';
                            fp_sets_flags <= '1';
                            uses_fs1      <= '1';
                            uses_fs2      <= '1';
                            is_illegal    <= '0';
                        end if;

                    when "0101100" => -- FSQRT.S
                        if rs2 = "00000" and rm_ok then
                            fp_reg_write  <= '1';
                            is_fp         <= '1';
                            fpu_unit_sel  <= "10";
                            fpu_op        <= "0001";
                            fp_uses_rm    <= '1';
                            fp_sets_flags <= '1';
                            uses_fs1      <= '1';
                            is_illegal    <= '0';
                        end if;

                    when "0010000" => -- FSGNJ.S / FSGNJN.S / FSGNJX.S
                        case funct3 is
                            when "000" => -- FSGNJ.S
                                fp_reg_write <= '1';
                                is_fp        <= '1';
                                fpu_unit_sel <= "11";
                                fpu_op       <= "0000";
                                uses_fs1     <= '1';
                                uses_fs2     <= '1';
                                is_illegal   <= '0';
                            when "001" => -- FSGNJN.S
                                fp_reg_write <= '1';
                                is_fp        <= '1';
                                fpu_unit_sel <= "11";
                                fpu_op       <= "0001";
                                uses_fs1     <= '1';
                                uses_fs2     <= '1';
                                is_illegal   <= '0';
                            when "010" => -- FSGNJX.S
                                fp_reg_write <= '1';
                                is_fp        <= '1';
                                fpu_unit_sel <= "11";
                                fpu_op       <= "0010";
                                uses_fs1     <= '1';
                                uses_fs2     <= '1';
                                is_illegal   <= '0';
                            when others =>
                                null;
                        end case;

                    when "0010100" => -- FMIN.S / FMAX.S
                        case funct3 is
                            when "000" => -- FMIN.S
                                fp_reg_write  <= '1';
                                is_fp         <= '1';
                                fpu_unit_sel  <= "11";
                                fpu_op        <= "0011";
                                fp_sets_flags <= '1';
                                uses_fs1      <= '1';
                                uses_fs2      <= '1';
                                is_illegal    <= '0';
                            when "001" => -- FMAX.S
                                fp_reg_write  <= '1';
                                is_fp         <= '1';
                                fpu_unit_sel  <= "11";
                                fpu_op        <= "0100";
                                fp_sets_flags <= '1';
                                uses_fs1      <= '1';
                                uses_fs2      <= '1';
                                is_illegal    <= '0';
                            when others =>
                                null;
                        end case;

                    when "1010000" => -- FLE.S / FLT.S / FEQ.S
                        case funct3 is
                            when "000" => -- FLE.S
                                reg_write     <= '1';
                                is_fp         <= '1';
                                fpu_unit_sel  <= "11";
                                fpu_op        <= "0111";
                                fp_sets_flags <= '1';
                                uses_fs1      <= '1';
                                uses_fs2      <= '1';
                                is_illegal    <= '0';
                            when "001" => -- FLT.S
                                reg_write     <= '1';
                                is_fp         <= '1';
                                fpu_unit_sel  <= "11";
                                fpu_op        <= "0110";
                                fp_sets_flags <= '1';
                                uses_fs1      <= '1';
                                uses_fs2      <= '1';
                                is_illegal    <= '0';
                            when "010" => -- FEQ.S
                                reg_write     <= '1';
                                is_fp         <= '1';
                                fpu_unit_sel  <= "11";
                                fpu_op        <= "0101";
                                fp_sets_flags <= '1';
                                uses_fs1      <= '1';
                                uses_fs2      <= '1';
                                is_illegal    <= '0';
                            when others =>
                                null;
                        end case;

                    when "1100000" => -- FCVT.W.S / FCVT.WU.S
                        if rm_ok then
                            case rs2 is
                                when "00000" => -- FCVT.W.S
                                    reg_write     <= '1';
                                    is_fp         <= '1';
                                    fpu_unit_sel  <= "11";
                                    fpu_op        <= "1000";
                                    fp_uses_rm    <= '1';
                                    fp_sets_flags <= '1';
                                    uses_fs1      <= '1';
                                    is_illegal    <= '0';
                                when "00001" => -- FCVT.WU.S
                                    reg_write     <= '1';
                                    is_fp         <= '1';
                                    fpu_unit_sel  <= "11";
                                    fpu_op        <= "1001";
                                    fp_uses_rm    <= '1';
                                    fp_sets_flags <= '1';
                                    uses_fs1      <= '1';
                                    is_illegal    <= '0';
                                when others =>
                                    null;
                            end case;
                        end if;

                    when "1101000" => -- FCVT.S.W / FCVT.S.WU
                        if rm_ok then
                            case rs2 is
                                when "00000" => -- FCVT.S.W
                                    fp_reg_write  <= '1';
                                    is_fp         <= '1';
                                    fpu_unit_sel  <= "11";
                                    fpu_op        <= "1010";
                                    fp_uses_rm    <= '1';
                                    fp_sets_flags <= '1';
                                    uses_rs1      <= '1';
                                    is_illegal    <= '0';
                                when "00001" => -- FCVT.S.WU
                                    fp_reg_write  <= '1';
                                    is_fp         <= '1';
                                    fpu_unit_sel  <= "11";
                                    fpu_op        <= "1011";
                                    fp_uses_rm    <= '1';
                                    fp_sets_flags <= '1';
                                    uses_rs1      <= '1';
                                    is_illegal    <= '0';
                                when others =>
                                    null;
                            end case;
                        end if;

                    when "1110000" => -- FMV.X.W / FCLASS.S
                        if rs2 = "00000" then
                            case funct3 is
                                when "000" => -- FMV.X.W
                                    reg_write    <= '1';
                                    is_fp        <= '1';
                                    fpu_unit_sel <= "11";
                                    fpu_op       <= "1100";
                                    uses_fs1     <= '1';
                                    is_illegal   <= '0';
                                when "001" => -- FCLASS.S
                                    reg_write    <= '1';
                                    is_fp        <= '1';
                                    fpu_unit_sel <= "11";
                                    fpu_op       <= "1110";
                                    uses_fs1     <= '1';
                                    is_illegal   <= '0';
                                when others =>
                                    null;
                            end case;
                        end if;

                    when "1111000" => -- FMV.W.X
                        if rs2 = "00000" and funct3 = "000" then
                            fp_reg_write <= '1';
                            is_fp        <= '1';
                            fpu_unit_sel <= "11";
                            fpu_op       <= "1101";
                            uses_rs1     <= '1';
                            is_illegal   <= '0';
                        end if;

                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;
    end process;
end behavioral;
