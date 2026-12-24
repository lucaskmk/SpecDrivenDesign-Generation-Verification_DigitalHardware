-- RV32IMFCB_Zicond_Zicsr five-stage pipeline (IF / ID / EX / MEM / WB).
--
-- All architectural side effects other than register file and memory writes
-- (CSR accesses, fflags accrual, traps, minstret) commit in EX, in program
-- order. CSR and FP instructions therefore always observe exact state.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package cpu_types is
    type alu_op_t is (
        ALU_ADD, ALU_SUB, ALU_SLL, ALU_SLT, ALU_SLTU, ALU_XOR, ALU_SRL,
        ALU_SRA, ALU_OR, ALU_AND, ALU_PASSB,
        ALU_MUL, ALU_MULH, ALU_MULHSU, ALU_MULHU,
        ALU_SH1ADD, ALU_SH2ADD, ALU_SH3ADD,
        ALU_ANDN, ALU_ORN, ALU_XNOR, ALU_MIN, ALU_MINU, ALU_MAX, ALU_MAXU,
        ALU_ZEXTH, ALU_ROL, ALU_ROR, ALU_CLZ, ALU_CTZ, ALU_CPOP,
        ALU_SEXTB, ALU_SEXTH, ALU_ORCB, ALU_REV8,
        ALU_BCLR, ALU_BEXT, ALU_BINV, ALU_BSET,
        ALU_CZEQZ, ALU_CZNEZ);

    type fp_op_t is (
        FP_ADD, FP_SUB, FP_MUL, FP_MADD, FP_MSUB, FP_NMSUB, FP_NMADD,
        FP_DIV, FP_SQRT, FP_CVT_W, FP_CVT_WU, FP_CVT_S_W, FP_CVT_S_WU,
        FP_SGNJ, FP_SGNJN, FP_SGNJX, FP_MIN, FP_MAX, FP_EQ, FP_LT, FP_LE,
        FP_MV_X_W, FP_MV_W_X, FP_CLASS);

    type ctrl_t is record
        alu_op   : alu_op_t;
        fp_op    : fp_op_t;
        a_pc     : std_logic;
        b_imm    : std_logic;
        branch   : std_logic;
        jal      : std_logic;
        jalr     : std_logic;
        load     : std_logic;
        store    : std_logic;
        csr      : std_logic;
        ecall    : std_logic;
        ebreak   : std_logic;
        mret     : std_logic;
        illegal  : std_logic;
        int_div  : std_logic;
        fp_multi : std_logic;
        fp_misc  : std_logic;
        fp_any   : std_logic;
        use_rm   : std_logic;
        reg_we   : std_logic;
        freg_we  : std_logic;
        use_rs1  : std_logic;
        use_rs2  : std_logic;
        use_fs1  : std_logic;
        use_fs2  : std_logic;
        use_fs3  : std_logic;
    end record;

    constant CTRL_NOP : ctrl_t := (
        alu_op => ALU_ADD,
        fp_op  => FP_ADD,
        others => '0');
end package cpu_types;

--------------------------------------------------------------------------------
-- RV32C (Zca + Zcf) combinational decompressor
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decompressor is
    port(
        instr_in   : in  std_logic_vector(31 downto 0);
        instr_out  : out std_logic_vector(31 downto 0);
        raw_out    : out std_logic_vector(31 downto 0);
        compressed : out std_logic
    );
end entity decompressor;

architecture rtl of decompressor is
begin
    process(instr_in)
        variable ci     : std_logic_vector(15 downto 0);
        variable o      : std_logic_vector(31 downto 0);
        variable rd     : std_logic_vector(4 downto 0);
        variable rs2    : std_logic_vector(4 downto 0);
        variable rs1p   : std_logic_vector(4 downto 0);
        variable rs2p   : std_logic_vector(4 downto 0);
        variable f3     : std_logic_vector(2 downto 0);
        variable imm6   : std_logic_vector(5 downto 0);
        variable imm12  : std_logic_vector(11 downto 0);
        variable imm20  : std_logic_vector(19 downto 0);
        variable i4spn  : std_logic_vector(11 downto 0);
        variable ilw    : std_logic_vector(11 downto 0);
        variable ilwsp  : std_logic_vector(11 downto 0);
        variable iswsp  : std_logic_vector(11 downto 0);
        variable i16raw : std_logic_vector(9 downto 0);
        variable i16sp  : std_logic_vector(11 downto 0);
        variable jraw   : std_logic_vector(11 downto 0);
        variable j      : std_logic_vector(20 downto 0);
        variable braw   : std_logic_vector(8 downto 0);
        variable b      : std_logic_vector(12 downto 0);
        variable jrd    : std_logic_vector(4 downto 0);
        variable bf3    : std_logic_vector(2 downto 0);
    begin
        ci   := instr_in(15 downto 0);
        rd   := ci(11 downto 7);
        rs2  := ci(6 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rs2p := "01" & ci(4 downto 2);
        f3   := ci(15 downto 13);

        imm6   := ci(12) & ci(6 downto 2);
        imm12  := std_logic_vector(resize(signed(imm6), 12));
        imm20  := std_logic_vector(resize(signed(imm6), 20));
        i4spn  := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
        ilw    := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        ilwsp  := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        iswsp  := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
        i16raw := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        i16sp  := std_logic_vector(resize(signed(i16raw), 12));
        jraw   := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2)
                  & ci(11) & ci(5 downto 3) & '0';
        j      := std_logic_vector(resize(signed(jraw), 21));
        braw   := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10)
                  & ci(4 downto 3) & '0';
        b      := std_logic_vector(resize(signed(braw), 13));

        if f3 = "001" then
            jrd := "00001";
        else
            jrd := "00000";
        end if;
        if f3 = "110" then
            bf3 := "000";
        else
            bf3 := "001";
        end if;

        -- The all-zero word is the internal marker for a reserved encoding.
        o := (others => '0');

        case ci(1 downto 0) is
            when "00" =>
                case f3 is
                    when "000" =>
                        if i4spn /= x"000" then
                            o := i4spn & "00010" & "000" & rs2p & "0010011";
                        end if;
                    when "010" =>
                        o := ilw & rs1p & "010" & rs2p & "0000011";
                    when "011" =>
                        o := ilw & rs1p & "010" & rs2p & "0000111";
                    when "110" =>
                        o := ilw(11 downto 5) & rs2p & rs1p & "010"
                             & ilw(4 downto 0) & "0100011";
                    when "111" =>
                        o := ilw(11 downto 5) & rs2p & rs1p & "010"
                             & ilw(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;

            when "01" =>
                case f3 is
                    when "000" =>
                        o := imm12 & rd & "000" & rd & "0010011";
                    when "001" | "101" =>
                        o := j(20) & j(10 downto 1) & j(11) & j(19 downto 12)
                             & jrd & "1101111";
                    when "010" =>
                        o := imm12 & "00000" & "000" & rd & "0010011";
                    when "011" =>
                        if imm6 /= "000000" then
                            if rd = "00010" then
                                o := i16sp & "00010" & "000" & "00010" & "0010011";
                            else
                                o := imm20 & rd & "0110111";
                            end if;
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    o := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    o := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "10" =>
                                o := imm12 & rs1p & "111" & rs1p & "0010011";
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" =>
                                            o := "0100000" & rs2p & rs1p & "000" & rs1p & "0110011";
                                        when "01" =>
                                            o := "0000000" & rs2p & rs1p & "100" & rs1p & "0110011";
                                        when "10" =>
                                            o := "0000000" & rs2p & rs1p & "110" & rs1p & "0110011";
                                        when others =>
                                            o := "0000000" & rs2p & rs1p & "111" & rs1p & "0110011";
                                    end case;
                                end if;
                        end case;
                    when others =>
                        o := b(12) & b(10 downto 5) & "00000" & rs1p & bf3
                             & b(4 downto 1) & b(11) & "1100011";
                end case;

            when "10" =>
                case f3 is
                    when "000" =>
                        if ci(12) = '0' then
                            o := "0000000" & rs2 & rd & "001" & rd & "0010011";
                        end if;
                    when "010" =>
                        if rd /= "00000" then
                            o := ilwsp & "00010" & "010" & rd & "0000011";
                        end if;
                    when "011" =>
                        o := ilwsp & "00010" & "010" & rd & "0000111";
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then
                                    o := x"000" & rd & "000" & "00000" & "1100111";
                                end if;
                            else
                                o := "0000000" & rs2 & "00000" & "000" & rd & "0110011";
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    o := x"00100073";
                                else
                                    o := x"000" & rd & "000" & "00001" & "1100111";
                                end if;
                            else
                                o := "0000000" & rs2 & rd & "000" & rd & "0110011";
                            end if;
                        end if;
                    when "110" =>
                        o := iswsp(11 downto 5) & rs2 & "00010" & "010"
                             & iswsp(4 downto 0) & "0100011";
                    when "111" =>
                        o := iswsp(11 downto 5) & rs2 & "00010" & "010"
                             & iswsp(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        if ci(1 downto 0) = "11" then
            instr_out  <= instr_in;
            raw_out    <= instr_in;
            compressed <= '0';
        else
            instr_out  <= o;
            raw_out    <= x"0000" & ci;
            compressed <= '1';
        end if;
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Instruction decoder
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_types.all;

entity decoder is
    port(
        instr : in  std_logic_vector(31 downto 0);
        ctrl  : out ctrl_t;
        imm   : out std_logic_vector(31 downto 0)
    );
end entity decoder;

architecture rtl of decoder is
begin
    process(instr)
        variable c     : ctrl_t;
        variable f3    : std_logic_vector(2 downto 0);
        variable f7    : std_logic_vector(6 downto 0);
        variable rs2   : std_logic_vector(4 downto 0);
        variable sel   : std_logic_vector(9 downto 0);
        variable imm_i : std_logic_vector(31 downto 0);
        variable imm_s : std_logic_vector(31 downto 0);
        variable imm_b : std_logic_vector(31 downto 0);
        variable imm_u : std_logic_vector(31 downto 0);
        variable imm_j : std_logic_vector(31 downto 0);
        variable s12   : std_logic_vector(11 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
        variable im    : std_logic_vector(31 downto 0);
    begin
        c   := CTRL_NOP;
        f3  := instr(14 downto 12);
        f7  := instr(31 downto 25);
        rs2 := instr(24 downto 20);
        sel := f7 & f3;

        s12 := instr(31 downto 25) & instr(11 downto 7);
        b13 := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        j21 := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(s12), 32));
        imm_b := std_logic_vector(resize(signed(b13), 32));
        imm_u := instr(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(j21), 32));
        im    := imm_i;

        case instr(6 downto 0) is
            when "0110111" =>  -- LUI
                c.alu_op := ALU_PASSB;
                c.b_imm  := '1';
                c.reg_we := '1';
                im       := imm_u;

            when "0010111" =>  -- AUIPC
                c.a_pc   := '1';
                c.b_imm  := '1';
                c.reg_we := '1';
                im       := imm_u;

            when "1101111" =>  -- JAL
                c.jal    := '1';
                c.reg_we := '1';
                im       := imm_j;

            when "1100111" =>  -- JALR
                c.jalr    := '1';
                c.reg_we  := '1';
                c.use_rs1 := '1';
                if f3 /= "000" then
                    c.illegal := '1';
                end if;

            when "1100011" =>  -- branches
                c.branch  := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                im        := imm_b;
                if f3 = "010" or f3 = "011" then
                    c.illegal := '1';
                end if;

            when "0000011" =>  -- integer loads
                c.load    := '1';
                c.b_imm   := '1';
                c.reg_we  := '1';
                c.use_rs1 := '1';
                case f3 is
                    when "000" | "001" | "010" | "100" | "101" => null;
                    when others => c.illegal := '1';
                end case;

            when "0100011" =>  -- integer stores
                c.store   := '1';
                c.b_imm   := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                im        := imm_s;
                case f3 is
                    when "000" | "001" | "010" => null;
                    when others => c.illegal := '1';
                end case;

            when "0010011" =>  -- OP-IMM
                c.b_imm   := '1';
                c.reg_we  := '1';
                c.use_rs1 := '1';
                case f3 is
                    when "000" => c.alu_op := ALU_ADD;
                    when "010" => c.alu_op := ALU_SLT;
                    when "011" => c.alu_op := ALU_SLTU;
                    when "100" => c.alu_op := ALU_XOR;
                    when "110" => c.alu_op := ALU_OR;
                    when "111" => c.alu_op := ALU_AND;
                    when "001" =>
                        case f7 is
                            when "0000000" => c.alu_op := ALU_SLL;
                            when "0100100" => c.alu_op := ALU_BCLR;
                            when "0110100" => c.alu_op := ALU_BINV;
                            when "0010100" => c.alu_op := ALU_BSET;
                            when "0110000" =>
                                case rs2 is
                                    when "00000" => c.alu_op := ALU_CLZ;
                                    when "00001" => c.alu_op := ALU_CTZ;
                                    when "00010" => c.alu_op := ALU_CPOP;
                                    when "00100" => c.alu_op := ALU_SEXTB;
                                    when "00101" => c.alu_op := ALU_SEXTH;
                                    when others  => c.illegal := '1';
                                end case;
                            when others => c.illegal := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => c.alu_op := ALU_SRL;
                            when "0100000" => c.alu_op := ALU_SRA;
                            when "0110000" => c.alu_op := ALU_ROR;
                            when "0100100" => c.alu_op := ALU_BEXT;
                            when "0010100" =>
                                c.alu_op := ALU_ORCB;
                                if rs2 /= "00111" then
                                    c.illegal := '1';
                                end if;
                            when "0110100" =>
                                c.alu_op := ALU_REV8;
                                if rs2 /= "11000" then
                                    c.illegal := '1';
                                end if;
                            when others => c.illegal := '1';
                        end case;
                end case;

            when "0110011" =>  -- OP
                c.reg_we  := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                case sel is
                    when "0000000000" => c.alu_op := ALU_ADD;
                    when "0100000000" => c.alu_op := ALU_SUB;
                    when "0000000001" => c.alu_op := ALU_SLL;
                    when "0000000010" => c.alu_op := ALU_SLT;
                    when "0000000011" => c.alu_op := ALU_SLTU;
                    when "0000000100" => c.alu_op := ALU_XOR;
                    when "0000000101" => c.alu_op := ALU_SRL;
                    when "0100000101" => c.alu_op := ALU_SRA;
                    when "0000000110" => c.alu_op := ALU_OR;
                    when "0000000111" => c.alu_op := ALU_AND;
                    when "0000001000" => c.alu_op := ALU_MUL;
                    when "0000001001" => c.alu_op := ALU_MULH;
                    when "0000001010" => c.alu_op := ALU_MULHSU;
                    when "0000001011" => c.alu_op := ALU_MULHU;
                    when "0000001100" | "0000001101" | "0000001110" | "0000001111" =>
                        c.int_div := '1';
                    when "0010000010" => c.alu_op := ALU_SH1ADD;
                    when "0010000100" => c.alu_op := ALU_SH2ADD;
                    when "0010000110" => c.alu_op := ALU_SH3ADD;
                    when "0100000111" => c.alu_op := ALU_ANDN;
                    when "0100000110" => c.alu_op := ALU_ORN;
                    when "0100000100" => c.alu_op := ALU_XNOR;
                    when "0000101100" => c.alu_op := ALU_MIN;
                    when "0000101101" => c.alu_op := ALU_MINU;
                    when "0000101110" => c.alu_op := ALU_MAX;
                    when "0000101111" => c.alu_op := ALU_MAXU;
                    when "0000100100" =>
                        c.alu_op := ALU_ZEXTH;
                        if rs2 /= "00000" then
                            c.illegal := '1';
                        end if;
                    when "0110000001" => c.alu_op := ALU_ROL;
                    when "0110000101" => c.alu_op := ALU_ROR;
                    when "0100100001" => c.alu_op := ALU_BCLR;
                    when "0100100101" => c.alu_op := ALU_BEXT;
                    when "0110100001" => c.alu_op := ALU_BINV;
                    when "0010100001" => c.alu_op := ALU_BSET;
                    when "0000111101" => c.alu_op := ALU_CZEQZ;
                    when "0000111111" => c.alu_op := ALU_CZNEZ;
                    when others       => c.illegal := '1';
                end case;

            when "0001111" =>  -- FENCE executes as a NOP
                if f3 /= "000" then
                    c.illegal := '1';
                end if;

            when "1110011" =>  -- SYSTEM
                case f3 is
                    when "000" =>
                        if instr = x"00000073" then
                            c.ecall := '1';
                        elsif instr = x"00100073" then
                            c.ebreak := '1';
                        elsif instr = x"30200073" then
                            c.mret := '1';
                        elsif instr = x"10500073" then
                            null;  -- WFI is legal in M-mode; it acts as a NOP
                        else
                            c.illegal := '1';
                        end if;
                    when "100" =>
                        c.illegal := '1';
                    when others =>
                        c.csr     := '1';
                        c.reg_we  := '1';
                        c.use_rs1 := not f3(2);
                end case;

            when "0000111" =>  -- FLW
                c.load    := '1';
                c.b_imm   := '1';
                c.freg_we := '1';
                c.use_rs1 := '1';
                c.fp_any  := '1';
                if f3 /= "010" then
                    c.illegal := '1';
                end if;

            when "0100111" =>  -- FSW
                c.store   := '1';
                c.b_imm   := '1';
                c.use_rs1 := '1';
                c.use_fs2 := '1';
                c.fp_any  := '1';
                im        := imm_s;
                if f3 /= "010" then
                    c.illegal := '1';
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>  -- FMA family
                c.fp_any   := '1';
                c.fp_multi := '1';
                c.use_rm   := '1';
                c.freg_we  := '1';
                c.use_fs1  := '1';
                c.use_fs2  := '1';
                c.use_fs3  := '1';
                case instr(3 downto 2) is
                    when "00"   => c.fp_op := FP_MADD;
                    when "01"   => c.fp_op := FP_MSUB;
                    when "10"   => c.fp_op := FP_NMSUB;
                    when others => c.fp_op := FP_NMADD;
                end case;
                if instr(26 downto 25) /= "00" then
                    c.illegal := '1';
                end if;

            when "1010011" =>  -- OP-FP
                c.fp_any := '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        c.fp_multi := '1';
                        c.use_rm   := '1';
                        c.freg_we  := '1';
                        c.use_fs1  := '1';
                        c.use_fs2  := '1';
                        case f7(3 downto 2) is
                            when "00"   => c.fp_op := FP_ADD;
                            when "01"   => c.fp_op := FP_SUB;
                            when "10"   => c.fp_op := FP_MUL;
                            when others => c.fp_op := FP_DIV;
                        end case;
                    when "0101100" =>
                        c.fp_multi := '1';
                        c.use_rm   := '1';
                        c.freg_we  := '1';
                        c.use_fs1  := '1';
                        c.fp_op    := FP_SQRT;
                        if rs2 /= "00000" then
                            c.illegal := '1';
                        end if;
                    when "0010000" =>
                        c.fp_misc := '1';
                        c.freg_we := '1';
                        c.use_fs1 := '1';
                        c.use_fs2 := '1';
                        case f3 is
                            when "000"  => c.fp_op := FP_SGNJ;
                            when "001"  => c.fp_op := FP_SGNJN;
                            when "010"  => c.fp_op := FP_SGNJX;
                            when others => c.illegal := '1';
                        end case;
                    when "0010100" =>
                        c.fp_misc := '1';
                        c.freg_we := '1';
                        c.use_fs1 := '1';
                        c.use_fs2 := '1';
                        case f3 is
                            when "000"  => c.fp_op := FP_MIN;
                            when "001"  => c.fp_op := FP_MAX;
                            when others => c.illegal := '1';
                        end case;
                    when "1010000" =>
                        c.fp_misc := '1';
                        c.reg_we  := '1';
                        c.use_fs1 := '1';
                        c.use_fs2 := '1';
                        case f3 is
                            when "010"  => c.fp_op := FP_EQ;
                            when "001"  => c.fp_op := FP_LT;
                            when "000"  => c.fp_op := FP_LE;
                            when others => c.illegal := '1';
                        end case;
                    when "1100000" =>
                        c.fp_multi := '1';
                        c.use_rm   := '1';
                        c.reg_we   := '1';
                        c.use_fs1  := '1';
                        case rs2 is
                            when "00000" => c.fp_op := FP_CVT_W;
                            when "00001" => c.fp_op := FP_CVT_WU;
                            when others  => c.illegal := '1';
                        end case;
                    when "1101000" =>
                        c.fp_multi := '1';
                        c.use_rm   := '1';
                        c.freg_we  := '1';
                        c.use_rs1  := '1';
                        case rs2 is
                            when "00000" => c.fp_op := FP_CVT_S_W;
                            when "00001" => c.fp_op := FP_CVT_S_WU;
                            when others  => c.illegal := '1';
                        end case;
                    when "1110000" =>
                        c.fp_misc := '1';
                        c.reg_we  := '1';
                        c.use_fs1 := '1';
                        case f3 is
                            when "000"  => c.fp_op := FP_MV_X_W;
                            when "001"  => c.fp_op := FP_CLASS;
                            when others => c.illegal := '1';
                        end case;
                        if rs2 /= "00000" then
                            c.illegal := '1';
                        end if;
                    when "1111000" =>
                        c.fp_misc := '1';
                        c.freg_we := '1';
                        c.use_rs1 := '1';
                        c.fp_op   := FP_MV_W_X;
                        if rs2 /= "00000" or f3 /= "000" then
                            c.illegal := '1';
                        end if;
                    when others =>
                        c.illegal := '1';
                end case;

            when others =>
                c.illegal := '1';
        end case;

        if c.illegal = '1' then
            c         := CTRL_NOP;
            c.illegal := '1';
        end if;

        -- x0 is never written, so forwarding does not need a special case.
        if instr(11 downto 7) = "00000" then
            c.reg_we := '0';
        end if;

        ctrl <= c;
        imm  <= im;
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Integer register file, 2 read ports, WB->ID bypass
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_regfile is
    port(
        clk : in  std_logic;
        rst : in  std_logic;
        we  : in  std_logic;
        wa  : in  std_logic_vector(4 downto 0);
        wd  : in  std_logic_vector(31 downto 0);
        ra1 : in  std_logic_vector(4 downto 0);
        ra2 : in  std_logic_vector(4 downto 0);
        rd1 : out std_logic_vector(31 downto 0);
        rd2 : out std_logic_vector(31 downto 0)
    );
end entity int_regfile;

architecture rtl of int_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
begin
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and wa /= "00000" then
                regs(to_integer(unsigned(wa))) <= wd;
            end if;
        end if;
    end process;

    rd1 <= (others => '0') when ra1 = "00000" else
           wd when we = '1' and wa = ra1 else
           regs(to_integer(unsigned(ra1)));
    rd2 <= (others => '0') when ra2 = "00000" else
           wd when we = '1' and wa = ra2 else
           regs(to_integer(unsigned(ra2)));
end architecture rtl;

--------------------------------------------------------------------------------
-- Floating-point register file, 3 read ports, f0 is an ordinary register
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_regfile is
    port(
        clk : in  std_logic;
        rst : in  std_logic;
        we  : in  std_logic;
        wa  : in  std_logic_vector(4 downto 0);
        wd  : in  std_logic_vector(31 downto 0);
        ra1 : in  std_logic_vector(4 downto 0);
        ra2 : in  std_logic_vector(4 downto 0);
        ra3 : in  std_logic_vector(4 downto 0);
        rd1 : out std_logic_vector(31 downto 0);
        rd2 : out std_logic_vector(31 downto 0);
        rd3 : out std_logic_vector(31 downto 0)
    );
end entity fp_regfile;

architecture rtl of fp_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal fregs : reg_array_t := (others => (others => '0'));
begin
    process(clk, rst)
    begin
        if rst = '1' then
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' then
                fregs(to_integer(unsigned(wa))) <= wd;
            end if;
        end if;
    end process;

    rd1 <= wd when we = '1' and wa = ra1 else fregs(to_integer(unsigned(ra1)));
    rd2 <= wd when we = '1' and wa = ra2 else fregs(to_integer(unsigned(ra2)));
    rd3 <= wd when we = '1' and wa = ra3 else fregs(to_integer(unsigned(ra3)));
end architecture rtl;

--------------------------------------------------------------------------------
-- Integer ALU: RV32I + MUL* + Zba + Zbb + Zbs + Zicond
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_types.all;

entity alu is
    port(
        op : in  alu_op_t;
        a  : in  std_logic_vector(31 downto 0);
        b  : in  std_logic_vector(31 downto 0);
        y  : out std_logic_vector(31 downto 0)
    );
end entity alu;

architecture rtl of alu is
begin
    process(op, a, b)
        variable ua, ub : unsigned(31 downto 0);
        variable sa, sb : signed(31 downto 0);
        variable ma, mb : signed(32 downto 0);
        variable prod   : signed(65 downto 0);
        variable sh     : natural range 0 to 31;
        variable mask   : unsigned(31 downto 0);
        variable r      : unsigned(31 downto 0);
        variable cnt    : natural range 0 to 32;
    begin
        ua   := unsigned(a);
        ub   := unsigned(b);
        sa   := signed(a);
        sb   := signed(b);
        sh   := to_integer(ub(4 downto 0));
        mask := shift_left(to_unsigned(1, 32), sh);
        r    := (others => '0');
        cnt  := 0;

        if op = ALU_MULHU then
            ma := signed(resize(ua, 33));
        else
            ma := resize(sa, 33);
        end if;
        if op = ALU_MULHU or op = ALU_MULHSU then
            mb := signed(resize(ub, 33));
        else
            mb := resize(sb, 33);
        end if;
        prod := ma * mb;

        case op is
            when ALU_ADD   => r := ua + ub;
            when ALU_SUB   => r := ua - ub;
            when ALU_SLL   => r := shift_left(ua, sh);
            when ALU_SLT   =>
                if sa < sb then
                    r := to_unsigned(1, 32);
                end if;
            when ALU_SLTU  =>
                if ua < ub then
                    r := to_unsigned(1, 32);
                end if;
            when ALU_XOR   => r := ua xor ub;
            when ALU_SRL   => r := shift_right(ua, sh);
            when ALU_SRA   => r := unsigned(shift_right(sa, sh));
            when ALU_OR    => r := ua or ub;
            when ALU_AND   => r := ua and ub;
            when ALU_PASSB => r := ub;
            when ALU_MUL   => r := unsigned(prod(31 downto 0));
            when ALU_MULH | ALU_MULHSU | ALU_MULHU =>
                r := unsigned(prod(63 downto 32));
            when ALU_SH1ADD => r := shift_left(ua, 1) + ub;
            when ALU_SH2ADD => r := shift_left(ua, 2) + ub;
            when ALU_SH3ADD => r := shift_left(ua, 3) + ub;
            when ALU_ANDN  => r := ua and (not ub);
            when ALU_ORN   => r := ua or (not ub);
            when ALU_XNOR  => r := not (ua xor ub);
            when ALU_MIN   =>
                if sa < sb then
                    r := ua;
                else
                    r := ub;
                end if;
            when ALU_MINU  =>
                if ua < ub then
                    r := ua;
                else
                    r := ub;
                end if;
            when ALU_MAX   =>
                if sa < sb then
                    r := ub;
                else
                    r := ua;
                end if;
            when ALU_MAXU  =>
                if ua < ub then
                    r := ub;
                else
                    r := ua;
                end if;
            when ALU_ZEXTH => r := resize(ua(15 downto 0), 32);
            when ALU_ROL   => r := rotate_left(ua, sh);
            when ALU_ROR   => r := rotate_right(ua, sh);
            when ALU_CLZ   =>
                cnt := 32;
                for i in 0 to 31 loop
                    if ua(i) = '1' then
                        cnt := 31 - i;
                    end if;
                end loop;
                r := to_unsigned(cnt, 32);
            when ALU_CTZ   =>
                cnt := 32;
                for i in 31 downto 0 loop
                    if ua(i) = '1' then
                        cnt := i;
                    end if;
                end loop;
                r := to_unsigned(cnt, 32);
            when ALU_CPOP  =>
                for i in 0 to 31 loop
                    if ua(i) = '1' then
                        cnt := cnt + 1;
                    end if;
                end loop;
                r := to_unsigned(cnt, 32);
            when ALU_SEXTB => r := unsigned(resize(sa(7 downto 0), 32));
            when ALU_SEXTH => r := unsigned(resize(sa(15 downto 0), 32));
            when ALU_ORCB  =>
                for i in 0 to 3 loop
                    if ua(8 * i + 7 downto 8 * i) /= 0 then
                        r(8 * i + 7 downto 8 * i) := (others => '1');
                    end if;
                end loop;
            when ALU_REV8  =>
                r := ua(7 downto 0) & ua(15 downto 8) & ua(23 downto 16) & ua(31 downto 24);
            when ALU_BCLR  => r := ua and (not mask);
            when ALU_BEXT  =>
                if (ua and mask) /= 0 then
                    r := to_unsigned(1, 32);
                end if;
            when ALU_BINV  => r := ua xor mask;
            when ALU_BSET  => r := ua or mask;
            when ALU_CZEQZ =>
                if ub /= 0 then
                    r := ua;
                end if;
            when ALU_CZNEZ =>
                if ub = 0 then
                    r := ua;
                end if;
        end case;

        y <= std_logic_vector(r);
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Iterative radix-2 restoring integer divider
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk       : in  std_logic;
        rst       : in  std_logic;
        start     : in  std_logic;
        is_signed : in  std_logic;
        want_rem  : in  std_logic;
        a         : in  std_logic_vector(31 downto 0);
        b         : in  std_logic_vector(31 downto 0);
        busy      : out std_logic;
        done      : out std_logic;
        result    : out std_logic_vector(31 downto 0)
    );
end entity int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state : state_t := S_IDLE;
    signal quo   : unsigned(31 downto 0) := (others => '0');
    signal rmd   : unsigned(31 downto 0) := (others => '0');
    signal dvs   : unsigned(31 downto 0) := (others => '0');
    signal neg_q : std_logic := '0';
    signal neg_r : std_logic := '0';
    signal sel_r : std_logic := '0';
    signal count : unsigned(4 downto 0) := (others => '0');
begin
    process(clk, rst)
        variable t : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state <= S_IDLE;
            quo   <= (others => '0');
            rmd   <= (others => '0');
            dvs   <= (others => '0');
            neg_q <= '0';
            neg_r <= '0';
            sel_r <= '0';
            count <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        sel_r <= want_rem;
                        if unsigned(b) = 0 then
                            quo   <= (others => '1');
                            rmd   <= unsigned(a);
                            neg_q <= '0';
                            neg_r <= '0';
                            state <= S_DONE;
                        else
                            rmd   <= (others => '0');
                            count <= (others => '1');
                            neg_q <= is_signed and (a(31) xor b(31));
                            neg_r <= is_signed and a(31);
                            if is_signed = '1' and a(31) = '1' then
                                quo <= unsigned(-signed(a));
                            else
                                quo <= unsigned(a);
                            end if;
                            if is_signed = '1' and b(31) = '1' then
                                dvs <= unsigned(-signed(b));
                            else
                                dvs <= unsigned(b);
                            end if;
                            state <= S_RUN;
                        end if;
                    end if;
                when S_RUN =>
                    t := rmd & quo(31);
                    if t >= resize(dvs, 33) then
                        t   := t - resize(dvs, 33);
                        quo <= quo(30 downto 0) & '1';
                    else
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    rmd   <= t(31 downto 0);
                    count <= count - 1;
                    if count = 0 then
                        state <= S_DONE;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    busy <= '1' when state = S_RUN else '0';
    done <= '1' when state = S_DONE else '0';

    process(quo, rmd, neg_q, neg_r, sel_r)
        variable v : unsigned(31 downto 0);
        variable n : std_logic;
    begin
        if sel_r = '1' then
            v := rmd;
            n := neg_r;
        else
            v := quo;
            n := neg_q;
        end if;
        if n = '1' then
            v := unsigned(-signed(v));
        end if;
        result <= std_logic_vector(v);
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Single-cycle FP operations: sign injection, min/max, compare, move, classify
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_types.all;

entity fp_misc_unit is
    port(
        op     : in  fp_op_t;
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end entity fp_misc_unit;

architecture rtl of fp_misc_unit is
begin
    process(op, a, b)
        variable nan_a, nan_b   : boolean;
        variable snan_a, snan_b : boolean;
        variable both_zero      : boolean;
        variable less           : boolean;
        variable ez, em, fz     : boolean;
        variable r              : std_logic_vector(31 downto 0);
        variable f              : std_logic_vector(4 downto 0);
        variable k              : natural range 0 to 9;
    begin
        r := (others => '0');
        f := (others => '0');
        k := 0;

        nan_a     := a(30 downto 23) = "11111111" and unsigned(a(22 downto 0)) /= 0;
        nan_b     := b(30 downto 23) = "11111111" and unsigned(b(22 downto 0)) /= 0;
        snan_a    := nan_a and a(22) = '0';
        snan_b    := nan_b and b(22) = '0';
        both_zero := unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0;
        ez        := unsigned(a(30 downto 23)) = 0;
        em        := a(30 downto 23) = "11111111";
        fz        := unsigned(a(22 downto 0)) = 0;

        -- Ordering in which -0.0 sorts below +0.0.
        if a(31) /= b(31) then
            less := a(31) = '1';
        elsif a(31) = '0' then
            less := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            less := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;

        case op is
            when FP_SGNJ  => r := b(31) & a(30 downto 0);
            when FP_SGNJN => r := (not b(31)) & a(30 downto 0);
            when FP_SGNJX => r := (a(31) xor b(31)) & a(30 downto 0);
            when FP_MIN | FP_MAX =>
                if snan_a or snan_b then
                    f(4) := '1';
                end if;
                if nan_a and nan_b then
                    r := x"7FC00000";
                elsif nan_a then
                    r := b;
                elsif nan_b then
                    r := a;
                elsif less = (op = FP_MIN) then
                    r := a;
                else
                    r := b;
                end if;
            when FP_EQ =>
                if snan_a or snan_b then
                    f(4) := '1';
                end if;
                if not nan_a and not nan_b and (a = b or both_zero) then
                    r(0) := '1';
                end if;
            when FP_LT =>
                if nan_a or nan_b then
                    f(4) := '1';
                elsif less and not both_zero then
                    r(0) := '1';
                end if;
            when FP_LE =>
                if nan_a or nan_b then
                    f(4) := '1';
                elsif less or a = b or both_zero then
                    r(0) := '1';
                end if;
            when FP_MV_X_W | FP_MV_W_X =>
                r := a;
            when FP_CLASS =>
                if em and not fz then
                    if a(22) = '1' then
                        k := 9;
                    else
                        k := 8;
                    end if;
                elsif em then
                    if a(31) = '1' then
                        k := 0;
                    else
                        k := 7;
                    end if;
                elsif ez and fz then
                    if a(31) = '1' then
                        k := 3;
                    else
                        k := 4;
                    end if;
                elsif ez then
                    if a(31) = '1' then
                        k := 2;
                    else
                        k := 5;
                    end if;
                else
                    if a(31) = '1' then
                        k := 1;
                    else
                        k := 6;
                    end if;
                end if;
                r(k) := '1';
            when others =>
                null;
        end case;

        result <= r;
        flags  <= f;
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Multicycle FPU: add/sub/mul/FMA/div/sqrt/conversions with one exact rounding
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_types.all;

entity fpu is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  fp_op_t;
        rm     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        busy   : out std_logic;
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end entity fpu;

architecture rtl of fpu is
    constant QNAN   : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FP_ONE : std_logic_vector(31 downto 0) := x"3F800000";
    constant ZERO31 : std_logic_vector(30 downto 0) := (others => '0');
    constant INF31  : std_logic_vector(30 downto 0) := "1111111100000000000000000000000";
    constant MAX31  : std_logic_vector(30 downto 0) := "1111111011111111111111111111111";

    type state_t is (S_IDLE, S_UNPACK, S_SPECIAL, S_ALIGN, S_ADD, S_NORM,
                     S_DENORM, S_ROUND, S_DIV, S_SQRT, S_ITER_END,
                     S_CVT_ROUND, S_DONE);

    type fp_num_t is record
        sign    : std_logic;
        ex      : signed(11 downto 0);
        sig     : unsigned(23 downto 0);
        is_zero : boolean;
        is_inf  : boolean;
        is_nan  : boolean;
        is_snan : boolean;
    end record;

    constant NUM_ZERO : fp_num_t := (
        sign    => '0',
        ex      => (others => '0'),
        sig     => (others => '0'),
        is_zero => true,
        is_inf  => false,
        is_nan  => false,
        is_snan => false);

    function lzc(v : unsigned) return natural is
        variable n : natural range 0 to 64;
    begin
        n := v'length;
        for i in v'low to v'high loop
            if v(i) = '1' then
                n := v'high - i;
            end if;
        end loop;
        return n;
    end function;

    function unpack(v : std_logic_vector(31 downto 0)) return fp_num_t is
        variable r    : fp_num_t;
        variable raw  : unsigned(23 downto 0);
        variable n    : natural range 0 to 64;
        variable e8   : unsigned(7 downto 0);
        variable frac : unsigned(22 downto 0);
    begin
        r      := NUM_ZERO;
        e8     := unsigned(v(30 downto 23));
        frac   := unsigned(v(22 downto 0));
        r.sign := v(31);
        r.is_zero := e8 = 0 and frac = 0;
        r.is_inf  := e8 = 255 and frac = 0;
        r.is_nan  := e8 = 255 and frac /= 0;
        r.is_snan := e8 = 255 and frac /= 0 and frac(22) = '0';
        if e8 = 0 then
            raw := '0' & frac;
            n   := lzc(raw);
            if frac = 0 then
                -- Far below any nonzero operand, so zero is always the
                -- smaller addend during alignment.
                r.ex  := to_signed(-400, 12);
                r.sig := (others => '0');
            else
                r.ex  := to_signed(-126 - n, 12);
                r.sig := shift_left(raw, n);
            end if;
        else
            r.ex  := signed(resize(e8, 12)) - 127;
            r.sig := '1' & frac;
        end if;
        return r;
    end function;

    -- Right shift that ORs every lost bit into the LSB.
    function shift_jam(v : unsigned(51 downto 0); dist : natural)
        return unsigned is
        variable r    : unsigned(51 downto 0);
        variable n    : unsigned(5 downto 0);
        variable lost : std_logic;
    begin
        r := v;
        if dist > 63 then
            n := (others => '1');
        else
            n := to_unsigned(dist, 6);
        end if;
        for i in 0 to 5 loop
            if n(i) = '1' then
                lost := '0';
                for k in 0 to 51 loop
                    if k < 2 ** i then
                        lost := lost or r(k);
                    end if;
                end loop;
                r    := shift_right(r, 2 ** i);
                r(0) := r(0) or lost;
            end if;
        end loop;
        return r;
    end function;

    function round_up(mode  : std_logic_vector(2 downto 0);
                      sign  : std_logic;
                      lsb   : std_logic;
                      g     : std_logic;
                      s     : std_logic) return std_logic is
    begin
        case mode is
            when "000"  => return g and (s or lsb);
            when "010"  => return sign and (g or s);
            when "011"  => return (not sign) and (g or s);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    function flip(v : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r     := v;
        r(31) := not v(31);
        return r;
    end function;

    signal state      : state_t := S_IDLE;
    signal op_r       : fp_op_t := FP_ADD;
    signal rm_r       : std_logic_vector(2 downto 0) := (others => '0');
    signal ra, rb, rc : std_logic_vector(31 downto 0) := (others => '0');
    signal ua, ub, uc : fp_num_t := NUM_ZERO;
    signal prod       : unsigned(47 downto 0) := (others => '0');
    signal pe         : signed(11 downto 0) := (others => '0');
    signal psign      : std_logic := '0';
    signal big, small : unsigned(51 downto 0) := (others => '0');
    signal big_sign   : std_logic := '0';
    signal small_sign : std_logic := '0';
    signal e_r        : signed(11 downto 0) := (others => '0');
    signal sum        : unsigned(51 downto 0) := (others => '0');
    signal sign_r     : std_logic := '0';
    signal subnormal  : std_logic := '0';
    signal not_tiny   : std_logic := '0';
    signal iter_rem   : unsigned(29 downto 0) := (others => '0');
    signal iter_q     : unsigned(26 downto 0) := (others => '0');
    signal iter_rad   : unsigned(51 downto 0) := (others => '0');
    signal count      : unsigned(4 downto 0) := (others => '0');
    signal cvt_v      : unsigned(63 downto 0) := (others => '0');
    signal res_r      : std_logic_vector(31 downto 0) := (others => '0');
    signal flags_r    : std_logic_vector(4 downto 0) := (others => '0');
begin
    busy   <= '0' when state = S_IDLE or state = S_DONE else '1';
    done   <= '1' when state = S_DONE else '0';
    result <= res_r;
    flags  <= flags_r;

    process(clk, rst)
        variable ps      : std_logic;
        variable px, cx  : unsigned(51 downto 0);
        variable d       : signed(11 downto 0);
        variable n       : natural range 0 to 64;
        variable t       : unsigned(29 downto 0);
        variable trial   : unsigned(29 downto 0);
        variable sticky  : std_logic;
        variable g, s    : std_logic;
        variable up      : std_logic;
        variable biased  : signed(11 downto 0);
        variable packed  : unsigned(31 downto 0);
        variable to_inf  : boolean;
        variable mag     : unsigned(32 downto 0);
        variable mag32   : unsigned(31 downto 0);
        variable invalid : boolean;
        variable sh64    : unsigned(63 downto 0);
        variable sat     : std_logic_vector(31 downto 0);
    begin
        if rst = '1' then
            state      <= S_IDLE;
            op_r       <= FP_ADD;
            rm_r       <= (others => '0');
            ra         <= (others => '0');
            rb         <= (others => '0');
            rc         <= (others => '0');
            ua         <= NUM_ZERO;
            ub         <= NUM_ZERO;
            uc         <= NUM_ZERO;
            prod       <= (others => '0');
            pe         <= (others => '0');
            psign      <= '0';
            big        <= (others => '0');
            small      <= (others => '0');
            big_sign   <= '0';
            small_sign <= '0';
            e_r        <= (others => '0');
            sum        <= (others => '0');
            sign_r     <= '0';
            subnormal  <= '0';
            not_tiny   <= '0';
            iter_rem   <= (others => '0');
            iter_q     <= (others => '0');
            iter_rad   <= (others => '0');
            count      <= (others => '0');
            cvt_v      <= (others => '0');
            res_r      <= (others => '0');
            flags_r    <= (others => '0');
        elsif rising_edge(clk) then
            -- Saturation value for float-to-integer conversions.
            if op_r = FP_CVT_W then
                if ua.sign = '1' and not ua.is_nan then
                    sat := x"80000000";
                else
                    sat := x"7FFFFFFF";
                end if;
            else
                if ua.sign = '1' and not ua.is_nan then
                    sat := x"00000000";
                else
                    sat := x"FFFFFFFF";
                end if;
            end if;

            case state is
                when S_IDLE =>
                    if start = '1' then
                        op_r    <= op;
                        rm_r    <= rm;
                        flags_r <= (others => '0');
                        ra      <= a;
                        rb      <= b;
                        rc      <= c;
                        -- Add, subtract and multiply are mapped onto the FMA.
                        case op is
                            when FP_ADD =>
                                rb <= FP_ONE;
                                rc <= b;
                            when FP_SUB =>
                                rb <= FP_ONE;
                                rc <= flip(b);
                            when FP_MUL =>
                                rc <= (a(31) xor b(31)) & ZERO31;
                            when FP_MSUB =>
                                rc <= flip(c);
                            when FP_NMSUB =>
                                ra <= flip(a);
                            when FP_NMADD =>
                                ra <= flip(a);
                                rc <= flip(c);
                            when others =>
                                null;
                        end case;
                        state <= S_UNPACK;
                    end if;

                when S_UNPACK =>
                    ua    <= unpack(ra);
                    ub    <= unpack(rb);
                    uc    <= unpack(rc);
                    state <= S_SPECIAL;

                when S_SPECIAL =>
                    ps := ua.sign xor ub.sign;
                    case op_r is
                        when FP_DIV =>
                            state <= S_DONE;
                            if ua.is_nan or ub.is_nan then
                                res_r <= QNAN;
                                if ua.is_snan or ub.is_snan then
                                    flags_r(4) <= '1';
                                end if;
                            elsif (ua.is_inf and ub.is_inf) or (ua.is_zero and ub.is_zero) then
                                res_r      <= QNAN;
                                flags_r(4) <= '1';
                            elsif ua.is_inf then
                                res_r <= ps & INF31;
                            elsif ub.is_zero then
                                res_r      <= ps & INF31;
                                flags_r(3) <= '1';
                            elsif ua.is_zero or ub.is_inf then
                                res_r <= ps & ZERO31;
                            else
                                sign_r   <= ps;
                                e_r      <= ua.ex - ub.ex - 2;
                                iter_rem <= resize(ua.sig, 30);
                                iter_q   <= (others => '0');
                                count    <= to_unsigned(26, 5);
                                state    <= S_DIV;
                            end if;

                        when FP_SQRT =>
                            state <= S_DONE;
                            if ua.is_nan then
                                res_r <= QNAN;
                                if ua.is_snan then
                                    flags_r(4) <= '1';
                                end if;
                            elsif ua.is_zero then
                                res_r <= ua.sign & ZERO31;
                            elsif ua.sign = '1' then
                                res_r      <= QNAN;
                                flags_r(4) <= '1';
                            elsif ua.is_inf then
                                res_r <= '0' & INF31;
                            else
                                sign_r   <= '0';
                                e_r      <= shift_right(ua.ex, 1) - 2;
                                iter_rem <= (others => '0');
                                iter_q   <= (others => '0');
                                iter_rad <= (others => '0');
                                if ua.ex(0) = '1' then
                                    iter_rad(51 downto 28) <= ua.sig;
                                else
                                    iter_rad(50 downto 27) <= ua.sig;
                                end if;
                                count <= to_unsigned(25, 5);
                                state <= S_SQRT;
                            end if;

                        when FP_CVT_S_W | FP_CVT_S_WU =>
                            mag32 := unsigned(ra);
                            if op_r = FP_CVT_S_W and ra(31) = '1' then
                                mag32  := unsigned(-signed(ra));
                                sign_r <= '1';
                            else
                                sign_r <= '0';
                            end if;
                            sum               <= (others => '0');
                            sum(51 downto 20) <= mag32;
                            e_r               <= to_signed(29, 12);
                            state             <= S_NORM;

                        when FP_CVT_W | FP_CVT_WU =>
                            if ua.is_nan or ua.is_inf or ua.ex > 31 then
                                res_r      <= sat;
                                flags_r(4) <= '1';
                                state      <= S_DONE;
                            else
                                sh64               := (others => '0');
                                sh64(63 downto 40) := ua.sig;
                                d := to_signed(31, 12) - ua.ex;
                                if d > 40 then
                                    n := 40;
                                else
                                    n := to_integer(unsigned(d(5 downto 0)));
                                end if;
                                cvt_v <= shift_right(sh64, n);
                                state <= S_CVT_ROUND;
                            end if;

                        when others =>  -- FMA family
                            state <= S_DONE;
                            if (ua.is_inf and ub.is_zero) or (ua.is_zero and ub.is_inf) then
                                res_r      <= QNAN;
                                flags_r(4) <= '1';
                            elsif ua.is_nan or ub.is_nan or uc.is_nan then
                                res_r <= QNAN;
                                if ua.is_snan or ub.is_snan or uc.is_snan then
                                    flags_r(4) <= '1';
                                end if;
                            elsif ua.is_inf or ub.is_inf then
                                if uc.is_inf and uc.sign /= ps then
                                    res_r      <= QNAN;
                                    flags_r(4) <= '1';
                                else
                                    res_r <= ps & INF31;
                                end if;
                            elsif uc.is_inf then
                                res_r <= uc.sign & INF31;
                            else
                                psign <= ps;
                                prod  <= ua.sig * ub.sig;
                                pe    <= ua.ex + ub.ex;
                                state <= S_ALIGN;
                            end if;
                    end case;

                when S_ALIGN =>
                    -- Bit 49 has weight 2**exponent for both operands.
                    px               := (others => '0');
                    px(50 downto 3)  := prod;
                    cx               := (others => '0');
                    cx(49 downto 26) := uc.sig;
                    if pe >= uc.ex then
                        d          := pe - uc.ex;
                        big        <= px;
                        big_sign   <= psign;
                        small      <= shift_jam(cx, to_integer(unsigned(d)));
                        small_sign <= uc.sign;
                        e_r        <= pe;
                    else
                        d          := uc.ex - pe;
                        big        <= cx;
                        big_sign   <= uc.sign;
                        small      <= shift_jam(px, to_integer(unsigned(d)));
                        small_sign <= psign;
                        e_r        <= uc.ex;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if big_sign = small_sign then
                        sum    <= big + small;
                        sign_r <= big_sign;
                    elsif big > small then
                        sum    <= big - small;
                        sign_r <= big_sign;
                    elsif big < small then
                        sum    <= small - big;
                        sign_r <= small_sign;
                    else
                        sum <= (others => '0');
                        if rm_r = "010" then
                            sign_r <= '1';
                        else
                            sign_r <= '0';
                        end if;
                    end if;
                    state <= S_NORM;

                when S_NORM =>
                    if sum = 0 then
                        res_r <= sign_r & ZERO31;
                        state <= S_DONE;
                    else
                        n     := lzc(sum);
                        sum   <= shift_left(sum, n);
                        e_r   <= e_r + 2 - n;
                        state <= S_DENORM;
                    end if;

                when S_DENORM =>
                    subnormal <= '0';
                    not_tiny  <= '0';
                    if e_r < -126 then
                        subnormal <= '1';
                        d   := to_signed(-126, 12) - e_r;
                        sum <= shift_jam(sum, to_integer(unsigned(d)));
                        -- Tininess is detected after rounding.
                        if sum(26 downto 0) /= 0 then
                            s := '1';
                        else
                            s := '0';
                        end if;
                        if e_r = -127 and sum(51 downto 28) = x"FFFFFF" then
                            not_tiny <= round_up(rm_r, sign_r, '1', sum(27), s);
                        end if;
                    end if;
                    state <= S_ROUND;

                when S_ROUND =>
                    g := sum(27);
                    if sum(26 downto 0) /= 0 then
                        s := '1';
                    else
                        s := '0';
                    end if;
                    up := round_up(rm_r, sign_r, sum(28), g, s);
                    if subnormal = '1' then
                        biased := (others => '0');
                    else
                        biased := e_r + 127;
                    end if;
                    packed := unsigned(biased(8 downto 0)) & sum(50 downto 28);
                    if up = '1' then
                        packed := packed + 1;
                    end if;
                    if packed(31 downto 23) >= 255 then
                        case rm_r is
                            when "001"  => to_inf := false;
                            when "010"  => to_inf := sign_r = '1';
                            when "011"  => to_inf := sign_r = '0';
                            when others => to_inf := true;
                        end case;
                        if to_inf then
                            res_r <= sign_r & INF31;
                        else
                            res_r <= sign_r & MAX31;
                        end if;
                        flags_r <= "00101";
                    else
                        res_r      <= sign_r & std_logic_vector(packed(30 downto 0));
                        flags_r(0) <= g or s;
                        flags_r(1) <= (g or s) and subnormal and (not not_tiny);
                    end if;
                    state <= S_DONE;

                when S_DIV =>
                    t := iter_rem;
                    if t >= resize(ub.sig, 30) then
                        t      := t - resize(ub.sig, 30);
                        iter_q <= iter_q(25 downto 0) & '1';
                    else
                        iter_q <= iter_q(25 downto 0) & '0';
                    end if;
                    iter_rem <= shift_left(t, 1);
                    count    <= count - 1;
                    if count = 0 then
                        state <= S_ITER_END;
                    end if;

                when S_SQRT =>
                    t     := iter_rem(27 downto 0) & iter_rad(51 downto 50);
                    trial := '0' & iter_q & "01";
                    if t >= trial then
                        t      := t - trial;
                        iter_q <= iter_q(25 downto 0) & '1';
                    else
                        iter_q <= iter_q(25 downto 0) & '0';
                    end if;
                    iter_rem <= t;
                    iter_rad <= shift_left(iter_rad, 2);
                    count    <= count - 1;
                    if count = 0 then
                        state <= S_ITER_END;
                    end if;

                when S_ITER_END =>
                    if iter_rem /= 0 then
                        sticky := '1';
                    else
                        sticky := '0';
                    end if;
                    sum <= (others => '0');
                    if op_r = FP_DIV then
                        sum(51 downto 25) <= iter_q;
                    else
                        sum(51 downto 26) <= iter_q(25 downto 0);
                    end if;
                    sum(0) <= sticky;
                    state  <= S_NORM;

                when S_CVT_ROUND =>
                    g := cvt_v(31);
                    if cvt_v(30 downto 0) /= 0 then
                        s := '1';
                    else
                        s := '0';
                    end if;
                    up  := round_up(rm_r, ua.sign, cvt_v(32), g, s);
                    mag := '0' & cvt_v(63 downto 32);
                    if up = '1' then
                        mag := mag + 1;
                    end if;
                    if op_r = FP_CVT_W then
                        if ua.sign = '1' then
                            invalid := mag(32) = '1' or
                                       (mag(31) = '1' and mag(30 downto 0) /= 0);
                        else
                            invalid := mag(32) = '1' or mag(31) = '1';
                        end if;
                    else
                        if ua.sign = '1' then
                            invalid := mag /= 0;
                        else
                            invalid := mag(32) = '1';
                        end if;
                    end if;
                    if invalid then
                        res_r      <= sat;
                        flags_r(4) <= '1';
                    else
                        mag32 := mag(31 downto 0);
                        if ua.sign = '1' then
                            mag32 := unsigned(-signed(mag32));
                        end if;
                        res_r      <= std_logic_vector(mag32);
                        flags_r(0) <= g or s;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- CSR file and M-mode trap state
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk        : in  std_logic;
        rst        : in  std_logic;
        csr_valid  : in  std_logic;
        csr_addr   : in  std_logic_vector(11 downto 0);
        csr_op     : in  std_logic_vector(1 downto 0);
        csr_src    : in  std_logic_vector(31 downto 0);
        src_is_x0  : in  std_logic;
        trap       : in  std_logic;
        trap_pc    : in  std_logic_vector(31 downto 0);
        trap_cause : in  std_logic_vector(3 downto 0);
        trap_val   : in  std_logic_vector(31 downto 0);
        mret       : in  std_logic;
        retire     : in  std_logic;
        fp_flags   : in  std_logic_vector(4 downto 0);
        fp_dirty   : in  std_logic;
        rdata      : out std_logic_vector(31 downto 0);
        illegal    : out std_logic;
        fs         : out std_logic_vector(1 downto 0);
        frm        : out std_logic_vector(2 downto 0);
        mtvec      : out std_logic_vector(31 downto 0);
        mepc       : out std_logic_vector(31 downto 0)
    );
end entity csr_unit;

architecture rtl of csr_unit is
    signal fflags_r   : std_logic_vector(4 downto 0) := (others => '0');
    signal frm_r      : std_logic_vector(2 downto 0) := (others => '0');
    signal fs_r       : std_logic_vector(1 downto 0) := "01";
    signal mie_r      : std_logic := '0';
    signal mpie_r     : std_logic := '0';
    signal mtvec_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal mscratch_r : std_logic_vector(31 downto 0) := (others => '0');
    signal mepc_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal mcause_r   : std_logic_vector(31 downto 0) := (others => '0');
    signal mtval_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal mcycle_r   : unsigned(63 downto 0) := (others => '0');
    signal minstret_r : unsigned(63 downto 0) := (others => '0');
    signal old_val    : std_logic_vector(31 downto 0);
    signal bad        : std_logic;
    signal wants_wr   : std_logic;
begin
    fs    <= fs_r;
    frm   <= frm_r;
    mtvec <= mtvec_r;
    mepc  <= mepc_r;
    rdata <= old_val;

    -- CSRRW/CSRRWI always write; set/clear forms only with a nonzero field.
    wants_wr <= '1' when csr_op = "01" or src_is_x0 = '0' else '0';

    process(all)
        variable v   : std_logic_vector(31 downto 0);
        variable ill : std_logic;
    begin
        v   := (others => '0');
        ill := '0';
        case csr_addr is
            when x"001" =>
                v(4 downto 0) := fflags_r;
                if fs_r = "00" then
                    ill := '1';
                end if;
            when x"002" =>
                v(2 downto 0) := frm_r;
                if fs_r = "00" then
                    ill := '1';
                end if;
            when x"003" =>
                v(7 downto 0) := frm_r & fflags_r;
                if fs_r = "00" then
                    ill := '1';
                end if;
            when x"300" =>
                v(14 downto 13) := fs_r;
                v(12 downto 11) := "11";
                v(7)            := mpie_r;
                v(3)            := mie_r;
            when x"301" => v := x"40001126";  -- RV32 I, M, F, C, B
            when x"305" => v := mtvec_r;
            when x"340" => v := mscratch_r;
            when x"341" => v := mepc_r;
            when x"342" => v := mcause_r;
            when x"343" => v := mtval_r;
            when x"B00" | x"C00" => v := std_logic_vector(mcycle_r(31 downto 0));
            when x"B80" | x"C80" => v := std_logic_vector(mcycle_r(63 downto 32));
            when x"B02" | x"C02" => v := std_logic_vector(minstret_r(31 downto 0));
            when x"B82" | x"C82" => v := std_logic_vector(minstret_r(63 downto 32));
            -- Architecturally mandatory M-mode CSRs, hardwired to zero here:
            -- mie, mip, mstatush, mvendorid, marchid, mimpid, mhartid, mconfigptr
            when x"304" | x"344" | x"310" | x"F11" | x"F12" | x"F13" | x"F14" | x"F15" =>
                null;
            when others =>
                ill := '1';
        end case;
        if csr_addr(11 downto 10) = "11" and wants_wr = '1' then
            ill := '1';
        end if;
        old_val <= v;
        bad     <= ill;
    end process;

    illegal <= csr_valid and bad;

    process(clk, rst)
        variable w : std_logic_vector(31 downto 0);
    begin
        if rst = '1' then
            fflags_r   <= (others => '0');
            frm_r      <= (others => '0');
            fs_r       <= "01";
            mie_r      <= '0';
            mpie_r     <= '0';
            mtvec_r    <= (others => '0');
            mscratch_r <= (others => '0');
            mepc_r     <= (others => '0');
            mcause_r   <= (others => '0');
            mtval_r    <= (others => '0');
            mcycle_r   <= (others => '0');
            minstret_r <= (others => '0');
        elsif rising_edge(clk) then
            mcycle_r <= mcycle_r + 1;
            if retire = '1' then
                minstret_r <= minstret_r + 1;
            end if;

            case csr_op is
                when "01"   => w := csr_src;
                when "10"   => w := old_val or csr_src;
                when others => w := old_val and (not csr_src);
            end case;

            if trap = '1' then
                mepc_r   <= trap_pc(31 downto 1) & '0';
                mcause_r <= x"0000000" & trap_cause;
                mtval_r  <= trap_val;
                mpie_r   <= mie_r;
                mie_r    <= '0';
            elsif mret = '1' then
                mie_r  <= mpie_r;
                mpie_r <= '1';
            elsif csr_valid = '1' and bad = '0' and wants_wr = '1' then
                case csr_addr is
                    when x"001" =>
                        fflags_r <= w(4 downto 0);
                        fs_r     <= "11";
                    when x"002" =>
                        frm_r <= w(2 downto 0);
                        fs_r  <= "11";
                    when x"003" =>
                        frm_r    <= w(7 downto 5);
                        fflags_r <= w(4 downto 0);
                        fs_r     <= "11";
                    when x"300" =>
                        fs_r   <= w(14 downto 13);
                        mpie_r <= w(7);
                        mie_r  <= w(3);
                    when x"305" => mtvec_r    <= w;
                    when x"340" => mscratch_r <= w;
                    when x"341" => mepc_r     <= w(31 downto 1) & '0';
                    when x"342" => mcause_r   <= w;
                    when x"343" => mtval_r    <= w;
                    -- An explicit counter write replaces that cycle's increment.
                    when x"B00" => mcycle_r   <= mcycle_r(63 downto 32) & unsigned(w);
                    when x"B80" => mcycle_r   <= unsigned(w) & mcycle_r(31 downto 0);
                    when x"B02" => minstret_r <= minstret_r(63 downto 32) & unsigned(w);
                    when x"B82" => minstret_r <= unsigned(w) & minstret_r(31 downto 0);
                    when others => null;
                end case;
            elsif fp_dirty = '1' then
                fflags_r <= fflags_r or fp_flags;
                fs_r     <= "11";
            end if;
        end if;
    end process;
end architecture rtl;

--------------------------------------------------------------------------------
-- Top level: five-stage pipeline
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_types.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is
    subtype word_t is std_logic_vector(31 downto 0);
    constant ZERO_WORD : word_t := (others => '0');
    constant NOP_INSTR : word_t := x"00000013";

    type if_id_t is record
        valid : std_logic;
        comp  : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
    end record;
    constant IF_ID_BUBBLE : if_id_t := (
        valid => '0', comp => '0', pc => ZERO_WORD,
        instr => NOP_INSTR, raw => NOP_INSTR);

    type id_ex_t is record
        valid : std_logic;
        comp  : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        imm   : word_t;
        ctrl  : ctrl_t;
        rs1   : word_t;
        rs2   : word_t;
        fs1   : word_t;
        fs2   : word_t;
        fs3   : word_t;
    end record;
    constant ID_EX_BUBBLE : id_ex_t := (
        valid => '0', comp => '0', pc => ZERO_WORD,
        instr => NOP_INSTR, raw => NOP_INSTR, imm => ZERO_WORD,
        ctrl => CTRL_NOP, rs1 => ZERO_WORD, rs2 => ZERO_WORD,
        fs1 => ZERO_WORD, fs2 => ZERO_WORD, fs3 => ZERO_WORD);

    type ex_mem_t is record
        valid   : std_logic;
        load    : std_logic;
        store   : std_logic;
        reg_we  : std_logic;
        freg_we : std_logic;
        f3      : std_logic_vector(2 downto 0);
        rd      : std_logic_vector(4 downto 0);
        result  : word_t;
        sdata   : word_t;
    end record;
    constant EX_MEM_BUBBLE : ex_mem_t := (
        valid => '0', load => '0', store => '0', reg_we => '0', freg_we => '0',
        f3 => "010", rd => "00000", result => ZERO_WORD, sdata => ZERO_WORD);

    type mem_wb_t is record
        valid   : std_logic;
        reg_we  : std_logic;
        freg_we : std_logic;
        rd      : std_logic_vector(4 downto 0);
        result  : word_t;
    end record;
    constant MEM_WB_BUBBLE : mem_wb_t := (
        valid => '0', reg_we => '0', freg_we => '0',
        rd => "00000", result => ZERO_WORD);

    signal pc     : word_t := ZERO_WORD;
    signal if_id  : if_id_t := IF_ID_BUBBLE;
    signal id_ex  : id_ex_t := ID_EX_BUBBLE;
    signal ex_mem : ex_mem_t := EX_MEM_BUBBLE;
    signal mem_wb : mem_wb_t := MEM_WB_BUBBLE;

    -- IF
    signal if_instr : word_t;
    signal if_raw   : word_t;
    signal if_comp  : std_logic;
    signal pc_seq   : word_t;

    -- ID
    signal id_ctrl  : ctrl_t;
    signal id_imm   : word_t;
    signal id_rs1   : word_t;
    signal id_rs2   : word_t;
    signal id_fs1   : word_t;
    signal id_fs2   : word_t;
    signal id_fs3   : word_t;
    signal load_use : std_logic;

    -- EX
    signal ex_rs1, ex_rs2         : word_t;
    signal ex_fs1, ex_fs2, ex_fs3 : word_t;
    signal ex_f3       : std_logic_vector(2 downto 0);
    signal alu_a       : word_t;
    signal alu_b       : word_t;
    signal alu_y       : word_t;
    signal ex_link     : word_t;
    signal ex_target   : word_t;
    signal ex_taken    : std_logic;
    signal ex_result   : word_t;
    signal ex_stall    : std_logic;
    signal ex_trap     : std_logic;
    signal ex_cause    : std_logic_vector(3 downto 0);
    signal ex_tval     : word_t;
    signal ex_retire   : std_logic;
    signal ex_mret     : std_logic;
    signal redirect    : std_logic;
    signal redirect_pc : word_t;

    signal div_start  : std_logic;
    signal div_busy   : std_logic;
    signal div_done   : std_logic;
    signal div_signed : std_logic;
    signal div_result : word_t;

    signal fp_a        : word_t;
    signal fp_rm       : std_logic_vector(2 downto 0);
    signal fpu_start   : std_logic;
    signal fpu_busy    : std_logic;
    signal fpu_done    : std_logic;
    signal fpu_result  : word_t;
    signal fpu_flags   : std_logic_vector(4 downto 0);
    signal misc_result : word_t;
    signal misc_flags  : std_logic_vector(4 downto 0);
    signal ex_fflags   : std_logic_vector(4 downto 0);
    signal fp_dirty    : std_logic;

    signal csr_valid   : std_logic;
    signal csr_src     : word_t;
    signal csr_src_x0  : std_logic;
    signal csr_rdata   : word_t;
    signal csr_illegal : std_logic;
    signal csr_fs      : std_logic_vector(1 downto 0);
    signal csr_frm     : std_logic_vector(2 downto 0);
    signal csr_mtvec   : word_t;
    signal csr_mepc    : word_t;

    -- MEM
    signal mem_loaded : word_t;
begin
    ----------------------------------------------------------------------------
    -- IF
    ----------------------------------------------------------------------------
    instr_addr <= pc;

    u_decompressor : entity work.decompressor
        port map(
            instr_in   => instr_data,
            instr_out  => if_instr,
            raw_out    => if_raw,
            compressed => if_comp
        );

    pc_seq <= std_logic_vector(unsigned(pc) + 2) when if_comp = '1' else
              std_logic_vector(unsigned(pc) + 4);

    ----------------------------------------------------------------------------
    -- ID
    ----------------------------------------------------------------------------
    u_decoder : entity work.decoder
        port map(
            instr => if_id.instr,
            ctrl  => id_ctrl,
            imm   => id_imm
        );

    u_int_regfile : entity work.int_regfile
        port map(
            clk => clk,
            rst => rst,
            we  => mem_wb.reg_we,
            wa  => mem_wb.rd,
            wd  => mem_wb.result,
            ra1 => if_id.instr(19 downto 15),
            ra2 => if_id.instr(24 downto 20),
            rd1 => id_rs1,
            rd2 => id_rs2
        );

    u_fp_regfile : entity work.fp_regfile
        port map(
            clk => clk,
            rst => rst,
            we  => mem_wb.freg_we,
            wa  => mem_wb.rd,
            wd  => mem_wb.result,
            ra1 => if_id.instr(19 downto 15),
            ra2 => if_id.instr(24 downto 20),
            ra3 => if_id.instr(31 downto 27),
            rd1 => id_fs1,
            rd2 => id_fs2,
            rd3 => id_fs3
        );

    process(id_ex, if_id, id_ctrl)
        variable m1, m2, m3 : boolean;
    begin
        m1 := id_ex.instr(11 downto 7) = if_id.instr(19 downto 15);
        m2 := id_ex.instr(11 downto 7) = if_id.instr(24 downto 20);
        m3 := id_ex.instr(11 downto 7) = if_id.instr(31 downto 27);
        load_use <= '0';
        if id_ex.ctrl.load = '1' and if_id.valid = '1' then
            if id_ex.ctrl.reg_we = '1' and
               ((m1 and id_ctrl.use_rs1 = '1') or
                (m2 and id_ctrl.use_rs2 = '1')) then
                load_use <= '1';
            end if;
            if id_ex.ctrl.freg_we = '1' and
               ((m1 and id_ctrl.use_fs1 = '1') or
                (m2 and id_ctrl.use_fs2 = '1') or
                (m3 and id_ctrl.use_fs3 = '1')) then
                load_use <= '1';
            end if;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: forwarding
    ----------------------------------------------------------------------------
    process(id_ex, ex_mem, mem_wb)
        variable a1, a2, a3 : std_logic_vector(4 downto 0);
    begin
        a1 := id_ex.instr(19 downto 15);
        a2 := id_ex.instr(24 downto 20);
        a3 := id_ex.instr(31 downto 27);

        ex_rs1 <= id_ex.rs1;
        if ex_mem.reg_we = '1' and ex_mem.rd = a1 then
            ex_rs1 <= ex_mem.result;
        elsif mem_wb.reg_we = '1' and mem_wb.rd = a1 then
            ex_rs1 <= mem_wb.result;
        end if;

        ex_rs2 <= id_ex.rs2;
        if ex_mem.reg_we = '1' and ex_mem.rd = a2 then
            ex_rs2 <= ex_mem.result;
        elsif mem_wb.reg_we = '1' and mem_wb.rd = a2 then
            ex_rs2 <= mem_wb.result;
        end if;

        ex_fs1 <= id_ex.fs1;
        if ex_mem.freg_we = '1' and ex_mem.rd = a1 then
            ex_fs1 <= ex_mem.result;
        elsif mem_wb.freg_we = '1' and mem_wb.rd = a1 then
            ex_fs1 <= mem_wb.result;
        end if;

        ex_fs2 <= id_ex.fs2;
        if ex_mem.freg_we = '1' and ex_mem.rd = a2 then
            ex_fs2 <= ex_mem.result;
        elsif mem_wb.freg_we = '1' and mem_wb.rd = a2 then
            ex_fs2 <= mem_wb.result;
        end if;

        ex_fs3 <= id_ex.fs3;
        if ex_mem.freg_we = '1' and ex_mem.rd = a3 then
            ex_fs3 <= ex_mem.result;
        elsif mem_wb.freg_we = '1' and mem_wb.rd = a3 then
            ex_fs3 <= mem_wb.result;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: functional units
    ----------------------------------------------------------------------------
    ex_f3 <= id_ex.instr(14 downto 12);
    alu_a <= id_ex.pc when id_ex.ctrl.a_pc = '1' else ex_rs1;
    alu_b <= id_ex.imm when id_ex.ctrl.b_imm = '1' else ex_rs2;

    u_alu : entity work.alu
        port map(
            op => id_ex.ctrl.alu_op,
            a  => alu_a,
            b  => alu_b,
            y  => alu_y
        );

    div_start  <= id_ex.valid and id_ex.ctrl.int_div and (not div_busy) and (not div_done);
    div_signed <= not ex_f3(0);

    u_int_divider : entity work.int_divider
        port map(
            clk       => clk,
            rst       => rst,
            start     => div_start,
            is_signed => div_signed,
            want_rem  => ex_f3(1),
            a         => ex_rs1,
            b         => ex_rs2,
            busy      => div_busy,
            done      => div_done,
            result    => div_result
        );

    fp_a      <= ex_rs1 when id_ex.ctrl.use_rs1 = '1' else ex_fs1;
    fp_rm     <= csr_frm when ex_f3 = "111" else ex_f3;
    fpu_start <= id_ex.valid and id_ex.ctrl.fp_multi and (not ex_trap)
                 and (not fpu_busy) and (not fpu_done);

    u_fpu : entity work.fpu
        port map(
            clk    => clk,
            rst    => rst,
            start  => fpu_start,
            op     => id_ex.ctrl.fp_op,
            rm     => fp_rm,
            a      => fp_a,
            b      => ex_fs2,
            c      => ex_fs3,
            busy   => fpu_busy,
            done   => fpu_done,
            result => fpu_result,
            flags  => fpu_flags
        );

    u_fp_misc : entity work.fp_misc_unit
        port map(
            op     => id_ex.ctrl.fp_op,
            a      => fp_a,
            b      => ex_fs2,
            result => misc_result,
            flags  => misc_flags
        );

    ----------------------------------------------------------------------------
    -- EX: CSRs
    ----------------------------------------------------------------------------
    csr_valid  <= id_ex.valid and id_ex.ctrl.csr;
    csr_src    <= "000000000000000000000000000" & id_ex.instr(19 downto 15)
                  when ex_f3(2) = '1' else ex_rs1;
    csr_src_x0 <= '1' when id_ex.instr(19 downto 15) = "00000" else '0';

    u_csr_unit : entity work.csr_unit
        port map(
            clk        => clk,
            rst        => rst,
            csr_valid  => csr_valid,
            csr_addr   => id_ex.instr(31 downto 20),
            csr_op     => ex_f3(1 downto 0),
            csr_src    => csr_src,
            src_is_x0  => csr_src_x0,
            trap       => ex_trap,
            trap_pc    => id_ex.pc,
            trap_cause => ex_cause,
            trap_val   => ex_tval,
            mret       => ex_mret,
            retire     => ex_retire,
            fp_flags   => ex_fflags,
            fp_dirty   => fp_dirty,
            rdata      => csr_rdata,
            illegal    => csr_illegal,
            fs         => csr_fs,
            frm        => csr_frm,
            mtvec      => csr_mtvec,
            mepc       => csr_mepc
        );

    ex_fflags <= fpu_flags when id_ex.ctrl.fp_multi = '1' else
                 misc_flags when id_ex.ctrl.fp_misc = '1' else
                 "00000";
    fp_dirty  <= '1' when ex_retire = '1' and
                          (id_ex.ctrl.freg_we = '1' or ex_fflags /= "00000") else '0';

    ----------------------------------------------------------------------------
    -- EX: exceptions
    ----------------------------------------------------------------------------
    process(id_ex, ex_f3, fp_rm, csr_fs, csr_illegal, alu_y)
        variable misaligned : boolean;
        variable ill        : boolean;
    begin
        ex_trap  <= '0';
        ex_cause <= "0000";
        ex_tval  <= (others => '0');

        misaligned := (ex_f3(1 downto 0) = "01" and alu_y(0) = '1') or
                      (ex_f3(1 downto 0) = "10" and alu_y(1 downto 0) /= "00");
        ill := id_ex.ctrl.illegal = '1' or
               csr_illegal = '1' or
               (id_ex.ctrl.fp_any = '1' and csr_fs = "00") or
               (id_ex.ctrl.use_rm = '1' and
                (fp_rm = "101" or fp_rm = "110" or fp_rm = "111"));

        if id_ex.valid = '1' then
            if ill then
                ex_trap  <= '1';
                ex_cause <= "0010";
                ex_tval  <= id_ex.raw;
            elsif id_ex.ctrl.ebreak = '1' then
                ex_trap  <= '1';
                ex_cause <= "0011";
                ex_tval  <= id_ex.pc;
            elsif id_ex.ctrl.ecall = '1' then
                ex_trap  <= '1';
                ex_cause <= "1011";
            elsif id_ex.ctrl.load = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0100";
                ex_tval  <= alu_y;
            elsif id_ex.ctrl.store = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0110";
                ex_tval  <= alu_y;
            end if;
        end if;
    end process;

    ex_stall <= '1' when id_ex.valid = '1' and ex_trap = '0' and
                         ((id_ex.ctrl.int_div = '1' and div_done = '0') or
                          (id_ex.ctrl.fp_multi = '1' and fpu_done = '0')) else '0';
    ex_retire <= id_ex.valid and (not ex_trap) and (not ex_stall);
    ex_mret   <= id_ex.valid and id_ex.ctrl.mret;

    ----------------------------------------------------------------------------
    -- EX: control transfer
    ----------------------------------------------------------------------------
    process(id_ex, ex_rs1, ex_rs2, ex_f3)
        variable base  : unsigned(31 downto 0);
        variable tgt   : unsigned(31 downto 0);
        variable cond  : boolean;
    begin
        if id_ex.ctrl.jalr = '1' then
            base := unsigned(ex_rs1);
        else
            base := unsigned(id_ex.pc);
        end if;
        tgt       := base + unsigned(id_ex.imm);
        ex_target <= std_logic_vector(tgt(31 downto 1)) & '0';

        if id_ex.comp = '1' then
            ex_link <= std_logic_vector(unsigned(id_ex.pc) + 2);
        else
            ex_link <= std_logic_vector(unsigned(id_ex.pc) + 4);
        end if;

        case ex_f3 is
            when "000"  => cond := ex_rs1 = ex_rs2;
            when "001"  => cond := ex_rs1 /= ex_rs2;
            when "100"  => cond := signed(ex_rs1) < signed(ex_rs2);
            when "101"  => cond := signed(ex_rs1) >= signed(ex_rs2);
            when "110"  => cond := unsigned(ex_rs1) < unsigned(ex_rs2);
            when "111"  => cond := unsigned(ex_rs1) >= unsigned(ex_rs2);
            when others => cond := false;
        end case;

        ex_taken <= '0';
        if id_ex.valid = '1' then
            if id_ex.ctrl.jal = '1' or id_ex.ctrl.jalr = '1' or
               (id_ex.ctrl.branch = '1' and cond) then
                ex_taken <= '1';
            end if;
        end if;
    end process;

    redirect    <= ex_trap or ex_mret or ex_taken;
    redirect_pc <= csr_mtvec(31 downto 2) & "00" when ex_trap = '1' else
                   csr_mepc when ex_mret = '1' else
                   ex_target;

    ex_result <= ex_link when id_ex.ctrl.jal = '1' or id_ex.ctrl.jalr = '1' else
                 csr_rdata when id_ex.ctrl.csr = '1' else
                 div_result when id_ex.ctrl.int_div = '1' else
                 fpu_result when id_ex.ctrl.fp_multi = '1' else
                 misc_result when id_ex.ctrl.fp_misc = '1' else
                 alu_y;

    ----------------------------------------------------------------------------
    -- MEM
    ----------------------------------------------------------------------------
    data_addr       <= ex_mem.result when ex_mem.load = '1' or ex_mem.store = '1'
                       else ZERO_WORD;
    data_write      <= ex_mem.store and (not rst);
    data_width      <= ex_mem.f3(1 downto 0) when ex_mem.load = '1' or ex_mem.store = '1'
                       else "10";
    data_write_data <= ex_mem.sdata;

    process(ex_mem, data_read_data)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case ex_mem.result(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;
        if ex_mem.result(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;
        case ex_mem.f3 is
            when "000"  => mem_loaded <= std_logic_vector(resize(signed(byte_v), 32));
            when "001"  => mem_loaded <= std_logic_vector(resize(signed(half_v), 32));
            when "100"  => mem_loaded <= std_logic_vector(resize(unsigned(byte_v), 32));
            when "101"  => mem_loaded <= std_logic_vector(resize(unsigned(half_v), 32));
            when others => mem_loaded <= data_read_data;
        end case;
    end process;

    ----------------------------------------------------------------------------
    -- Pipeline registers
    ----------------------------------------------------------------------------
    process(clk, rst)
    begin
        if rst = '1' then
            pc     <= ZERO_WORD;
            if_id  <= IF_ID_BUBBLE;
            id_ex  <= ID_EX_BUBBLE;
            ex_mem <= EX_MEM_BUBBLE;
            mem_wb <= MEM_WB_BUBBLE;
        elsif rising_edge(clk) then
            -- MEM/WB
            mem_wb.valid   <= ex_mem.valid;
            mem_wb.reg_we  <= ex_mem.reg_we;
            mem_wb.freg_we <= ex_mem.freg_we;
            mem_wb.rd      <= ex_mem.rd;
            if ex_mem.load = '1' then
                mem_wb.result <= mem_loaded;
            else
                mem_wb.result <= ex_mem.result;
            end if;

            -- EX/MEM: only instructions that complete EX without a trap advance
            if ex_retire = '1' then
                ex_mem.valid   <= '1';
                ex_mem.load    <= id_ex.ctrl.load;
                ex_mem.store   <= id_ex.ctrl.store;
                ex_mem.reg_we  <= id_ex.ctrl.reg_we;
                ex_mem.freg_we <= id_ex.ctrl.freg_we;
                ex_mem.f3      <= ex_f3;
                ex_mem.rd      <= id_ex.instr(11 downto 7);
                ex_mem.result  <= ex_result;
                if id_ex.ctrl.fp_any = '1' then
                    ex_mem.sdata <= ex_fs2;
                else
                    ex_mem.sdata <= ex_rs2;
                end if;
            else
                ex_mem <= EX_MEM_BUBBLE;
            end if;

            -- ID/EX
            if ex_stall = '1' then
                -- Producers drain while EX waits, so keep forwarded operands.
                id_ex.rs1 <= ex_rs1;
                id_ex.rs2 <= ex_rs2;
                id_ex.fs1 <= ex_fs1;
                id_ex.fs2 <= ex_fs2;
                id_ex.fs3 <= ex_fs3;
            elsif redirect = '1' or load_use = '1' or if_id.valid = '0' then
                id_ex <= ID_EX_BUBBLE;
            else
                id_ex.valid <= '1';
                id_ex.comp  <= if_id.comp;
                id_ex.pc    <= if_id.pc;
                id_ex.instr <= if_id.instr;
                id_ex.raw   <= if_id.raw;
                id_ex.imm   <= id_imm;
                id_ex.ctrl  <= id_ctrl;
                id_ex.rs1   <= id_rs1;
                id_ex.rs2   <= id_rs2;
                id_ex.fs1   <= id_fs1;
                id_ex.fs2   <= id_fs2;
                id_ex.fs3   <= id_fs3;
            end if;

            -- PC and IF/ID
            if redirect = '1' then
                pc    <= redirect_pc;
                if_id <= IF_ID_BUBBLE;
            elsif ex_stall = '0' and load_use = '0' then
                pc          <= pc_seq;
                if_id.valid <= '1';
                if_id.comp  <= if_comp;
                if_id.pc    <= pc;
                if_id.instr <= if_instr;
                if_id.raw   <= if_raw;
            end if;
        end if;
    end process;
end architecture rtl;
