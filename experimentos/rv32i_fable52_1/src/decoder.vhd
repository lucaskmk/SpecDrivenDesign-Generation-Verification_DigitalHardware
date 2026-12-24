library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1_addr : out std_logic_vector(4 downto 0);
        rs2_addr : out std_logic_vector(4 downto 0);
        rd_addr : out std_logic_vector(4 downto 0);
        imm : out std_logic_vector(31 downto 0);
        alu_op : out std_logic_vector(3 downto 0);
        alu_a_sel : out std_logic;
        alu_b_sel : out std_logic;
        reg_write : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic;
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic;
        funct3 : out std_logic_vector(2 downto 0)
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
    constant OPC_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    signal s_bits : std_logic_vector(11 downto 0);
    signal b_bits : std_logic_vector(12 downto 0);
    signal j_bits : std_logic_vector(20 downto 0);
begin
    -- Raw field slices, independent of the opcode
    rs1_addr <= instr(19 downto 15);
    rs2_addr <= instr(24 downto 20);
    rd_addr  <= instr(11 downto 7);
    funct3   <= instr(14 downto 12);

    -- Immediate candidates
    s_bits <= instr(31 downto 25) & instr(11 downto 7);
    b_bits <= instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
    j_bits <= instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

    imm_i <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(s_bits), 32));
    imm_b <= std_logic_vector(resize(signed(b_bits), 32));
    imm_u <= instr(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(j_bits), 32));

    decode : process(instr, imm_i, imm_s, imm_b, imm_u, imm_j)
        variable opcode : std_logic_vector(6 downto 0);
        variable f3     : std_logic_vector(2 downto 0);
        variable b30    : std_logic;
        variable op_sel : std_logic_vector(3 downto 0);
        variable is_op  : std_logic;
    begin
        opcode := instr(6 downto 0);
        f3     := instr(14 downto 12);
        b30    := instr(30);

        -- Defaults: UNKNOWN class row
        imm           <= (others => '0');
        alu_op        <= "0000";
        alu_a_sel     <= '0';
        alu_b_sel     <= '0';
        reg_write     <= '0';
        wb_sel        <= "00";
        mem_write     <= '0';
        mem_width     <= "10";
        load_unsigned <= '0';
        is_branch     <= '0';
        is_jal        <= '0';
        is_jalr       <= '0';

        -- ALU operation for OP / OP-IMM
        if opcode = OPC_OP then
            is_op := '1';
        else
            is_op := '0';
        end if;

        case f3 is
            when "000" =>
                if is_op = '1' and b30 = '1' then
                    op_sel := "0001";
                else
                    op_sel := "0000";
                end if;
            when "001" => op_sel := "0010";
            when "010" => op_sel := "0011";
            when "011" => op_sel := "0100";
            when "100" => op_sel := "0101";
            when "101" =>
                if b30 = '1' then
                    op_sel := "0111";
                else
                    op_sel := "0110";
                end if;
            when "110" => op_sel := "1000";
            when "111" => op_sel := "1001";
            when others => op_sel := "0000";
        end case;

        case opcode is
            when OPC_LUI =>
                imm       <= imm_u;
                alu_op    <= "1010";
                alu_b_sel <= '1';
                reg_write <= '1';

            when OPC_AUIPC =>
                imm       <= imm_u;
                alu_a_sel <= '1';
                alu_b_sel <= '1';
                reg_write <= '1';

            when OPC_JAL =>
                imm       <= imm_j;
                alu_a_sel <= '1';
                alu_b_sel <= '1';
                reg_write <= '1';
                wb_sel    <= "10";
                is_jal    <= '1';

            when OPC_JALR =>
                imm       <= imm_i;
                alu_b_sel <= '1';
                reg_write <= '1';
                wb_sel    <= "10";
                is_jalr   <= '1';

            when OPC_BRANCH =>
                imm       <= imm_b;
                alu_a_sel <= '1';
                alu_b_sel <= '1';
                is_branch <= '1';

            when OPC_LOAD =>
                imm           <= imm_i;
                alu_b_sel     <= '1';
                reg_write     <= '1';
                wb_sel        <= "01";
                mem_width     <= instr(13 downto 12);
                load_unsigned <= instr(14);

            when OPC_STORE =>
                imm       <= imm_s;
                alu_b_sel <= '1';
                mem_write <= '1';
                mem_width <= instr(13 downto 12);

            when OPC_OPIMM =>
                imm       <= imm_i;
                alu_op    <= op_sel;
                alu_b_sel <= '1';
                reg_write <= '1';

            when OPC_OP =>
                alu_op    <= op_sel;
                reg_write <= '1';

            when others =>
                null;
        end case;
    end process decode;
end architecture rtl;
