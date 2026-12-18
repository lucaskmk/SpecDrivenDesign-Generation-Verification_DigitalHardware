library ieee;
use ieee.std_logic_1164.all;

entity rv32i_decode is
    port(
        instr : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        mem_write : out std_logic;
        alu_a_pc : out std_logic;
        alu_b_imm : out std_logic;
        alu_op : out std_logic_vector(3 downto 0);
        wb_sel : out std_logic_vector(1 downto 0);
        branch : out std_logic;
        jump : out std_logic;
        jalr : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic
    );
end rv32i_decode;

architecture rtl of rv32i_decode is
begin
    process(all)
    begin
        reg_write <= '0';
        mem_write <= '0';
        alu_a_pc <= '0';
        alu_b_imm <= '0';
        alu_op <= "0000";
        wb_sel <= "00";
        branch <= '0';
        jump <= '0';
        jalr <= '0';
        data_width <= "10";
        load_unsigned <= '0';

        case instr(6 downto 0) is
            when "0110111" =>  -- LUI
                reg_write <= '1';
                wb_sel <= "11";

            when "0010111" =>  -- AUIPC
                reg_write <= '1';
                alu_a_pc <= '1';
                alu_b_imm <= '1';

            when "1101111" =>  -- JAL
                reg_write <= '1';
                alu_a_pc <= '1';
                alu_b_imm <= '1';
                wb_sel <= "10";
                jump <= '1';

            when "1100111" =>  -- JALR
                if instr(14 downto 12) = "000" then
                    reg_write <= '1';
                    alu_b_imm <= '1';
                    wb_sel <= "10";
                    jump <= '1';
                    jalr <= '1';
                end if;

            when "1100011" =>  -- Conditional branches
                case instr(14 downto 12) is
                    when "000" =>
                        branch <= '1';
                        alu_op <= "1010";
                    when "001" =>
                        branch <= '1';
                        alu_op <= "1011";
                    when "100" =>
                        branch <= '1';
                        alu_op <= "1100";
                    when "101" =>
                        branch <= '1';
                        alu_op <= "1101";
                    when "110" =>
                        branch <= '1';
                        alu_op <= "1110";
                    when "111" =>
                        branch <= '1';
                        alu_op <= "1111";
                    when others =>
                        null;
                end case;

            when "0000011" =>  -- Loads
                case instr(14 downto 12) is
                    when "000" =>  -- LB
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        wb_sel <= "01";
                        data_width <= "00";
                    when "001" =>  -- LH
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        wb_sel <= "01";
                        data_width <= "01";
                    when "010" =>  -- LW
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        wb_sel <= "01";
                    when "100" =>  -- LBU
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        wb_sel <= "01";
                        data_width <= "00";
                        load_unsigned <= '1';
                    when "101" =>  -- LHU
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        wb_sel <= "01";
                        data_width <= "01";
                        load_unsigned <= '1';
                    when others =>
                        null;
                end case;

            when "0100011" =>  -- Stores
                case instr(14 downto 12) is
                    when "000" =>  -- SB
                        mem_write <= '1';
                        alu_b_imm <= '1';
                        data_width <= "00";
                    when "001" =>  -- SH
                        mem_write <= '1';
                        alu_b_imm <= '1';
                        data_width <= "01";
                    when "010" =>  -- SW
                        mem_write <= '1';
                        alu_b_imm <= '1';
                    when others =>
                        null;
                end case;

            when "0110011" =>  -- OP
                case instr(14 downto 12) is
                    when "000" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                        elsif instr(31 downto 25) = "0100000" then
                            reg_write <= '1';
                            alu_op <= "0001";
                        end if;
                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "0010";
                        end if;
                    when "010" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "0011";
                        end if;
                    when "011" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "0100";
                        end if;
                    when "100" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "0101";
                        end if;
                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "0110";
                        elsif instr(31 downto 25) = "0100000" then
                            reg_write <= '1';
                            alu_op <= "0111";
                        end if;
                    when "110" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "1000";
                        end if;
                    when "111" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_op <= "1001";
                        end if;
                    when others =>
                        null;
                end case;

            when "0010011" =>  -- OP-IMM
                case instr(14 downto 12) is
                    when "000" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_b_imm <= '1';
                            alu_op <= "0010";
                        end if;
                    when "010" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        alu_op <= "0011";
                    when "011" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        alu_op <= "0100";
                    when "100" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        alu_op <= "0101";
                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            reg_write <= '1';
                            alu_b_imm <= '1';
                            alu_op <= "0110";
                        elsif instr(31 downto 25) = "0100000" then
                            reg_write <= '1';
                            alu_b_imm <= '1';
                            alu_op <= "0111";
                        end if;
                    when "110" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        alu_op <= "1000";
                    when "111" =>
                        reg_write <= '1';
                        alu_b_imm <= '1';
                        alu_op <= "1001";
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;
    end process;
end rtl;
