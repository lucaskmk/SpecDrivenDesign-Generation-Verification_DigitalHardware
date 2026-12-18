library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity control is
    port(
        instr : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        alu_a_src : out std_logic;
        alu_b_src : out std_logic;
        alu_ctrl : out std_logic_vector(3 downto 0);
        imm_sel : out std_logic_vector(2 downto 0);
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        load_en : out std_logic;
        load_signed : out std_logic;
        branch : out std_logic;
        jump : out std_logic;
        jalr : out std_logic;
        wb_src : out std_logic_vector(1 downto 0)
    );
end control;

architecture rtl of control is
    constant OPCODE_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPCODE_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPCODE_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPCODE_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPCODE_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPCODE_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPCODE_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPCODE_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPCODE_OP     : std_logic_vector(6 downto 0) := "0110011";
begin
    process(instr)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);

        variable v_reg_write   : std_logic;
        variable v_alu_a_src   : std_logic;
        variable v_alu_b_src   : std_logic;
        variable v_alu_ctrl    : std_logic_vector(3 downto 0);
        variable v_imm_sel     : std_logic_vector(2 downto 0);
        variable v_mem_write   : std_logic;
        variable v_mem_width   : std_logic_vector(1 downto 0);
        variable v_load_en     : std_logic;
        variable v_load_signed : std_logic;
        variable v_branch      : std_logic;
        variable v_jump        : std_logic;
        variable v_jalr        : std_logic;
        variable v_wb_src      : std_logic_vector(1 downto 0);
    begin
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        funct7 := instr(31 downto 25);

        -- Invalid/reserved default vector.
        v_reg_write   := '0';
        v_alu_a_src   := '0';
        v_alu_b_src   := '0';
        v_alu_ctrl    := "0000";
        v_imm_sel     := "000";
        v_mem_write   := '0';
        v_mem_width   := "10";
        v_load_en     := '0';
        v_load_signed := '0';
        v_branch      := '0';
        v_jump        := '0';
        v_jalr        := '0';
        v_wb_src      := "00";

        case opcode is
            when OPCODE_LUI =>
                v_reg_write := '1';
                v_alu_a_src := '0';
                v_alu_b_src := '1';
                v_alu_ctrl  := "1010"; -- PASS_B
                v_imm_sel   := "011";  -- U
                v_wb_src    := "00";

            when OPCODE_AUIPC =>
                v_reg_write := '1';
                v_alu_a_src := '1';    -- PC
                v_alu_b_src := '1';    -- immediate
                v_alu_ctrl  := "0000"; -- ADD
                v_imm_sel   := "011";  -- U
                v_wb_src    := "00";

            when OPCODE_JAL =>
                v_reg_write := '1';
                v_alu_a_src := '1';    -- PC
                v_alu_b_src := '1';    -- immediate
                v_alu_ctrl  := "0000"; -- ADD (pc + J)
                v_imm_sel   := "100";  -- J
                v_jump      := '1';
                v_wb_src    := "10";   -- PC + 4

            when OPCODE_JALR =>
                if funct3 = "000" then
                    v_reg_write := '1';
                    v_alu_a_src := '0';    -- rs1
                    v_alu_b_src := '1';    -- immediate
                    v_alu_ctrl  := "0000"; -- ADD (rs1 + I)
                    v_imm_sel   := "000";  -- I
                    v_jalr      := '1';
                    v_wb_src    := "10";   -- PC + 4
                end if;

            when OPCODE_BRANCH =>
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        v_alu_a_src := '0';
                        v_alu_b_src := '0';
                        v_alu_ctrl  := "0000";
                        v_imm_sel   := "010";  -- B
                        v_branch    := '1';
                        v_wb_src    := "00";
                    when others =>
                        null;
                end case;

            when OPCODE_LOAD =>
                if funct3 = "000" or funct3 = "001" or funct3 = "010" or
                   funct3 = "100" or funct3 = "101" then
                    v_reg_write := '1';
                    v_alu_a_src := '0';
                    v_alu_b_src := '1';
                    v_alu_ctrl  := "0000"; -- ADD (rs1 + I)
                    v_imm_sel   := "000";  -- I
                    v_load_en   := '1';
                    v_wb_src    := "01";   -- loaded data
                    case funct3 is
                        when "000" => -- LB
                            v_mem_width   := "00";
                            v_load_signed := '1';
                        when "001" => -- LH
                            v_mem_width   := "01";
                            v_load_signed := '1';
                        when "010" => -- LW
                            v_mem_width   := "10";
                            v_load_signed := '0';
                        when "100" => -- LBU
                            v_mem_width   := "00";
                            v_load_signed := '0';
                        when "101" => -- LHU
                            v_mem_width   := "01";
                            v_load_signed := '0';
                        when others =>
                            null;
                    end case;
                end if;

            when OPCODE_STORE =>
                if funct3 = "000" or funct3 = "001" or funct3 = "010" then
                    v_alu_a_src := '0';
                    v_alu_b_src := '1';
                    v_alu_ctrl  := "0000"; -- ADD (rs1 + S)
                    v_imm_sel   := "001";  -- S
                    v_mem_write := '1';
                    v_wb_src    := "00";
                    case funct3 is
                        when "000" => v_mem_width := "00"; -- SB
                        when "001" => v_mem_width := "01"; -- SH
                        when "010" => v_mem_width := "10"; -- SW
                        when others => null;
                    end case;
                end if;

            when OPCODE_OP_IMM =>
                case funct3 is
                    when "000" => -- ADDI
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "0000";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when "001" => -- SLLI
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_a_src := '0';
                            v_alu_b_src := '1';
                            v_alu_ctrl  := "0010";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "010" => -- SLTI
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "0011";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when "011" => -- SLTIU
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "0100";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when "100" => -- XORI
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "0101";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when "101" => -- SRLI / SRAI
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_a_src := '0';
                            v_alu_b_src := '1';
                            v_alu_ctrl  := "0110"; -- SRLI
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        elsif funct7 = "0100000" then
                            v_reg_write := '1';
                            v_alu_a_src := '0';
                            v_alu_b_src := '1';
                            v_alu_ctrl  := "0111"; -- SRAI
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "110" => -- ORI
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "1000";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when "111" => -- ANDI
                        v_reg_write := '1';
                        v_alu_a_src := '0';
                        v_alu_b_src := '1';
                        v_alu_ctrl  := "1001";
                        v_imm_sel   := "000";
                        v_wb_src    := "00";
                    when others =>
                        null;
                end case;

            when OPCODE_OP =>
                case funct3 is
                    when "000" => -- ADD / SUB
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0000";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        elsif funct7 = "0100000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0001";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "001" => -- SLL
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0010";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "010" => -- SLT
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0011";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "011" => -- SLTU
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0100";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "100" => -- XOR
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0101";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "101" => -- SRL / SRA
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0110";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        elsif funct7 = "0100000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "0111";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "110" => -- OR
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "1000";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when "111" => -- AND
                        if funct7 = "0000000" then
                            v_reg_write := '1';
                            v_alu_b_src := '0';
                            v_alu_ctrl  := "1001";
                            v_imm_sel   := "000";
                            v_wb_src    := "00";
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        reg_write   <= v_reg_write;
        alu_a_src   <= v_alu_a_src;
        alu_b_src   <= v_alu_b_src;
        alu_ctrl    <= v_alu_ctrl;
        imm_sel     <= v_imm_sel;
        mem_write   <= v_mem_write;
        mem_width   <= v_mem_width;
        load_en     <= v_load_en;
        load_signed <= v_load_signed;
        branch      <= v_branch;
        jump        <= v_jump;
        jalr        <= v_jalr;
        wb_src      <= v_wb_src;
    end process;
end architecture rtl;
