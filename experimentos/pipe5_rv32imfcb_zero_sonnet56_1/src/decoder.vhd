library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1 : out std_logic_vector(4 downto 0);
        rs2 : out std_logic_vector(4 downto 0);
        rs3 : out std_logic_vector(4 downto 0);
        rd : out std_logic_vector(4 downto 0);
        imm : out std_logic_vector(31 downto 0);
        use_rs1 : out std_logic;
        use_rs2 : out std_logic;
        use_frs1 : out std_logic;
        use_frs2 : out std_logic;
        use_frs3 : out std_logic;
        x_we : out std_logic;
        f_we : out std_logic;
        ex_unit : out std_logic_vector(2 downto 0);
        alu_op : out std_logic_vector(5 downto 0);
        alu_a_pc : out std_logic;
        alu_b_imm : out std_logic;
        md_op : out std_logic_vector(2 downto 0);
        fp_op : out std_logic_vector(4 downto 0);
        is_fp : out std_logic;
        uses_rm : out std_logic;
        rm : out std_logic_vector(2 downto 0);
        is_load : out std_logic;
        is_store : out std_logic;
        mem_funct3 : out std_logic_vector(2 downto 0);
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic;
        csr_op : out std_logic_vector(1 downto 0);
        csr_imm : out std_logic;
        csr_addr : out std_logic_vector(11 downto 0);
        sys_op : out std_logic_vector(1 downto 0);
        illegal : out std_logic
    );
end decoder;

architecture rtl of decoder is
    constant UNIT_ALU : std_logic_vector(2 downto 0) := "000";
    constant UNIT_MULDIV : std_logic_vector(2 downto 0) := "001";
    constant UNIT_ADDMUL : std_logic_vector(2 downto 0) := "010";
    constant UNIT_DIVSQRT : std_logic_vector(2 downto 0) := "011";
    constant UNIT_FPMISC : std_logic_vector(2 downto 0) := "100";
    constant UNIT_CSR : std_logic_vector(2 downto 0) := "101";
begin
    -- Raw instruction fields, driven for every word.
    rd <= instr(11 downto 7);
    rs1 <= instr(19 downto 15);
    rs2 <= instr(24 downto 20);
    rs3 <= instr(31 downto 27);
    md_op <= instr(14 downto 12);
    rm <= instr(14 downto 12);
    mem_funct3 <= instr(14 downto 12);
    csr_addr <= instr(31 downto 20);

    -- Immediate format depends on the opcode only.
    imm_gen : process(all)
        variable opcode : std_logic_vector(6 downto 0);
    begin
        opcode := instr(6 downto 0);
        case opcode is
            when "0100011" | "0100111" =>
                imm <= std_logic_vector(resize(signed(std_logic_vector'(
                    instr(31 downto 25) & instr(11 downto 7))), 32));
            when "1100011" =>
                imm <= std_logic_vector(resize(signed(std_logic_vector'(
                    instr(31) & instr(7) & instr(30 downto 25) &
                    instr(11 downto 8) & '0')), 32));
            when "0110111" | "0010111" =>
                imm <= instr(31 downto 12) & x"000";
            when "1101111" =>
                imm <= std_logic_vector(resize(signed(std_logic_vector'(
                    instr(31) & instr(19 downto 12) & instr(20) &
                    instr(30 downto 21) & '0')), 32));
            when others =>
                imm <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        end case;
    end process;

    control : process(all)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);
        variable rs2f : std_logic_vector(4 downto 0);
        variable v_use_rs1, v_use_rs2 : std_logic;
        variable v_use_frs1, v_use_frs2, v_use_frs3 : std_logic;
        variable v_x_we, v_f_we : std_logic;
        variable v_ex_unit : std_logic_vector(2 downto 0);
        variable v_alu_op : natural range 0 to 63;
        variable v_alu_a_pc, v_alu_b_imm : std_logic;
        variable v_fp_op : natural range 0 to 31;
        variable v_is_fp, v_uses_rm : std_logic;
        variable v_is_load, v_is_store : std_logic;
        variable v_is_branch, v_is_jal, v_is_jalr : std_logic;
        variable v_csr_op : std_logic_vector(1 downto 0);
        variable v_csr_imm : std_logic;
        variable v_sys_op : std_logic_vector(1 downto 0);
        variable v_illegal : std_logic;
    begin
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        funct7 := instr(31 downto 25);
        rs2f := instr(24 downto 20);

        v_use_rs1 := '0';
        v_use_rs2 := '0';
        v_use_frs1 := '0';
        v_use_frs2 := '0';
        v_use_frs3 := '0';
        v_x_we := '0';
        v_f_we := '0';
        v_ex_unit := UNIT_ALU;
        v_alu_op := 0;
        v_alu_a_pc := '0';
        v_alu_b_imm := '0';
        v_fp_op := 0;
        v_is_fp := '0';
        v_uses_rm := '0';
        v_is_load := '0';
        v_is_store := '0';
        v_is_branch := '0';
        v_is_jal := '0';
        v_is_jalr := '0';
        v_csr_op := "00";
        v_csr_imm := '0';
        v_sys_op := "00";
        v_illegal := '0';

        case opcode is
            when "0110111" => -- LUI
                v_alu_op := 36;
                v_alu_b_imm := '1';
                v_x_we := '1';

            when "0010111" => -- AUIPC
                v_alu_a_pc := '1';
                v_alu_b_imm := '1';
                v_x_we := '1';

            when "1101111" => -- JAL
                v_is_jal := '1';
                v_x_we := '1';

            when "1100111" => -- JALR
                if funct3 = "000" then
                    v_is_jalr := '1';
                    v_use_rs1 := '1';
                    v_alu_b_imm := '1';
                    v_x_we := '1';
                else
                    v_illegal := '1';
                end if;

            when "1100011" => -- branches
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        v_is_branch := '1';
                        v_use_rs1 := '1';
                        v_use_rs2 := '1';
                    when others =>
                        v_illegal := '1';
                end case;

            when "0000011" => -- integer loads
                case funct3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        v_is_load := '1';
                        v_use_rs1 := '1';
                        v_alu_b_imm := '1';
                        v_x_we := '1';
                    when others =>
                        v_illegal := '1';
                end case;

            when "0100011" => -- integer stores
                case funct3 is
                    when "000" | "001" | "010" =>
                        v_is_store := '1';
                        v_use_rs1 := '1';
                        v_use_rs2 := '1';
                        v_alu_b_imm := '1';
                    when others =>
                        v_illegal := '1';
                end case;

            when "0000111" => -- FLW
                if funct3 = "010" then
                    v_is_load := '1';
                    v_is_fp := '1';
                    v_use_rs1 := '1';
                    v_alu_b_imm := '1';
                    v_f_we := '1';
                else
                    v_illegal := '1';
                end if;

            when "0100111" => -- FSW
                if funct3 = "010" then
                    v_is_store := '1';
                    v_is_fp := '1';
                    v_use_rs1 := '1';
                    v_use_frs2 := '1';
                    v_alu_b_imm := '1';
                else
                    v_illegal := '1';
                end if;

            when "0010011" => -- OP-IMM
                v_use_rs1 := '1';
                v_alu_b_imm := '1';
                v_x_we := '1';
                case funct3 is
                    when "000" => v_alu_op := 0;
                    when "010" => v_alu_op := 3;
                    when "011" => v_alu_op := 4;
                    when "100" => v_alu_op := 5;
                    when "110" => v_alu_op := 8;
                    when "111" => v_alu_op := 9;
                    when "001" =>
                        case funct7 is
                            when "0000000" => v_alu_op := 2;
                            when "0010100" => v_alu_op := 33;
                            when "0100100" => v_alu_op := 30;
                            when "0110100" => v_alu_op := 32;
                            when "0110000" =>
                                case rs2f is
                                    when "00000" => v_alu_op := 23;
                                    when "00001" => v_alu_op := 24;
                                    when "00010" => v_alu_op := 25;
                                    when "00100" => v_alu_op := 26;
                                    when "00101" => v_alu_op := 27;
                                    when others => v_illegal := '1';
                                end case;
                            when others => v_illegal := '1';
                        end case;
                    when others => -- "101"
                        case funct7 is
                            when "0000000" => v_alu_op := 6;
                            when "0100000" => v_alu_op := 7;
                            when "0110000" => v_alu_op := 22;
                            when "0100100" => v_alu_op := 31;
                            when "0010100" =>
                                if rs2f = "00111" then
                                    v_alu_op := 28;
                                else
                                    v_illegal := '1';
                                end if;
                            when "0110100" =>
                                if rs2f = "11000" then
                                    v_alu_op := 29;
                                else
                                    v_illegal := '1';
                                end if;
                            when others => v_illegal := '1';
                        end case;
                end case;

            when "0110011" => -- OP
                v_use_rs1 := '1';
                v_use_rs2 := '1';
                v_x_we := '1';
                case funct7 is
                    when "0000000" =>
                        case funct3 is
                            when "000" => v_alu_op := 0;
                            when "001" => v_alu_op := 2;
                            when "010" => v_alu_op := 3;
                            when "011" => v_alu_op := 4;
                            when "100" => v_alu_op := 5;
                            when "101" => v_alu_op := 6;
                            when "110" => v_alu_op := 8;
                            when others => v_alu_op := 9;
                        end case;
                    when "0100000" =>
                        case funct3 is
                            when "000" => v_alu_op := 1;
                            when "100" => v_alu_op := 15;
                            when "101" => v_alu_op := 7;
                            when "110" => v_alu_op := 14;
                            when "111" => v_alu_op := 13;
                            when others => v_illegal := '1';
                        end case;
                    when "0000001" => -- RV32M
                        v_ex_unit := UNIT_MULDIV;
                    when "0010000" =>
                        case funct3 is
                            when "010" => v_alu_op := 10;
                            when "100" => v_alu_op := 11;
                            when "110" => v_alu_op := 12;
                            when others => v_illegal := '1';
                        end case;
                    when "0000101" =>
                        case funct3 is
                            when "100" => v_alu_op := 16;
                            when "101" => v_alu_op := 17;
                            when "110" => v_alu_op := 18;
                            when "111" => v_alu_op := 19;
                            when others => v_illegal := '1';
                        end case;
                    when "0000100" =>
                        if funct3 = "100" and rs2f = "00000" then
                            v_alu_op := 20;
                            v_use_rs2 := '0';
                        else
                            v_illegal := '1';
                        end if;
                    when "0110000" =>
                        case funct3 is
                            when "001" => v_alu_op := 21;
                            when "101" => v_alu_op := 22;
                            when others => v_illegal := '1';
                        end case;
                    when "0100100" =>
                        case funct3 is
                            when "001" => v_alu_op := 30;
                            when "101" => v_alu_op := 31;
                            when others => v_illegal := '1';
                        end case;
                    when "0110100" =>
                        if funct3 = "001" then
                            v_alu_op := 32;
                        else
                            v_illegal := '1';
                        end if;
                    when "0010100" =>
                        if funct3 = "001" then
                            v_alu_op := 33;
                        else
                            v_illegal := '1';
                        end if;
                    when "0000111" =>
                        case funct3 is
                            when "101" => v_alu_op := 34;
                            when "111" => v_alu_op := 35;
                            when others => v_illegal := '1';
                        end case;
                    when others =>
                        v_illegal := '1';
                end case;

            when "1000011" | "1000111" | "1001011" | "1001111" => -- FMA
                if instr(26 downto 25) = "00" then
                    v_ex_unit := UNIT_ADDMUL;
                    v_is_fp := '1';
                    v_uses_rm := '1';
                    v_use_frs1 := '1';
                    v_use_frs2 := '1';
                    v_use_frs3 := '1';
                    v_f_we := '1';
                    case opcode is
                        when "1000011" => v_fp_op := 3;
                        when "1000111" => v_fp_op := 4;
                        when "1001011" => v_fp_op := 5;
                        when others => v_fp_op := 6;
                    end case;
                else
                    v_illegal := '1';
                end if;

            when "1010011" => -- OP-FP
                v_is_fp := '1';
                case funct7 is
                    when "0000000" | "0000100" | "0001000" =>
                        v_ex_unit := UNIT_ADDMUL;
                        v_use_frs1 := '1';
                        v_use_frs2 := '1';
                        v_f_we := '1';
                        v_uses_rm := '1';
                        case funct7 is
                            when "0000000" => v_fp_op := 0;
                            when "0000100" => v_fp_op := 1;
                            when others => v_fp_op := 2;
                        end case;
                    when "0001100" => -- FDIV.S
                        v_ex_unit := UNIT_DIVSQRT;
                        v_fp_op := 7;
                        v_use_frs1 := '1';
                        v_use_frs2 := '1';
                        v_f_we := '1';
                        v_uses_rm := '1';
                    when "0101100" => -- FSQRT.S
                        v_ex_unit := UNIT_DIVSQRT;
                        v_fp_op := 8;
                        v_use_frs1 := '1';
                        v_f_we := '1';
                        v_uses_rm := '1';
                        if rs2f /= "00000" then
                            v_illegal := '1';
                        end if;
                    when "0010000" => -- sign injection
                        v_ex_unit := UNIT_FPMISC;
                        v_use_frs1 := '1';
                        v_use_frs2 := '1';
                        v_f_we := '1';
                        case funct3 is
                            when "000" => v_fp_op := 9;
                            when "001" => v_fp_op := 10;
                            when "010" => v_fp_op := 11;
                            when others => v_illegal := '1';
                        end case;
                    when "0010100" => -- min/max
                        v_ex_unit := UNIT_FPMISC;
                        v_use_frs1 := '1';
                        v_use_frs2 := '1';
                        v_f_we := '1';
                        case funct3 is
                            when "000" => v_fp_op := 12;
                            when "001" => v_fp_op := 13;
                            when others => v_illegal := '1';
                        end case;
                    when "1010000" => -- compares
                        v_ex_unit := UNIT_FPMISC;
                        v_use_frs1 := '1';
                        v_use_frs2 := '1';
                        v_x_we := '1';
                        case funct3 is
                            when "010" => v_fp_op := 14;
                            when "001" => v_fp_op := 15;
                            when "000" => v_fp_op := 16;
                            when others => v_illegal := '1';
                        end case;
                    when "1100000" => -- FCVT.W[U].S
                        v_ex_unit := UNIT_FPMISC;
                        v_use_frs1 := '1';
                        v_x_we := '1';
                        v_uses_rm := '1';
                        case rs2f is
                            when "00000" => v_fp_op := 17;
                            when "00001" => v_fp_op := 18;
                            when others => v_illegal := '1';
                        end case;
                    when "1101000" => -- FCVT.S.W[U]
                        v_ex_unit := UNIT_FPMISC;
                        v_use_rs1 := '1';
                        v_f_we := '1';
                        v_uses_rm := '1';
                        case rs2f is
                            when "00000" => v_fp_op := 19;
                            when "00001" => v_fp_op := 20;
                            when others => v_illegal := '1';
                        end case;
                    when "1110000" => -- FMV.X.W, FCLASS.S
                        v_ex_unit := UNIT_FPMISC;
                        v_use_frs1 := '1';
                        v_x_we := '1';
                        if rs2f = "00000" and funct3 = "000" then
                            v_fp_op := 21;
                        elsif rs2f = "00000" and funct3 = "001" then
                            v_fp_op := 23;
                        else
                            v_illegal := '1';
                        end if;
                    when "1111000" => -- FMV.W.X
                        v_ex_unit := UNIT_FPMISC;
                        v_use_rs1 := '1';
                        v_f_we := '1';
                        v_fp_op := 22;
                        if rs2f /= "00000" or funct3 /= "000" then
                            v_illegal := '1';
                        end if;
                    when others =>
                        v_illegal := '1';
                end case;

            when "0001111" => -- FENCE is a NOP
                if funct3 /= "000" then
                    v_illegal := '1';
                end if;

            when "1110011" => -- SYSTEM
                case funct3 is
                    when "000" =>
                        if instr = x"00000073" then
                            v_sys_op := "01";
                        elsif instr = x"00100073" then
                            v_sys_op := "10";
                        elsif instr = x"30200073" then
                            v_sys_op := "11";
                        else
                            v_illegal := '1';
                        end if;
                    when "001" | "010" | "011" =>
                        v_ex_unit := UNIT_CSR;
                        v_csr_op := funct3(1 downto 0);
                        v_use_rs1 := '1';
                        v_x_we := '1';
                    when "101" | "110" | "111" =>
                        v_ex_unit := UNIT_CSR;
                        v_csr_op := funct3(1 downto 0);
                        v_csr_imm := '1';
                        v_x_we := '1';
                    when others =>
                        v_illegal := '1';
                end case;

            when others =>
                v_illegal := '1';
        end case;

        -- An illegal word exposes no partial decode.
        if v_illegal = '1' then
            v_use_rs1 := '0';
            v_use_rs2 := '0';
            v_use_frs1 := '0';
            v_use_frs2 := '0';
            v_use_frs3 := '0';
            v_x_we := '0';
            v_f_we := '0';
            v_ex_unit := UNIT_ALU;
            v_alu_op := 0;
            v_alu_a_pc := '0';
            v_alu_b_imm := '0';
            v_fp_op := 0;
            v_is_fp := '0';
            v_uses_rm := '0';
            v_is_load := '0';
            v_is_store := '0';
            v_is_branch := '0';
            v_is_jal := '0';
            v_is_jalr := '0';
            v_csr_op := "00";
            v_csr_imm := '0';
            v_sys_op := "00";
        end if;

        use_rs1 <= v_use_rs1;
        use_rs2 <= v_use_rs2;
        use_frs1 <= v_use_frs1;
        use_frs2 <= v_use_frs2;
        use_frs3 <= v_use_frs3;
        x_we <= v_x_we;
        f_we <= v_f_we;
        ex_unit <= v_ex_unit;
        alu_op <= std_logic_vector(to_unsigned(v_alu_op, 6));
        alu_a_pc <= v_alu_a_pc;
        alu_b_imm <= v_alu_b_imm;
        fp_op <= std_logic_vector(to_unsigned(v_fp_op, 5));
        is_fp <= v_is_fp;
        uses_rm <= v_uses_rm;
        is_load <= v_is_load;
        is_store <= v_is_store;
        is_branch <= v_is_branch;
        is_jal <= v_is_jal;
        is_jalr <= v_is_jalr;
        csr_op <= v_csr_op;
        csr_imm <= v_csr_imm;
        sys_op <= v_sys_op;
        illegal <= v_illegal;
    end process;
end rtl;
