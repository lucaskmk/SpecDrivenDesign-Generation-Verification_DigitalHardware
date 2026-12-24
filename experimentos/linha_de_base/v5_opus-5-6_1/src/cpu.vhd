-- RV32IMFCB_Zicond_Zicsr five-stage pipelined CPU (IF / ID / EX / MEM / WB).
--
-- All architectural side effects other than register-file and memory writes
-- (CSRs, fflags, traps, minstret) commit in EX, in program order. MEM and WB
-- can never fault, so exceptions are precise and CSR/FP accesses are serialized.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package cpu_pkg is

    type alu_op_t is (
        ALU_ADD, ALU_SUB, ALU_SLL, ALU_SLT, ALU_SLTU, ALU_XOR, ALU_SRL, ALU_SRA,
        ALU_OR, ALU_AND, ALU_SH1ADD, ALU_SH2ADD, ALU_SH3ADD, ALU_ANDN, ALU_ORN,
        ALU_XNOR, ALU_MIN, ALU_MINU, ALU_MAX, ALU_MAXU, ALU_ZEXTH, ALU_ROL,
        ALU_ROR, ALU_CLZ, ALU_CTZ, ALU_CPOP, ALU_SEXTB, ALU_SEXTH, ALU_ORCB,
        ALU_REV8, ALU_BCLR, ALU_BEXT, ALU_BINV, ALU_BSET, ALU_CZEQZ, ALU_CZNEZ);

    type fpu_op_t is (FOP_FMA, FOP_ADD, FOP_MUL, FOP_DIV, FOP_SQRT, FOP_F2I, FOP_I2F);

    type misc_op_t is (MOP_SGNJ, MOP_MINMAX, MOP_CMP, MOP_CLASS, MOP_MOVE);

    type res_sel_t is (RES_ALU, RES_MUL, RES_DIV, RES_LINK, RES_CSR, RES_FPU, RES_MISC);

    type ctrl_t is record
        illegal      : std_logic;
        reg_write    : std_logic;
        freg_write   : std_logic;
        use_rs1      : std_logic;
        use_rs2      : std_logic;
        use_fs1      : std_logic;
        use_fs2      : std_logic;
        use_fs3      : std_logic;
        alu_op       : alu_op_t;
        a_pc         : std_logic;
        a_zero       : std_logic;
        b_imm        : std_logic;
        imm          : std_logic_vector(31 downto 0);
        funct3       : std_logic_vector(2 downto 0);
        branch       : std_logic;
        jal          : std_logic;
        jalr         : std_logic;
        mem_read     : std_logic;
        mem_write    : std_logic;
        is_fp        : std_logic;
        use_rm       : std_logic;
        is_div       : std_logic;
        is_fpu       : std_logic;
        neg_p        : std_logic;
        neg_c        : std_logic;
        cvt_unsigned : std_logic;
        fpu_op       : fpu_op_t;
        misc_op      : misc_op_t;
        is_csr       : std_logic;
        is_ecall     : std_logic;
        is_ebreak    : std_logic;
        is_mret      : std_logic;
        res_sel      : res_sel_t;
    end record;

    constant CTRL_NOP : ctrl_t := (
        illegal      => '0',
        reg_write    => '0',
        freg_write   => '0',
        use_rs1      => '0',
        use_rs2      => '0',
        use_fs1      => '0',
        use_fs2      => '0',
        use_fs3      => '0',
        alu_op       => ALU_ADD,
        a_pc         => '0',
        a_zero       => '0',
        b_imm        => '0',
        imm          => x"00000000",
        funct3       => "000",
        branch       => '0',
        jal          => '0',
        jalr         => '0',
        mem_read     => '0',
        mem_write    => '0',
        is_fp        => '0',
        use_rm       => '0',
        is_div       => '0',
        is_fpu       => '0',
        neg_p        => '0',
        neg_c        => '0',
        cvt_unsigned => '0',
        fpu_op       => FOP_FMA,
        misc_op      => MOP_SGNJ,
        is_csr       => '0',
        is_ecall     => '0',
        is_ebreak    => '0',
        is_mret      => '0',
        res_sel      => RES_ALU);

    function b2sl(b : boolean) return std_logic;
    function count_lz(v : unsigned) return natural;

end package;

package body cpu_pkg is

    function b2sl(b : boolean) return std_logic is
    begin
        if b then
            return '1';
        else
            return '0';
        end if;
    end function;

    -- Number of leading zeros; returns the vector length when it is all zero.
    function count_lz(v : unsigned) return natural is
        variable x : unsigned(v'length - 1 downto 0);
        variable n : natural range 0 to v'length;
    begin
        x := v;
        n := v'length;
        for i in 0 to v'length - 1 loop
            if x(i) = '1' then
                n := v'length - 1 - i;
            end if;
        end loop;
        return n;
    end function;

end package body;

--------------------------------------------------------------------------------
-- RV32C (Zca + Zcf) combinational decompressor
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_decompressor is
    port(
        instr_in      : in  std_logic_vector(31 downto 0);
        instr_out     : out std_logic_vector(31 downto 0);
        raw_out       : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic
    );
end entity;

architecture rtl of rvc_decompressor is
begin
    process(all)
        variable ci      : std_logic_vector(15 downto 0);
        variable o       : std_logic_vector(31 downto 0);
        variable rdp     : std_logic_vector(4 downto 0);
        variable rs1p    : std_logic_vector(4 downto 0);
        variable rd      : std_logic_vector(4 downto 0);
        variable rs2     : std_logic_vector(4 downto 0);
        variable u7      : std_logic_vector(6 downto 0);
        variable ul      : std_logic_vector(7 downto 0);
        variable us      : std_logic_vector(7 downto 0);
        variable u10     : std_logic_vector(9 downto 0);
        variable i6      : std_logic_vector(5 downto 0);
        variable i12     : std_logic_vector(11 downto 0);
        variable i20     : std_logic_vector(19 downto 0);
        variable sp10    : std_logic_vector(9 downto 0);
        variable sp12    : std_logic_vector(11 downto 0);
        variable j12     : std_logic_vector(11 downto 0);
        variable j21     : std_logic_vector(20 downto 0);
        variable b9      : std_logic_vector(8 downto 0);
        variable b13     : std_logic_vector(12 downto 0);
        variable jal_hi  : std_logic_vector(19 downto 0);
    begin
        ci   := instr_in(15 downto 0);
        o    := (others => '0');  -- all-zero word decodes as illegal
        rdp  := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rd   := ci(11 downto 7);
        rs2  := ci(6 downto 2);
        u7   := ci(5) & ci(12 downto 10) & ci(6) & "00";
        ul   := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        us   := ci(8 downto 7) & ci(12 downto 9) & "00";
        u10  := ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
        i6   := ci(12) & ci(6 downto 2);
        i12  := std_logic_vector(resize(signed(i6), 12));
        i20  := std_logic_vector(resize(signed(i6), 20));
        sp10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        sp12 := std_logic_vector(resize(signed(sp10), 12));
        j12  := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2)
                & ci(11) & ci(5 downto 3) & '0';
        j21  := std_logic_vector(resize(signed(j12), 21));
        b9   := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13  := std_logic_vector(resize(signed(b9), 13));
        jal_hi := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12);

        case ci(1 downto 0) is
            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.ADDI4SPN
                        if u10 /= "0000000000" then
                            o := "00" & u10 & "00010" & "000" & rdp & "0010011";
                        end if;
                    when "010" =>  -- C.LW
                        o := "00000" & u7 & rs1p & "010" & rdp & "0000011";
                    when "011" =>  -- C.FLW
                        o := "00000" & u7 & rs1p & "010" & rdp & "0000111";
                    when "110" =>  -- C.SW
                        o := "00000" & u7(6 downto 5) & rdp & rs1p & "010"
                             & u7(4 downto 0) & "0100011";
                    when "111" =>  -- C.FSW
                        o := "00000" & u7(6 downto 5) & rdp & rs1p & "010"
                             & u7(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;

            when "01" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.NOP / C.ADDI
                        o := i12 & rd & "000" & rd & "0010011";
                    when "001" =>  -- C.JAL
                        o := jal_hi & "00001" & "1101111";
                    when "010" =>  -- C.LI
                        o := i12 & "00000" & "000" & rd & "0010011";
                    when "011" =>  -- C.ADDI16SP / C.LUI
                        if i6 /= "000000" then
                            if rd = "00010" then
                                o := sp12 & "00010" & "000" & "00010" & "0010011";
                            else
                                o := i20 & rd & "0110111";
                            end if;
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>  -- C.SRLI
                                if ci(12) = '0' then
                                    o := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "01" =>  -- C.SRAI
                                if ci(12) = '0' then
                                    o := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "10" =>  -- C.ANDI
                                o := i12 & rs1p & "111" & rs1p & "0010011";
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" =>
                                            o := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                                        when "01" =>
                                            o := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                                        when "10" =>
                                            o := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                                        when others =>
                                            o := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                                    end case;
                                end if;
                        end case;
                    when "101" =>  -- C.J
                        o := jal_hi & "00000" & "1101111";
                    when "110" =>  -- C.BEQZ
                        o := b13(12) & b13(10 downto 5) & "00000" & rs1p & "000"
                             & b13(4 downto 1) & b13(11) & "1100011";
                    when others =>  -- C.BNEZ
                        o := b13(12) & b13(10 downto 5) & "00000" & rs1p & "001"
                             & b13(4 downto 1) & b13(11) & "1100011";
                end case;

            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.SLLI
                        if ci(12) = '0' then
                            o := "0000000" & rs2 & rd & "001" & rd & "0010011";
                        end if;
                    when "010" =>  -- C.LWSP
                        if rd /= "00000" then
                            o := "0000" & ul & "00010" & "010" & rd & "0000011";
                        end if;
                    when "011" =>  -- C.FLWSP
                        o := "0000" & ul & "00010" & "010" & rd & "0000111";
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then  -- C.JR
                                    o := x"000" & rd & "000" & "00000" & "1100111";
                                end if;
                            else  -- C.MV
                                o := "0000000" & rs2 & "00000" & "000" & rd & "0110011";
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then  -- C.EBREAK
                                    o := x"00100073";
                                else  -- C.JALR
                                    o := x"000" & rd & "000" & "00001" & "1100111";
                                end if;
                            else  -- C.ADD
                                o := "0000000" & rs2 & rd & "000" & rd & "0110011";
                            end if;
                        end if;
                    when "110" =>  -- C.SWSP
                        o := "0000" & us(7 downto 5) & rs2 & "00010" & "010"
                             & us(4 downto 0) & "0100011";
                    when "111" =>  -- C.FSWSP
                        o := "0000" & us(7 downto 5) & rs2 & "00010" & "010"
                             & us(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        if ci(1 downto 0) = "11" then
            instr_out     <= instr_in;
            raw_out       <= instr_in;
            is_compressed <= '0';
        else
            instr_out     <= o;
            raw_out       <= x"0000" & ci;
            is_compressed <= '1';
        end if;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Instruction decoder
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity decoder is
    port(
        instr : in  std_logic_vector(31 downto 0);
        ctrl  : out ctrl_t
    );
end entity;

architecture rtl of decoder is
begin
    process(all)
        variable c     : ctrl_t;
        variable ill   : std_logic;
        variable f3    : std_logic_vector(2 downto 0);
        variable f7    : std_logic_vector(6 downto 0);
        variable f10   : std_logic_vector(9 downto 0);
        variable r2    : std_logic_vector(4 downto 0);
        variable imm_i : std_logic_vector(31 downto 0);
        variable s12   : std_logic_vector(11 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
    begin
        c     := CTRL_NOP;
        ill   := '0';
        f3    := instr(14 downto 12);
        f7    := instr(31 downto 25);
        f10   := f7 & f3;
        r2    := instr(24 downto 20);
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        s12   := instr(31 downto 25) & instr(11 downto 7);
        b13   := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        j21   := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        c.funct3 := f3;

        case instr(6 downto 0) is
            when "0110111" =>  -- LUI
                c.reg_write := '1';
                c.a_zero    := '1';
                c.b_imm     := '1';
                c.imm       := instr(31 downto 12) & x"000";

            when "0010111" =>  -- AUIPC
                c.reg_write := '1';
                c.a_pc      := '1';
                c.b_imm     := '1';
                c.imm       := instr(31 downto 12) & x"000";

            when "1101111" =>  -- JAL
                c.reg_write := '1';
                c.jal       := '1';
                c.res_sel   := RES_LINK;
                c.imm       := std_logic_vector(resize(signed(j21), 32));

            when "1100111" =>  -- JALR
                c.reg_write := '1';
                c.jalr      := '1';
                c.use_rs1   := '1';
                c.res_sel   := RES_LINK;
                c.imm       := imm_i;
                if f3 /= "000" then
                    ill := '1';
                end if;

            when "1100011" =>  -- Branches
                c.branch  := '1';
                c.use_rs1 := '1';
                c.use_rs2 := '1';
                c.imm     := std_logic_vector(resize(signed(b13), 32));
                if f3 = "010" or f3 = "011" then
                    ill := '1';
                end if;

            when "0000011" =>  -- Integer loads
                c.reg_write := '1';
                c.mem_read  := '1';
                c.use_rs1   := '1';
                c.b_imm     := '1';
                c.imm       := imm_i;
                if f3 = "011" or f3 = "110" or f3 = "111" then
                    ill := '1';
                end if;

            when "0100011" =>  -- Integer stores
                c.mem_write := '1';
                c.use_rs1   := '1';
                c.use_rs2   := '1';
                c.b_imm     := '1';
                c.imm       := std_logic_vector(resize(signed(s12), 32));
                if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                    ill := '1';
                end if;

            when "0000111" =>  -- FLW
                c.freg_write := '1';
                c.mem_read   := '1';
                c.use_rs1    := '1';
                c.b_imm      := '1';
                c.is_fp      := '1';
                c.imm        := imm_i;
                if f3 /= "010" then
                    ill := '1';
                end if;

            when "0100111" =>  -- FSW
                c.mem_write := '1';
                c.use_rs1   := '1';
                c.use_fs2   := '1';
                c.b_imm     := '1';
                c.is_fp     := '1';
                c.imm       := std_logic_vector(resize(signed(s12), 32));
                if f3 /= "010" then
                    ill := '1';
                end if;

            when "0010011" =>  -- OP-IMM
                c.reg_write := '1';
                c.use_rs1   := '1';
                c.b_imm     := '1';
                c.imm       := imm_i;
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
                                case r2 is
                                    when "00000" => c.alu_op := ALU_CLZ;
                                    when "00001" => c.alu_op := ALU_CTZ;
                                    when "00010" => c.alu_op := ALU_CPOP;
                                    when "00100" => c.alu_op := ALU_SEXTB;
                                    when "00101" => c.alu_op := ALU_SEXTH;
                                    when others  => ill := '1';
                                end case;
                            when others => ill := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => c.alu_op := ALU_SRL;
                            when "0100000" => c.alu_op := ALU_SRA;
                            when "0110000" => c.alu_op := ALU_ROR;
                            when "0100100" => c.alu_op := ALU_BEXT;
                            when "0010100" =>
                                c.alu_op := ALU_ORCB;
                                if r2 /= "00111" then
                                    ill := '1';
                                end if;
                            when "0110100" =>
                                c.alu_op := ALU_REV8;
                                if r2 /= "11000" then
                                    ill := '1';
                                end if;
                            when others => ill := '1';
                        end case;
                end case;

            when "0110011" =>  -- OP
                c.reg_write := '1';
                c.use_rs1   := '1';
                c.use_rs2   := '1';
                if f7 = "0000001" then  -- M extension
                    if f3(2) = '0' then
                        c.res_sel := RES_MUL;
                    else
                        c.res_sel := RES_DIV;
                        c.is_div  := '1';
                    end if;
                else
                    case f10 is
                        when b"0000000_000" => c.alu_op := ALU_ADD;
                        when b"0100000_000" => c.alu_op := ALU_SUB;
                        when b"0000000_001" => c.alu_op := ALU_SLL;
                        when b"0000000_010" => c.alu_op := ALU_SLT;
                        when b"0000000_011" => c.alu_op := ALU_SLTU;
                        when b"0000000_100" => c.alu_op := ALU_XOR;
                        when b"0000000_101" => c.alu_op := ALU_SRL;
                        when b"0100000_101" => c.alu_op := ALU_SRA;
                        when b"0000000_110" => c.alu_op := ALU_OR;
                        when b"0000000_111" => c.alu_op := ALU_AND;
                        when b"0010000_010" => c.alu_op := ALU_SH1ADD;
                        when b"0010000_100" => c.alu_op := ALU_SH2ADD;
                        when b"0010000_110" => c.alu_op := ALU_SH3ADD;
                        when b"0100000_111" => c.alu_op := ALU_ANDN;
                        when b"0100000_110" => c.alu_op := ALU_ORN;
                        when b"0100000_100" => c.alu_op := ALU_XNOR;
                        when b"0000101_100" => c.alu_op := ALU_MIN;
                        when b"0000101_101" => c.alu_op := ALU_MINU;
                        when b"0000101_110" => c.alu_op := ALU_MAX;
                        when b"0000101_111" => c.alu_op := ALU_MAXU;
                        when b"0000100_100" =>
                            c.alu_op := ALU_ZEXTH;
                            if r2 /= "00000" then
                                ill := '1';
                            end if;
                        when b"0110000_001" => c.alu_op := ALU_ROL;
                        when b"0110000_101" => c.alu_op := ALU_ROR;
                        when b"0100100_001" => c.alu_op := ALU_BCLR;
                        when b"0100100_101" => c.alu_op := ALU_BEXT;
                        when b"0110100_001" => c.alu_op := ALU_BINV;
                        when b"0010100_001" => c.alu_op := ALU_BSET;
                        when b"0000111_101" => c.alu_op := ALU_CZEQZ;
                        when b"0000111_111" => c.alu_op := ALU_CZNEZ;
                        when others         => ill := '1';
                    end case;
                end if;

            when "0001111" =>  -- FENCE executes as a NOP
                if f3 /= "000" then
                    ill := '1';
                end if;

            when "1110011" =>  -- SYSTEM
                c.imm := imm_i;
                if f3 = "000" then
                    case instr is
                        when x"00000073" => c.is_ecall  := '1';
                        when x"00100073" => c.is_ebreak := '1';
                        when x"30200073" => c.is_mret   := '1';
                        when x"10500073" => null;  -- WFI executes as a NOP
                        when others      => ill := '1';
                    end case;
                elsif f3 = "100" then
                    ill := '1';
                else
                    c.is_csr    := '1';
                    c.reg_write := '1';
                    c.use_rs1   := not f3(2);
                    c.res_sel   := RES_CSR;
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>  -- Fused multiply-add
                c.freg_write := '1';
                c.is_fp      := '1';
                c.is_fpu     := '1';
                c.use_rm     := '1';
                c.use_fs1    := '1';
                c.use_fs2    := '1';
                c.use_fs3    := '1';
                c.fpu_op     := FOP_FMA;
                c.res_sel    := RES_FPU;
                c.neg_p      := instr(3);
                c.neg_c      := instr(3) xor instr(2);
                -- FMADD 00: +p +c, FMSUB 01: +p -c, FNMSUB 10: -p +c, FNMADD 11: -p -c
                c.neg_c      := instr(2);
                if instr(26 downto 25) /= "00" then
                    ill := '1';
                end if;

            when "1010011" =>  -- OP-FP
                c.is_fp := '1';
                case f7 is
                    when "0000000" | "0000100" =>  -- FADD.S / FSUB.S
                        c.freg_write := '1';
                        c.is_fpu     := '1';
                        c.use_rm     := '1';
                        c.use_fs1    := '1';
                        c.use_fs2    := '1';
                        c.fpu_op     := FOP_ADD;
                        c.neg_c      := f7(2);
                        c.res_sel    := RES_FPU;
                    when "0001000" =>  -- FMUL.S
                        c.freg_write := '1';
                        c.is_fpu     := '1';
                        c.use_rm     := '1';
                        c.use_fs1    := '1';
                        c.use_fs2    := '1';
                        c.fpu_op     := FOP_MUL;
                        c.res_sel    := RES_FPU;
                    when "0001100" =>  -- FDIV.S
                        c.freg_write := '1';
                        c.is_fpu     := '1';
                        c.use_rm     := '1';
                        c.use_fs1    := '1';
                        c.use_fs2    := '1';
                        c.fpu_op     := FOP_DIV;
                        c.res_sel    := RES_FPU;
                    when "0101100" =>  -- FSQRT.S
                        c.freg_write := '1';
                        c.is_fpu     := '1';
                        c.use_rm     := '1';
                        c.use_fs1    := '1';
                        c.fpu_op     := FOP_SQRT;
                        c.res_sel    := RES_FPU;
                        if r2 /= "00000" then
                            ill := '1';
                        end if;
                    when "0010000" =>  -- FSGNJ*.S
                        c.freg_write := '1';
                        c.use_fs1    := '1';
                        c.use_fs2    := '1';
                        c.misc_op    := MOP_SGNJ;
                        c.res_sel    := RES_MISC;
                        if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                            ill := '1';
                        end if;
                    when "0010100" =>  -- FMIN.S / FMAX.S
                        c.freg_write := '1';
                        c.use_fs1    := '1';
                        c.use_fs2    := '1';
                        c.misc_op    := MOP_MINMAX;
                        c.res_sel    := RES_MISC;
                        if f3 /= "000" and f3 /= "001" then
                            ill := '1';
                        end if;
                    when "1010000" =>  -- FEQ.S / FLT.S / FLE.S
                        c.reg_write := '1';
                        c.use_fs1   := '1';
                        c.use_fs2   := '1';
                        c.misc_op   := MOP_CMP;
                        c.res_sel   := RES_MISC;
                        if f3 /= "000" and f3 /= "001" and f3 /= "010" then
                            ill := '1';
                        end if;
                    when "1100000" =>  -- FCVT.W.S / FCVT.WU.S
                        c.reg_write    := '1';
                        c.is_fpu       := '1';
                        c.use_rm       := '1';
                        c.use_fs1      := '1';
                        c.fpu_op       := FOP_F2I;
                        c.cvt_unsigned := r2(0);
                        c.res_sel      := RES_FPU;
                        if r2(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                    when "1101000" =>  -- FCVT.S.W / FCVT.S.WU
                        c.freg_write   := '1';
                        c.is_fpu       := '1';
                        c.use_rm       := '1';
                        c.use_rs1      := '1';
                        c.fpu_op       := FOP_I2F;
                        c.cvt_unsigned := r2(0);
                        c.res_sel      := RES_FPU;
                        if r2(4 downto 1) /= "0000" then
                            ill := '1';
                        end if;
                    when "1110000" =>  -- FMV.X.W / FCLASS.S
                        c.reg_write := '1';
                        c.use_fs1   := '1';
                        c.res_sel   := RES_MISC;
                        if f3 = "000" then
                            c.misc_op := MOP_MOVE;
                        else
                            c.misc_op := MOP_CLASS;
                        end if;
                        if r2 /= "00000" or (f3 /= "000" and f3 /= "001") then
                            ill := '1';
                        end if;
                    when "1111000" =>  -- FMV.W.X
                        c.freg_write := '1';
                        c.use_rs1    := '1';
                        c.misc_op    := MOP_MOVE;
                        c.res_sel    := RES_MISC;
                        if r2 /= "00000" or f3 /= "000" then
                            ill := '1';
                        end if;
                    when others =>
                        ill := '1';
                end case;

            when others =>
                ill := '1';
        end case;

        if instr(11 downto 7) = "00000" then
            c.reg_write := '0';  -- x0 is never written (f0 is a normal register)
        end if;

        if ill = '1' then
            c         := CTRL_NOP;
            c.illegal := '1';
        end if;

        ctrl <= c;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Integer register file with WB->ID bypass
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_regfile is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        we     : in  std_logic;
        waddr  : in  std_logic_vector(4 downto 0);
        wdata  : in  std_logic_vector(31 downto 0);
        raddr1 : in  std_logic_vector(4 downto 0);
        raddr2 : in  std_logic_vector(4 downto 0);
        rdata1 : out std_logic_vector(31 downto 0);
        rdata2 : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of int_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' and waddr /= "00000" then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process;

    rdata1 <= x"00000000" when raddr1 = "00000" else
              wdata when we = '1' and waddr = raddr1 else
              regs(to_integer(unsigned(raddr1)));
    rdata2 <= x"00000000" when raddr2 = "00000" else
              wdata when we = '1' and waddr = raddr2 else
              regs(to_integer(unsigned(raddr2)));
end architecture;

--------------------------------------------------------------------------------
-- Floating-point register file (f0 is writable) with WB->ID bypass
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fp_regfile is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        we     : in  std_logic;
        waddr  : in  std_logic_vector(4 downto 0);
        wdata  : in  std_logic_vector(31 downto 0);
        raddr1 : in  std_logic_vector(4 downto 0);
        raddr2 : in  std_logic_vector(4 downto 0);
        raddr3 : in  std_logic_vector(4 downto 0);
        rdata1 : out std_logic_vector(31 downto 0);
        rdata2 : out std_logic_vector(31 downto 0);
        rdata3 : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of fp_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if we = '1' then
                regs(to_integer(unsigned(waddr))) <= wdata;
            end if;
        end if;
    end process;

    rdata1 <= wdata when we = '1' and waddr = raddr1 else
              regs(to_integer(unsigned(raddr1)));
    rdata2 <= wdata when we = '1' and waddr = raddr2 else
              regs(to_integer(unsigned(raddr2)));
    rdata3 <= wdata when we = '1' and waddr = raddr3 else
              regs(to_integer(unsigned(raddr3)));
end architecture;

--------------------------------------------------------------------------------
-- Integer ALU (RV32I + Zba + Zbb + Zbs + Zicond)
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity alu is
    port(
        op     : in  alu_op_t;
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of alu is
begin
    process(all)
        variable r     : std_logic_vector(31 downto 0);
        variable rev   : unsigned(31 downto 0);
        variable sh    : natural range 0 to 31;
        variable onehot : std_logic_vector(31 downto 0);
        variable cnt   : natural range 0 to 32;
        variable lts   : boolean;
        variable ltu   : boolean;
    begin
        r      := (others => '0');
        rev    := (others => '0');
        cnt    := 0;
        sh     := to_integer(unsigned(b(4 downto 0)));
        onehot := (others => '0');
        onehot(sh) := '1';
        lts    := signed(a) < signed(b);
        ltu    := unsigned(a) < unsigned(b);

        case op is
            when ALU_ADD    => r := std_logic_vector(unsigned(a) + unsigned(b));
            when ALU_SUB    => r := std_logic_vector(unsigned(a) - unsigned(b));
            when ALU_SLL    => r := std_logic_vector(shift_left(unsigned(a), sh));
            when ALU_SLT    => r(0) := b2sl(lts);
            when ALU_SLTU   => r(0) := b2sl(ltu);
            when ALU_XOR    => r := a xor b;
            when ALU_SRL    => r := std_logic_vector(shift_right(unsigned(a), sh));
            when ALU_SRA    => r := std_logic_vector(shift_right(signed(a), sh));
            when ALU_OR     => r := a or b;
            when ALU_AND    => r := a and b;
            when ALU_SH1ADD => r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
            when ALU_SH2ADD => r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
            when ALU_SH3ADD => r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
            when ALU_ANDN   => r := a and (not b);
            when ALU_ORN    => r := a or (not b);
            when ALU_XNOR   => r := not (a xor b);
            when ALU_MIN =>
                if lts then r := a; else r := b; end if;
            when ALU_MINU =>
                if ltu then r := a; else r := b; end if;
            when ALU_MAX =>
                if lts then r := b; else r := a; end if;
            when ALU_MAXU =>
                if ltu then r := b; else r := a; end if;
            when ALU_ZEXTH  => r := x"0000" & a(15 downto 0);
            when ALU_ROL    => r := std_logic_vector(rotate_left(unsigned(a), sh));
            when ALU_ROR    => r := std_logic_vector(rotate_right(unsigned(a), sh));
            when ALU_CLZ    => r := std_logic_vector(to_unsigned(count_lz(unsigned(a)), 32));
            when ALU_CTZ =>
                for i in 0 to 31 loop
                    rev(i) := a(31 - i);
                end loop;
                r := std_logic_vector(to_unsigned(count_lz(rev), 32));
            when ALU_CPOP =>
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        cnt := cnt + 1;
                    end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when ALU_SEXTB  => r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
            when ALU_SEXTH  => r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
            when ALU_ORCB =>
                for i in 0 to 3 loop
                    if a(8 * i + 7 downto 8 * i) /= x"00" then
                        r(8 * i + 7 downto 8 * i) := x"FF";
                    end if;
                end loop;
            when ALU_REV8 =>
                r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
            when ALU_BCLR   => r := a and (not onehot);
            when ALU_BEXT   => r(0) := a(sh);
            when ALU_BINV   => r := a xor onehot;
            when ALU_BSET   => r := a or onehot;
            when ALU_CZEQZ =>
                if b /= x"00000000" then r := a; end if;
            when ALU_CZNEZ =>
                if b = x"00000000" then r := a; end if;
        end case;

        result <= r;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Integer multiplier
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity mul_unit is
    port(
        funct3 : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of mul_unit is
begin
    process(all)
        variable xa : signed(32 downto 0);
        variable xb : signed(32 downto 0);
        variable p  : signed(65 downto 0);
    begin
        if funct3(1 downto 0) = "11" then
            xa := signed('0' & a);
        else
            xa := resize(signed(a), 33);
        end if;
        if funct3(1) = '1' then
            xb := signed('0' & b);
        else
            xb := resize(signed(b), 33);
        end if;
        p := xa * xb;
        if funct3(1 downto 0) = "00" then
            result <= std_logic_vector(p(31 downto 0));
        else
            result <= std_logic_vector(p(63 downto 32));
        end if;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Iterative integer divider (restoring, one quotient bit per cycle)
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity div_unit is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        req    : in  std_logic;
        funct3 : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        busy   : out std_logic;
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of div_unit is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state     : state_t;
    signal quotient  : unsigned(31 downto 0);
    signal remainder : unsigned(31 downto 0);
    signal divisor   : unsigned(31 downto 0);
    signal count     : unsigned(4 downto 0);
    signal neg_q     : std_logic;
    signal neg_r     : std_logic;
    signal want_rem  : std_logic;
begin
    busy <= '1' when state = S_RUN else '0';
    done <= '1' when state = S_DONE else '0';

    process(clk, rst)
        variable partial : unsigned(32 downto 0);
        variable sa      : std_logic;
        variable sb      : std_logic;
    begin
        if rst = '1' then
            state     <= S_IDLE;
            quotient  <= (others => '0');
            remainder <= (others => '0');
            divisor   <= (others => '0');
            count     <= (others => '0');
            neg_q     <= '0';
            neg_r     <= '0';
            want_rem  <= '0';
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if req = '1' then
                        sa := a(31) and (not funct3(0));
                        sb := b(31) and (not funct3(0));
                        if sa = '1' then
                            quotient <= unsigned(not a) + 1;
                        else
                            quotient <= unsigned(a);
                        end if;
                        if sb = '1' then
                            divisor <= unsigned(not b) + 1;
                        else
                            divisor <= unsigned(b);
                        end if;
                        remainder <= (others => '0');
                        count     <= (others => '1');
                        neg_r     <= sa;
                        -- Division by zero naturally yields all ones: never negate it.
                        if b = x"00000000" then
                            neg_q <= '0';
                        else
                            neg_q <= sa xor sb;
                        end if;
                        want_rem <= funct3(1);
                        state    <= S_RUN;
                    end if;

                when S_RUN =>
                    partial := remainder & quotient(31);
                    if partial >= ('0' & divisor) then
                        partial  := partial - ('0' & divisor);
                        quotient <= quotient(30 downto 0) & '1';
                    else
                        quotient <= quotient(30 downto 0) & '0';
                    end if;
                    remainder <= partial(31 downto 0);
                    count     <= count - 1;
                    if count = 0 then
                        state <= S_DONE;
                    end if;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    process(all)
        variable v : unsigned(31 downto 0);
        variable n : std_logic;
    begin
        if want_rem = '1' then
            v := remainder;
            n := neg_r;
        else
            v := quotient;
            n := neg_q;
        end if;
        if n = '1' then
            v := (not v) + 1;
        end if;
        result <= std_logic_vector(v);
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Single-cycle FP operations: sign injection, min/max, compare, classify, move
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity fpu_misc is
    port(
        op     : in  misc_op_t;
        funct3 : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end entity;

architecture rtl of fpu_misc is
begin
    process(all)
        variable r         : std_logic_vector(31 downto 0);
        variable f         : std_logic_vector(4 downto 0);
        variable a_nan     : boolean;
        variable b_nan     : boolean;
        variable a_snan    : boolean;
        variable b_snan    : boolean;
        variable both_zero : boolean;
        variable total_lt  : boolean;
        variable lt        : boolean;
        variable eq        : boolean;
        variable exp_ones  : boolean;
        variable exp_zero  : boolean;
        variable frac_zero : boolean;
    begin
        r := (others => '0');
        f := (others => '0');

        a_nan     := a(30 downto 23) = x"FF" and unsigned(a(22 downto 0)) /= 0;
        b_nan     := b(30 downto 23) = x"FF" and unsigned(b(22 downto 0)) /= 0;
        a_snan    := a_nan and a(22) = '0';
        b_snan    := b_nan and b(22) = '0';
        both_zero := unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0;
        exp_ones  := a(30 downto 23) = x"FF";
        exp_zero  := a(30 downto 23) = x"00";
        frac_zero := unsigned(a(22 downto 0)) = 0;

        -- Ordering in which -0.0 is smaller than +0.0
        if a(31) /= b(31) then
            total_lt := a(31) = '1';
        elsif a(31) = '0' then
            total_lt := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            total_lt := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
        lt := total_lt and not both_zero;
        eq := a = b or both_zero;

        case op is
            when MOP_SGNJ =>
                r := a;
                case funct3(1 downto 0) is
                    when "00"   => r(31) := b(31);
                    when "01"   => r(31) := not b(31);
                    when others => r(31) := a(31) xor b(31);
                end case;

            when MOP_MINMAX =>
                if a_nan and b_nan then
                    r := x"7FC00000";
                elsif a_nan then
                    r := b;
                elsif b_nan then
                    r := a;
                elsif total_lt = (funct3(0) = '0') then
                    r := a;
                else
                    r := b;
                end if;
                f(4) := b2sl(a_snan or b_snan);

            when MOP_CMP =>
                if a_nan or b_nan then
                    if funct3(1) = '1' then
                        f(4) := b2sl(a_snan or b_snan);
                    else
                        f(4) := '1';
                    end if;
                else
                    case funct3(1 downto 0) is
                        when "10"   => r(0) := b2sl(eq);
                        when "01"   => r(0) := b2sl(lt);
                        when others => r(0) := b2sl(lt or eq);
                    end case;
                end if;

            when MOP_CLASS =>
                if a_nan then
                    if a_snan then
                        r(8) := '1';
                    else
                        r(9) := '1';
                    end if;
                elsif exp_ones then
                    if a(31) = '1' then r(0) := '1'; else r(7) := '1'; end if;
                elsif exp_zero and frac_zero then
                    if a(31) = '1' then r(3) := '1'; else r(4) := '1'; end if;
                elsif exp_zero then
                    if a(31) = '1' then r(2) := '1'; else r(5) := '1'; end if;
                else
                    if a(31) = '1' then r(1) := '1'; else r(6) := '1'; end if;
                end if;

            when MOP_MOVE =>
                r := a;
        end case;

        result <= r;
        flags  <= f;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Multi-cycle FPU: add/sub/mul/fma, div, sqrt and int<->float conversions.
-- Add and mul reuse the fused path: a*1.0+b and a*b+(zero with product sign).
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

entity fpu_seq is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        req         : in  std_logic;
        op          : in  fpu_op_t;
        neg_p       : in  std_logic;
        neg_c       : in  std_logic;
        is_unsigned : in  std_logic;
        rm          : in  std_logic_vector(2 downto 0);
        a           : in  std_logic_vector(31 downto 0);
        b           : in  std_logic_vector(31 downto 0);
        c           : in  std_logic_vector(31 downto 0);
        busy        : out std_logic;
        done        : out std_logic;
        result      : out std_logic_vector(31 downto 0);
        flags       : out std_logic_vector(4 downto 0)
    );
end entity;

architecture rtl of fpu_seq is

    type state_t is (S_IDLE, S_UNPACK, S_MUL, S_ALIGN, S_ADD, S_DIV, S_SQRT,
                     S_NORM, S_RND1, S_RND2, S_CVT1, S_CVT2, S_DONE);

    type fp_t is record
        sign : std_logic;
        zero : boolean;
        inf  : boolean;
        nan  : boolean;
        snan : boolean;
        ex   : signed(11 downto 0);
        man  : unsigned(23 downto 0);
    end record;

    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant INF_MAG : std_logic_vector(30 downto 0) := "1111111100000000000000000000000";
    constant MAX_MAG : std_logic_vector(30 downto 0) := "1111111011111111111111111111111";
    constant ZERO_MAG : std_logic_vector(30 downto 0) := (others => '0');

    -- Unpack to a normalized significand (bit 23 set) and unbiased exponent.
    function unpack(x : std_logic_vector(31 downto 0)) return fp_t is
        variable r    : fp_t;
        variable frac : unsigned(22 downto 0);
        variable lz   : natural range 0 to 23;
    begin
        frac   := unsigned(x(22 downto 0));
        r.sign := x(31);
        r.zero := x(30 downto 23) = x"00" and frac = 0;
        r.inf  := x(30 downto 23) = x"FF" and frac = 0;
        r.nan  := x(30 downto 23) = x"FF" and frac /= 0;
        r.snan := r.nan and x(22) = '0';
        if x(30 downto 23) = x"00" then
            lz    := count_lz(frac);
            r.man := shift_left('0' & frac, lz + 1);
            r.ex  := to_signed(-127 - lz, 12);
        else
            r.man := '1' & frac;
            r.ex  := signed(resize(unsigned(x(30 downto 23)), 12)) - 127;
        end if;
        return r;
    end function;

    -- Right shift that ORs all lost bits into the LSB.
    function shift_right_jam(v : unsigned; n : natural) return unsigned is
        variable x      : unsigned(v'length - 1 downto 0);
        variable y      : unsigned(v'length - 1 downto 0);
        variable sticky : std_logic;
    begin
        x      := v;
        sticky := '0';
        for i in 0 to v'length - 1 loop
            if i < n and x(i) = '1' then
                sticky := '1';
            end if;
        end loop;
        y    := shift_right(x, n);
        y(0) := y(0) or sticky;
        return y;
    end function;

    function round_up(mode : std_logic_vector(2 downto 0);
                      sign, lsb, g, s : std_logic) return std_logic is
    begin
        case mode is
            when "000"  => return g and (s or lsb);
            when "010"  => return sign and (g or s);
            when "011"  => return (not sign) and (g or s);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    -- Saturated integer value for invalid float-to-int conversions.
    function saturate(neg, uns : std_logic) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        if uns = '1' then
            if neg = '1' then r := x"00000000"; else r := x"FFFFFFFF"; end if;
        else
            if neg = '1' then r := x"80000000"; else r := x"7FFFFFFF"; end if;
        end if;
        return r;
    end function;

    signal state    : state_t;
    signal op_r     : fpu_op_t;
    signal rm_r     : std_logic_vector(2 downto 0);
    signal uns_r    : std_logic;
    signal a_r      : std_logic_vector(31 downto 0);
    signal b_r      : std_logic_vector(31 downto 0);
    signal c_r      : std_logic_vector(31 downto 0);

    signal ea       : signed(11 downto 0);
    signal ec       : signed(11 downto 0);
    signal ep       : signed(11 downto 0);
    signal ma       : unsigned(23 downto 0);
    signal mb       : unsigned(23 downto 0);
    signal mc       : unsigned(23 downto 0);
    signal sp       : std_logic;
    signal sc       : std_logic;
    signal p_zero   : std_logic;
    signal c_zero   : std_logic;
    signal prod     : unsigned(47 downto 0);

    signal big_r    : unsigned(51 downto 0);
    signal small_r  : unsigned(51 downto 0);
    signal s_big    : std_logic;
    signal s_small  : std_logic;

    signal count    : unsigned(4 downto 0);
    signal rem_r    : unsigned(29 downto 0);
    signal rad_r    : unsigned(51 downto 0);
    signal q_r      : unsigned(26 downto 0);

    signal sign_r   : std_logic;
    signal e_top    : signed(11 downto 0);  -- exponent weight of sig_r(52)
    signal sig_r    : unsigned(52 downto 0);
    signal rnd_v    : unsigned(25 downto 0);  -- 24-bit significand, guard, sticky
    signal rnd_e    : unsigned(7 downto 0);
    signal rnd_ovf  : std_logic;
    signal rnd_tiny : std_logic;

    signal int_r    : unsigned(31 downto 0);
    signal int_g    : std_logic;
    signal int_s    : std_logic;

    signal result_r : std_logic_vector(31 downto 0);
    signal flags_r  : std_logic_vector(4 downto 0);

begin

    busy   <= '0' when state = S_IDLE or state = S_DONE else '1';
    done   <= '1' when state = S_DONE else '0';
    result <= result_r;
    flags  <= flags_r;

    process(clk, rst)
        variable ua, ub, uc : fp_t;
        variable psign      : std_logic;
        variable pinf       : boolean;
        variable bad        : boolean;
        variable cx         : unsigned(47 downto 0);
        variable dist       : natural range 0 to 2047;
        variable sum        : unsigned(52 downto 0);
        variable rv         : unsigned(29 downto 0);
        variable trial      : unsigned(29 downto 0);
        variable sticky     : std_logic;
        variable lz         : natural range 0 to 53;
        variable v          : unsigned(25 downto 0);
        variable inc        : std_logic;
        variable packed     : unsigned(30 downto 0);
        variable inexact    : std_logic;
        variable fx         : unsigned(54 downto 0);
        variable t33        : unsigned(32 downto 0);
        variable mag        : unsigned(31 downto 0);
        variable to_inf     : boolean;
    begin
        if rst = '1' then
            state    <= S_IDLE;
            op_r     <= FOP_FMA;
            rm_r     <= (others => '0');
            uns_r    <= '0';
            a_r      <= (others => '0');
            b_r      <= (others => '0');
            c_r      <= (others => '0');
            ea       <= (others => '0');
            ec       <= (others => '0');
            ep       <= (others => '0');
            ma       <= (others => '0');
            mb       <= (others => '0');
            mc       <= (others => '0');
            sp       <= '0';
            sc       <= '0';
            p_zero   <= '0';
            c_zero   <= '0';
            prod     <= (others => '0');
            big_r    <= (others => '0');
            small_r  <= (others => '0');
            s_big    <= '0';
            s_small  <= '0';
            count    <= (others => '0');
            rem_r    <= (others => '0');
            rad_r    <= (others => '0');
            q_r      <= (others => '0');
            sign_r   <= '0';
            e_top    <= (others => '0');
            sig_r    <= (others => '0');
            rnd_v    <= (others => '0');
            rnd_e    <= (others => '0');
            rnd_ovf  <= '0';
            rnd_tiny <= '0';
            int_r    <= (others => '0');
            int_g    <= '0';
            int_s    <= '0';
            result_r <= (others => '0');
            flags_r  <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if req = '1' then
                        op_r    <= op;
                        rm_r    <= rm;
                        uns_r   <= is_unsigned;
                        flags_r <= (others => '0');
                        a_r     <= (a(31) xor neg_p) & a(30 downto 0);
                        b_r     <= b;
                        c_r     <= (c(31) xor neg_c) & c(30 downto 0);
                        if op = FOP_ADD then
                            b_r <= x"3F800000";
                            c_r <= (b(31) xor neg_c) & b(30 downto 0);
                        elsif op = FOP_MUL then
                            c_r <= (a(31) xor b(31)) & ZERO_MAG;
                        end if;
                        state <= S_UNPACK;
                    end if;

                when S_UNPACK =>
                    ua     := unpack(a_r);
                    ub     := unpack(b_r);
                    uc     := unpack(c_r);
                    psign  := ua.sign xor ub.sign;
                    ea     <= ua.ex;
                    ec     <= uc.ex;
                    ep     <= ua.ex + ub.ex;
                    ma     <= ua.man;
                    mb     <= ub.man;
                    mc     <= uc.man;
                    sp     <= psign;
                    sc     <= uc.sign;
                    p_zero <= b2sl(ua.zero or ub.zero);
                    c_zero <= b2sl(uc.zero);
                    q_r    <= (others => '0');

                    case op_r is
                        when FOP_FMA | FOP_ADD | FOP_MUL =>
                            pinf := ua.inf or ub.inf;
                            bad  := (ua.inf and ub.zero) or (ua.zero and ub.inf);
                            if ua.nan or ub.nan or uc.nan or bad then
                                result_r   <= QNAN;
                                flags_r(4) <= b2sl(ua.snan or ub.snan or uc.snan or bad);
                                state      <= S_DONE;
                            elsif pinf and uc.inf and psign /= uc.sign then
                                result_r   <= QNAN;
                                flags_r(4) <= '1';
                                state      <= S_DONE;
                            elsif pinf then
                                result_r <= psign & INF_MAG;
                                state    <= S_DONE;
                            elsif uc.inf then
                                result_r <= uc.sign & INF_MAG;
                                state    <= S_DONE;
                            else
                                state <= S_MUL;
                            end if;

                        when FOP_DIV =>
                            sign_r <= psign;
                            e_top  <= ua.ex - ub.ex;
                            rem_r  <= resize(ua.man, 30);
                            count  <= to_unsigned(27, 5);
                            bad    := (ua.inf and ub.inf) or (ua.zero and ub.zero);
                            if ua.nan or ub.nan or bad then
                                result_r   <= QNAN;
                                flags_r(4) <= b2sl(ua.snan or ub.snan or bad);
                                state      <= S_DONE;
                            elsif ua.inf then
                                result_r <= psign & INF_MAG;
                                state    <= S_DONE;
                            elsif ub.zero then
                                result_r   <= psign & INF_MAG;
                                flags_r(3) <= '1';
                                state      <= S_DONE;
                            elsif ua.zero or ub.inf then
                                result_r <= psign & ZERO_MAG;
                                state    <= S_DONE;
                            else
                                state <= S_DIV;
                            end if;

                        when FOP_SQRT =>
                            sign_r <= '0';
                            e_top  <= shift_right(ua.ex, 1);
                            rem_r  <= (others => '0');
                            count  <= to_unsigned(26, 5);
                            rad_r  <= (others => '0');
                            if ua.ex(0) = '1' then
                                rad_r(51 downto 28) <= ua.man;
                            else
                                rad_r(50 downto 27) <= ua.man;
                            end if;
                            if ua.nan then
                                result_r   <= QNAN;
                                flags_r(4) <= b2sl(ua.snan);
                                state      <= S_DONE;
                            elsif ua.zero then
                                result_r <= a_r;
                                state    <= S_DONE;
                            elsif ua.sign = '1' then
                                result_r   <= QNAN;
                                flags_r(4) <= '1';
                                state      <= S_DONE;
                            elsif ua.inf then
                                result_r <= a_r;
                                state    <= S_DONE;
                            else
                                state <= S_SQRT;
                            end if;

                        when FOP_F2I =>
                            sign_r <= ua.sign;
                            if ua.nan then
                                result_r   <= saturate('0', uns_r);
                                flags_r(4) <= '1';
                                state      <= S_DONE;
                            elsif ua.zero then
                                result_r <= (others => '0');
                                state    <= S_DONE;
                            elsif ua.inf or ua.ex > 31 then
                                result_r   <= saturate(ua.sign, uns_r);
                                flags_r(4) <= '1';
                                state      <= S_DONE;
                            else
                                state <= S_CVT1;
                            end if;

                        when FOP_I2F =>
                            mag := unsigned(a_r);
                            sign_r <= '0';
                            if uns_r = '0' and a_r(31) = '1' then
                                mag := (not mag) + 1;
                                sign_r <= '1';
                            end if;
                            sig_r <= (others => '0');
                            sig_r(52 downto 21) <= mag;
                            e_top <= to_signed(31, 12);
                            if mag = 0 then
                                result_r <= (others => '0');
                                state    <= S_DONE;
                            else
                                state <= S_NORM;
                            end if;
                    end case;

                when S_MUL =>
                    prod  <= ma * mb;
                    state <= S_ALIGN;

                when S_ALIGN =>
                    -- Both operands use the format value = X * 2**(exponent - 46).
                    cx := (others => '0');
                    if c_zero = '0' then
                        cx(46 downto 23) := mc;
                    end if;
                    if p_zero = '1' then
                        big_r   <= cx & "0000";
                        small_r <= (others => '0');
                        s_big   <= sc;
                        s_small <= sp;
                        e_top   <= ec + 2;
                    elsif c_zero = '1' then
                        big_r   <= prod & "0000";
                        small_r <= (others => '0');
                        s_big   <= sp;
                        s_small <= sc;
                        e_top   <= ep + 2;
                    elsif ep >= ec then
                        dist    := to_integer(ep - ec);
                        big_r   <= prod & "0000";
                        small_r <= shift_right_jam(cx & "0000", dist);
                        s_big   <= sp;
                        s_small <= sc;
                        e_top   <= ep + 2;
                    else
                        dist    := to_integer(ec - ep);
                        big_r   <= cx & "0000";
                        small_r <= shift_right_jam(prod & "0000", dist);
                        s_big   <= sc;
                        s_small <= sp;
                        e_top   <= ec + 2;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    sign_r <= s_big;
                    if s_big = s_small then
                        sum := ('0' & big_r) + ('0' & small_r);
                    elsif big_r >= small_r then
                        sum := ('0' & big_r) - ('0' & small_r);
                    else
                        sum    := ('0' & small_r) - ('0' & big_r);
                        sign_r <= s_small;
                    end if;
                    sig_r <= sum;
                    if sum = 0 then
                        if s_big = s_small then
                            result_r <= s_big & ZERO_MAG;
                        else
                            result_r <= b2sl(rm_r = "010") & ZERO_MAG;
                        end if;
                        state <= S_DONE;
                    else
                        state <= S_NORM;
                    end if;

                when S_DIV =>
                    if count = 0 then
                        sig_r <= (others => '0');
                        sig_r(52 downto 26) <= q_r;
                        sig_r(0) <= b2sl(rem_r /= 0);
                        state    <= S_NORM;
                    else
                        rv := rem_r;
                        if rv >= resize(mb, 30) then
                            rv  := rv - resize(mb, 30);
                            q_r <= q_r(25 downto 0) & '1';
                        else
                            q_r <= q_r(25 downto 0) & '0';
                        end if;
                        rem_r <= shift_left(rv, 1);
                        count <= count - 1;
                    end if;

                when S_SQRT =>
                    if count = 0 then
                        sig_r <= (others => '0');
                        sig_r(52 downto 27) <= q_r(25 downto 0);
                        sig_r(0) <= b2sl(rem_r /= 0);
                        state    <= S_NORM;
                    else
                        rv    := rem_r(27 downto 0) & rad_r(51 downto 50);
                        trial := "00" & q_r(25 downto 0) & "01";
                        if rv >= trial then
                            rv  := rv - trial;
                            q_r <= q_r(25 downto 0) & '1';
                        else
                            q_r <= q_r(25 downto 0) & '0';
                        end if;
                        rem_r <= rv;
                        rad_r <= shift_left(rad_r, 2);
                        count <= count - 1;
                    end if;

                when S_NORM =>
                    lz    := count_lz(sig_r);
                    sig_r <= shift_left(sig_r, lz);
                    e_top <= e_top - lz;
                    state <= S_RND1;

                when S_RND1 =>
                    sticky := b2sl(sig_r(27 downto 0) /= 0);
                    v      := sig_r(52 downto 28) & sticky;
                    inc    := round_up(rm_r, sign_r, v(2), v(1), v(0));
                    rnd_ovf  <= '0';
                    rnd_tiny <= '0';
                    if e_top < -126 then
                        -- Tininess is detected after rounding with unbounded exponent.
                        if e_top = -127 and v(25 downto 2) = x"FFFFFF" and inc = '1' then
                            rnd_tiny <= '0';
                        else
                            rnd_tiny <= '1';
                        end if;
                        dist  := to_integer(-126 - e_top);
                        rnd_v <= shift_right_jam(v, dist);
                        rnd_e <= (others => '0');
                    else
                        rnd_v <= v;
                        rnd_e <= resize(unsigned(e_top + 127), 8);
                        if e_top > 127 then
                            rnd_ovf <= '1';
                        end if;
                    end if;
                    state <= S_RND2;

                when S_RND2 =>
                    inexact := rnd_v(1) or rnd_v(0);
                    inc     := round_up(rm_r, sign_r, rnd_v(2), rnd_v(1), rnd_v(0));
                    packed  := rnd_e & rnd_v(24 downto 2);
                    if inc = '1' then
                        packed := packed + 1;
                    end if;
                    if rnd_ovf = '1' or packed(30 downto 23) = x"FF" then
                        case rm_r is
                            when "001"  => to_inf := false;
                            when "010"  => to_inf := sign_r = '1';
                            when "011"  => to_inf := sign_r = '0';
                            when others => to_inf := true;
                        end case;
                        if to_inf then
                            result_r <= sign_r & INF_MAG;
                        else
                            result_r <= sign_r & MAX_MAG;
                        end if;
                        flags_r <= "00101";
                    else
                        result_r   <= sign_r & std_logic_vector(packed);
                        flags_r(1) <= rnd_tiny and inexact;
                        flags_r(0) <= inexact;
                    end if;
                    state <= S_DONE;

                when S_CVT1 =>
                    if ea >= 0 then
                        fx    := shift_left(resize(ma, 55), to_integer(unsigned(ea(4 downto 0))));
                        int_r <= fx(54 downto 23);
                        int_g <= fx(22);
                        int_s <= b2sl(fx(21 downto 0) /= 0);
                    else
                        int_r <= (others => '0');
                        if ea = -1 then
                            int_g <= '1';
                            int_s <= b2sl(ma(22 downto 0) /= 0);
                        else
                            int_g <= '0';
                            int_s <= '1';
                        end if;
                    end if;
                    state <= S_CVT2;

                when S_CVT2 =>
                    inc := round_up(rm_r, sign_r, int_r(0), int_g, int_s);
                    t33 := '0' & int_r;
                    if inc = '1' then
                        t33 := t33 + 1;
                    end if;
                    if uns_r = '1' then
                        if sign_r = '1' then
                            bad := t33 /= 0;
                        else
                            bad := t33(32) = '1';
                        end if;
                    else
                        if sign_r = '1' then
                            bad := t33(32) = '1' or (t33(31) = '1' and t33(30 downto 0) /= 0);
                        else
                            bad := t33(32) = '1' or t33(31) = '1';
                        end if;
                    end if;
                    if bad then
                        result_r   <= saturate(sign_r, uns_r);
                        flags_r(4) <= '1';
                    else
                        mag := t33(31 downto 0);
                        if sign_r = '1' then
                            mag := (not mag) + 1;
                        end if;
                        result_r   <= std_logic_vector(mag);
                        flags_r(0) <= int_g or int_s;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Machine-mode CSR unit
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        csr_en      : in  std_logic;
        csr_wr_req  : in  std_logic;
        csr_func    : in  std_logic_vector(1 downto 0);
        csr_addr    : in  std_logic_vector(11 downto 0);
        csr_operand : in  std_logic_vector(31 downto 0);
        csr_rdata   : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        trap        : in  std_logic;
        trap_cause  : in  std_logic_vector(3 downto 0);
        trap_tval   : in  std_logic_vector(31 downto 0);
        trap_pc     : in  std_logic_vector(31 downto 0);
        mret        : in  std_logic;
        retire      : in  std_logic;
        fp_dirty    : in  std_logic;
        fp_flags    : in  std_logic_vector(4 downto 0);
        frm_out     : out std_logic_vector(2 downto 0);
        fs_out      : out std_logic_vector(1 downto 0);
        mtvec_out   : out std_logic_vector(31 downto 0);
        mepc_out    : out std_logic_vector(31 downto 0)
    );
end entity;

architecture rtl of csr_unit is
    -- MXL=32, extensions B, C, F, I, M
    constant MISA_VALUE : std_logic_vector(31 downto 0) := x"40001126";

    signal fflags   : std_logic_vector(4 downto 0);
    signal frm      : std_logic_vector(2 downto 0);
    signal mie_bit  : std_logic;
    signal mpie_bit : std_logic;
    signal fs       : std_logic_vector(1 downto 0);
    signal mtvec    : std_logic_vector(31 downto 0);
    signal mscratch : std_logic_vector(31 downto 0);
    signal mepc     : std_logic_vector(31 downto 0);
    signal mcause   : std_logic_vector(31 downto 0);
    signal mtval    : std_logic_vector(31 downto 0);
    signal mcycle   : unsigned(63 downto 0);
    signal minstret : unsigned(63 downto 0);
    signal rdata    : std_logic_vector(31 downto 0);
    signal wdata    : std_logic_vector(31 downto 0);
begin
    frm_out   <= frm;
    fs_out    <= fs;
    mtvec_out <= mtvec;
    mepc_out  <= mepc;
    csr_rdata <= rdata;

    process(all)
        variable r      : std_logic_vector(31 downto 0);
        variable exists : std_logic;
        variable is_fcsr : std_logic;
        variable n      : natural range 0 to 4095;
    begin
        r       := (others => '0');
        exists  := '1';
        is_fcsr := '0';
        n       := to_integer(unsigned(csr_addr));

        case csr_addr is
            when x"001" =>
                r(4 downto 0) := fflags;
                is_fcsr       := '1';
            when x"002" =>
                r(2 downto 0) := frm;
                is_fcsr       := '1';
            when x"003" =>
                r(7 downto 5) := frm;
                r(4 downto 0) := fflags;
                is_fcsr       := '1';
            when x"300" =>
                -- Only MIE, MPIE, MPP and FS are visible; other bits read as zero.
                r(3)            := mie_bit;
                r(7)            := mpie_bit;
                r(12 downto 11) := "11";
                r(14 downto 13) := fs;
            when x"301" => r := MISA_VALUE;
            when x"304" | x"344" | x"310" | x"320" =>
                null;  -- mie, mip, mstatush, mcountinhibit: hardwired to zero
            when x"305" => r := mtvec;
            when x"340" => r := mscratch;
            when x"341" => r := mepc;
            when x"342" => r := mcause;
            when x"343" => r := mtval;
            when x"B00" | x"C00" => r := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => r := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => r := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => r := std_logic_vector(minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" =>
                null;  -- machine information registers: zero
            when others =>
                -- mhpmcounter3..31(h) and mhpmevent3..31 are hardwired to zero
                if (n >= 16#B03# and n <= 16#B1F#) or
                   (n >= 16#B83# and n <= 16#B9F#) or
                   (n >= 16#323# and n <= 16#33F#) then
                    exists := '1';
                else
                    exists := '0';
                end if;
        end case;

        rdata <= r;

        csr_illegal <= '0';
        if exists = '0' then
            csr_illegal <= '1';
        elsif is_fcsr = '1' and fs = "00" then
            csr_illegal <= '1';
        elsif csr_wr_req = '1' and csr_addr(11 downto 10) = "11" then
            csr_illegal <= '1';
        end if;

        case csr_func is
            when "10"   => wdata <= r or csr_operand;
            when "11"   => wdata <= r and (not csr_operand);
            when others => wdata <= csr_operand;
        end case;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            fflags   <= (others => '0');
            frm      <= (others => '0');
            mie_bit  <= '0';
            mpie_bit <= '0';
            fs       <= "01";
            mtvec    <= (others => '0');
            mscratch <= (others => '0');
            mepc     <= (others => '0');
            mcause   <= (others => '0');
            mtval    <= (others => '0');
            mcycle   <= (others => '0');
            minstret <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            if retire = '1' then
                minstret <= minstret + 1;
            end if;

            fflags <= fflags or fp_flags;
            if fp_dirty = '1' or (fflags or fp_flags) /= fflags then
                fs <= "11";
            end if;

            if csr_en = '1' and csr_wr_req = '1' then
                case csr_addr is
                    when x"001" =>
                        fflags <= wdata(4 downto 0);
                        fs     <= "11";
                    when x"002" =>
                        frm <= wdata(2 downto 0);
                        fs  <= "11";
                    when x"003" =>
                        fflags <= wdata(4 downto 0);
                        frm    <= wdata(7 downto 5);
                        fs     <= "11";
                    when x"300" =>
                        mie_bit  <= wdata(3);
                        mpie_bit <= wdata(7);
                        fs       <= wdata(14 downto 13);
                    when x"305" =>
                        mtvec(31 downto 2) <= wdata(31 downto 2);
                        -- WARL: reserved modes (2, 3) keep the previous mode
                        if wdata(1) = '0' then
                            mtvec(1 downto 0) <= wdata(1 downto 0);
                        end if;
                    when x"340" => mscratch <= wdata;
                    when x"341" => mepc     <= wdata(31 downto 1) & '0';
                    when x"342" => mcause   <= wdata;
                    when x"343" => mtval    <= wdata;
                    when x"B00" => mcycle   <= mcycle(63 downto 32) & unsigned(wdata);
                    when x"B80" => mcycle   <= unsigned(wdata) & mcycle(31 downto 0);
                    when x"B02" => minstret <= minstret(63 downto 32) & unsigned(wdata);
                    when x"B82" => minstret <= unsigned(wdata) & minstret(31 downto 0);
                    when others => null;
                end case;
            end if;

            if trap = '1' then
                mepc     <= trap_pc(31 downto 1) & '0';
                mcause   <= x"0000000" & trap_cause;
                mtval    <= trap_tval;
                mpie_bit <= mie_bit;
                mie_bit  <= '0';
            elsif mret = '1' then
                mie_bit  <= mpie_bit;
                mpie_bit <= '1';
            end if;
        end if;
    end process;
end architecture;

--------------------------------------------------------------------------------
-- Top level
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cpu_pkg.all;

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

    -- IF
    signal pc            : std_logic_vector(31 downto 0);
    signal if_seq        : std_logic_vector(31 downto 0);
    signal if_instr      : std_logic_vector(31 downto 0);
    signal if_raw        : std_logic_vector(31 downto 0);
    signal if_compressed : std_logic;

    -- IF/ID
    signal ifid_valid : std_logic;
    signal ifid_instr : std_logic_vector(31 downto 0);
    signal ifid_raw   : std_logic_vector(31 downto 0);
    signal ifid_pc    : std_logic_vector(31 downto 0);
    signal ifid_seq   : std_logic_vector(31 downto 0);

    -- ID
    signal id_ctrl  : ctrl_t;
    signal id_rs1   : std_logic_vector(4 downto 0);
    signal id_rs2   : std_logic_vector(4 downto 0);
    signal id_rs3   : std_logic_vector(4 downto 0);
    signal id_x1    : std_logic_vector(31 downto 0);
    signal id_x2    : std_logic_vector(31 downto 0);
    signal id_f1    : std_logic_vector(31 downto 0);
    signal id_f2    : std_logic_vector(31 downto 0);
    signal id_f3    : std_logic_vector(31 downto 0);
    signal load_use : std_logic;

    -- ID/EX
    signal idex_valid : std_logic;
    signal idex_ctrl  : ctrl_t;
    signal idex_raw   : std_logic_vector(31 downto 0);
    signal idex_pc    : std_logic_vector(31 downto 0);
    signal idex_seq   : std_logic_vector(31 downto 0);
    signal idex_rs1   : std_logic_vector(4 downto 0);
    signal idex_rs2   : std_logic_vector(4 downto 0);
    signal idex_rs3   : std_logic_vector(4 downto 0);
    signal idex_rd    : std_logic_vector(4 downto 0);
    signal idex_x1    : std_logic_vector(31 downto 0);
    signal idex_x2    : std_logic_vector(31 downto 0);
    signal idex_f1    : std_logic_vector(31 downto 0);
    signal idex_f2    : std_logic_vector(31 downto 0);
    signal idex_f3    : std_logic_vector(31 downto 0);

    -- EX
    signal ex_x1          : std_logic_vector(31 downto 0);
    signal ex_x2          : std_logic_vector(31 downto 0);
    signal ex_f1          : std_logic_vector(31 downto 0);
    signal ex_f2          : std_logic_vector(31 downto 0);
    signal ex_f3          : std_logic_vector(31 downto 0);
    signal ex_alu_a       : std_logic_vector(31 downto 0);
    signal ex_alu_b       : std_logic_vector(31 downto 0);
    signal ex_alu_res     : std_logic_vector(31 downto 0);
    signal ex_mul_res     : std_logic_vector(31 downto 0);
    signal ex_div_res     : std_logic_vector(31 downto 0);
    signal ex_div_req     : std_logic;
    signal ex_div_done    : std_logic;
    signal ex_fpu_a       : std_logic_vector(31 downto 0);
    signal ex_fpu_res     : std_logic_vector(31 downto 0);
    signal ex_fpu_flags   : std_logic_vector(4 downto 0);
    signal ex_fpu_req     : std_logic;
    signal ex_fpu_done    : std_logic;
    signal ex_misc_a      : std_logic_vector(31 downto 0);
    signal ex_misc_res    : std_logic_vector(31 downto 0);
    signal ex_misc_flags  : std_logic_vector(4 downto 0);
    signal ex_rm          : std_logic_vector(2 downto 0);
    signal ex_addr        : std_logic_vector(31 downto 0);
    signal ex_result      : std_logic_vector(31 downto 0);
    signal ex_store_data  : std_logic_vector(31 downto 0);
    signal ex_taken       : std_logic;
    signal ex_trap        : std_logic;
    signal ex_cause       : std_logic_vector(3 downto 0);
    signal ex_tval        : std_logic_vector(31 downto 0);
    signal ex_stall       : std_logic;
    signal ex_commit      : std_logic;
    signal redirect       : std_logic;
    signal redirect_pc    : std_logic_vector(31 downto 0);

    -- CSR interface
    signal csr_en       : std_logic;
    signal csr_wr_req   : std_logic;
    signal csr_operand  : std_logic_vector(31 downto 0);
    signal csr_rdata    : std_logic_vector(31 downto 0);
    signal csr_illegal  : std_logic;
    signal csr_mret     : std_logic;
    signal csr_fp_dirty : std_logic;
    signal csr_fp_flags : std_logic_vector(4 downto 0);
    signal csr_frm      : std_logic_vector(2 downto 0);
    signal csr_fs       : std_logic_vector(1 downto 0);
    signal csr_mtvec    : std_logic_vector(31 downto 0);
    signal csr_mepc     : std_logic_vector(31 downto 0);

    -- EX/MEM
    signal exmem_reg_write  : std_logic;
    signal exmem_freg_write : std_logic;
    signal exmem_mem_read   : std_logic;
    signal exmem_mem_write  : std_logic;
    signal exmem_funct3     : std_logic_vector(2 downto 0);
    signal exmem_rd         : std_logic_vector(4 downto 0);
    signal exmem_result     : std_logic_vector(31 downto 0);
    signal exmem_store_data : std_logic_vector(31 downto 0);

    -- MEM
    signal mem_wb_data : std_logic_vector(31 downto 0);

    -- MEM/WB
    signal memwb_reg_write  : std_logic;
    signal memwb_freg_write : std_logic;
    signal memwb_rd         : std_logic_vector(4 downto 0);
    signal memwb_data       : std_logic_vector(31 downto 0);

begin

    ----------------------------------------------------------------------------
    -- IF
    ----------------------------------------------------------------------------
    instr_addr <= pc;

    u_decompressor : entity work.rvc_decompressor
        port map(
            instr_in      => instr_data,
            instr_out     => if_instr,
            raw_out       => if_raw,
            is_compressed => if_compressed);

    if_seq <= std_logic_vector(unsigned(pc) + 2) when if_compressed = '1' else
              std_logic_vector(unsigned(pc) + 4);

    ----------------------------------------------------------------------------
    -- ID
    ----------------------------------------------------------------------------
    id_rs1 <= ifid_instr(19 downto 15);
    id_rs2 <= ifid_instr(24 downto 20);
    id_rs3 <= ifid_instr(31 downto 27);

    u_decoder : entity work.decoder
        port map(
            instr => ifid_instr,
            ctrl  => id_ctrl);

    u_int_regfile : entity work.int_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb_reg_write,
            waddr  => memwb_rd,
            wdata  => memwb_data,
            raddr1 => id_rs1,
            raddr2 => id_rs2,
            rdata1 => id_x1,
            rdata2 => id_x2);

    u_fp_regfile : entity work.fp_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb_freg_write,
            waddr  => memwb_rd,
            wdata  => memwb_data,
            raddr1 => id_rs1,
            raddr2 => id_rs2,
            raddr3 => id_rs3,
            rdata1 => id_f1,
            rdata2 => id_f2,
            rdata3 => id_f3);

    process(all)
        variable hit : std_logic;
    begin
        hit := '0';
        if idex_ctrl.reg_write = '1' then
            if (id_ctrl.use_rs1 = '1' and id_rs1 = idex_rd) or
               (id_ctrl.use_rs2 = '1' and id_rs2 = idex_rd) then
                hit := '1';
            end if;
        end if;
        if idex_ctrl.freg_write = '1' then
            if (id_ctrl.use_fs1 = '1' and id_rs1 = idex_rd) or
               (id_ctrl.use_fs2 = '1' and id_rs2 = idex_rd) or
               (id_ctrl.use_fs3 = '1' and id_rs3 = idex_rd) then
                hit := '1';
            end if;
        end if;
        load_use <= hit and ifid_valid and idex_valid and idex_ctrl.mem_read;
    end process;

    ----------------------------------------------------------------------------
    -- EX: operand forwarding
    ----------------------------------------------------------------------------
    process(all)
    begin
        ex_x1 <= idex_x1;
        ex_x2 <= idex_x2;
        ex_f1 <= idex_f1;
        ex_f2 <= idex_f2;
        ex_f3 <= idex_f3;

        if exmem_reg_write = '1' and exmem_mem_read = '0' and exmem_rd = idex_rs1 then
            ex_x1 <= exmem_result;
        elsif memwb_reg_write = '1' and memwb_rd = idex_rs1 then
            ex_x1 <= memwb_data;
        end if;
        if exmem_reg_write = '1' and exmem_mem_read = '0' and exmem_rd = idex_rs2 then
            ex_x2 <= exmem_result;
        elsif memwb_reg_write = '1' and memwb_rd = idex_rs2 then
            ex_x2 <= memwb_data;
        end if;

        if exmem_freg_write = '1' and exmem_mem_read = '0' and exmem_rd = idex_rs1 then
            ex_f1 <= exmem_result;
        elsif memwb_freg_write = '1' and memwb_rd = idex_rs1 then
            ex_f1 <= memwb_data;
        end if;
        if exmem_freg_write = '1' and exmem_mem_read = '0' and exmem_rd = idex_rs2 then
            ex_f2 <= exmem_result;
        elsif memwb_freg_write = '1' and memwb_rd = idex_rs2 then
            ex_f2 <= memwb_data;
        end if;
        if exmem_freg_write = '1' and exmem_mem_read = '0' and exmem_rd = idex_rs3 then
            ex_f3 <= exmem_result;
        elsif memwb_freg_write = '1' and memwb_rd = idex_rs3 then
            ex_f3 <= memwb_data;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: execution units
    ----------------------------------------------------------------------------
    ex_alu_a <= idex_pc when idex_ctrl.a_pc = '1' else
                x"00000000" when idex_ctrl.a_zero = '1' else
                ex_x1;
    ex_alu_b <= idex_ctrl.imm when idex_ctrl.b_imm = '1' else ex_x2;

    u_alu : entity work.alu
        port map(
            op     => idex_ctrl.alu_op,
            a      => ex_alu_a,
            b      => ex_alu_b,
            result => ex_alu_res);

    u_mul : entity work.mul_unit
        port map(
            funct3 => idex_ctrl.funct3,
            a      => ex_x1,
            b      => ex_x2,
            result => ex_mul_res);

    ex_div_req <= idex_valid and idex_ctrl.is_div and (not ex_trap);

    u_div : entity work.div_unit
        port map(
            clk    => clk,
            rst    => rst,
            req    => ex_div_req,
            funct3 => idex_ctrl.funct3,
            a      => ex_x1,
            b      => ex_x2,
            busy   => open,
            done   => ex_div_done,
            result => ex_div_res);

    ex_rm      <= csr_frm when idex_ctrl.funct3 = "111" else idex_ctrl.funct3;
    ex_fpu_a   <= ex_x1 when idex_ctrl.use_rs1 = '1' else ex_f1;
    ex_misc_a  <= ex_x1 when idex_ctrl.use_rs1 = '1' else ex_f1;
    ex_fpu_req <= idex_valid and idex_ctrl.is_fpu and (not ex_trap);

    u_fpu_seq : entity work.fpu_seq
        port map(
            clk         => clk,
            rst         => rst,
            req         => ex_fpu_req,
            op          => idex_ctrl.fpu_op,
            neg_p       => idex_ctrl.neg_p,
            neg_c       => idex_ctrl.neg_c,
            is_unsigned => idex_ctrl.cvt_unsigned,
            rm          => ex_rm,
            a           => ex_fpu_a,
            b           => ex_f2,
            c           => ex_f3,
            busy        => open,
            done        => ex_fpu_done,
            result      => ex_fpu_res,
            flags       => ex_fpu_flags);

    u_fpu_misc : entity work.fpu_misc
        port map(
            op     => idex_ctrl.misc_op,
            funct3 => idex_ctrl.funct3,
            a      => ex_misc_a,
            b      => ex_f2,
            result => ex_misc_res,
            flags  => ex_misc_flags);

    -- Operands are captured by the iterative units in their first cycle, so the
    -- forwarding sources may drain while EX is stalled.
    ex_stall <= (ex_div_req and (not ex_div_done)) or (ex_fpu_req and (not ex_fpu_done));
    ex_commit <= idex_valid and (not ex_trap) and (not ex_stall);

    ex_addr       <= std_logic_vector(unsigned(ex_x1) + unsigned(idex_ctrl.imm));
    ex_store_data <= ex_f2 when idex_ctrl.use_fs2 = '1' else ex_x2;

    process(all)
    begin
        case idex_ctrl.res_sel is
            when RES_ALU  => ex_result <= ex_alu_res;
            when RES_MUL  => ex_result <= ex_mul_res;
            when RES_DIV  => ex_result <= ex_div_res;
            when RES_LINK => ex_result <= idex_seq;
            when RES_CSR  => ex_result <= csr_rdata;
            when RES_FPU  => ex_result <= ex_fpu_res;
            when RES_MISC => ex_result <= ex_misc_res;
        end case;
    end process;

    ----------------------------------------------------------------------------
    -- EX: branch decision
    ----------------------------------------------------------------------------
    process(all)
        variable t : std_logic;
    begin
        case idex_ctrl.funct3 is
            when "000"  => t := b2sl(ex_x1 = ex_x2);
            when "001"  => t := b2sl(ex_x1 /= ex_x2);
            when "100"  => t := b2sl(signed(ex_x1) < signed(ex_x2));
            when "101"  => t := b2sl(signed(ex_x1) >= signed(ex_x2));
            when "110"  => t := b2sl(unsigned(ex_x1) < unsigned(ex_x2));
            when "111"  => t := b2sl(unsigned(ex_x1) >= unsigned(ex_x2));
            when others => t := '0';
        end case;
        ex_taken <= t and idex_ctrl.branch;
    end process;

    ----------------------------------------------------------------------------
    -- EX: exception detection
    ----------------------------------------------------------------------------
    process(all)
        variable ill        : std_logic;
        variable misaligned : std_logic;
    begin
        ill := idex_ctrl.illegal;
        if idex_ctrl.is_fp = '1' and csr_fs = "00" then
            ill := '1';
        end if;
        if idex_ctrl.use_rm = '1' and (ex_rm = "101" or ex_rm = "110" or ex_rm = "111") then
            ill := '1';
        end if;
        if idex_ctrl.is_csr = '1' and csr_illegal = '1' then
            ill := '1';
        end if;

        misaligned := '0';
        if idex_ctrl.funct3(1 downto 0) = "01" then
            misaligned := ex_addr(0);
        elsif idex_ctrl.funct3(1 downto 0) = "10" then
            misaligned := ex_addr(0) or ex_addr(1);
        end if;

        ex_trap  <= '0';
        ex_cause <= "0000";
        ex_tval  <= (others => '0');
        if idex_valid = '1' then
            if ill = '1' then
                ex_trap  <= '1';
                ex_cause <= "0010";
                ex_tval  <= idex_raw;
            elsif idex_ctrl.is_ebreak = '1' then
                ex_trap  <= '1';
                ex_cause <= "0011";
                ex_tval  <= idex_pc;
            elsif idex_ctrl.is_ecall = '1' then
                ex_trap  <= '1';
                ex_cause <= "1011";
            elsif idex_ctrl.mem_read = '1' and misaligned = '1' then
                ex_trap  <= '1';
                ex_cause <= "0100";
                ex_tval  <= ex_addr;
            elsif idex_ctrl.mem_write = '1' and misaligned = '1' then
                ex_trap  <= '1';
                ex_cause <= "0110";
                ex_tval  <= ex_addr;
            end if;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: control-flow redirection (trap > MRET > jumps > taken branch)
    ----------------------------------------------------------------------------
    process(all)
    begin
        redirect    <= '0';
        redirect_pc <= std_logic_vector(unsigned(idex_pc) + unsigned(idex_ctrl.imm));
        if ex_trap = '1' then
            redirect    <= '1';
            redirect_pc <= csr_mtvec(31 downto 2) & "00";
        elsif idex_valid = '1' then
            if idex_ctrl.is_mret = '1' then
                redirect    <= '1';
                redirect_pc <= csr_mepc;
            elsif idex_ctrl.jalr = '1' then
                redirect    <= '1';
                redirect_pc <= ex_addr(31 downto 1) & '0';
            elsif idex_ctrl.jal = '1' or ex_taken = '1' then
                redirect <= '1';
            end if;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: CSR unit
    ----------------------------------------------------------------------------
    csr_en      <= ex_commit and idex_ctrl.is_csr;
    csr_wr_req  <= '1' when idex_ctrl.funct3(1 downto 0) = "01" or idex_rs1 /= "00000" else '0';
    csr_operand <= x"000000" & "000" & idex_rs1 when idex_ctrl.funct3(2) = '1' else ex_x1;
    csr_mret     <= ex_commit and idex_ctrl.is_mret;
    csr_fp_dirty <= ex_commit and idex_ctrl.freg_write;

    process(all)
    begin
        csr_fp_flags <= (others => '0');
        if ex_commit = '1' then
            if idex_ctrl.res_sel = RES_FPU then
                csr_fp_flags <= ex_fpu_flags;
            elsif idex_ctrl.res_sel = RES_MISC then
                csr_fp_flags <= ex_misc_flags;
            end if;
        end if;
    end process;

    u_csr : entity work.csr_unit
        port map(
            clk         => clk,
            rst         => rst,
            csr_en      => csr_en,
            csr_wr_req  => csr_wr_req,
            csr_func    => idex_ctrl.funct3(1 downto 0),
            csr_addr    => idex_ctrl.imm(11 downto 0),
            csr_operand => csr_operand,
            csr_rdata   => csr_rdata,
            csr_illegal => csr_illegal,
            trap        => ex_trap,
            trap_cause  => ex_cause,
            trap_tval   => ex_tval,
            trap_pc     => idex_pc,
            mret        => csr_mret,
            retire      => ex_commit,
            fp_dirty    => csr_fp_dirty,
            fp_flags    => csr_fp_flags,
            frm_out     => csr_frm,
            fs_out      => csr_fs,
            mtvec_out   => csr_mtvec,
            mepc_out    => csr_mepc);

    ----------------------------------------------------------------------------
    -- MEM
    ----------------------------------------------------------------------------
    data_addr       <= exmem_result;
    data_write      <= exmem_mem_write;
    data_width      <= exmem_funct3(1 downto 0);
    data_write_data <= exmem_store_data;

    process(all)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case exmem_result(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;
        if exmem_result(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;

        if exmem_mem_read = '1' then
            case exmem_funct3 is
                when "000"  => mem_wb_data <= std_logic_vector(resize(signed(byte_v), 32));
                when "001"  => mem_wb_data <= std_logic_vector(resize(signed(half_v), 32));
                when "100"  => mem_wb_data <= x"000000" & byte_v;
                when "101"  => mem_wb_data <= x"0000" & half_v;
                when others => mem_wb_data <= data_read_data;
            end case;
        else
            mem_wb_data <= exmem_result;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- Pipeline registers
    ----------------------------------------------------------------------------
    process(clk, rst)
    begin
        if rst = '1' then
            pc               <= (others => '0');
            ifid_valid       <= '0';
            ifid_instr       <= x"00000013";
            ifid_raw         <= x"00000013";
            ifid_pc          <= (others => '0');
            ifid_seq         <= (others => '0');
            idex_valid       <= '0';
            idex_ctrl        <= CTRL_NOP;
            idex_raw         <= x"00000013";
            idex_pc          <= (others => '0');
            idex_seq         <= (others => '0');
            idex_rs1         <= (others => '0');
            idex_rs2         <= (others => '0');
            idex_rs3         <= (others => '0');
            idex_rd          <= (others => '0');
            idex_x1          <= (others => '0');
            idex_x2          <= (others => '0');
            idex_f1          <= (others => '0');
            idex_f2          <= (others => '0');
            idex_f3          <= (others => '0');
            exmem_reg_write  <= '0';
            exmem_freg_write <= '0';
            exmem_mem_read   <= '0';
            exmem_mem_write  <= '0';
            exmem_funct3     <= (others => '0');
            exmem_rd         <= (others => '0');
            exmem_result     <= (others => '0');
            exmem_store_data <= (others => '0');
            memwb_reg_write  <= '0';
            memwb_freg_write <= '0';
            memwb_rd         <= (others => '0');
            memwb_data       <= (others => '0');
        elsif rising_edge(clk) then
            -- PC and IF/ID
            if redirect = '1' then
                pc         <= redirect_pc;
                ifid_valid <= '0';
                ifid_instr <= x"00000013";
            elsif ex_stall = '0' and load_use = '0' then
                pc         <= if_seq;
                ifid_valid <= '1';
                ifid_instr <= if_instr;
                ifid_raw   <= if_raw;
                ifid_pc    <= pc;
                ifid_seq   <= if_seq;
            end if;

            -- ID/EX
            if redirect = '1' or (ex_stall = '0' and (load_use = '1' or ifid_valid = '0')) then
                idex_valid <= '0';
                idex_ctrl  <= CTRL_NOP;
            elsif ex_stall = '0' then
                idex_valid <= '1';
                idex_ctrl  <= id_ctrl;
                idex_raw   <= ifid_raw;
                idex_pc    <= ifid_pc;
                idex_seq   <= ifid_seq;
                idex_rs1   <= id_rs1;
                idex_rs2   <= id_rs2;
                idex_rs3   <= id_rs3;
                idex_rd    <= ifid_instr(11 downto 7);
                idex_x1    <= id_x1;
                idex_x2    <= id_x2;
                idex_f1    <= id_f1;
                idex_f2    <= id_f2;
                idex_f3    <= id_f3;
            end if;

            -- EX/MEM: a bubble is inserted on stall, trap or invalid instruction
            exmem_reg_write  <= ex_commit and idex_ctrl.reg_write;
            exmem_freg_write <= ex_commit and idex_ctrl.freg_write;
            exmem_mem_read   <= ex_commit and idex_ctrl.mem_read;
            exmem_mem_write  <= ex_commit and idex_ctrl.mem_write;
            exmem_funct3     <= idex_ctrl.funct3;
            exmem_rd         <= idex_rd;
            exmem_result     <= ex_result;
            exmem_store_data <= ex_store_data;

            -- MEM/WB
            memwb_reg_write  <= exmem_reg_write;
            memwb_freg_write <= exmem_freg_write;
            memwb_rd         <= exmem_rd;
            memwb_data       <= mem_wb_data;
        end if;
    end process;

end architecture;
