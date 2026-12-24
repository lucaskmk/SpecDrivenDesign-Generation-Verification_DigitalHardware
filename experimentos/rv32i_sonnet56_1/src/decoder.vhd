library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1_addr : out std_logic_vector(4 downto 0);
        rs2_addr : out std_logic_vector(4 downto 0);
        rd_addr : out std_logic_vector(4 downto 0);
        funct3 : out std_logic_vector(2 downto 0);
        imm : out std_logic_vector(31 downto 0);
        alu_op : out std_logic_vector(3 downto 0);
        alu_a_sel : out std_logic_vector(1 downto 0);
        alu_b_sel : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        reg_write : out std_logic;
        mem_write : out std_logic;
        is_mem : out std_logic;
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic
    );
end decoder;

architecture rtl of decoder is
    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OP_IMM : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);
begin
    rs1_addr <= instr(19 downto 15);
    rs2_addr <= instr(24 downto 20);
    rd_addr  <= instr(11 downto 7);
    funct3   <= instr(14 downto 12);

    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr(31 downto 25) & instr(11 downto 7))), 32));
    imm_b <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr(31) & instr(7) & instr(30 downto 25) &
                 instr(11 downto 8) & '0')), 32));
    imm_u <= instr(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(std_logic_vector'(
                 instr(31) & instr(19 downto 12) & instr(20) &
                 instr(30 downto 21) & '0')), 32));

    decode : process(instr, imm_i, imm_s, imm_b, imm_u, imm_j)
    begin
        imm       <= (others => '0');
        alu_op    <= "0000";
        alu_a_sel <= "00";
        alu_b_sel <= '1';
        wb_sel    <= "00";
        reg_write <= '0';
        mem_write <= '0';
        is_mem    <= '0';
        is_branch <= '0';
        is_jal    <= '0';
        is_jalr   <= '0';

        case instr(6 downto 0) is
            when OPC_LUI =>
                imm       <= imm_u;
                alu_a_sel <= "10";
                reg_write <= '1';
            when OPC_AUIPC =>
                imm       <= imm_u;
                alu_a_sel <= "01";
                reg_write <= '1';
            when OPC_JAL =>
                imm       <= imm_j;
                alu_a_sel <= "01";
                wb_sel    <= "10";
                reg_write <= '1';
                is_jal    <= '1';
            when OPC_JALR =>
                imm       <= imm_i;
                wb_sel    <= "10";
                reg_write <= '1';
                is_jalr   <= '1';
            when OPC_BRANCH =>
                imm       <= imm_b;
                alu_a_sel <= "01";
                is_branch <= '1';
            when OPC_LOAD =>
                imm       <= imm_i;
                wb_sel    <= "01";
                reg_write <= '1';
                is_mem    <= '1';
            when OPC_STORE =>
                imm       <= imm_s;
                mem_write <= '1';
                is_mem    <= '1';
            when OPC_OP_IMM =>
                imm       <= imm_i;
                reg_write <= '1';
                if instr(14 downto 12) = "101" then
                    alu_op <= instr(30) & instr(14 downto 12);
                else
                    alu_op <= '0' & instr(14 downto 12);
                end if;
            when OPC_OP =>
                alu_op    <= instr(30) & instr(14 downto 12);
                alu_b_sel <= '0';
                reg_write <= '1';
            when others =>
                null;
        end case;
    end process;
end rtl;
