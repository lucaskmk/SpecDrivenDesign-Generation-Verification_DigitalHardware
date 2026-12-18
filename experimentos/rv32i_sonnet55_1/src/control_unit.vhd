library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity control_unit is
    port(
        instr : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        mem_write : out std_logic;
        mem_read : out std_logic;
        alu_src_a_pc : out std_logic;
        alu_src_b_imm : out std_logic;
        alu_op : out std_logic_vector(3 downto 0);
        result_sel : out std_logic_vector(1 downto 0);
        is_jal : out std_logic;
        is_jalr : out std_logic;
        is_branch : out std_logic;
        data_width : out std_logic_vector(1 downto 0)
    );
end control_unit;

architecture rtl of control_unit is
begin
    process(instr)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable b30    : std_logic;
    begin
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        b30    := instr(30);

        -- defaults (inactive value set)
        reg_write     <= '0';
        mem_write     <= '0';
        mem_read      <= '0';
        alu_src_a_pc  <= '0';
        alu_src_b_imm <= '0';
        alu_op        <= "0000";
        result_sel    <= "00";
        is_jal        <= '0';
        is_jalr       <= '0';
        is_branch     <= '0';
        data_width    <= "00";

        case opcode is
            when "0110011" => -- OP
                reg_write <= '1';
                case funct3 is
                    when "000" =>
                        if b30 = '1' then
                            alu_op <= "0001";
                        else
                            alu_op <= "0000";
                        end if;
                    when "001" => alu_op <= "0010";
                    when "010" => alu_op <= "0011";
                    when "011" => alu_op <= "0100";
                    when "100" => alu_op <= "0101";
                    when "101" =>
                        if b30 = '1' then
                            alu_op <= "0111";
                        else
                            alu_op <= "0110";
                        end if;
                    when "110" => alu_op <= "1000";
                    when others => alu_op <= "1001";
                end case;

            when "0010011" => -- OP-IMM
                reg_write     <= '1';
                alu_src_b_imm <= '1';
                case funct3 is
                    when "000" => alu_op <= "0000";
                    when "001" => alu_op <= "0010";
                    when "010" => alu_op <= "0011";
                    when "011" => alu_op <= "0100";
                    when "100" => alu_op <= "0101";
                    when "101" =>
                        if b30 = '1' then
                            alu_op <= "0111";
                        else
                            alu_op <= "0110";
                        end if;
                    when "110" => alu_op <= "1000";
                    when others => alu_op <= "1001";
                end case;

            when "0000011" => -- LOAD
                case funct3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        reg_write     <= '1';
                        mem_read      <= '1';
                        alu_src_b_imm <= '1';
                        result_sel    <= "01";
                        data_width    <= instr(13 downto 12);
                    when others =>
                        null;
                end case;

            when "0100011" => -- STORE
                case funct3 is
                    when "000" | "001" | "010" =>
                        mem_write     <= '1';
                        alu_src_b_imm <= '1';
                        data_width    <= instr(13 downto 12);
                    when others =>
                        null;
                end case;

            when "1100011" => -- BRANCH
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        is_branch     <= '1';
                        alu_src_a_pc  <= '1';
                        alu_src_b_imm <= '1';
                    when others =>
                        null;
                end case;

            when "1101111" => -- JAL
                reg_write     <= '1';
                alu_src_a_pc  <= '1';
                alu_src_b_imm <= '1';
                result_sel    <= "10";
                is_jal        <= '1';

            when "1100111" => -- JALR
                reg_write     <= '1';
                alu_src_b_imm <= '1';
                result_sel    <= "10";
                is_jalr       <= '1';

            when "0110111" => -- LUI
                reg_write     <= '1';
                alu_src_b_imm <= '1';
                result_sel    <= "11";

            when "0010111" => -- AUIPC
                reg_write     <= '1';
                alu_src_a_pc  <= '1';
                alu_src_b_imm <= '1';

            when others =>
                null;
        end case;
    end process;
end rtl;
