library ieee;
use ieee.std_logic_1164.all;

entity control_unit is
    port(
        instr : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        mem_write : out std_logic;
        alu_src_a_pc : out std_logic;
        alu_src_b_imm : out std_logic;
        alu_op : out std_logic_vector(3 downto 0);
        wb_sel : out std_logic_vector(1 downto 0);
        imm_sel : out std_logic_vector(2 downto 0);
        is_jal : out std_logic;
        is_jalr : out std_logic;
        is_branch : out std_logic;
        is_load : out std_logic;
        is_store : out std_logic;
        illegal : out std_logic
    );
end control_unit;

architecture rtl of control_unit is
    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal funct7 : std_logic_vector(6 downto 0);
begin

    opcode <= instr(6 downto 0);
    funct3 <= instr(14 downto 12);
    funct7 <= instr(31 downto 25);

    -- Purely combinational decode. Defaults correspond to the illegal vector.
    process(opcode, funct3, funct7)
    begin
        -- Default (illegal) outputs
        reg_write     <= '0';
        mem_write     <= '0';
        alu_src_a_pc  <= '0';
        alu_src_b_imm <= '0';
        alu_op        <= "0000";
        wb_sel        <= "00";
        imm_sel       <= "000";
        is_jal        <= '0';
        is_jalr       <= '0';
        is_branch     <= '0';
        is_load       <= '0';
        is_store      <= '0';
        illegal       <= '1';

        case opcode is

            -- LUI
            when "0110111" =>
                reg_write     <= '1';
                alu_src_b_imm <= '1';
                alu_op        <= "0000";
                wb_sel        <= "11";
                imm_sel       <= "011";
                illegal       <= '0';

            -- AUIPC
            when "0010111" =>
                reg_write     <= '1';
                alu_src_a_pc  <= '1';
                alu_src_b_imm <= '1';
                alu_op        <= "0000";
                wb_sel        <= "00";
                imm_sel       <= "011";
                illegal       <= '0';

            -- JAL
            when "1101111" =>
                reg_write     <= '1';
                alu_src_a_pc  <= '1';
                alu_src_b_imm <= '1';
                alu_op        <= "0000";
                wb_sel        <= "10";
                imm_sel       <= "100";
                is_jal        <= '1';
                illegal       <= '0';

            -- JALR
            when "1100111" =>
                if funct3 = "000" then
                    reg_write     <= '1';
                    alu_src_b_imm <= '1';
                    alu_op        <= "0000";
                    wb_sel        <= "10";
                    imm_sel       <= "000";
                    is_jalr       <= '1';
                    illegal       <= '0';
                end if;

            -- BRANCH
            when "1100011" =>
                case funct3 is
                    when "000" =>
                        alu_op    <= "1010";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when "001" =>
                        alu_op    <= "1011";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when "100" =>
                        alu_op    <= "1100";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when "101" =>
                        alu_op    <= "1101";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when "110" =>
                        alu_op    <= "1110";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when "111" =>
                        alu_op    <= "1111";
                        is_branch <= '1';
                        imm_sel   <= "010";
                        illegal   <= '0';
                    when others =>
                        null;
                end case;

            -- LOAD
            when "0000011" =>
                case funct3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        alu_op        <= "0000";
                        wb_sel        <= "01";
                        imm_sel       <= "000";
                        is_load       <= '1';
                        illegal       <= '0';
                    when others =>
                        null;
                end case;

            -- STORE
            when "0100011" =>
                case funct3 is
                    when "000" | "001" | "010" =>
                        mem_write     <= '1';
                        alu_src_b_imm <= '1';
                        alu_op        <= "0000";
                        wb_sel        <= "00";
                        imm_sel       <= "001";
                        is_store      <= '1';
                        illegal       <= '0';
                    when others =>
                        null;
                end case;

            -- OP-IMM
            when "0010011" =>
                case funct3 is
                    when "000" =>
                        alu_op        <= "0000";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when "001" =>
                        if funct7 = "0000000" then
                            alu_op        <= "0010";
                            reg_write     <= '1';
                            alu_src_b_imm <= '1';
                            imm_sel       <= "000";
                            illegal       <= '0';
                        end if;
                    when "010" =>
                        alu_op        <= "0011";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when "011" =>
                        alu_op        <= "0100";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when "100" =>
                        alu_op        <= "0101";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when "101" =>
                        if funct7 = "0000000" then
                            alu_op        <= "0110";
                            reg_write     <= '1';
                            alu_src_b_imm <= '1';
                            imm_sel       <= "000";
                            illegal       <= '0';
                        elsif funct7 = "0100000" then
                            alu_op        <= "0111";
                            reg_write     <= '1';
                            alu_src_b_imm <= '1';
                            imm_sel       <= "000";
                            illegal       <= '0';
                        end if;
                    when "110" =>
                        alu_op        <= "1000";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when "111" =>
                        alu_op        <= "1001";
                        reg_write     <= '1';
                        alu_src_b_imm <= '1';
                        imm_sel       <= "000";
                        illegal       <= '0';
                    when others =>
                        null;
                end case;

            -- OP
            when "0110011" =>
                case funct3 is
                    when "000" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0000";
                            reg_write <= '1';
                            illegal   <= '0';
                        elsif funct7 = "0100000" then
                            alu_op    <= "0001";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "001" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0010";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "010" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0011";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "011" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0100";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "100" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0101";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "101" =>
                        if funct7 = "0000000" then
                            alu_op    <= "0110";
                            reg_write <= '1';
                            illegal   <= '0';
                        elsif funct7 = "0100000" then
                            alu_op    <= "0111";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "110" =>
                        if funct7 = "0000000" then
                            alu_op    <= "1000";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when "111" =>
                        if funct7 = "0000000" then
                            alu_op    <= "1001";
                            reg_write <= '1';
                            illegal   <= '0';
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;

        end case;
    end process;

end rtl;
