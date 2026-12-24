library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity instr_decoder is
    port(
        instr : in std_logic_vector(31 downto 0);
        illegal_c : in std_logic;
        frm : in std_logic_vector(2 downto 0);
        fs : in std_logic_vector(1 downto 0);
        imm : out std_logic_vector(31 downto 0);
        alu_op : out std_logic_vector(5 downto 0);
        op_a_sel : out std_logic_vector(1 downto 0);
        op_b_imm : out std_logic;
        result_sel : out std_logic_vector(2 downto 0);
        fp_op : out std_logic_vector(3 downto 0);
        fp_rm : out std_logic_vector(2 downto 0);
        use_rs1 : out std_logic;
        use_rs2 : out std_logic;
        use_fs1 : out std_logic;
        use_fs2 : out std_logic;
        use_fs3 : out std_logic;
        int_we : out std_logic;
        fp_we : out std_logic;
        fp_flags_we : out std_logic;
        mem_read : out std_logic;
        mem_write : out std_logic;
        store_fp : out std_logic;
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic;
        is_csr : out std_logic;
        csr_write : out std_logic;
        is_ecall : out std_logic;
        is_ebreak : out std_logic;
        is_mret : out std_logic;
        serialize : out std_logic;
        illegal : out std_logic
    );
end instr_decoder;

architecture rtl of instr_decoder is

    type ctrl_t is record
        imm : std_logic_vector(31 downto 0);
        alu_op : std_logic_vector(5 downto 0);
        op_a_sel : std_logic_vector(1 downto 0);
        op_b_imm : std_logic;
        result_sel : std_logic_vector(2 downto 0);
        fp_op : std_logic_vector(3 downto 0);
        use_rs1 : std_logic;
        use_rs2 : std_logic;
        use_fs1 : std_logic;
        use_fs2 : std_logic;
        use_fs3 : std_logic;
        int_we : std_logic;
        fp_we : std_logic;
        fp_flags_we : std_logic;
        mem_read : std_logic;
        mem_write : std_logic;
        store_fp : std_logic;
        is_branch : std_logic;
        is_jal : std_logic;
        is_jalr : std_logic;
        is_csr : std_logic;
        csr_write : std_logic;
        is_ecall : std_logic;
        is_ebreak : std_logic;
        is_mret : std_logic;
        serialize : std_logic;
    end record;

    constant CTRL_ZERO : ctrl_t := (
        imm => (others => '0'),
        alu_op => (others => '0'),
        op_a_sel => (others => '0'),
        op_b_imm => '0',
        result_sel => (others => '0'),
        fp_op => (others => '0'),
        use_rs1 => '0',
        use_rs2 => '0',
        use_fs1 => '0',
        use_fs2 => '0',
        use_fs3 => '0',
        int_we => '0',
        fp_we => '0',
        fp_flags_we => '0',
        mem_read => '0',
        mem_write => '0',
        store_fp => '0',
        is_branch => '0',
        is_jal => '0',
        is_jalr => '0',
        is_csr => '0',
        csr_write => '0',
        is_ecall => '0',
        is_ebreak => '0',
        is_mret => '0',
        serialize => '0'
    );

    function alu(code : natural) return std_logic_vector is
    begin
        return std_logic_vector(to_unsigned(code, 6));
    end function;

    function fop(code : natural) return std_logic_vector is
    begin
        return std_logic_vector(to_unsigned(code, 4));
    end function;

begin

    decode : process(all)
        variable c : ctrl_t;
        variable opcode : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable f7 : std_logic_vector(6 downto 0);
        variable rs1f : std_logic_vector(4 downto 0);
        variable rs2f : std_logic_vector(4 downto 0);
        variable raw_s : std_logic_vector(11 downto 0);
        variable raw_b : std_logic_vector(12 downto 0);
        variable raw_j : std_logic_vector(20 downto 0);
        variable imm_i : std_logic_vector(31 downto 0);
        variable imm_s : std_logic_vector(31 downto 0);
        variable imm_b : std_logic_vector(31 downto 0);
        variable imm_u : std_logic_vector(31 downto 0);
        variable imm_j : std_logic_vector(31 downto 0);
        variable rm_eff : std_logic_vector(2 downto 0);
        variable bad : boolean;     -- unknown encoding or any illegal cause
        variable is_fp : boolean;   -- instruction requires FS /= Off
        variable has_rm : boolean;  -- instruction has a rounding mode field
    begin
        c := CTRL_ZERO;
        bad := false;
        is_fp := false;
        has_rm := false;

        opcode := instr(6 downto 0);
        f3 := instr(14 downto 12);
        f7 := instr(31 downto 25);
        rs1f := instr(19 downto 15);
        rs2f := instr(24 downto 20);

        raw_s := instr(31 downto 25) & instr(11 downto 7);
        raw_b := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        raw_j := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(raw_s), 32));
        imm_b := std_logic_vector(resize(signed(raw_b), 32));
        imm_u := instr(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(raw_j), 32));

        if f3 = "111" then
            rm_eff := frm;
        else
            rm_eff := f3;
        end if;

        case opcode is

            when "0110111" => -- LUI
                c.imm := imm_u;
                c.alu_op := alu(10);
                c.op_a_sel := "10";
                c.op_b_imm := '1';
                c.int_we := '1';

            when "0010111" => -- AUIPC
                c.imm := imm_u;
                c.op_a_sel := "01";
                c.op_b_imm := '1';
                c.int_we := '1';

            when "1101111" => -- JAL
                c.imm := imm_j;
                c.op_a_sel := "01";
                c.op_b_imm := '1';
                c.result_sel := "011";
                c.int_we := '1';
                c.is_jal := '1';

            when "1100111" => -- JALR
                c.imm := imm_i;
                c.op_b_imm := '1';
                c.result_sel := "011";
                c.use_rs1 := '1';
                c.int_we := '1';
                c.is_jalr := '1';
                bad := f3 /= "000";

            when "1100011" => -- Branches
                c.imm := imm_b;
                c.op_a_sel := "01";
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                c.is_branch := '1';
                bad := f3 = "010" or f3 = "011";

            when "0000011" => -- Integer loads
                c.imm := imm_i;
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.int_we := '1';
                c.mem_read := '1';
                bad := f3 = "011" or f3 = "110" or f3 = "111";

            when "0100011" => -- Integer stores
                c.imm := imm_s;
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                c.mem_write := '1';
                bad := not (f3 = "000" or f3 = "001" or f3 = "010");

            when "0000111" => -- FLW
                is_fp := true;
                c.imm := imm_i;
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.fp_we := '1';
                c.mem_read := '1';
                bad := f3 /= "010";

            when "0100111" => -- FSW
                is_fp := true;
                c.imm := imm_s;
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.use_fs2 := '1';
                c.mem_write := '1';
                c.store_fp := '1';
                bad := f3 /= "010";

            when "0001111" => -- FENCE (NOP)
                bad := f3 /= "000";

            when "0010011" => -- OP-IMM
                c.imm := imm_i;
                c.op_b_imm := '1';
                c.use_rs1 := '1';
                c.int_we := '1';
                case f3 is
                    when "000" => c.alu_op := alu(0);
                    when "010" => c.alu_op := alu(3);
                    when "011" => c.alu_op := alu(4);
                    when "100" => c.alu_op := alu(5);
                    when "110" => c.alu_op := alu(8);
                    when "111" => c.alu_op := alu(9);
                    when "001" =>
                        case f7 is
                            when "0000000" => c.alu_op := alu(2);  -- SLLI
                            when "0010100" => c.alu_op := alu(34); -- BSETI
                            when "0100100" => c.alu_op := alu(31); -- BCLRI
                            when "0110100" => c.alu_op := alu(33); -- BINVI
                            when "0110000" =>
                                case rs2f is
                                    when "00000" => c.alu_op := alu(24); -- CLZ
                                    when "00001" => c.alu_op := alu(25); -- CTZ
                                    when "00010" => c.alu_op := alu(26); -- CPOP
                                    when "00100" => c.alu_op := alu(27); -- SEXT.B
                                    when "00101" => c.alu_op := alu(28); -- SEXT.H
                                    when others => bad := true;
                                end case;
                            when others => bad := true;
                        end case;
                    when "101" =>
                        case f7 is
                            when "0000000" => c.alu_op := alu(6);  -- SRLI
                            when "0100000" => c.alu_op := alu(7);  -- SRAI
                            when "0100100" => c.alu_op := alu(32); -- BEXTI
                            when "0110000" => c.alu_op := alu(23); -- RORI
                            when "0010100" =>                      -- ORC.B
                                c.alu_op := alu(29);
                                bad := rs2f /= "00111";
                            when "0110100" =>                      -- REV8
                                c.alu_op := alu(30);
                                bad := rs2f /= "11000";
                            when others => bad := true;
                        end case;
                    when others => bad := true;
                end case;

            when "0110011" => -- OP
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                c.int_we := '1';
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => c.alu_op := alu(0);
                            when "001" => c.alu_op := alu(2);
                            when "010" => c.alu_op := alu(3);
                            when "011" => c.alu_op := alu(4);
                            when "100" => c.alu_op := alu(5);
                            when "101" => c.alu_op := alu(6);
                            when "110" => c.alu_op := alu(8);
                            when "111" => c.alu_op := alu(9);
                            when others => bad := true;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000" => c.alu_op := alu(1);  -- SUB
                            when "100" => c.alu_op := alu(16); -- XNOR
                            when "101" => c.alu_op := alu(7);  -- SRA
                            when "110" => c.alu_op := alu(15); -- ORN
                            when "111" => c.alu_op := alu(14); -- ANDN
                            when others => bad := true;
                        end case;
                    when "0000001" => -- M extension
                        if f3(2) = '0' then
                            c.result_sel := "001";
                        else
                            c.result_sel := "010";
                        end if;
                    when "0010000" =>
                        case f3 is
                            when "010" => c.alu_op := alu(11); -- SH1ADD
                            when "100" => c.alu_op := alu(12); -- SH2ADD
                            when "110" => c.alu_op := alu(13); -- SH3ADD
                            when others => bad := true;
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100" => c.alu_op := alu(17); -- MIN
                            when "101" => c.alu_op := alu(18); -- MINU
                            when "110" => c.alu_op := alu(19); -- MAX
                            when "111" => c.alu_op := alu(20); -- MAXU
                            when others => bad := true;
                        end case;
                    when "0000100" => -- ZEXT.H
                        c.alu_op := alu(21);
                        c.use_rs2 := '0';
                        bad := f3 /= "100" or rs2f /= "00000";
                    when "0110000" =>
                        case f3 is
                            when "001" => c.alu_op := alu(22); -- ROL
                            when "101" => c.alu_op := alu(23); -- ROR
                            when others => bad := true;
                        end case;
                    when "0100100" =>
                        case f3 is
                            when "001" => c.alu_op := alu(31); -- BCLR
                            when "101" => c.alu_op := alu(32); -- BEXT
                            when others => bad := true;
                        end case;
                    when "0110100" => -- BINV
                        c.alu_op := alu(33);
                        bad := f3 /= "001";
                    when "0010100" => -- BSET
                        c.alu_op := alu(34);
                        bad := f3 /= "001";
                    when "0000111" =>
                        case f3 is
                            when "101" => c.alu_op := alu(35); -- CZERO.EQZ
                            when "111" => c.alu_op := alu(36); -- CZERO.NEZ
                            when others => bad := true;
                        end case;
                    when others => bad := true;
                end case;

            when "1000011" | "1000111" | "1001011" | "1001111" => -- FMA family
                is_fp := true;
                has_rm := true;
                c.result_sel := "100";
                c.use_fs1 := '1';
                c.use_fs2 := '1';
                c.use_fs3 := '1';
                c.fp_we := '1';
                c.fp_flags_we := '1';
                case opcode(3 downto 2) is
                    when "00" => c.fp_op := fop(3);   -- FMADD
                    when "01" => c.fp_op := fop(4);   -- FMSUB
                    when "10" => c.fp_op := fop(5);   -- FNMSUB
                    when others => c.fp_op := fop(6); -- FNMADD
                end case;
                bad := instr(26 downto 25) /= "00";

            when "1010011" => -- OP-FP
                is_fp := true;
                c.use_fs1 := '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" => -- FADD, FSUB, FMUL
                        has_rm := true;
                        c.result_sel := "100";
                        c.use_fs2 := '1';
                        c.fp_we := '1';
                        c.fp_flags_we := '1';
                        case f7(3 downto 2) is
                            when "00" => c.fp_op := fop(0);
                            when "01" => c.fp_op := fop(1);
                            when others => c.fp_op := fop(2);
                        end case;
                    when "0001100" => -- FDIV
                        has_rm := true;
                        c.result_sel := "101";
                        c.use_fs2 := '1';
                        c.fp_we := '1';
                        c.fp_flags_we := '1';
                    when "0101100" => -- FSQRT
                        has_rm := true;
                        c.result_sel := "101";
                        c.fp_op := fop(1);
                        c.fp_we := '1';
                        c.fp_flags_we := '1';
                        bad := rs2f /= "00000";
                    when "0010000" => -- FSGNJ, FSGNJN, FSGNJX
                        c.result_sel := "110";
                        c.use_fs2 := '1';
                        c.fp_we := '1';
                        case f3 is
                            when "000" => c.fp_op := fop(0);
                            when "001" => c.fp_op := fop(1);
                            when "010" => c.fp_op := fop(2);
                            when others => bad := true;
                        end case;
                    when "0010100" => -- FMIN, FMAX
                        c.result_sel := "110";
                        c.use_fs2 := '1';
                        c.fp_we := '1';
                        c.fp_flags_we := '1';
                        case f3 is
                            when "000" => c.fp_op := fop(3);
                            when "001" => c.fp_op := fop(4);
                            when others => bad := true;
                        end case;
                    when "1010000" => -- FEQ, FLT, FLE
                        c.result_sel := "110";
                        c.use_fs2 := '1';
                        c.int_we := '1';
                        c.fp_flags_we := '1';
                        case f3 is
                            when "010" => c.fp_op := fop(5);
                            when "001" => c.fp_op := fop(6);
                            when "000" => c.fp_op := fop(7);
                            when others => bad := true;
                        end case;
                    when "1100000" => -- FCVT.W.S, FCVT.WU.S
                        has_rm := true;
                        c.result_sel := "110";
                        c.int_we := '1';
                        c.fp_flags_we := '1';
                        case rs2f is
                            when "00000" => c.fp_op := fop(8);
                            when "00001" => c.fp_op := fop(9);
                            when others => bad := true;
                        end case;
                    when "1101000" => -- FCVT.S.W, FCVT.S.WU
                        has_rm := true;
                        c.result_sel := "110";
                        c.use_fs1 := '0';
                        c.use_rs1 := '1';
                        c.fp_we := '1';
                        c.fp_flags_we := '1';
                        case rs2f is
                            when "00000" => c.fp_op := fop(10);
                            when "00001" => c.fp_op := fop(11);
                            when others => bad := true;
                        end case;
                    when "1110000" => -- FMV.X.W, FCLASS
                        c.result_sel := "110";
                        c.int_we := '1';
                        case f3 is
                            when "000" => c.fp_op := fop(12);
                            when "001" => c.fp_op := fop(14);
                            when others => bad := true;
                        end case;
                        if rs2f /= "00000" then
                            bad := true;
                        end if;
                    when "1111000" => -- FMV.W.X
                        c.result_sel := "110";
                        c.fp_op := fop(13);
                        c.use_fs1 := '0';
                        c.use_rs1 := '1';
                        c.fp_we := '1';
                        bad := f3 /= "000" or rs2f /= "00000";
                    when others => bad := true;
                end case;

            when "1110011" => -- SYSTEM
                c.serialize := '1';
                case f3 is
                    when "000" =>
                        if instr = x"00000073" then
                            c.is_ecall := '1';
                        elsif instr = x"00100073" then
                            c.is_ebreak := '1';
                        elsif instr = x"30200073" then
                            c.is_mret := '1';
                        else
                            bad := true;
                        end if;
                    when "001" | "010" | "011" | "101" | "110" | "111" =>
                        c.imm := imm_i;
                        c.is_csr := '1';
                        c.int_we := '1';
                        c.result_sel := "111";
                        c.use_rs1 := not f3(2);
                        -- Set/clear forms with a zero source field do not write
                        if f3(1) = '0' or rs1f /= "00000" then
                            c.csr_write := '1';
                        end if;
                    when others => bad := true;
                end case;

            when others =>
                bad := true;
        end case;

        if illegal_c = '1' then
            bad := true;
        end if;
        if is_fp and fs = "00" then
            bad := true;
        end if;
        if has_rm and (rm_eff = "101" or rm_eff = "110" or rm_eff = "111") then
            bad := true;
        end if;

        if bad then
            c := CTRL_ZERO;
            c.serialize := '1';
            illegal <= '1';
        else
            illegal <= '0';
        end if;

        fp_rm <= rm_eff;
        imm <= c.imm;
        alu_op <= c.alu_op;
        op_a_sel <= c.op_a_sel;
        op_b_imm <= c.op_b_imm;
        result_sel <= c.result_sel;
        fp_op <= c.fp_op;
        use_rs1 <= c.use_rs1;
        use_rs2 <= c.use_rs2;
        use_fs1 <= c.use_fs1;
        use_fs2 <= c.use_fs2;
        use_fs3 <= c.use_fs3;
        int_we <= c.int_we;
        fp_we <= c.fp_we;
        fp_flags_we <= c.fp_flags_we;
        mem_read <= c.mem_read;
        mem_write <= c.mem_write;
        store_fp <= c.store_fp;
        is_branch <= c.is_branch;
        is_jal <= c.is_jal;
        is_jalr <= c.is_jalr;
        is_csr <= c.is_csr;
        csr_write <= c.csr_write;
        is_ecall <= c.is_ecall;
        is_ebreak <= c.is_ebreak;
        is_mret <= c.is_mret;
        serialize <= c.serialize;
    end process;

end rtl;
