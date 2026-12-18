library ieee;
use ieee.std_logic_1164.all;

entity control_unit is
    port(
        opcode        : in  std_logic_vector(6 downto 0);
        funct3        : in  std_logic_vector(2 downto 0);
        funct7        : in  std_logic_vector(6 downto 0);
        reg_write     : out std_logic;
        alu_src_a     : out std_logic;
        alu_src_b     : out std_logic_vector(1 downto 0);
        alu_op        : out std_logic_vector(3 downto 0);
        wb_sel        : out std_logic_vector(1 downto 0);
        is_branch     : out std_logic;
        is_jal        : out std_logic;
        is_jalr       : out std_logic;
        mem_write     : out std_logic;
        data_width    : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic
    );
end control_unit;

architecture rtl of control_unit is
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG    : std_logic_vector(6 downto 0) := "0110011";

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
    constant ALU_PASS_B : std_logic_vector(3 downto 0) := "1010";
begin
    decode_proc : process(opcode, funct3, funct7)
    begin
        -- Safe inactive defaults
        reg_write     <= '0';
        alu_src_a     <= '0';
        alu_src_b     <= "00";
        alu_op        <= ALU_ADD;
        wb_sel        <= "00";
        is_branch     <= '0';
        is_jal        <= '0';
        is_jalr       <= '0';
        mem_write     <= '0';
        data_width    <= "00";
        load_unsigned <= '0';

        case opcode is
            when OP_LUI =>
                reg_write <= '1';
                alu_src_b <= "11";
                alu_op    <= ALU_PASS_B;

            when OP_AUIPC =>
                reg_write <= '1';
                alu_src_a <= '1';
                alu_src_b <= "11";
                alu_op    <= ALU_ADD;

            when OP_JAL =>
                reg_write <= '1';
                wb_sel    <= "10";
                is_jal    <= '1';

            when OP_JALR =>
                if funct3 = "000" then
                    reg_write <= '1';
                    alu_src_b <= "01";
                    alu_op    <= ALU_ADD;
                    wb_sel    <= "10";
                    is_jalr   <= '1';
                end if;

            when OP_BRANCH =>
                case funct3 is
                    when "000" | "001" =>
                        is_branch <= '1';
                        alu_op    <= ALU_SUB;
                    when "100" | "101" =>
                        is_branch <= '1';
                        alu_op    <= ALU_SLT;
                    when "110" | "111" =>
                        is_branch <= '1';
                        alu_op    <= ALU_SLTU;
                    when others =>
                        null;
                end case;

            when OP_LOAD =>
                case funct3 is
                    when "000" =>
                        reg_write     <= '1';
                        alu_src_b     <= "01";
                        wb_sel        <= "01";
                        data_width    <= "00";
                        load_unsigned <= '0';
                    when "001" =>
                        reg_write     <= '1';
                        alu_src_b     <= "01";
                        wb_sel        <= "01";
                        data_width    <= "01";
                        load_unsigned <= '0';
                    when "010" =>
                        reg_write     <= '1';
                        alu_src_b     <= "01";
                        wb_sel        <= "01";
                        data_width    <= "10";
                        load_unsigned <= '0';
                    when "100" =>
                        reg_write     <= '1';
                        alu_src_b     <= "01";
                        wb_sel        <= "01";
                        data_width    <= "00";
                        load_unsigned <= '1';
                    when "101" =>
                        reg_write     <= '1';
                        alu_src_b     <= "01";
                        wb_sel        <= "01";
                        data_width    <= "01";
                        load_unsigned <= '1';
                    when others =>
                        null;
                end case;

            when OP_STORE =>
                case funct3 is
                    when "000" =>
                        alu_src_b  <= "10";
                        mem_write  <= '1';
                        data_width <= "00";
                    when "001" =>
                        alu_src_b  <= "10";
                        mem_write  <= '1';
                        data_width <= "01";
                    when "010" =>
                        alu_src_b  <= "10";
                        mem_write  <= '1';
                        data_width <= "10";
                    when others =>
                        null;
                end case;

            when OP_IMM =>
                case funct3 is
                    when "000" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_ADD;
                    when "001" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src_b <= "01";
                            alu_op    <= ALU_SLL;
                        end if;
                    when "010" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_SLT;
                    when "011" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_SLTU;
                    when "100" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_XOR;
                    when "101" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_src_b <= "01";
                            alu_op    <= ALU_SRL;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_src_b <= "01";
                            alu_op    <= ALU_SRA;
                        end if;
                    when "110" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_OR;
                    when "111" =>
                        reg_write <= '1';
                        alu_src_b <= "01";
                        alu_op    <= ALU_AND;
                    when others =>
                        null;
                end case;

            when OP_REG =>
                case funct3 is
                    when "000" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_ADD;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SUB;
                        end if;
                    when "001" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SLL;
                        end if;
                    when "010" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SLT;
                        end if;
                    when "011" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SLTU;
                        end if;
                    when "100" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_XOR;
                        end if;
                    when "101" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SRL;
                        elsif funct7 = "0100000" then
                            reg_write <= '1';
                            alu_op    <= ALU_SRA;
                        end if;
                    when "110" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_OR;
                        end if;
                    when "111" =>
                        if funct7 = "0000000" then
                            reg_write <= '1';
                            alu_op    <= ALU_AND;
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;
    end process decode_proc;
end rtl;
