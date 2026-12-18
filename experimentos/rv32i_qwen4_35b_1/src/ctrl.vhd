library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity ctrl is
    port(
        instr : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        alu_src : out std_logic;
        alu_op : out std_logic_vector(3 downto 0);
        mem_read : out std_logic;
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        branch : out std_logic;
        jump : out std_logic;
        wb_sel : out std_logic
    );
end ctrl;

architecture rtl of ctrl is
    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);
    signal funct7 : std_logic_vector(6 downto 0);

    -- Opcodes
    constant OP_LUI     : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC   : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL     : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR    : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH  : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD    : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE   : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM     : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG     : std_logic_vector(6 downto 0) := "0110011";

    -- ALU operation codes
    constant ALU_ADD   : std_logic_vector(3 downto 0) := "0000";
    constant ALU_SUB   : std_logic_vector(3 downto 0) := "0001";
    constant ALU_AND   : std_logic_vector(3 downto 0) := "0010";
    constant ALU_OR    : std_logic_vector(3 downto 0) := "0011";
    constant ALU_XOR   : std_logic_vector(3 downto 0) := "0100";
    constant ALU_SLL   : std_logic_vector(3 downto 0) := "0101";
    constant ALU_SRL   : std_logic_vector(3 downto 0) := "0110";
    constant ALU_SRA   : std_logic_vector(3 downto 0) := "0111";
    constant ALU_SLT   : std_logic_vector(3 downto 0) := "1000";
    constant ALU_SLTU  : std_logic_vector(3 downto 0) := "1001";
    constant ALU_PASSB : std_logic_vector(3 downto 0) := "1010";

    -- Default (safe) control tuple
    constant DEF_RW  : std_logic := '0';
    constant DEF_AS  : std_logic := '0';
    constant DEF_OP  : std_logic_vector(3 downto 0) := ALU_ADD;
    constant DEF_MR  : std_logic := '0';
    constant DEF_MW  : std_logic := '0';
    constant DEF_W   : std_logic_vector(1 downto 0) := "00";
    constant DEF_BR  : std_logic := '0';
    constant DEF_JP  : std_logic := '0';
    constant DEF_WB  : std_logic := '0';
begin
    opcode <= instr(6 downto 0);
    rd     <= instr(11 downto 7);
    funct3 <= instr(14 downto 12);
    rs1    <= instr(19 downto 15);
    rs2    <= instr(24 downto 20);
    funct7 <= instr(31 downto 25);

    process(all)
    begin
        -- Defaults first: no write, no memory access, no control transfer
        reg_write <= DEF_RW;
        alu_src   <= DEF_AS;
        alu_op    <= DEF_OP;
        mem_read  <= DEF_MR;
        mem_write <= DEF_MW;
        mem_width <= DEF_W;
        branch    <= DEF_BR;
        jump      <= DEF_JP;
        wb_sel    <= DEF_WB;

        case opcode is
            when OP_LUI =>
                reg_write <= '1';
                alu_src   <= '1';
                alu_op    <= ALU_PASSB;

            when OP_AUIPC =>
                reg_write <= '1';
                alu_src   <= '1';
                alu_op    <= ALU_ADD;

            when OP_JAL =>
                reg_write <= '1';
                alu_src   <= '1';
                alu_op    <= ALU_ADD;
                jump      <= '1';

            when OP_JALR =>
                if funct3 = "000" then
                    reg_write <= '1';
                    alu_src   <= '1';
                    alu_op    <= ALU_ADD;
                    jump      <= '1';
                end if;

            when OP_BRANCH =>
                case funct3 is
                    when "000" =>            -- beq
                        alu_src <= '0';
                        alu_op  <= ALU_SUB;
                        branch  <= '1';
                    when "001" =>            -- bne
                        alu_src <= '0';
                        alu_op  <= ALU_SUB;
                        branch  <= '1';
                    when "100" =>            -- blt
                        alu_src <= '0';
                        alu_op  <= ALU_SLT;
                        branch  <= '1';
                    when "101" =>            -- bltu
                        alu_src <= '0';
                        alu_op  <= ALU_SLTU;
                        branch  <= '1';
                    when "110" =>            -- bge
                        alu_src <= '0';
                        alu_op  <= ALU_SLT;
                        branch  <= '1';
                    when "111" =>            -- bgeu
                        alu_src <= '0';
                        alu_op  <= ALU_SLTU;
                        branch  <= '1';
                    when others =>           -- reserved: default tuple
                        null;
                end case;

            when OP_LOAD =>
                case funct3 is
                    when "000" =>            -- lb
                        mem_read  <= '1';
                        mem_width <= "00";
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                        wb_sel    <= '1';
                    when "001" =>            -- lh
                        mem_read  <= '1';
                        mem_width <= "01";
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                        wb_sel    <= '1';
                    when "010" =>            -- lw
                        mem_read  <= '1';
                        mem_width <= "10";
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                        wb_sel    <= '1';
                    when "100" =>            -- lbu
                        mem_read  <= '1';
                        mem_width <= "00";
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                        wb_sel    <= '1';
                    when "101" =>            -- lhu
                        mem_read  <= '1';
                        mem_width <= "01";
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                        wb_sel    <= '1';
                    when others =>           -- reserved: default tuple
                        null;
                end case;

            when OP_STORE =>
                case funct3 is
                    when "000" =>            -- sb
                        mem_write <= '1';
                        mem_width <= "00";
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                    when "001" =>            -- sh
                        mem_write <= '1';
                        mem_width <= "01";
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                    when "010" =>            -- sw
                        mem_write <= '1';
                        mem_width <= "10";
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                    when others =>           -- reserved: default tuple
                        null;
                end case;

            when OP_IMM =>
                case funct3 is
                    when "000" =>            -- addi
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_ADD;
                    when "001" =>            -- slli
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '1';
                            alu_op    <= ALU_SLL;
                        end if;
                    when "010" =>            -- slti
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_SLT;
                    when "011" =>            -- sltiu
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_SLTU;
                    when "100" =>            -- xori
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_XOR;
                    when "101" =>            -- srli / srai
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '1';
                            alu_op    <= ALU_SRL;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_src   <= '1';
                            alu_op    <= ALU_SRA;
                        end if;
                    when "110" =>            -- ori
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_OR;
                    when "111" =>            -- andi
                        reg_write <= '1';
                        alu_src   <= '1';
                        alu_op    <= ALU_AND;
                    when others =>
                        null;
                end case;

            when OP_REG =>
                case funct3 is
                    when "000" =>            -- add / sub
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_ADD;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SUB;
                        end if;
                    when "001" =>            -- sll
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SLL;
                        end if;
                    when "010" =>            -- slt
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SLT;
                        end if;
                    when "011" =>            -- sltu
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SLTU;
                        end if;
                    when "100" =>            -- xor
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_XOR;
                        end if;
                    when "101" =>            -- srl / sra
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SRL;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_SRA;
                        end if;
                    when "110" =>            -- or
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_OR;
                        end if;
                    when "111" =>            -- and
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src   <= '0';
                            alu_op    <= ALU_AND;
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;
    end process;
end rtl;
