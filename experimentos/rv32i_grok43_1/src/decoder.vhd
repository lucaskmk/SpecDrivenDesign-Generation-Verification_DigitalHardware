library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr      : in  std_logic_vector(31 downto 0);
        opcode     : out std_logic_vector(6 downto 0);
        funct3     : out std_logic_vector(2 downto 0);
        funct7     : out std_logic_vector(6 downto 0);
        rd         : out std_logic_vector(4 downto 0);
        rs1        : out std_logic_vector(4 downto 0);
        rs2        : out std_logic_vector(4 downto 0);
        imm_type   : out std_logic_vector(2 downto 0);
        alu_op     : out std_logic_vector(3 downto 0);
        reg_write  : out std_logic;
        mem_read   : out std_logic;
        mem_write  : out std_logic;
        mem_width  : out std_logic_vector(1 downto 0);
        branch     : out std_logic;
        jump       : out std_logic;
        jalr       : out std_logic;
        auipc      : out std_logic;
        lui        : out std_logic;
        alu_src    : out std_logic;
        pc_src     : out std_logic
    );
end decoder;

architecture rtl of decoder is
    signal op      : std_logic_vector(6 downto 0);
    signal f3      : std_logic_vector(2 downto 0);
    signal f7_5    : std_logic;
begin
    op    <= instr(6 downto 0);
    f3    <= instr(14 downto 12);
    f7_5  <= instr(30);

    opcode <= op;
    funct3 <= f3;
    funct7 <= instr(31 downto 25);
    rd     <= instr(11 downto 7);
    rs1    <= instr(19 downto 15);
    rs2    <= instr(24 downto 20);

    process(all)
    begin
        -- defaults
        imm_type  <= "000";
        alu_op    <= "0000";
        reg_write <= '0';
        mem_read  <= '0';
        mem_write <= '0';
        mem_width <= "00";
        branch    <= '0';
        jump      <= '0';
        jalr      <= '0';
        auipc     <= '0';
        lui       <= '0';
        alu_src   <= '0';
        pc_src    <= '0';

        case op is
            when "0110011" =>  -- R-type OP
                reg_write <= '1';
                case f3 is
                    when "000" => alu_op <= "0000" when f7_5 = '0' else "0001"; -- add/sub
                    when "001" => alu_op <= "0010"; -- sll
                    when "010" => alu_op <= "0011"; -- slt
                    when "011" => alu_op <= "0100"; -- sltu
                    when "100" => alu_op <= "0101"; -- xor
                    when "101" => alu_op <= "0110" when f7_5 = '0' else "0111"; -- srl/sra
                    when "110" => alu_op <= "1000"; -- or
                    when "111" => alu_op <= "1001"; -- and
                    when others => null;
                end case;

            when "0010011" =>  -- OP-IMM
                reg_write <= '1';
                alu_src   <= '1';
                imm_type  <= "000";
                case f3 is
                    when "000" => alu_op <= "0000"; -- addi
                    when "010" => alu_op <= "0011"; -- slti
                    when "011" => alu_op <= "0100"; -- sltiu
                    when "100" => alu_op <= "0101"; -- xori
                    when "110" => alu_op <= "1000"; -- ori
                    when "111" => alu_op <= "1001"; -- andi
                    when "001" => alu_op <= "0010"; -- slli
                    when "101" => alu_op <= "0110" when f7_5 = '0' else "0111"; -- srli/srai
                    when others => null;
                end case;

            when "0000011" =>  -- LOAD
                reg_write <= '1';
                mem_read  <= '1';
                alu_src   <= '1';
                imm_type  <= "000";
                alu_op    <= "0000";
                mem_width <= f3(1 downto 0);

            when "0100011" =>  -- STORE
                mem_write <= '1';
                alu_src   <= '1';
                imm_type  <= "001";
                alu_op    <= "0000";
                mem_width <= f3(1 downto 0);

            when "1100011" =>  -- BRANCH
                branch    <= '1';
                alu_src   <= '0';
                imm_type  <= "010";
                alu_op    <= "0001";
                pc_src    <= '1';

            when "1101111" =>  -- JAL
                reg_write <= '1';
                jump      <= '1';
                alu_src   <= '1';
                imm_type  <= "100";
                alu_op    <= "0000";
                pc_src    <= '1';

            when "1100111" =>  -- JALR
                reg_write <= '1';
                jalr      <= '1';
                alu_src   <= '1';
                imm_type  <= "000";
                alu_op    <= "0000";
                pc_src    <= '1';

            when "0110111" =>  -- LUI
                reg_write <= '1';
                lui       <= '1';
                alu_src   <= '1';
                imm_type  <= "011";
                alu_op    <= "0000";

            when "0010111" =>  -- AUIPC
                reg_write <= '1';
                auipc     <= '1';
                alu_src   <= '1';
                imm_type  <= "011";
                alu_op    <= "0000";

            when others =>
                null;
        end case;
    end process;
end rtl;
