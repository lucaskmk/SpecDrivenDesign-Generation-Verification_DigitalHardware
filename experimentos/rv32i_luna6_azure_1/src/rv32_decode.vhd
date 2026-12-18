library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32_decode is
    port(
        instr : in std_logic_vector(31 downto 0);
        imm : out std_logic_vector(31 downto 0);
        alu_op : out std_logic_vector(3 downto 0);
        alu_src_imm : out std_logic;
        alu_src_pc : out std_logic;
        reg_write : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        load_en : out std_logic;
        store_en : out std_logic;
        mem_funct3 : out std_logic_vector(2 downto 0);
        branch_en : out std_logic;
        branch_funct3 : out std_logic_vector(2 downto 0);
        jal : out std_logic;
        jalr : out std_logic
    );
end rv32_decode;

architecture rtl of rv32_decode is
begin
    decode_process : process(instr)
        variable imm_value : std_logic_vector(31 downto 0);
        variable valid_op : boolean;
        variable operation : std_logic_vector(3 downto 0);
    begin
        imm_value := (others => '0');

        case instr(6 downto 0) is
            when "0000011" | "0010011" | "1100111" =>
                imm_value := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
            when "0100011" =>
                imm_value := std_logic_vector(resize(
                    signed(instr(31 downto 25) & instr(11 downto 7)), 32));
            when "1100011" =>
                imm_value := std_logic_vector(resize(
                    signed(instr(31) & instr(7) & instr(30 downto 25) &
                           instr(11 downto 8) & '0'), 32));
            when "0110111" | "0010111" =>
                imm_value := instr(31 downto 12) & x"000";
            when "1101111" =>
                imm_value := std_logic_vector(resize(
                    signed(instr(31) & instr(19 downto 12) & instr(20) &
                           instr(30 downto 21) & '0'), 32));
            when others =>
                null;
        end case;

        imm <= imm_value;
        alu_op <= "0000";
        alu_src_imm <= '0';
        alu_src_pc <= '0';
        reg_write <= '0';
        wb_sel <= "00";
        load_en <= '0';
        store_en <= '0';
        mem_funct3 <= "000";
        branch_en <= '0';
        branch_funct3 <= "000";
        jal <= '0';
        jalr <= '0';

        valid_op := false;
        operation := "0000";

        case instr(6 downto 0) is
            when "0110111" =>  -- LUI
                alu_op <= "1010";
                alu_src_imm <= '1';
                reg_write <= '1';

            when "0010111" =>  -- AUIPC
                alu_src_imm <= '1';
                alu_src_pc <= '1';
                reg_write <= '1';

            when "1101111" =>  -- JAL
                alu_src_imm <= '1';
                alu_src_pc <= '1';
                reg_write <= '1';
                wb_sel <= "10";
                jal <= '1';

            when "1100111" =>  -- JALR
                if instr(14 downto 12) = "000" then
                    alu_src_imm <= '1';
                    reg_write <= '1';
                    wb_sel <= "10";
                    jalr <= '1';
                end if;

            when "1100011" =>  -- Branch
                case instr(14 downto 12) is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        alu_op <= "0001";
                        branch_en <= '1';
                        branch_funct3 <= instr(14 downto 12);
                    when others =>
                        null;
                end case;

            when "0000011" =>  -- Loads
                case instr(14 downto 12) is
                    when "000" | "001" | "010" | "100" | "101" =>
                        alu_src_imm <= '1';
                        reg_write <= '1';
                        wb_sel <= "01";
                        load_en <= '1';
                        mem_funct3 <= instr(14 downto 12);
                    when others =>
                        null;
                end case;

            when "0100011" =>  -- Stores
                case instr(14 downto 12) is
                    when "000" | "001" | "010" =>
                        alu_src_imm <= '1';
                        store_en <= '1';
                        mem_funct3 <= instr(14 downto 12);
                    when others =>
                        null;
                end case;

            when "0010011" =>  -- OP-IMM
                case instr(14 downto 12) is
                    when "000" =>
                        valid_op := true;
                        operation := "0000";
                    when "010" =>
                        valid_op := true;
                        operation := "0011";
                    when "011" =>
                        valid_op := true;
                        operation := "0100";
                    when "100" =>
                        valid_op := true;
                        operation := "0101";
                    when "110" =>
                        valid_op := true;
                        operation := "1000";
                    when "111" =>
                        valid_op := true;
                        operation := "1001";
                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0010";
                        end if;
                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0110";
                        elsif instr(31 downto 25) = "0100000" then
                            valid_op := true;
                            operation := "0111";
                        end if;
                    when others =>
                        null;
                end case;

                if valid_op then
                    alu_op <= operation;
                    alu_src_imm <= '1';
                    reg_write <= '1';
                end if;

            when "0110011" =>  -- OP
                case instr(14 downto 12) is
                    when "000" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0000";
                        elsif instr(31 downto 25) = "0100000" then
                            valid_op := true;
                            operation := "0001";
                        end if;
                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0010";
                        end if;
                    when "010" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0011";
                        end if;
                    when "011" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0100";
                        end if;
                    when "100" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0101";
                        end if;
                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "0110";
                        elsif instr(31 downto 25) = "0100000" then
                            valid_op := true;
                            operation := "0111";
                        end if;
                    when "110" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "1000";
                        end if;
                    when "111" =>
                        if instr(31 downto 25) = "0000000" then
                            valid_op := true;
                            operation := "1001";
                        end if;
                    when others =>
                        null;
                end case;

                if valid_op then
                    alu_op <= operation;
                    reg_write <= '1';
                end if;

            when others =>
                null;
        end case;
    end process;
end rtl;
