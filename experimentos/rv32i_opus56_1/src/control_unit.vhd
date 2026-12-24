library ieee;
use ieee.std_logic_1164.all;

entity control_unit is
    port(
        opcode : in std_logic_vector(6 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        funct7 : in std_logic_vector(6 downto 0);
        imm_sel : out std_logic_vector(2 downto 0);
        alu_op : out std_logic_vector(3 downto 0);
        alu_src_imm : out std_logic;
        wb_sel : out std_logic_vector(2 downto 0);
        reg_write : out std_logic;
        mem_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic
    );
end control_unit;

architecture rtl of control_unit is
    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    constant IMM_I : std_logic_vector(2 downto 0) := "000";
    constant IMM_S : std_logic_vector(2 downto 0) := "001";
    constant IMM_B : std_logic_vector(2 downto 0) := "010";
    constant IMM_U : std_logic_vector(2 downto 0) := "011";
    constant IMM_J : std_logic_vector(2 downto 0) := "100";

    constant WB_ALU    : std_logic_vector(2 downto 0) := "000";
    constant WB_LOAD   : std_logic_vector(2 downto 0) := "001";
    constant WB_PC4    : std_logic_vector(2 downto 0) := "010";
    constant WB_IMM    : std_logic_vector(2 downto 0) := "011";
    constant WB_PC_IMM : std_logic_vector(2 downto 0) := "100";
begin

    decode : process(all)
    begin
        -- Safe defaults: no writes, no control transfer, ADD, word width
        imm_sel     <= IMM_I;
        alu_op      <= "0000";
        alu_src_imm <= '0';
        wb_sel      <= WB_ALU;
        reg_write   <= '0';
        mem_write   <= '0';
        data_width  <= "10";
        is_branch   <= '0';
        is_jal      <= '0';
        is_jalr     <= '0';

        case opcode is
            when OPC_LUI =>
                imm_sel   <= IMM_U;
                wb_sel    <= WB_IMM;
                reg_write <= '1';

            when OPC_AUIPC =>
                imm_sel   <= IMM_U;
                wb_sel    <= WB_PC_IMM;
                reg_write <= '1';

            when OPC_JAL =>
                imm_sel   <= IMM_J;
                wb_sel    <= WB_PC4;
                reg_write <= '1';
                is_jal    <= '1';

            when OPC_JALR =>
                imm_sel     <= IMM_I;
                alu_src_imm <= '1';
                wb_sel      <= WB_PC4;
                reg_write   <= '1';
                is_jalr     <= '1';

            when OPC_BRANCH =>
                imm_sel   <= IMM_B;
                is_branch <= '1';

            when OPC_LOAD =>
                imm_sel     <= IMM_I;
                alu_src_imm <= '1';
                wb_sel      <= WB_LOAD;
                reg_write   <= '1';
                data_width  <= funct3(1 downto 0);

            when OPC_STORE =>
                imm_sel     <= IMM_S;
                alu_src_imm <= '1';
                mem_write   <= '1';
                data_width  <= funct3(1 downto 0);

            when OPC_OP_IMM =>
                imm_sel     <= IMM_I;
                alu_src_imm <= '1';
                reg_write   <= '1';
                -- Only right shifts use instr[30]; otherwise it is immediate data
                if funct3 = "101" then
                    alu_op <= funct7(5) & funct3;
                else
                    alu_op <= '0' & funct3;
                end if;

            when OPC_OP =>
                reg_write <= '1';
                alu_op    <= funct7(5) & funct3;

            when others =>
                null;
        end case;
    end process decode;

end architecture rtl;
