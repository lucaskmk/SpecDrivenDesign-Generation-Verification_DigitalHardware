library ieee;
use ieee.std_logic_1164.all;

entity control_unit is
    port(
        instr : in std_logic_vector(31 downto 0);
        alu_op : out std_logic_vector(3 downto 0);
        alu_src_a_pc : out std_logic;
        alu_src_b_imm : out std_logic;
        reg_we : out std_logic;
        mem_write : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic
    );
end control_unit;

architecture rtl of control_unit is
    -- ALU operation codes (private to this unit)
    constant ALU_ADD    : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SUB    : std_logic_vector(3 downto 0) := "0001";
    constant ALU_SLL    : std_logic_vector(3 downto 0) := "0010";
    constant ALU_SLT    : std_logic_vector(3 downto 0) := "0011";
    constant ALU_SLTU   : std_logic_vector(3 downto 0) := "0100";
    constant ALU_XOR    : std_logic_vector(3 downto 0) := "0101";
    constant ALU_SRL    : std_logic_vector(3 downto 0) := "0110";
    constant ALU_SRA    : std_logic_vector(3 downto 0) := "0111";
    constant ALU_OR     : std_logic_vector(3 downto 0) := "1000";
    constant ALU_AND    : std_logic_vector(3 downto 0) := "1001";
    constant ALU_COPY_B : std_logic_vector(3 downto 0) := "1010";

    -- Writeback source codes (private to this unit)
    constant WB_ALU  : std_logic_vector(1 downto 0) := "00";
    constant WB_MEM  : std_logic_vector(1 downto 0) := "01";
    constant WB_PC4  : std_logic_vector(1 downto 0) := "10";
begin

    -- Purely combinational decode: outputs are a function of instr only.
    decode : process(instr)
        variable opc            : std_logic_vector(6 downto 0);
        variable f3             : std_logic_vector(2 downto 0);
        variable f7             : std_logic_vector(6 downto 0);
        variable v_alu_op       : std_logic_vector(3 downto 0);
        variable v_a_pc         : std_logic;
        variable v_b_imm        : std_logic;
        variable v_reg_we       : std_logic;
        variable v_mem_write    : std_logic;
        variable v_wb_sel       : std_logic_vector(1 downto 0);
        variable v_is_branch    : std_logic;
        variable v_is_jal       : std_logic;
        variable v_is_jalr      : std_logic;
    begin
        opc := instr(6 downto 0);
        f3  := instr(14 downto 12);
        f7  := instr(31 downto 25);

        -- Inactive vector by default (illegal encodings keep these values)
        v_alu_op    := ALU_ADD;
        v_a_pc      := '0';
        v_b_imm     := '0';
        v_reg_we    := '0';
        v_mem_write := '0';
        v_wb_sel    := WB_ALU;
        v_is_branch := '0';
        v_is_jal    := '0';
        v_is_jalr   := '0';

        case opc is
            when "0110111" =>  -- LUI
                v_alu_op := ALU_COPY_B;
                v_a_pc   := '0';
                v_b_imm  := '1';
                v_reg_we := '1';
                v_wb_sel := WB_ALU;

            when "0010111" =>  -- AUIPC
                v_alu_op := ALU_ADD;
                v_a_pc   := '1';
                v_b_imm  := '1';
                v_reg_we := '1';
                v_wb_sel := WB_ALU;

            when "1101111" =>  -- JAL
                v_alu_op  := ALU_ADD;
                v_a_pc    := '1';
                v_b_imm   := '1';
                v_reg_we  := '1';
                v_wb_sel  := WB_PC4;
                v_is_jal  := '1';

            when "1100111" =>  -- JALR
                if f3 = "000" then
                    v_alu_op  := ALU_ADD;
                    v_a_pc    := '0';
                    v_b_imm   := '1';
                    v_reg_we  := '1';
                    v_wb_sel  := WB_PC4;
                    v_is_jalr := '1';
                end if;

            when "1100011" =>  -- BRANCH
                if f3 /= "010" and f3 /= "011" then
                    v_alu_op    := ALU_SUB;
                    v_a_pc      := '0';
                    v_b_imm     := '0';
                    v_reg_we    := '0';
                    v_mem_write := '0';
                    v_is_branch := '1';
                end if;

            when "0000011" =>  -- LOAD
                case f3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        v_alu_op := ALU_ADD;
                        v_a_pc   := '0';
                        v_b_imm  := '1';
                        v_reg_we := '1';
                        v_wb_sel := WB_MEM;
                    when others =>
                        null;
                end case;

            when "0100011" =>  -- STORE
                case f3 is
                    when "000" | "001" | "010" =>
                        v_alu_op    := ALU_ADD;
                        v_a_pc      := '0';
                        v_b_imm     := '1';
                        v_reg_we    := '0';
                        v_mem_write := '1';
                    when others =>
                        null;
                end case;

            when "0010011" =>  -- OP-IMM
                case f3 is
                    when "000" =>  -- ADDI
                        v_alu_op := ALU_ADD;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "010" =>  -- SLTI
                        v_alu_op := ALU_SLT;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "011" =>  -- SLTIU
                        v_alu_op := ALU_SLTU;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "100" =>  -- XORI
                        v_alu_op := ALU_XOR;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "110" =>  -- ORI
                        v_alu_op := ALU_OR;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "111" =>  -- ANDI
                        v_alu_op := ALU_AND;
                        v_b_imm  := '1';
                        v_reg_we := '1';
                    when "001" =>  -- SLLI
                        if f7 = "0000000" then
                            v_alu_op := ALU_SLL;
                            v_b_imm  := '1';
                            v_reg_we := '1';
                        end if;
                    when "101" =>  -- SRLI / SRAI
                        if f7 = "0000000" then
                            v_alu_op := ALU_SRL;
                            v_b_imm  := '1';
                            v_reg_we := '1';
                        elsif f7 = "0100000" then
                            v_alu_op := ALU_SRA;
                            v_b_imm  := '1';
                            v_reg_we := '1';
                        end if;
                    when others =>
                        null;
                end case;

            when "0110011" =>  -- OP
                -- funct7 legality: 0000000 for all funct3;
                -- 0100000 additionally for funct3 000 and 101
                if f7 = "0000000" or (f7 = "0100000" and (f3 = "000" or f3 = "101")) then
                    v_a_pc   := '0';
                    v_b_imm  := '0';
                    v_reg_we := '1';
                    case f3 is
                        when "000" =>
                            if f7(5) = '1' then
                                v_alu_op := ALU_SUB;
                            else
                                v_alu_op := ALU_ADD;
                            end if;
                        when "001" =>
                            v_alu_op := ALU_SLL;
                        when "010" =>
                            v_alu_op := ALU_SLT;
                        when "011" =>
                            v_alu_op := ALU_SLTU;
                        when "100" =>
                            v_alu_op := ALU_XOR;
                        when "101" =>
                            if f7(5) = '1' then
                                v_alu_op := ALU_SRA;
                            else
                                v_alu_op := ALU_SRL;
                            end if;
                        when "110" =>
                            v_alu_op := ALU_OR;
                        when others =>  -- "111"
                            v_alu_op := ALU_AND;
                    end case;
                end if;

            when others =>
                -- FENCE, SYSTEM, and any other opcode: inactive
                null;
        end case;

        alu_op        <= v_alu_op;
        alu_src_a_pc  <= v_a_pc;
        alu_src_b_imm <= v_b_imm;
        reg_we        <= v_reg_we;
        mem_write     <= v_mem_write;
        wb_sel        <= v_wb_sel;
        is_branch     <= v_is_branch;
        is_jal        <= v_is_jal;
        is_jalr       <= v_is_jalr;
    end process decode;

end rtl;
