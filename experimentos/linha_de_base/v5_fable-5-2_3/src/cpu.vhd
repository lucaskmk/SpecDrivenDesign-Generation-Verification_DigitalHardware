library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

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

    subtype word is std_logic_vector(31 downto 0);
    subtype ridx is std_logic_vector(5 downto 0);
    subtype fres is std_logic_vector(36 downto 0);
    subtype rmode is std_logic_vector(2 downto 0);
    subtype flag5 is std_logic_vector(4 downto 0);
    type reg_array is array (0 to 31) of word;

    constant ZERO32 : word := (others => '0');
    constant QNAN   : word := x"7FC00000";
    constant FONE   : word := x"3F800000";
    constant INF31  : std_logic_vector(30 downto 0) := "1111111100000000000000000000000";
    constant MAX31  : std_logic_vector(30 downto 0) := "1111111011111111111111111111111";
    constant ZERO31 : std_logic_vector(30 downto 0) := (others => '0');
    constant NOFLAG : flag5 := "00000";
    constant NVFLAG : flag5 := "10000";

    type op_t is (A_ADD, A_SUB, A_SLL, A_SLT, A_SLTU, A_XOR, A_SRL, A_SRA, A_OR, A_AND, A_PASSB,
        A_MUL, A_MULH, A_MULHSU, A_MULHU, A_DIV, A_DIVU, A_REM, A_REMU,
        A_SH1ADD, A_SH2ADD, A_SH3ADD, A_ANDN, A_ORN, A_XNOR, A_MIN, A_MINU, A_MAX, A_MAXU,
        A_ZEXTH, A_ROL, A_ROR, A_CLZ, A_CTZ, A_CPOP, A_SEXTB, A_SEXTH, A_ORCB, A_REV8,
        A_BCLR, A_BEXT, A_BINV, A_BSET, A_CZEQZ, A_CZNEZ,
        F_ADD, F_SUB, F_MUL, F_MADD, F_MSUB, F_NMSUB, F_NMADD, F_DIV, F_SQRT,
        F_SGNJ, F_SGNJN, F_SGNJX, F_MIN, F_MAX, F_EQ, F_LT, F_LE,
        F_CVTWS, F_CVTWUS, F_CVTSW, F_CVTSWU, F_MVXW, F_MVWX, F_CLASS);

    type dec_t is record
        illegal   : std_logic;
        op        : op_t;
        rs1x      : ridx;
        rs2x      : ridx;
        rs3x      : ridx;
        rdx       : ridx;
        imm       : word;
        use_pc    : std_logic;
        use_imm   : std_logic;
        is_load   : std_logic;
        is_store  : std_logic;
        is_branch : std_logic;
        is_jal    : std_logic;
        is_jalr   : std_logic;
        is_csr    : std_logic;
        is_ecall  : std_logic;
        is_ebreak : std_logic;
        is_mret   : std_logic;
        is_fp     : std_logic;
        use_rm    : std_logic;
        is_mc     : std_logic;
        f3        : std_logic_vector(2 downto 0);
    end record;

    constant DEC_NOP : dec_t := (
        illegal => '0', op => A_ADD,
        rs1x => "000000", rs2x => "000000", rs3x => "000000", rdx => "000000",
        imm => ZERO32, use_pc => '0', use_imm => '0',
        is_load => '0', is_store => '0', is_branch => '0', is_jal => '0', is_jalr => '0',
        is_csr => '0', is_ecall => '0', is_ebreak => '0', is_mret => '0',
        is_fp => '0', use_rm => '0', is_mc => '0', f3 => "000");

    type idex_t is record
        valid : std_logic;
        pc    : word;
        instr : word;
        raw   : word;
        comp  : std_logic;
        d     : dec_t;
        a     : word;
        b     : word;
        c     : word;
    end record;

    constant IDEX_NOP : idex_t := (
        valid => '0', pc => ZERO32, instr => ZERO32, raw => ZERO32, comp => '0',
        d => DEC_NOP, a => ZERO32, b => ZERO32, c => ZERO32);

    type exmem_t is record
        rdx      : ridx;
        result   : word;
        sdata    : word;
        is_load  : std_logic;
        is_store : std_logic;
        f3       : std_logic_vector(2 downto 0);
    end record;

    constant EXMEM_NOP : exmem_t := (
        rdx => "000000", result => ZERO32, sdata => ZERO32,
        is_load => '0', is_store => '0', f3 => "010");

    type memwb_t is record
        rdx   : ridx;
        value : word;
    end record;

    constant MEMWB_NOP : memwb_t := (rdx => "000000", value => ZERO32);

    type mc_state_t is (MC_IDLE, MC_RUN, MC_DONE);

    ---------------------------------------------------------------------
    -- Compressed instruction expander (Zca + Zcf). Illegal -> all zeros.
    ---------------------------------------------------------------------
    function expand(ci : std_logic_vector(15 downto 0)) return word is
        variable r     : word := (others => '0');
        variable rdp   : std_logic_vector(4 downto 0);
        variable rs1p  : std_logic_vector(4 downto 0);
        variable rd    : std_logic_vector(4 downto 0);
        variable rs2   : std_logic_vector(4 downto 0);
        variable f3    : std_logic_vector(2 downto 0);
        variable quad  : std_logic_vector(1 downto 0);
        variable sel2  : std_logic_vector(1 downto 0);
        variable sel3  : std_logic_vector(1 downto 0);
        variable i6    : std_logic_vector(5 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable j12   : std_logic_vector(11 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
        variable b9    : std_logic_vector(8 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable u7    : std_logic_vector(6 downto 0);
        variable u8    : std_logic_vector(7 downto 0);
        variable nz    : std_logic_vector(9 downto 0);
        variable a10   : std_logic_vector(9 downto 0);
        variable a12   : std_logic_vector(11 downto 0);
        variable l20   : std_logic_vector(19 downto 0);
    begin
        rdp   := "01" & ci(4 downto 2);
        rs1p  := "01" & ci(9 downto 7);
        rd    := ci(11 downto 7);
        rs2   := ci(6 downto 2);
        f3    := ci(15 downto 13);
        quad  := ci(1 downto 0);
        sel2  := ci(11 downto 10);
        sel3  := ci(6 downto 5);
        i6    := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(i6), 12));
        u7    := ci(5) & ci(12 downto 10) & ci(6) & "00";
        j12   := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        j21   := std_logic_vector(resize(signed(j12), 21));
        b9    := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13   := std_logic_vector(resize(signed(b9), 13));
        case quad is
            when "00" =>
                case f3 is
                    when "000" =>
                        nz := ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        if nz /= "0000000000" then
                            r := "00" & nz & "00010" & "000" & rdp & "0010011";
                        end if;
                    when "010" =>
                        r := "00000" & u7 & rs1p & "010" & rdp & "0000011";
                    when "011" =>
                        r := "00000" & u7 & rs1p & "010" & rdp & "0000111";
                    when "110" =>
                        r := "00000" & u7(6 downto 5) & rdp & rs1p & "010" & u7(4 downto 0) & "0100011";
                    when "111" =>
                        r := "00000" & u7(6 downto 5) & rdp & rs1p & "010" & u7(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;
            when "01" =>
                case f3 is
                    when "000" =>
                        r := imm12 & rd & "000" & rd & "0010011";
                    when "001" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12) & "00001" & "1101111";
                    when "010" =>
                        r := imm12 & "00000" & "000" & rd & "0010011";
                    when "011" =>
                        if rd = "00010" then
                            a10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                            a12 := std_logic_vector(resize(signed(a10), 12));
                            if a10 /= "0000000000" then
                                r := a12 & "00010" & "000" & "00010" & "0010011";
                            end if;
                        else
                            l20 := std_logic_vector(resize(signed(i6), 20));
                            if i6 /= "000000" then
                                r := l20 & rd & "0110111";
                            end if;
                        end if;
                    when "100" =>
                        case sel2 is
                            when "00" =>
                                if ci(12) = '0' then
                                    r := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    r := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
                                end if;
                            when "10" =>
                                r := imm12 & rs1p & "111" & rs1p & "0010011";
                            when others =>
                                if ci(12) = '0' then
                                    case sel3 is
                                        when "00" =>
                                            r := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                                        when "01" =>
                                            r := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                                        when "10" =>
                                            r := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                                        when others =>
                                            r := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                                    end case;
                                end if;
                        end case;
                    when "101" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12) & "00000" & "1101111";
                    when "110" =>
                        r := b13(12) & b13(10 downto 5) & "00000" & rs1p & "000" & b13(4 downto 1) & b13(11) & "1100011";
                    when others =>
                        r := b13(12) & b13(10 downto 5) & "00000" & rs1p & "001" & b13(4 downto 1) & b13(11) & "1100011";
                end case;
            when "10" =>
                case f3 is
                    when "000" =>
                        if ci(12) = '0' then
                            r := "0000000" & rs2 & rd & "001" & rd & "0010011";
                        end if;
                    when "010" =>
                        u8 := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        if rd /= "00000" then
                            r := "0000" & u8 & "00010" & "010" & rd & "0000011";
                        end if;
                    when "011" =>
                        u8 := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        r := "0000" & u8 & "00010" & "010" & rd & "0000111";
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then
                                    r := "000000000000" & rd & "000" & "00000" & "1100111";
                                end if;
                            else
                                r := "0000000" & rs2 & "00000" & "000" & rd & "0110011";
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    r := x"00100073";
                                else
                                    r := "000000000000" & rd & "000" & "00001" & "1100111";
                                end if;
                            else
                                r := "0000000" & rs2 & rd & "000" & rd & "0110011";
                            end if;
                        end if;
                    when "110" =>
                        u8 := ci(8 downto 7) & ci(12 downto 9) & "00";
                        r := "0000" & u8(7 downto 5) & rs2 & "00010" & "010" & u8(4 downto 0) & "0100011";
                    when "111" =>
                        u8 := ci(8 downto 7) & ci(12 downto 9) & "00";
                        r := "0000" & u8(7 downto 5) & rs2 & "00010" & "010" & u8(4 downto 0) & "0100111";
                    when others =>
                        null;
                end case;
            when others =>
                null;
        end case;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Instruction decoder (32-bit canonical instructions)
    ---------------------------------------------------------------------
    function decode(i : word) return dec_t is
        variable d     : dec_t := DEC_NOP;
        variable opc   : std_logic_vector(6 downto 0);
        variable f3    : std_logic_vector(2 downto 0);
        variable f7    : std_logic_vector(6 downto 0);
        variable rs1   : std_logic_vector(4 downto 0);
        variable rs2   : std_logic_vector(4 downto 0);
        variable rd    : std_logic_vector(4 downto 0);
        variable s12   : std_logic_vector(11 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
        variable imm_i : word;
        variable imm_s : word;
        variable imm_b : word;
        variable imm_u : word;
        variable imm_j : word;
    begin
        opc := i(6 downto 0);
        f3  := i(14 downto 12);
        f7  := i(31 downto 25);
        rs1 := i(19 downto 15);
        rs2 := i(24 downto 20);
        rd  := i(11 downto 7);
        s12 := i(31 downto 25) & i(11 downto 7);
        b13 := i(31) & i(7) & i(30 downto 25) & i(11 downto 8) & '0';
        j21 := i(31) & i(19 downto 12) & i(20) & i(30 downto 21) & '0';
        imm_i := std_logic_vector(resize(signed(i(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(s12), 32));
        imm_b := std_logic_vector(resize(signed(b13), 32));
        imm_u := i(31 downto 12) & "000000000000";
        imm_j := std_logic_vector(resize(signed(j21), 32));
        d.f3 := f3;
        case opc is
            when "0110111" =>
                d.op := A_PASSB; d.use_imm := '1'; d.imm := imm_u; d.rdx := '0' & rd;
            when "0010111" =>
                d.op := A_ADD; d.use_pc := '1'; d.use_imm := '1'; d.imm := imm_u; d.rdx := '0' & rd;
            when "1101111" =>
                d.is_jal := '1'; d.imm := imm_j; d.rdx := '0' & rd;
            when "1100111" =>
                if f3 = "000" then
                    d.is_jalr := '1'; d.imm := imm_i; d.rs1x := '0' & rs1; d.rdx := '0' & rd;
                else
                    d.illegal := '1';
                end if;
            when "1100011" =>
                if f3 = "010" or f3 = "011" then
                    d.illegal := '1';
                else
                    d.is_branch := '1'; d.imm := imm_b; d.rs1x := '0' & rs1; d.rs2x := '0' & rs2;
                end if;
            when "0000011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101" then
                    d.is_load := '1'; d.use_imm := '1'; d.imm := imm_i;
                    d.rs1x := '0' & rs1; d.rdx := '0' & rd;
                else
                    d.illegal := '1';
                end if;
            when "0100011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    d.is_store := '1'; d.use_imm := '1'; d.imm := imm_s;
                    d.rs1x := '0' & rs1; d.rs2x := '0' & rs2;
                else
                    d.illegal := '1';
                end if;
            when "0010011" =>
                d.rs1x := '0' & rs1; d.rdx := '0' & rd; d.imm := imm_i; d.use_imm := '1';
                case f3 is
                    when "000" => d.op := A_ADD;
                    when "010" => d.op := A_SLT;
                    when "011" => d.op := A_SLTU;
                    when "100" => d.op := A_XOR;
                    when "110" => d.op := A_OR;
                    when "111" => d.op := A_AND;
                    when "001" =>
                        case f7 is
                            when "0000000" => d.op := A_SLL;
                            when "0110000" =>
                                case rs2 is
                                    when "00000" => d.op := A_CLZ;
                                    when "00001" => d.op := A_CTZ;
                                    when "00010" => d.op := A_CPOP;
                                    when "00100" => d.op := A_SEXTB;
                                    when "00101" => d.op := A_SEXTH;
                                    when others  => d.illegal := '1';
                                end case;
                            when "0100100" => d.op := A_BCLR;
                            when "0110100" => d.op := A_BINV;
                            when "0010100" => d.op := A_BSET;
                            when others    => d.illegal := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => d.op := A_SRL;
                            when "0100000" => d.op := A_SRA;
                            when "0110000" => d.op := A_ROR;
                            when "0100100" => d.op := A_BEXT;
                            when "0010100" =>
                                if rs2 = "00111" then d.op := A_ORCB; else d.illegal := '1'; end if;
                            when "0110100" =>
                                if rs2 = "11000" then d.op := A_REV8; else d.illegal := '1'; end if;
                            when others => d.illegal := '1';
                        end case;
                end case;
            when "0110011" =>
                d.rs1x := '0' & rs1; d.rs2x := '0' & rs2; d.rdx := '0' & rd;
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000" => d.op := A_ADD;
                            when "001" => d.op := A_SLL;
                            when "010" => d.op := A_SLT;
                            when "011" => d.op := A_SLTU;
                            when "100" => d.op := A_XOR;
                            when "101" => d.op := A_SRL;
                            when "110" => d.op := A_OR;
                            when others => d.op := A_AND;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000" => d.op := A_SUB;
                            when "101" => d.op := A_SRA;
                            when "111" => d.op := A_ANDN;
                            when "110" => d.op := A_ORN;
                            when "100" => d.op := A_XNOR;
                            when others => d.illegal := '1';
                        end case;
                    when "0000001" =>
                        case f3 is
                            when "000" => d.op := A_MUL;
                            when "001" => d.op := A_MULH;
                            when "010" => d.op := A_MULHSU;
                            when "011" => d.op := A_MULHU;
                            when "100" => d.op := A_DIV; d.is_mc := '1';
                            when "101" => d.op := A_DIVU; d.is_mc := '1';
                            when "110" => d.op := A_REM; d.is_mc := '1';
                            when others => d.op := A_REMU; d.is_mc := '1';
                        end case;
                    when "0010000" =>
                        case f3 is
                            when "010" => d.op := A_SH1ADD;
                            when "100" => d.op := A_SH2ADD;
                            when "110" => d.op := A_SH3ADD;
                            when others => d.illegal := '1';
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100" => d.op := A_MIN;
                            when "101" => d.op := A_MINU;
                            when "110" => d.op := A_MAX;
                            when "111" => d.op := A_MAXU;
                            when others => d.illegal := '1';
                        end case;
                    when "0000100" =>
                        if f3 = "100" and rs2 = "00000" then d.op := A_ZEXTH; else d.illegal := '1'; end if;
                    when "0110000" =>
                        if f3 = "001" then d.op := A_ROL;
                        elsif f3 = "101" then d.op := A_ROR;
                        else d.illegal := '1'; end if;
                    when "0100100" =>
                        if f3 = "001" then d.op := A_BCLR;
                        elsif f3 = "101" then d.op := A_BEXT;
                        else d.illegal := '1'; end if;
                    when "0110100" =>
                        if f3 = "001" then d.op := A_BINV; else d.illegal := '1'; end if;
                    when "0010100" =>
                        if f3 = "001" then d.op := A_BSET; else d.illegal := '1'; end if;
                    when "0000111" =>
                        if f3 = "101" then d.op := A_CZEQZ;
                        elsif f3 = "111" then d.op := A_CZNEZ;
                        else d.illegal := '1'; end if;
                    when others => d.illegal := '1';
                end case;
            when "0001111" =>
                null; -- FENCE / FENCE.TSO / hints execute as NOP
            when "1110011" =>
                if f3 = "000" then
                    if i = x"00000073" then d.is_ecall := '1';
                    elsif i = x"00100073" then d.is_ebreak := '1';
                    elsif i = x"30200073" then d.is_mret := '1';
                    elsif i = x"10500073" then null; -- WFI as NOP
                    else d.illegal := '1';
                    end if;
                elsif f3 = "100" then
                    d.illegal := '1';
                else
                    d.is_csr := '1'; d.rdx := '0' & rd;
                    if f3(2) = '0' then d.rs1x := '0' & rs1; end if;
                end if;
            when "0000111" =>
                if f3 = "010" then
                    d.is_load := '1'; d.is_fp := '1'; d.use_imm := '1'; d.imm := imm_i;
                    d.rs1x := '0' & rs1; d.rdx := '1' & rd;
                else
                    d.illegal := '1';
                end if;
            when "0100111" =>
                if f3 = "010" then
                    d.is_store := '1'; d.is_fp := '1'; d.use_imm := '1'; d.imm := imm_s;
                    d.rs1x := '0' & rs1; d.rs2x := '1' & rs2;
                else
                    d.illegal := '1';
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                if i(26 downto 25) = "00" then
                    d.is_fp := '1'; d.use_rm := '1';
                    d.rs1x := '1' & rs1; d.rs2x := '1' & rs2; d.rs3x := '1' & i(31 downto 27);
                    d.rdx := '1' & rd;
                    if opc = "1000011" then d.op := F_MADD;
                    elsif opc = "1000111" then d.op := F_MSUB;
                    elsif opc = "1001011" then d.op := F_NMSUB;
                    else d.op := F_NMADD;
                    end if;
                else
                    d.illegal := '1';
                end if;
            when "1010011" =>
                d.is_fp := '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        d.rs1x := '1' & rs1; d.rs2x := '1' & rs2; d.rdx := '1' & rd; d.use_rm := '1';
                        if f7 = "0000000" then d.op := F_ADD;
                        elsif f7 = "0000100" then d.op := F_SUB;
                        elsif f7 = "0001000" then d.op := F_MUL;
                        else d.op := F_DIV; d.is_mc := '1';
                        end if;
                    when "0101100" =>
                        if rs2 = "00000" then
                            d.rs1x := '1' & rs1; d.rdx := '1' & rd; d.use_rm := '1';
                            d.op := F_SQRT; d.is_mc := '1';
                        else
                            d.illegal := '1';
                        end if;
                    when "0010000" =>
                        d.rs1x := '1' & rs1; d.rs2x := '1' & rs2; d.rdx := '1' & rd;
                        if f3 = "000" then d.op := F_SGNJ;
                        elsif f3 = "001" then d.op := F_SGNJN;
                        elsif f3 = "010" then d.op := F_SGNJX;
                        else d.illegal := '1'; end if;
                    when "0010100" =>
                        d.rs1x := '1' & rs1; d.rs2x := '1' & rs2; d.rdx := '1' & rd;
                        if f3 = "000" then d.op := F_MIN;
                        elsif f3 = "001" then d.op := F_MAX;
                        else d.illegal := '1'; end if;
                    when "1010000" =>
                        d.rs1x := '1' & rs1; d.rs2x := '1' & rs2; d.rdx := '0' & rd;
                        if f3 = "010" then d.op := F_EQ;
                        elsif f3 = "001" then d.op := F_LT;
                        elsif f3 = "000" then d.op := F_LE;
                        else d.illegal := '1'; end if;
                    when "1100000" =>
                        d.rs1x := '1' & rs1; d.rdx := '0' & rd; d.use_rm := '1';
                        if rs2 = "00000" then d.op := F_CVTWS;
                        elsif rs2 = "00001" then d.op := F_CVTWUS;
                        else d.illegal := '1'; end if;
                    when "1101000" =>
                        d.rs1x := '0' & rs1; d.rdx := '1' & rd; d.use_rm := '1';
                        if rs2 = "00000" then d.op := F_CVTSW;
                        elsif rs2 = "00001" then d.op := F_CVTSWU;
                        else d.illegal := '1'; end if;
                    when "1110000" =>
                        d.rs1x := '1' & rs1; d.rdx := '0' & rd;
                        if rs2 = "00000" and f3 = "000" then d.op := F_MVXW;
                        elsif rs2 = "00000" and f3 = "001" then d.op := F_CLASS;
                        else d.illegal := '1'; end if;
                    when "1111000" =>
                        d.rs1x := '0' & rs1; d.rdx := '1' & rd;
                        if rs2 = "00000" and f3 = "000" then d.op := F_MVWX;
                        else d.illegal := '1'; end if;
                    when others =>
                        d.illegal := '1';
                end case;
            when others =>
                d.illegal := '1';
        end case;
        return d;
    end function;

    ---------------------------------------------------------------------
    -- Integer ALU (single-cycle operations)
    ---------------------------------------------------------------------
    function alu(op : op_t; a : word; b : word) return word is
        variable r      : word := (others => '0');
        variable sh     : integer range 0 to 31;
        variable ma     : signed(32 downto 0);
        variable mb     : signed(32 downto 0);
        variable prod   : signed(65 downto 0);
        variable cnt    : integer range 0 to 32;
        variable onehot : word;
    begin
        sh := to_integer(unsigned(b(4 downto 0)));
        onehot := std_logic_vector(shift_left(to_unsigned(1, 32), sh));
        case op is
            when A_ADD => r := std_logic_vector(unsigned(a) + unsigned(b));
            when A_SUB => r := std_logic_vector(unsigned(a) - unsigned(b));
            when A_SLL => r := std_logic_vector(shift_left(unsigned(a), sh));
            when A_SLT => if signed(a) < signed(b) then r(0) := '1'; end if;
            when A_SLTU => if unsigned(a) < unsigned(b) then r(0) := '1'; end if;
            when A_XOR => r := a xor b;
            when A_SRL => r := std_logic_vector(shift_right(unsigned(a), sh));
            when A_SRA => r := std_logic_vector(shift_right(signed(a), sh));
            when A_OR => r := a or b;
            when A_AND => r := a and b;
            when A_PASSB => r := b;
            when A_MUL | A_MULH | A_MULHSU | A_MULHU =>
                if op = A_MULHU then
                    ma := signed(resize(unsigned(a), 33));
                else
                    ma := resize(signed(a), 33);
                end if;
                if op = A_MULHU or op = A_MULHSU then
                    mb := signed(resize(unsigned(b), 33));
                else
                    mb := resize(signed(b), 33);
                end if;
                prod := ma * mb;
                if op = A_MUL then
                    r := std_logic_vector(prod(31 downto 0));
                else
                    r := std_logic_vector(prod(63 downto 32));
                end if;
            when A_SH1ADD => r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
            when A_SH2ADD => r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
            when A_SH3ADD => r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
            when A_ANDN => r := a and (not b);
            when A_ORN => r := a or (not b);
            when A_XNOR => r := not (a xor b);
            when A_MIN => if signed(a) < signed(b) then r := a; else r := b; end if;
            when A_MINU => if unsigned(a) < unsigned(b) then r := a; else r := b; end if;
            when A_MAX => if signed(a) < signed(b) then r := b; else r := a; end if;
            when A_MAXU => if unsigned(a) < unsigned(b) then r := b; else r := a; end if;
            when A_ZEXTH => r := std_logic_vector(resize(unsigned(a(15 downto 0)), 32));
            when A_ROL => r := std_logic_vector(rotate_left(unsigned(a), sh));
            when A_ROR => r := std_logic_vector(rotate_right(unsigned(a), sh));
            when A_CLZ =>
                cnt := 32;
                for k in 0 to 31 loop
                    if a(k) = '1' then cnt := 31 - k; end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when A_CTZ =>
                cnt := 32;
                for k in 31 downto 0 loop
                    if a(k) = '1' then cnt := k; end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when A_CPOP =>
                cnt := 0;
                for k in 0 to 31 loop
                    if a(k) = '1' then cnt := cnt + 1; end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when A_SEXTB => r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
            when A_SEXTH => r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
            when A_ORCB =>
                for k in 0 to 3 loop
                    if a(8 * k + 7 downto 8 * k) /= "00000000" then
                        r(8 * k + 7 downto 8 * k) := "11111111";
                    end if;
                end loop;
            when A_REV8 => r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
            when A_BCLR => r := a and (not onehot);
            when A_BEXT => r(0) := a(sh);
            when A_BINV => r := a xor onehot;
            when A_BSET => r := a or onehot;
            when A_CZEQZ => if unsigned(b) = 0 then r := ZERO32; else r := a; end if;
            when A_CZNEZ => if unsigned(b) /= 0 then r := ZERO32; else r := a; end if;
            when others => r := ZERO32;
        end case;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Forwarding / register read helpers
    ---------------------------------------------------------------------
    function fwd(idx : ridx; rv : word; m_rdx : ridx; m_val : word;
                 w_rdx : ridx; w_val : word) return word is
    begin
        if idx /= "000000" and m_rdx = idx then
            return m_val;
        elsif idx /= "000000" and w_rdx = idx then
            return w_val;
        else
            return rv;
        end if;
    end function;

    function rfsel(idx : ridx; xv : word; fv : word; w_rdx : ridx; w_val : word) return word is
    begin
        if idx = "000000" then
            return ZERO32;
        elsif w_rdx = idx then
            return w_val;
        elsif idx(5) = '1' then
            return fv;
        else
            return xv;
        end if;
    end function;

    ---------------------------------------------------------------------
    -- Floating-point helpers (binary32, integer-only arithmetic)
    ---------------------------------------------------------------------
    function pk(r : word; f : flag5) return fres is
    begin
        return r & f;
    end function;

    function f_nan(x : word) return boolean is
    begin
        return x(30 downto 23) = "11111111" and unsigned(x(22 downto 0)) /= 0;
    end function;

    function f_snan(x : word) return boolean is
    begin
        return f_nan(x) and x(22) = '0';
    end function;

    function f_inf(x : word) return boolean is
    begin
        return x(30 downto 23) = "11111111" and unsigned(x(22 downto 0)) = 0;
    end function;

    function f_zero(x : word) return boolean is
    begin
        return unsigned(x(30 downto 0)) = 0;
    end function;

    function f_lt(a : word; b : word) return boolean is
    begin
        if f_zero(a) and f_zero(b) then
            return false;
        elsif a(31) /= b(31) then
            return a(31) = '1';
        elsif a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            return unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
    end function;

    function f_eq(a : word; b : word) return boolean is
    begin
        return (a = b) or (f_zero(a) and f_zero(b));
    end function;

    -- Unpack to a normalized 24-bit significand and unbiased exponent
    procedure funpack(x : in word; m : out unsigned(23 downto 0); e : out integer) is
        variable mm : unsigned(23 downto 0);
        variable ee : integer;
    begin
        if x(30 downto 23) = "00000000" then
            mm := '0' & unsigned(x(22 downto 0));
            ee := -126;
            for k in 0 to 22 loop
                if mm(23) = '0' and mm /= 0 then
                    mm := shift_left(mm, 1);
                    ee := ee - 1;
                end if;
            end loop;
        else
            mm := '1' & unsigned(x(22 downto 0));
            ee := to_integer(unsigned(x(30 downto 23))) - 127;
        end if;
        m := mm;
        e := ee;
    end procedure;

    function clz64(x : unsigned(63 downto 0)) return integer is
        variable n : integer := 64;
    begin
        for k in 0 to 63 loop
            if x(k) = '1' then n := 63 - k; end if;
        end loop;
        return n;
    end function;

    -- Shift right with sticky bit jammed into the LSB
    function srj64(x : unsigned(63 downto 0); n : integer) return unsigned is
        variable r  : unsigned(63 downto 0);
        variable st : std_logic := '0';
    begin
        if n <= 0 then
            return x;
        elsif n >= 64 then
            r := (others => '0');
            if x /= 0 then r(0) := '1'; end if;
            return r;
        else
            r := shift_right(x, n);
            for k in 0 to 62 loop
                if k < n and x(k) = '1' then st := '1'; end if;
            end loop;
            r(0) := r(0) or st;
            return r;
        end if;
    end function;

    -- Rounding increment decision
    function rinc(sign : std_logic; rm : rmode; lsb : std_logic; g : std_logic; rs : std_logic)
        return std_logic is
    begin
        case rm is
            when "000" => return g and (rs or lsb);
            when "001" => return '0';
            when "010" => return sign and (g or rs);
            when "011" => return (not sign) and (g or rs);
            when "100" => return g;
            when others => return '0';
        end case;
    end function;

    -- Round and pack: sig normalized with MSB at bit 26 (24 bits + G + R + S)
    function fround(sign : std_logic; exp : integer; sig_in : unsigned(26 downto 0); rm : rmode)
        return fres is
        variable sig     : unsigned(26 downto 0);
        variable be      : integer;
        variable sh      : integer;
        variable inc_n   : std_logic;
        variable inc     : std_logic;
        variable g       : std_logic;
        variable rs      : std_logic;
        variable st      : std_logic := '0';
        variable carry_n : boolean;
        variable tiny    : boolean := false;
        variable to_inf  : boolean;
        variable mant    : unsigned(24 downto 0);
        variable flags   : flag5 := "00000";
        variable res     : word;
    begin
        if sig_in = 0 then
            res := sign & ZERO31;
            return pk(res, NOFLAG);
        end if;
        sig := sig_in;
        be := exp + 127;
        inc_n := rinc(sign, rm, sig_in(3), sig_in(2), sig_in(1) or sig_in(0));
        carry_n := (sig_in(26 downto 3) = to_unsigned(16#FFFFFF#, 24)) and (inc_n = '1');
        if be < 1 then
            tiny := (be < 0) or (not carry_n);
            sh := 1 - be;
            if sh > 27 then sh := 27; end if;
            for k in 0 to 26 loop
                if k < sh and sig_in(k) = '1' then st := '1'; end if;
            end loop;
            sig := shift_right(sig_in, sh);
            sig(0) := sig(0) or st;
            be := 0;
        end if;
        g := sig(2);
        rs := sig(1) or sig(0);
        inc := rinc(sign, rm, sig(3), g, rs);
        mant := resize(sig(26 downto 3), 25);
        if inc = '1' then mant := mant + 1; end if;
        if be = 0 then
            if mant(23) = '1' then be := 1; end if;
        elsif mant(24) = '1' then
            be := be + 1;
        end if;
        if be >= 255 then
            flags := "00101";
            to_inf := (rm = "000") or (rm = "100") or (rm = "010" and sign = '1')
                      or (rm = "011" and sign = '0');
            if to_inf then
                res := sign & INF31;
            else
                res := sign & MAX31;
            end if;
        else
            res := sign & std_logic_vector(to_unsigned(be, 8)) & std_logic_vector(mant(22 downto 0));
            if (g or rs) = '1' then
                flags(0) := '1';
                if tiny then flags(1) := '1'; end if;
            end if;
        end if;
        return pk(res, flags);
    end function;

    -- Normalize a 64-bit magnitude (value = r * 2^e_lsb), then round and pack
    function fnorm_round(sign : std_logic; r : unsigned(63 downto 0); e_lsb : integer; rm : rmode)
        return fres is
        variable lz  : integer;
        variable rn  : unsigned(63 downto 0);
        variable sig : unsigned(26 downto 0);
        variable res : word;
    begin
        if r = 0 then
            res := sign & ZERO31;
            return pk(res, NOFLAG);
        end if;
        lz := clz64(r);
        rn := shift_left(r, lz);
        sig := rn(63 downto 37);
        if rn(36 downto 0) /= 0 then sig(0) := '1'; end if;
        return fround(sign, e_lsb + 63 - lz, sig, rm);
    end function;

    -- Fused multiply-add with a single rounding: (+/-)(a*b) (+/-) c
    function ffma(a : word; b : word; c : word; negp : std_logic; negc : std_logic;
                  mulonly : std_logic; rm : rmode) return fres is
        variable psign : std_logic;
        variable csign : std_logic;
        variable sign  : std_logic;
        variable ma    : unsigned(23 downto 0);
        variable mb    : unsigned(23 downto 0);
        variable mc    : unsigned(23 downto 0);
        variable ea    : integer;
        variable eb    : integer;
        variable ec    : integer;
        variable d     : integer;
        variable fe    : integer;
        variable p     : unsigned(47 downto 0);
        variable x     : unsigned(63 downto 0);
        variable y     : unsigned(63 downto 0);
        variable r     : unsigned(63 downto 0);
        variable inv   : boolean;
        variable res   : word;
    begin
        psign := a(31) xor b(31) xor negp;
        csign := c(31) xor negc;
        if mulonly = '1' then csign := psign; end if;
        inv := (f_inf(a) and f_zero(b)) or (f_zero(a) and f_inf(b));
        if f_nan(a) or f_nan(b) or f_nan(c) then
            if f_snan(a) or f_snan(b) or f_snan(c) or inv then
                return pk(QNAN, NVFLAG);
            else
                return pk(QNAN, NOFLAG);
            end if;
        end if;
        if inv then
            return pk(QNAN, NVFLAG);
        end if;
        if f_inf(a) or f_inf(b) then
            if f_inf(c) and csign /= psign then
                return pk(QNAN, NVFLAG);
            end if;
            res := psign & INF31;
            return pk(res, NOFLAG);
        end if;
        if f_inf(c) then
            res := csign & INF31;
            return pk(res, NOFLAG);
        end if;
        if f_zero(a) or f_zero(b) then
            if f_zero(c) then
                if psign = csign then
                    res := psign & ZERO31;
                elsif rm = "010" then
                    res := '1' & ZERO31;
                else
                    res := '0' & ZERO31;
                end if;
            else
                res := csign & c(30 downto 0);
            end if;
            return pk(res, NOFLAG);
        end if;
        funpack(a, ma, ea);
        funpack(b, mb, eb);
        funpack(c, mc, ec);
        p := ma * mb;
        x := shift_left(resize(p, 64), 15);
        y := shift_left(resize(mc, 64), 39);
        d := ea + eb - ec + 1;
        if f_zero(c) then
            y := (others => '0');
            d := 0;
        end if;
        if d >= 0 then
            y := srj64(y, d);
            fe := ea + eb - 61;
        else
            x := srj64(x, -d);
            fe := ec - 62;
        end if;
        if psign = csign then
            r := x + y;
            sign := psign;
        elsif x >= y then
            r := x - y;
            sign := psign;
        else
            r := y - x;
            sign := csign;
        end if;
        if r = 0 then
            if rm = "010" then
                res := '1' & ZERO31;
            else
                res := '0' & ZERO31;
            end if;
            return pk(res, NOFLAG);
        end if;
        return fnorm_round(sign, r, fe, rm);
    end function;

    -- Final stage of the iterative divider
    function fdiv_fin(a : word; b : word; q : unsigned(26 downto 0); sticky : std_logic; rm : rmode)
        return fres is
        variable sign : std_logic;
        variable ma   : unsigned(23 downto 0);
        variable mb   : unsigned(23 downto 0);
        variable ea   : integer;
        variable eb   : integer;
        variable r    : unsigned(63 downto 0);
        variable res  : word;
    begin
        sign := a(31) xor b(31);
        if f_nan(a) or f_nan(b) then
            if f_snan(a) or f_snan(b) then
                return pk(QNAN, NVFLAG);
            else
                return pk(QNAN, NOFLAG);
            end if;
        end if;
        if f_inf(a) then
            if f_inf(b) then
                return pk(QNAN, NVFLAG);
            end if;
            res := sign & INF31;
            return pk(res, NOFLAG);
        end if;
        if f_inf(b) then
            res := sign & ZERO31;
            return pk(res, NOFLAG);
        end if;
        if f_zero(b) then
            if f_zero(a) then
                return pk(QNAN, NVFLAG);
            end if;
            res := sign & INF31;
            return pk(res, "01000");
        end if;
        if f_zero(a) then
            res := sign & ZERO31;
            return pk(res, NOFLAG);
        end if;
        funpack(a, ma, ea);
        funpack(b, mb, eb);
        r := shift_left(resize(q, 64), 1);
        r(0) := sticky;
        return fnorm_round(sign, r, ea - eb - 27, rm);
    end function;

    -- Final stage of the iterative square root
    function fsqrt_fin(a : word; root : unsigned(25 downto 0); sticky : std_logic; rm : rmode)
        return fres is
        variable ma : unsigned(23 downto 0);
        variable ea : integer;
        variable s  : integer;
        variable r  : unsigned(63 downto 0);
    begin
        if f_nan(a) then
            if f_snan(a) then
                return pk(QNAN, NVFLAG);
            else
                return pk(QNAN, NOFLAG);
            end if;
        end if;
        if f_zero(a) then
            return pk(a, NOFLAG);
        end if;
        if a(31) = '1' then
            return pk(QNAN, NVFLAG);
        end if;
        if f_inf(a) then
            return pk(a, NOFLAG);
        end if;
        funpack(a, ma, ea);
        if (ea mod 2) = 1 then
            s := 28;
        else
            s := 27;
        end if;
        r := shift_left(resize(root, 64), 1);
        r(0) := sticky;
        return fnorm_round('0', r, (ea - 23 - s) / 2 - 1, rm);
    end function;

    -- Float to integer conversion
    function fcvt_fi(a : word; uns : std_logic; rm : rmode) return fres is
        variable m     : unsigned(23 downto 0);
        variable e     : integer;
        variable w     : unsigned(63 downto 0);
        variable i33   : unsigned(32 downto 0);
        variable g     : std_logic;
        variable rs    : std_logic;
        variable inc   : std_logic;
        variable sign  : std_logic;
        variable res   : word := (others => '0');
        variable flags : flag5 := "00000";
        variable ovf   : boolean := false;
    begin
        sign := a(31);
        if f_nan(a) then
            sign := '0';
            ovf := true;
        elsif f_inf(a) then
            ovf := true;
        else
            funpack(a, m, e);
            if e > 31 then
                ovf := true;
            else
                w := srj64(shift_left(resize(m, 64), 40), 31 - e);
                g := w(31);
                rs := '0';
                if w(30 downto 0) /= 0 then rs := '1'; end if;
                inc := rinc(sign, rm, w(32), g, rs);
                i33 := resize(w(63 downto 32), 33);
                if inc = '1' then i33 := i33 + 1; end if;
                if uns = '1' then
                    if sign = '1' then
                        if i33 /= 0 then ovf := true; end if;
                    elsif i33(32) = '1' then
                        ovf := true;
                    end if;
                else
                    if sign = '0' then
                        if i33(32 downto 31) /= "00" then ovf := true; end if;
                    else
                        if i33(32) = '1' or (i33(31) = '1' and i33(30 downto 0) /= 0) then
                            ovf := true;
                        end if;
                    end if;
                end if;
                if not ovf then
                    if sign = '1' then
                        res := std_logic_vector(0 - i33(31 downto 0));
                    else
                        res := std_logic_vector(i33(31 downto 0));
                    end if;
                    if (g or rs) = '1' then flags(0) := '1'; end if;
                end if;
            end if;
        end if;
        if ovf then
            flags := "10000";
            if uns = '1' then
                if sign = '0' then res := x"FFFFFFFF"; else res := x"00000000"; end if;
            else
                if sign = '0' then res := x"7FFFFFFF"; else res := x"80000000"; end if;
            end if;
        end if;
        return pk(res, flags);
    end function;

    -- Integer to float conversion
    function fcvt_if(a : word; uns : std_logic; rm : rmode) return fres is
        variable sign : std_logic;
        variable mag  : unsigned(31 downto 0);
    begin
        sign := (not uns) and a(31);
        mag := unsigned(a);
        if sign = '1' then
            mag := (not mag) + 1;
        end if;
        return fnorm_round(sign, resize(mag, 64), 0, rm);
    end function;

    function fclass(a : word) return word is
        variable r : word := (others => '0');
    begin
        if a(30 downto 23) = "11111111" then
            if unsigned(a(22 downto 0)) = 0 then
                if a(31) = '1' then r(0) := '1'; else r(7) := '1'; end if;
            elsif a(22) = '1' then
                r(9) := '1';
            else
                r(8) := '1';
            end if;
        elsif a(30 downto 23) = "00000000" then
            if unsigned(a(22 downto 0)) = 0 then
                if a(31) = '1' then r(3) := '1'; else r(4) := '1'; end if;
            else
                if a(31) = '1' then r(2) := '1'; else r(5) := '1'; end if;
            end if;
        else
            if a(31) = '1' then r(1) := '1'; else r(6) := '1'; end if;
        end if;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Signals
    ---------------------------------------------------------------------
    signal pc         : word;
    signal regs       : reg_array;
    signal fregs      : reg_array;

    signal if_comp    : std_logic;
    signal if_instr   : word;
    signal if_raw     : word;

    signal ifid_valid : std_logic;
    signal ifid_pc    : word;
    signal ifid_instr : word;
    signal ifid_raw   : word;
    signal ifid_comp  : std_logic;

    signal id_d       : dec_t;
    signal id_a       : word;
    signal id_b       : word;
    signal id_c       : word;
    signal id_stall   : std_logic;

    signal idex       : idex_t;
    signal exmem      : exmem_t;
    signal memwb      : memwb_t;

    signal ex_a       : word;
    signal ex_b       : word;
    signal ex_c       : word;
    signal ex_result  : word;
    signal ex_trap    : std_logic;
    signal ex_cause   : word;
    signal ex_tval    : word;
    signal ex_redirect: std_logic;
    signal ex_target  : word;
    signal ex_stall   : std_logic;
    signal ex_flags   : flag5;
    signal ex_csr_we  : std_logic;
    signal ex_csr_new : word;
    signal ex_dirty   : std_logic;
    signal ex_mret    : std_logic;
    signal mc_start   : std_logic;

    signal mem_value  : word;

    -- CSRs
    signal csr_mie    : std_logic;
    signal csr_mpie   : std_logic;
    signal csr_fs     : std_logic_vector(1 downto 0);
    signal csr_mtvec  : word;
    signal csr_mscratch : word;
    signal csr_mepc   : word;
    signal csr_mcause : word;
    signal csr_mtval  : word;
    signal csr_mier   : word;
    signal csr_mcycle : unsigned(63 downto 0);
    signal csr_minstret : unsigned(63 downto 0);
    signal csr_frm    : std_logic_vector(2 downto 0);
    signal csr_fflags : flag5;

    -- Iterative unit (integer divide, FP divide, FP square root)
    signal mc_state   : mc_state_t;
    signal mc_cnt     : integer range 0 to 63;
    signal dv_q       : unsigned(31 downto 0);
    signal dv_d       : unsigned(31 downto 0);
    signal dv_rem     : unsigned(31 downto 0);
    signal fd_r       : unsigned(24 downto 0);
    signal fd_d       : unsigned(23 downto 0);
    signal fd_q       : unsigned(26 downto 0);
    signal sq_d       : unsigned(51 downto 0);
    signal sq_rem     : unsigned(29 downto 0);
    signal sq_root    : unsigned(25 downto 0);

begin

    ---------------------------------------------------------------------
    -- IF stage
    ---------------------------------------------------------------------
    instr_addr <= pc;
    if_comp  <= '0' when instr_data(1 downto 0) = "11" else '1';
    if_instr <= instr_data when instr_data(1 downto 0) = "11" else expand(instr_data(15 downto 0));
    if_raw   <= instr_data when instr_data(1 downto 0) = "11" else (x"0000" & instr_data(15 downto 0));

    ---------------------------------------------------------------------
    -- ID stage
    ---------------------------------------------------------------------
    id_comb : process(all)
        variable d : dec_t;
    begin
        d := decode(ifid_instr);
        id_d <= d;
        id_a <= rfsel(d.rs1x, regs(to_integer(unsigned(d.rs1x(4 downto 0)))),
                      fregs(to_integer(unsigned(d.rs1x(4 downto 0)))), memwb.rdx, memwb.value);
        id_b <= rfsel(d.rs2x, regs(to_integer(unsigned(d.rs2x(4 downto 0)))),
                      fregs(to_integer(unsigned(d.rs2x(4 downto 0)))), memwb.rdx, memwb.value);
        id_c <= rfsel(d.rs3x, regs(to_integer(unsigned(d.rs3x(4 downto 0)))),
                      fregs(to_integer(unsigned(d.rs3x(4 downto 0)))), memwb.rdx, memwb.value);
        id_stall <= '0';
        if ifid_valid = '1' and idex.valid = '1' and idex.d.is_load = '1'
           and idex.d.rdx /= "000000"
           and (idex.d.rdx = d.rs1x or idex.d.rdx = d.rs2x or idex.d.rdx = d.rs3x) then
            id_stall <= '1';
        end if;
    end process;

    ---------------------------------------------------------------------
    -- EX stage: forwarding
    ---------------------------------------------------------------------
    ex_a <= fwd(idex.d.rs1x, idex.a, exmem.rdx, exmem.result, memwb.rdx, memwb.value);
    ex_b <= fwd(idex.d.rs2x, idex.b, exmem.rdx, exmem.result, memwb.rdx, memwb.value);
    ex_c <= fwd(idex.d.rs3x, idex.c, exmem.rdx, exmem.result, memwb.rdx, memwb.value);

    ---------------------------------------------------------------------
    -- EX stage: execute, CSR access, trap detection
    ---------------------------------------------------------------------
    ex_comb : process(all)
        variable d      : dec_t;
        variable a      : word;
        variable b      : word;
        variable c      : word;
        variable in1    : word;
        variable in2    : word;
        variable res    : word;
        variable alu_r  : word;
        variable link   : word;
        variable tgt    : word;
        variable fr     : fres;
        variable usefr  : boolean;
        variable flags  : flag5;
        variable rm     : rmode;
        variable ill    : std_logic;
        variable trap   : std_logic;
        variable taken  : std_logic;
        variable redir  : std_logic;
        variable cause  : word;
        variable tval   : word;
        variable caddr  : std_logic_vector(11 downto 0);
        variable crd    : word;
        variable cwd    : word;
        variable cnew   : word;
        variable cex    : std_logic;
        variable cwen   : std_logic;
        variable cfp    : std_logic;
        variable f2     : std_logic_vector(1 downto 0);
        variable sticky : std_logic;
        variable mis    : std_logic;
        variable stall  : std_logic;
    begin
        d := idex.d;
        a := ex_a;
        b := ex_b;
        c := ex_c;
        if d.use_pc = '1' then in1 := idex.pc; else in1 := a; end if;
        if d.use_imm = '1' then in2 := d.imm; else in2 := b; end if;
        alu_r := alu(d.op, in1, in2);
        res := alu_r;
        flags := "00000";
        usefr := false;
        fr := (others => '0');

        if d.f3 = "111" then rm := csr_frm; else rm := d.f3; end if;

        -- CSR read
        caddr := idex.instr(31 downto 20);
        cex := '1';
        cfp := '0';
        crd := ZERO32;
        case caddr is
            when x"001" => crd(4 downto 0) := csr_fflags; cfp := '1';
            when x"002" => crd(2 downto 0) := csr_frm; cfp := '1';
            when x"003" => crd(4 downto 0) := csr_fflags; crd(7 downto 5) := csr_frm; cfp := '1';
            when x"300" =>
                crd(3) := csr_mie;
                crd(7) := csr_mpie;
                crd(12 downto 11) := "11";
                crd(14 downto 13) := csr_fs;
                if csr_fs = "11" then crd(31) := '1'; end if;
            when x"301" => crd := x"40001124";
            when x"304" => crd := csr_mier;
            when x"305" => crd := csr_mtvec;
            when x"340" => crd := csr_mscratch;
            when x"341" => crd := csr_mepc;
            when x"342" => crd := csr_mcause;
            when x"343" => crd := csr_mtval;
            when x"B00" | x"C00" => crd := std_logic_vector(csr_mcycle(31 downto 0));
            when x"B80" | x"C80" => crd := std_logic_vector(csr_mcycle(63 downto 32));
            when x"B02" | x"C02" => crd := std_logic_vector(csr_minstret(31 downto 0));
            when x"B82" | x"C82" => crd := std_logic_vector(csr_minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" | x"310" | x"344" | x"320" =>
                crd := ZERO32;
            when others =>
                if (caddr(11 downto 5) = "1011000" or caddr(11 downto 5) = "1011100"
                    or caddr(11 downto 5) = "1100000" or caddr(11 downto 5) = "1100100"
                    or caddr(11 downto 5) = "0011001")
                   and unsigned(caddr(4 downto 0)) >= 3 then
                    crd := ZERO32;
                else
                    cex := '0';
                end if;
        end case;
        cwd := ZERO32;
        if d.f3(2) = '1' then
            cwd(4 downto 0) := idex.instr(19 downto 15);
        else
            cwd := a;
        end if;
        f2 := d.f3(1 downto 0);
        case f2 is
            when "01" => cnew := cwd;
            when "10" => cnew := crd or cwd;
            when others => cnew := crd and (not cwd);
        end case;
        cwen := '0';
        if f2 = "01" or idex.instr(19 downto 15) /= "00000" then cwen := '1'; end if;

        -- Result selection
        if idex.comp = '1' then
            link := std_logic_vector(unsigned(idex.pc) + 2);
        else
            link := std_logic_vector(unsigned(idex.pc) + 4);
        end if;

        case d.op is
            when A_DIV | A_DIVU | A_REM | A_REMU =>
                if unsigned(b) = 0 then
                    if d.op = A_DIV or d.op = A_DIVU then
                        res := x"FFFFFFFF";
                    else
                        res := a;
                    end if;
                else
                    case d.op is
                        when A_DIV =>
                            if (a(31) xor b(31)) = '1' then
                                res := std_logic_vector(0 - dv_q);
                            else
                                res := std_logic_vector(dv_q);
                            end if;
                        when A_DIVU =>
                            res := std_logic_vector(dv_q);
                        when A_REM =>
                            if a(31) = '1' then
                                res := std_logic_vector(0 - dv_rem);
                            else
                                res := std_logic_vector(dv_rem);
                            end if;
                        when others =>
                            res := std_logic_vector(dv_rem);
                    end case;
                end if;
            when F_ADD => fr := ffma(a, FONE, b, '0', '0', '0', rm); usefr := true;
            when F_SUB => fr := ffma(a, FONE, b, '0', '1', '0', rm); usefr := true;
            when F_MUL => fr := ffma(a, b, ZERO32, '0', '0', '1', rm); usefr := true;
            when F_MADD => fr := ffma(a, b, c, '0', '0', '0', rm); usefr := true;
            when F_MSUB => fr := ffma(a, b, c, '0', '1', '0', rm); usefr := true;
            when F_NMSUB => fr := ffma(a, b, c, '1', '0', '0', rm); usefr := true;
            when F_NMADD => fr := ffma(a, b, c, '1', '1', '0', rm); usefr := true;
            when F_DIV =>
                sticky := '0';
                if fd_r /= 0 then sticky := '1'; end if;
                fr := fdiv_fin(a, b, fd_q, sticky, rm);
                usefr := true;
            when F_SQRT =>
                sticky := '0';
                if sq_rem /= 0 then sticky := '1'; end if;
                fr := fsqrt_fin(a, sq_root, sticky, rm);
                usefr := true;
            when F_SGNJ => res := b(31) & a(30 downto 0);
            when F_SGNJN => res := (not b(31)) & a(30 downto 0);
            when F_SGNJX => res := (a(31) xor b(31)) & a(30 downto 0);
            when F_MIN | F_MAX =>
                if f_snan(a) or f_snan(b) then flags := "10000"; end if;
                if f_nan(a) and f_nan(b) then
                    res := QNAN;
                elsif f_nan(a) then
                    res := b;
                elsif f_nan(b) then
                    res := a;
                elsif d.op = F_MIN then
                    if f_lt(a, b) or (f_zero(a) and f_zero(b) and a(31) = '1') then
                        res := a;
                    else
                        res := b;
                    end if;
                else
                    if f_lt(b, a) or (f_zero(a) and f_zero(b) and a(31) = '0') then
                        res := a;
                    else
                        res := b;
                    end if;
                end if;
            when F_EQ =>
                res := ZERO32;
                if f_nan(a) or f_nan(b) then
                    if f_snan(a) or f_snan(b) then flags := "10000"; end if;
                elsif f_eq(a, b) then
                    res(0) := '1';
                end if;
            when F_LT | F_LE =>
                res := ZERO32;
                if f_nan(a) or f_nan(b) then
                    flags := "10000";
                elsif f_lt(a, b) or (d.op = F_LE and f_eq(a, b)) then
                    res(0) := '1';
                end if;
            when F_CVTWS => fr := fcvt_fi(a, '0', rm); usefr := true;
            when F_CVTWUS => fr := fcvt_fi(a, '1', rm); usefr := true;
            when F_CVTSW => fr := fcvt_if(a, '0', rm); usefr := true;
            when F_CVTSWU => fr := fcvt_if(a, '1', rm); usefr := true;
            when F_MVXW | F_MVWX => res := a;
            when F_CLASS => res := fclass(a);
            when others => null;
        end case;
        if usefr then
            res := fr(36 downto 5);
            flags := fr(4 downto 0);
        end if;
        if d.is_jal = '1' or d.is_jalr = '1' then
            res := link;
        elsif d.is_csr = '1' then
            res := crd;
        end if;

        -- Branch condition
        taken := '0';
        case d.f3 is
            when "000" => if a = b then taken := '1'; end if;
            when "001" => if a /= b then taken := '1'; end if;
            when "100" => if signed(a) < signed(b) then taken := '1'; end if;
            when "101" => if signed(a) >= signed(b) then taken := '1'; end if;
            when "110" => if unsigned(a) < unsigned(b) then taken := '1'; end if;
            when others => if unsigned(a) >= unsigned(b) then taken := '1'; end if;
        end case;

        -- Trap detection
        ill := d.illegal;
        if d.is_fp = '1' and csr_fs = "00" then ill := '1'; end if;
        if d.use_rm = '1' and (rm = "101" or rm = "110" or rm = "111") then ill := '1'; end if;
        if d.is_csr = '1' then
            if cex = '0' then ill := '1'; end if;
            if cwen = '1' and caddr(11 downto 10) = "11" then ill := '1'; end if;
            if cfp = '1' and csr_fs = "00" then ill := '1'; end if;
        end if;
        mis := '0';
        if (d.f3(1 downto 0) = "01" and alu_r(0) = '1')
           or (d.f3(1 downto 0) = "10" and alu_r(1 downto 0) /= "00") then
            mis := '1';
        end if;
        trap := '0';
        cause := ZERO32;
        tval := ZERO32;
        if ill = '1' then
            trap := '1'; cause := x"00000002"; tval := idex.raw;
        elsif d.is_ecall = '1' then
            trap := '1'; cause := x"0000000B";
        elsif d.is_ebreak = '1' then
            trap := '1'; cause := x"00000003"; tval := idex.pc;
        elsif d.is_load = '1' and mis = '1' then
            trap := '1'; cause := x"00000004"; tval := alu_r;
        elsif d.is_store = '1' and mis = '1' then
            trap := '1'; cause := x"00000006"; tval := alu_r;
        end if;

        -- Next PC redirect
        redir := '0';
        tgt := std_logic_vector(unsigned(idex.pc) + unsigned(d.imm));
        if trap = '1' then
            redir := '1';
            tgt := csr_mtvec(31 downto 2) & "00";
        elsif d.is_mret = '1' then
            redir := '1';
            tgt := csr_mepc;
        elsif d.is_jal = '1' or (d.is_branch = '1' and taken = '1') then
            redir := '1';
        elsif d.is_jalr = '1' then
            redir := '1';
            tgt := std_logic_vector(unsigned(a) + unsigned(d.imm));
            tgt(0) := '0';
        end if;

        -- Multi-cycle stall
        stall := '0';
        if idex.valid = '1' and d.is_mc = '1' and trap = '0' and mc_state /= MC_DONE then
            stall := '1';
        end if;

        ex_result <= res;
        ex_cause <= cause;
        ex_tval <= tval;
        ex_target <= tgt;
        ex_csr_new <= cnew;
        ex_stall <= stall;
        ex_trap <= '0';
        ex_redirect <= '0';
        ex_flags <= "00000";
        ex_csr_we <= '0';
        ex_dirty <= '0';
        ex_mret <= '0';
        mc_start <= '0';
        if idex.valid = '1' then
            ex_trap <= trap;
            ex_redirect <= redir;
            if stall = '1' and mc_state = MC_IDLE then
                mc_start <= '1';
            end if;
            if trap = '0' then
                ex_flags <= flags;
                ex_mret <= d.is_mret;
                if d.is_csr = '1' and cwen = '1' then
                    ex_csr_we <= '1';
                end if;
                if d.rdx(5) = '1' or flags /= "00000"
                   or (d.is_csr = '1' and cwen = '1' and cfp = '1') then
                    ex_dirty <= '1';
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- Iterative unit: integer divide, FP divide, FP square root
    ---------------------------------------------------------------------
    mc_proc : process(clk, rst)
        variable r33   : unsigned(32 downto 0);
        variable ma    : unsigned(23 downto 0);
        variable mb    : unsigned(23 downto 0);
        variable ea    : integer;
        variable eb    : integer;
        variable fr    : unsigned(24 downto 0);
        variable rem30 : unsigned(29 downto 0);
        variable trial : unsigned(29 downto 0);
    begin
        if rst = '1' then
            mc_state <= MC_IDLE;
            mc_cnt <= 0;
            dv_q <= (others => '0');
            dv_d <= (others => '0');
            dv_rem <= (others => '0');
            fd_r <= (others => '0');
            fd_d <= (others => '0');
            fd_q <= (others => '0');
            sq_d <= (others => '0');
            sq_rem <= (others => '0');
            sq_root <= (others => '0');
        elsif rising_edge(clk) then
            case mc_state is
                when MC_IDLE =>
                    if mc_start = '1' then
                        mc_state <= MC_RUN;
                        case idex.d.op is
                            when A_DIV | A_REM =>
                                if ex_a(31) = '1' then
                                    dv_q <= unsigned(not ex_a) + 1;
                                else
                                    dv_q <= unsigned(ex_a);
                                end if;
                                if ex_b(31) = '1' then
                                    dv_d <= unsigned(not ex_b) + 1;
                                else
                                    dv_d <= unsigned(ex_b);
                                end if;
                                dv_rem <= (others => '0');
                                mc_cnt <= 32;
                            when A_DIVU | A_REMU =>
                                dv_q <= unsigned(ex_a);
                                dv_d <= unsigned(ex_b);
                                dv_rem <= (others => '0');
                                mc_cnt <= 32;
                            when F_DIV =>
                                funpack(ex_a, ma, ea);
                                funpack(ex_b, mb, eb);
                                fd_r <= resize(ma, 25);
                                fd_d <= mb;
                                fd_q <= (others => '0');
                                mc_cnt <= 27;
                            when others =>
                                funpack(ex_a, ma, ea);
                                if (ea mod 2) = 1 then
                                    sq_d <= shift_left(resize(ma, 52), 28);
                                else
                                    sq_d <= shift_left(resize(ma, 52), 27);
                                end if;
                                sq_rem <= (others => '0');
                                sq_root <= (others => '0');
                                mc_cnt <= 26;
                        end case;
                    end if;
                when MC_RUN =>
                    -- integer restoring division step
                    r33 := dv_rem & dv_q(31);
                    if r33 >= resize(dv_d, 33) then
                        r33 := r33 - resize(dv_d, 33);
                        dv_q <= dv_q(30 downto 0) & '1';
                    else
                        dv_q <= dv_q(30 downto 0) & '0';
                    end if;
                    dv_rem <= r33(31 downto 0);
                    -- significand division step
                    fr := fd_r;
                    if fr >= resize(fd_d, 25) then
                        fr := fr - resize(fd_d, 25);
                        fd_q <= fd_q(25 downto 0) & '1';
                    else
                        fd_q <= fd_q(25 downto 0) & '0';
                    end if;
                    fd_r <= shift_left(fr, 1);
                    -- square root step
                    rem30 := sq_rem(27 downto 0) & sq_d(51 downto 50);
                    trial := resize(sq_root & "01", 30);
                    if rem30 >= trial then
                        rem30 := rem30 - trial;
                        sq_root <= sq_root(24 downto 0) & '1';
                    else
                        sq_root <= sq_root(24 downto 0) & '0';
                    end if;
                    sq_rem <= rem30;
                    sq_d <= sq_d(49 downto 0) & "00";
                    if mc_cnt = 1 then
                        mc_state <= MC_DONE;
                    end if;
                    if mc_cnt /= 0 then
                        mc_cnt <= mc_cnt - 1;
                    end if;
                when MC_DONE =>
                    mc_state <= MC_IDLE;
            end case;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- MEM stage
    ---------------------------------------------------------------------
    mem_comb : process(all)
        variable w : word;
        variable v : word;
    begin
        w := std_logic_vector(shift_right(unsigned(data_read_data),
                                          8 * to_integer(unsigned(exmem.result(1 downto 0)))));
        case exmem.f3 is
            when "000" => v := std_logic_vector(resize(signed(w(7 downto 0)), 32));
            when "001" => v := std_logic_vector(resize(signed(w(15 downto 0)), 32));
            when "100" => v := std_logic_vector(resize(unsigned(w(7 downto 0)), 32));
            when "101" => v := std_logic_vector(resize(unsigned(w(15 downto 0)), 32));
            when others => v := w;
        end case;
        if exmem.is_load = '1' then
            mem_value <= v;
        else
            mem_value <= exmem.result;
        end if;
    end process;

    data_addr <= exmem.result when (exmem.is_load = '1' or exmem.is_store = '1') else ZERO32;
    data_write <= exmem.is_store and (not rst);
    data_width <= exmem.f3(1 downto 0) when (exmem.is_load = '1' or exmem.is_store = '1') else "10";
    data_write_data <= exmem.sdata;

    ---------------------------------------------------------------------
    -- Pipeline registers, PC and register files
    ---------------------------------------------------------------------
    seq : process(clk, rst)
    begin
        if rst = '1' then
            pc <= ZERO32;
            ifid_valid <= '0';
            ifid_pc <= ZERO32;
            ifid_instr <= ZERO32;
            ifid_raw <= ZERO32;
            ifid_comp <= '0';
            idex <= IDEX_NOP;
            exmem <= EXMEM_NOP;
            memwb <= MEMWB_NOP;
            regs <= (others => ZERO32);
            fregs <= (others => ZERO32);
        elsif rising_edge(clk) then
            -- WB
            if memwb.rdx /= "000000" then
                if memwb.rdx(5) = '1' then
                    fregs(to_integer(unsigned(memwb.rdx(4 downto 0)))) <= memwb.value;
                else
                    regs(to_integer(unsigned(memwb.rdx(4 downto 0)))) <= memwb.value;
                end if;
            end if;

            -- MEM/WB
            memwb.rdx <= exmem.rdx;
            memwb.value <= mem_value;

            -- EX/MEM
            if idex.valid = '1' and ex_stall = '0' and ex_trap = '0' then
                exmem.rdx <= idex.d.rdx;
                exmem.result <= ex_result;
                exmem.sdata <= ex_b;
                exmem.is_load <= idex.d.is_load;
                exmem.is_store <= idex.d.is_store;
                exmem.f3 <= idex.d.f3;
            else
                exmem <= EXMEM_NOP;
            end if;

            -- ID/EX
            if ex_stall = '1' then
                idex.a <= ex_a;
                idex.b <= ex_b;
                idex.c <= ex_c;
            elsif ex_redirect = '1' or id_stall = '1' or ifid_valid = '0' then
                idex <= IDEX_NOP;
            else
                idex.valid <= '1';
                idex.pc <= ifid_pc;
                idex.instr <= ifid_instr;
                idex.raw <= ifid_raw;
                idex.comp <= ifid_comp;
                idex.d <= id_d;
                idex.a <= id_a;
                idex.b <= id_b;
                idex.c <= id_c;
            end if;

            -- PC and IF/ID
            if ex_redirect = '1' then
                pc <= ex_target;
                ifid_valid <= '0';
            elsif ex_stall = '0' and id_stall = '0' then
                ifid_valid <= '1';
                ifid_pc <= pc;
                ifid_instr <= if_instr;
                ifid_raw <= if_raw;
                ifid_comp <= if_comp;
                if if_comp = '1' then
                    pc <= std_logic_vector(unsigned(pc) + 2);
                else
                    pc <= std_logic_vector(unsigned(pc) + 4);
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- CSR state
    ---------------------------------------------------------------------
    csr_seq : process(clk, rst)
        variable caddr : std_logic_vector(11 downto 0);
    begin
        if rst = '1' then
            csr_mie <= '0';
            csr_mpie <= '0';
            csr_fs <= "01";
            csr_mtvec <= ZERO32;
            csr_mscratch <= ZERO32;
            csr_mepc <= ZERO32;
            csr_mcause <= ZERO32;
            csr_mtval <= ZERO32;
            csr_mier <= ZERO32;
            csr_mcycle <= (others => '0');
            csr_minstret <= (others => '0');
            csr_frm <= "000";
            csr_fflags <= "00000";
        elsif rising_edge(clk) then
            csr_mcycle <= csr_mcycle + 1;
            if idex.valid = '1' and ex_stall = '0' then
                if ex_trap = '1' then
                    csr_mepc <= idex.pc(31 downto 1) & '0';
                    csr_mcause <= ex_cause;
                    csr_mtval <= ex_tval;
                    csr_mpie <= csr_mie;
                    csr_mie <= '0';
                else
                    csr_minstret <= csr_minstret + 1;
                    if ex_mret = '1' then
                        csr_mie <= csr_mpie;
                        csr_mpie <= '1';
                    end if;
                    csr_fflags <= csr_fflags or ex_flags;
                    if ex_dirty = '1' then
                        csr_fs <= "11";
                    end if;
                    if ex_csr_we = '1' then
                        caddr := idex.instr(31 downto 20);
                        case caddr is
                            when x"001" =>
                                csr_fflags <= ex_csr_new(4 downto 0);
                            when x"002" =>
                                csr_frm <= ex_csr_new(2 downto 0);
                            when x"003" =>
                                csr_fflags <= ex_csr_new(4 downto 0);
                                csr_frm <= ex_csr_new(7 downto 5);
                            when x"300" =>
                                csr_mie <= ex_csr_new(3);
                                csr_mpie <= ex_csr_new(7);
                                csr_fs <= ex_csr_new(14 downto 13);
                            when x"304" =>
                                csr_mier <= ex_csr_new and x"00000888";
                            when x"305" =>
                                csr_mtvec <= ex_csr_new(31 downto 2) & '0' & ex_csr_new(0);
                            when x"340" =>
                                csr_mscratch <= ex_csr_new;
                            when x"341" =>
                                csr_mepc <= ex_csr_new(31 downto 1) & '0';
                            when x"342" =>
                                csr_mcause <= ex_csr_new;
                            when x"343" =>
                                csr_mtval <= ex_csr_new;
                            when x"B00" =>
                                csr_mcycle(31 downto 0) <= unsigned(ex_csr_new);
                            when x"B80" =>
                                csr_mcycle(63 downto 32) <= unsigned(ex_csr_new);
                            when x"B02" =>
                                csr_minstret(31 downto 0) <= unsigned(ex_csr_new);
                            when x"B82" =>
                                csr_minstret(63 downto 32) <= unsigned(ex_csr_new);
                            when others =>
                                null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;

end architecture rtl;
