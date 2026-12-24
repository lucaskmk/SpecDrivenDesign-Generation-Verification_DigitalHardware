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

    constant FW : natural := 100;

    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
    constant ZERO31 : std_logic_vector(30 downto 0) := (others => '0');
    constant INF31  : std_logic_vector(30 downto 0) := (30 downto 23 => '1', others => '0');
    constant MAX31  : std_logic_vector(30 downto 0) := (23 => '0', others => '1');
    constant QNAN   : std_logic_vector(31 downto 0) := x"7FC00000";
    constant FP_ONE : std_logic_vector(31 downto 0) := x"3F800000";

    constant R_ALU  : std_logic_vector(2 downto 0) := "000";
    constant R_LINK : std_logic_vector(2 downto 0) := "001";
    constant R_CSR  : std_logic_vector(2 downto 0) := "010";
    constant R_DIV  : std_logic_vector(2 downto 0) := "011";
    constant R_FPU  : std_logic_vector(2 downto 0) := "100";

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    type alu_op_t is (A_ADD, A_SUB, A_SLL, A_SLT, A_SLTU, A_XOR, A_SRL, A_SRA, A_OR, A_AND,
                      A_MUL, A_MULH, A_MULHSU, A_MULHU,
                      A_SH1ADD, A_SH2ADD, A_SH3ADD, A_ANDN, A_ORN, A_XNOR,
                      A_MIN, A_MINU, A_MAX, A_MAXU, A_ZEXTH, A_ROL, A_ROR,
                      A_CLZ, A_CTZ, A_CPOP, A_SEXTB, A_SEXTH, A_ORCB, A_REV8,
                      A_BCLR, A_BEXT, A_BINV, A_BSET, A_CZEQZ, A_CZNEZ);

    type ctrl_t is record
        valid   : std_logic;
        illegal : std_logic;
        alu_op  : alu_op_t;
        a_sel   : std_logic_vector(1 downto 0);
        b_imm   : std_logic;
        branch  : std_logic;
        jal     : std_logic;
        jalr    : std_logic;
        load    : std_logic;
        store   : std_logic;
        divop   : std_logic;
        fpu     : std_logic;
        fp_any  : std_logic;
        fp_rm   : std_logic;
        csr     : std_logic;
        ecall   : std_logic;
        ebreak  : std_logic;
        mret    : std_logic;
        res_sel : std_logic_vector(2 downto 0);
        rs1     : std_logic_vector(5 downto 0);
        rs2     : std_logic_vector(5 downto 0);
        rs3     : std_logic_vector(5 downto 0);
        rd      : std_logic_vector(5 downto 0);
    end record;

    constant CTRL_NOP : ctrl_t := (
        valid => '0', illegal => '0', alu_op => A_ADD, a_sel => "00", b_imm => '0',
        branch => '0', jal => '0', jalr => '0', load => '0', store => '0', divop => '0',
        fpu => '0', fp_any => '0', fp_rm => '0', csr => '0', ecall => '0', ebreak => '0',
        mret => '0', res_sel => "000",
        rs1 => "000000", rs2 => "000000", rs3 => "000000", rd => "000000");

    type fp_t is record
        sign : std_logic;
        exp  : integer range 0 to 255;
        mant : unsigned(23 downto 0);
        zero : std_logic;
        inf  : std_logic;
        nan  : std_logic;
        snan : std_logic;
    end record;

    type div_state_t is (D_IDLE, D_BUSY, D_DONE);
    type fpu_state_t is (F_IDLE, F_EXEC, F_DIV, F_SQRT, F_ROUND, F_DONE);

    ---------------------------------------------------------------------
    -- Generic helpers
    ---------------------------------------------------------------------
    function b2s(b : boolean) return std_logic is
    begin
        if b then
            return '1';
        end if;
        return '0';
    end function;

    function any1(v : unsigned) return std_logic is
        variable r : std_logic := '0';
    begin
        for i in v'range loop
            if v(i) = '1' then
                r := '1';
            end if;
        end loop;
        return r;
    end function;

    function clz_u(v : unsigned) return natural is
        variable x : unsigned(v'length - 1 downto 0);
        variable n : natural;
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

    function ctz_u(v : unsigned) return natural is
        variable x : unsigned(v'length - 1 downto 0);
        variable n : natural;
    begin
        x := v;
        n := v'length;
        for i in v'length - 1 downto 0 loop
            if x(i) = '1' then
                n := i;
            end if;
        end loop;
        return n;
    end function;

    function srl_jam(v : unsigned; sh : natural) return unsigned is
        variable x    : unsigned(v'length - 1 downto 0);
        variable r    : unsigned(v'length - 1 downto 0);
        variable lost : std_logic := '0';
    begin
        x := v;
        if sh >= v'length then
            r := (others => '0');
            r(0) := any1(x);
        else
            r := shift_right(x, sh);
            for i in 0 to v'length - 1 loop
                if i < sh and x(i) = '1' then
                    lost := '1';
                end if;
            end loop;
            r(0) := r(0) or lost;
        end if;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Floating-point helpers
    ---------------------------------------------------------------------
    function round_inc(rm : std_logic_vector(2 downto 0); sign, lsb, g, s : std_logic)
        return std_logic is
    begin
        case rm is
            when "000"  => return g and (s or lsb);
            when "001"  => return '0';
            when "010"  => return sign and (g or s);
            when "011"  => return (not sign) and (g or s);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    function ovf_result(sign : std_logic; rm : std_logic_vector(2 downto 0))
        return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        if rm = "001" or (rm = "010" and sign = '0') or (rm = "011" and sign = '1') then
            r := sign & MAX31;
        else
            r := sign & INF31;
        end if;
        return r;
    end function;

    -- Returns flags(4:0) & result(31:0); value = m * 2^e
    function round_pack(sign : std_logic; m : unsigned(FW - 1 downto 0); e : integer;
                        rm : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable lz     : natural;
        variable mn, md : unsigned(FW - 1 downto 0);
        variable be, sh : integer;
        variable mant   : unsigned(23 downto 0);
        variable g, s, inc, incn, nx : std_logic;
        variable expf   : unsigned(7 downto 0);
        variable packed : unsigned(31 downto 0);
        variable flags  : std_logic_vector(4 downto 0);
        variable res    : std_logic_vector(31 downto 0);
    begin
        flags := "00000";
        if any1(m) = '0' then
            res := sign & ZERO31;
            return flags & res;
        end if;
        lz := clz_u(m);
        mn := shift_left(m, lz);
        be := e + (FW - 1) - lz + 127;
        incn := round_inc(rm, sign, mn(FW - 24), mn(FW - 25), any1(mn(FW - 26 downto 0)));
        if be >= 255 then
            res := ovf_result(sign, rm);
            flags := "00101";
            return flags & res;
        end if;
        if be >= 1 then
            mant := mn(FW - 1 downto FW - 24);
            g := mn(FW - 25);
            s := any1(mn(FW - 26 downto 0));
            expf := to_unsigned(be, 8);
        else
            sh := 1 - be;
            expf := (others => '0');
            if sh > 26 then
                mant := (others => '0');
                g := '0';
                s := '1';
            else
                md := srl_jam(mn, sh);
                mant := md(FW - 1 downto FW - 24);
                g := md(FW - 25);
                s := any1(md(FW - 26 downto 0));
            end if;
        end if;
        inc := round_inc(rm, sign, mant(0), g, s);
        packed := '0' & expf & mant(22 downto 0);
        if inc = '1' then
            packed := packed + 1;
        end if;
        nx := g or s;
        if packed(30 downto 23) = "11111111" then
            res := ovf_result(sign, rm);
            flags := "00101";
            return flags & res;
        end if;
        flags(0) := nx;
        if be < 1 and nx = '1' then
            if be = 0 and incn = '1' and mn(FW - 1 downto FW - 24) = x"FFFFFF" then
                null;
            else
                flags(1) := '1';
            end if;
        end if;
        res := sign & std_logic_vector(packed(30 downto 0));
        return flags & res;
    end function;

    function unpack(x : std_logic_vector(31 downto 0)) return fp_t is
        variable r      : fp_t;
        variable ez, eo, fz : boolean;
    begin
        ez := unsigned(x(30 downto 23)) = 0;
        eo := x(30 downto 23) = "11111111";
        fz := unsigned(x(22 downto 0)) = 0;
        r.sign := x(31);
        if ez then
            r.exp := 1;
            r.mant := '0' & unsigned(x(22 downto 0));
        else
            r.exp := to_integer(unsigned(x(30 downto 23)));
            r.mant := '1' & unsigned(x(22 downto 0));
        end if;
        r.zero := b2s(ez and fz);
        r.inf  := b2s(eo and fz);
        r.nan  := b2s(eo and not fz);
        r.snan := b2s(eo and (not fz) and x(22) = '0');
        return r;
    end function;

    -- Ordered compare, operands must not be NaN
    function fp_lt(a, b : std_logic_vector(31 downto 0)) return boolean is
        variable za, zb : boolean;
    begin
        za := unsigned(a(30 downto 0)) = 0;
        zb := unsigned(b(30 downto 0)) = 0;
        if za and zb then
            return false;
        end if;
        if a(31) /= b(31) then
            return a(31) = '1';
        end if;
        if a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        end if;
        return unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
    end function;

    function fp_eq(a, b : std_logic_vector(31 downto 0)) return boolean is
    begin
        if unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0 then
            return true;
        end if;
        return a = b;
    end function;

    ---------------------------------------------------------------------
    -- RV32C decompressor: returns illegal & instr32
    ---------------------------------------------------------------------
    function decompress(ci : std_logic_vector(15 downto 0)) return std_logic_vector is
        variable r     : std_logic_vector(31 downto 0);
        variable ill   : std_logic;
        variable rdp, rs1p, rd, rs2 : std_logic_vector(4 downto 0);
        variable v6    : std_logic_vector(5 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable imm20 : std_logic_vector(19 downto 0);
        variable v12   : std_logic_vector(11 downto 0);
        variable jimm  : std_logic_vector(20 downto 0);
        variable v9    : std_logic_vector(8 downto 0);
        variable bimm  : std_logic_vector(12 downto 0);
        variable v10   : std_logic_vector(9 downto 0);
        variable sp12  : std_logic_vector(11 downto 0);
        variable sel   : std_logic_vector(4 downto 0);
        variable c1110 : std_logic_vector(1 downto 0);
        variable c65   : std_logic_vector(1 downto 0);
    begin
        r := x"00000013";
        ill := '0';
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        v6 := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(v6), 12));
        imm20 := std_logic_vector(resize(signed(v6), 20));
        v12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        jimm := std_logic_vector(resize(signed(v12), 21));
        v9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        bimm := std_logic_vector(resize(signed(v9), 13));
        v10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        sp12 := std_logic_vector(resize(signed(v10), 12));
        sel := ci(1 downto 0) & ci(15 downto 13);
        c1110 := ci(11 downto 10);
        c65 := ci(6 downto 5);
        case sel is
            -- Quadrant 0
            when "00000" =>
                if ci(12 downto 5) = "00000000" then
                    ill := '1';
                end if;
                r := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00" &
                     "00010" & "000" & rdp & "0010011";
            when "00010" =>
                r := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00" & rs1p & "010" & rdp & "0000011";
            when "00011" =>
                r := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00" & rs1p & "010" & rdp & "0000111";
            when "00110" =>
                r := "00000" & ci(5) & ci(12) & rdp & rs1p & "010" & ci(11 downto 10) & ci(6) & "00" & "0100011";
            when "00111" =>
                r := "00000" & ci(5) & ci(12) & rdp & rs1p & "010" & ci(11 downto 10) & ci(6) & "00" & "0100111";
            -- Quadrant 1
            when "01000" =>
                r := imm12 & rd & "000" & rd & "0010011";
            when "01001" =>
                r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00001" & "1101111";
            when "01010" =>
                r := imm12 & "00000" & "000" & rd & "0010011";
            when "01011" =>
                if v6 = "000000" then
                    ill := '1';
                end if;
                if rd = "00010" then
                    r := sp12 & "00010" & "000" & "00010" & "0010011";
                else
                    r := imm20 & rd & "0110111";
                end if;
            when "01100" =>
                if c1110 = "00" then
                    if ci(12) = '1' then
                        ill := '1';
                    end if;
                    r := "0000000" & rs2 & rs1p & "101" & rs1p & "0010011";
                elsif c1110 = "01" then
                    if ci(12) = '1' then
                        ill := '1';
                    end if;
                    r := "0100000" & rs2 & rs1p & "101" & rs1p & "0010011";
                elsif c1110 = "10" then
                    r := imm12 & rs1p & "111" & rs1p & "0010011";
                else
                    if ci(12) = '1' then
                        ill := '1';
                    end if;
                    if c65 = "00" then
                        r := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                    elsif c65 = "01" then
                        r := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                    elsif c65 = "10" then
                        r := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                    else
                        r := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                    end if;
                end if;
            when "01101" =>
                r := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12) & "00000" & "1101111";
            when "01110" =>
                r := bimm(12) & bimm(10 downto 5) & "00000" & rs1p & "000" & bimm(4 downto 1) & bimm(11) & "1100011";
            when "01111" =>
                r := bimm(12) & bimm(10 downto 5) & "00000" & rs1p & "001" & bimm(4 downto 1) & bimm(11) & "1100011";
            -- Quadrant 2
            when "10000" =>
                if ci(12) = '1' then
                    ill := '1';
                end if;
                r := "0000000" & rs2 & rd & "001" & rd & "0010011";
            when "10010" =>
                if rd = "00000" then
                    ill := '1';
                end if;
                r := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00" & "00010" & "010" & rd & "0000011";
            when "10011" =>
                r := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00" & "00010" & "010" & rd & "0000111";
            when "10100" =>
                if ci(12) = '0' then
                    if rs2 = "00000" then
                        if rd = "00000" then
                            ill := '1';
                        end if;
                        r := "000000000000" & rd & "000" & "00000" & "1100111";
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
            when "10110" =>
                r := "0000" & ci(8 downto 7) & ci(12) & rs2 & "00010" & "010" & ci(11 downto 9) & "00" & "0100011";
            when "10111" =>
                r := "0000" & ci(8 downto 7) & ci(12) & rs2 & "00010" & "010" & ci(11 downto 9) & "00" & "0100111";
            when others =>
                ill := '1';
        end case;
        return ill & r;
    end function;

    ---------------------------------------------------------------------
    -- Immediate generator
    ---------------------------------------------------------------------
    function imm_gen(ins : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable op : std_logic_vector(6 downto 0);
        variable vs : std_logic_vector(11 downto 0);
        variable vb : std_logic_vector(12 downto 0);
        variable vj : std_logic_vector(20 downto 0);
        variable r  : std_logic_vector(31 downto 0);
    begin
        op := ins(6 downto 0);
        case op is
            when "0100011" | "0100111" =>
                vs := ins(31 downto 25) & ins(11 downto 7);
                r := std_logic_vector(resize(signed(vs), 32));
            when "1100011" =>
                vb := ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0';
                r := std_logic_vector(resize(signed(vb), 32));
            when "0110111" | "0010111" =>
                r := ins(31 downto 12) & x"000";
            when "1101111" =>
                vj := ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0';
                r := std_logic_vector(resize(signed(vj), 32));
            when others =>
                vs := ins(31 downto 20);
                r := std_logic_vector(resize(signed(vs), 32));
        end case;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Instruction decoder
    ---------------------------------------------------------------------
    function decode(ins : std_logic_vector(31 downto 0)) return ctrl_t is
        variable c  : ctrl_t;
        variable op : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable f7 : std_logic_vector(6 downto 0);
        variable r2 : std_logic_vector(4 downto 0);
        variable xr1, xr2, xrd, fr1, fr2, fr3, frd : std_logic_vector(5 downto 0);
    begin
        c := CTRL_NOP;
        c.valid := '1';
        op := ins(6 downto 0);
        f3 := ins(14 downto 12);
        f7 := ins(31 downto 25);
        r2 := ins(24 downto 20);
        xr1 := '0' & ins(19 downto 15);
        xr2 := '0' & ins(24 downto 20);
        xrd := '0' & ins(11 downto 7);
        fr1 := '1' & ins(19 downto 15);
        fr2 := '1' & ins(24 downto 20);
        fr3 := '1' & ins(31 downto 27);
        frd := '1' & ins(11 downto 7);
        case op is
            when "0110111" =>
                c.a_sel := "10"; c.b_imm := '1'; c.rd := xrd;
            when "0010111" =>
                c.a_sel := "01"; c.b_imm := '1'; c.rd := xrd;
            when "1101111" =>
                c.jal := '1'; c.res_sel := R_LINK; c.rd := xrd;
            when "1100111" =>
                if f3 = "000" then
                    c.jalr := '1'; c.b_imm := '1'; c.rs1 := xr1; c.res_sel := R_LINK; c.rd := xrd;
                else
                    c.illegal := '1';
                end if;
            when "1100011" =>
                if f3 = "010" or f3 = "011" then
                    c.illegal := '1';
                else
                    c.branch := '1'; c.rs1 := xr1; c.rs2 := xr2;
                end if;
            when "0000011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101" then
                    c.load := '1'; c.b_imm := '1'; c.rs1 := xr1; c.rd := xrd;
                else
                    c.illegal := '1';
                end if;
            when "0100011" =>
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    c.store := '1'; c.b_imm := '1'; c.rs1 := xr1; c.rs2 := xr2;
                else
                    c.illegal := '1';
                end if;
            when "0010011" =>
                c.b_imm := '1'; c.rs1 := xr1; c.rd := xrd;
                case f3 is
                    when "000" => c.alu_op := A_ADD;
                    when "010" => c.alu_op := A_SLT;
                    when "011" => c.alu_op := A_SLTU;
                    when "100" => c.alu_op := A_XOR;
                    when "110" => c.alu_op := A_OR;
                    when "111" => c.alu_op := A_AND;
                    when "001" =>
                        if f7 = "0000000" then
                            c.alu_op := A_SLL;
                        elsif f7 = "0110000" then
                            case r2 is
                                when "00000" => c.alu_op := A_CLZ;
                                when "00001" => c.alu_op := A_CTZ;
                                when "00010" => c.alu_op := A_CPOP;
                                when "00100" => c.alu_op := A_SEXTB;
                                when "00101" => c.alu_op := A_SEXTH;
                                when others  => c.illegal := '1';
                            end case;
                        elsif f7 = "0100100" then
                            c.alu_op := A_BCLR;
                        elsif f7 = "0110100" then
                            c.alu_op := A_BINV;
                        elsif f7 = "0010100" then
                            c.alu_op := A_BSET;
                        else
                            c.illegal := '1';
                        end if;
                    when others =>
                        if f7 = "0000000" then
                            c.alu_op := A_SRL;
                        elsif f7 = "0100000" then
                            c.alu_op := A_SRA;
                        elsif f7 = "0110000" then
                            c.alu_op := A_ROR;
                        elsif f7 = "0100100" then
                            c.alu_op := A_BEXT;
                        elsif f7 = "0010100" and r2 = "00111" then
                            c.alu_op := A_ORCB;
                        elsif f7 = "0110100" and r2 = "11000" then
                            c.alu_op := A_REV8;
                        else
                            c.illegal := '1';
                        end if;
                end case;
            when "0110011" =>
                c.rs1 := xr1; c.rs2 := xr2; c.rd := xrd;
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000"  => c.alu_op := A_ADD;
                            when "001"  => c.alu_op := A_SLL;
                            when "010"  => c.alu_op := A_SLT;
                            when "011"  => c.alu_op := A_SLTU;
                            when "100"  => c.alu_op := A_XOR;
                            when "101"  => c.alu_op := A_SRL;
                            when "110"  => c.alu_op := A_OR;
                            when others => c.alu_op := A_AND;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000"  => c.alu_op := A_SUB;
                            when "101"  => c.alu_op := A_SRA;
                            when "111"  => c.alu_op := A_ANDN;
                            when "110"  => c.alu_op := A_ORN;
                            when "100"  => c.alu_op := A_XNOR;
                            when others => c.illegal := '1';
                        end case;
                    when "0000001" =>
                        case f3 is
                            when "000"  => c.alu_op := A_MUL;
                            when "001"  => c.alu_op := A_MULH;
                            when "010"  => c.alu_op := A_MULHSU;
                            when "011"  => c.alu_op := A_MULHU;
                            when others => c.divop := '1'; c.res_sel := R_DIV;
                        end case;
                    when "0010000" =>
                        case f3 is
                            when "010"  => c.alu_op := A_SH1ADD;
                            when "100"  => c.alu_op := A_SH2ADD;
                            when "110"  => c.alu_op := A_SH3ADD;
                            when others => c.illegal := '1';
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100"  => c.alu_op := A_MIN;
                            when "101"  => c.alu_op := A_MINU;
                            when "110"  => c.alu_op := A_MAX;
                            when "111"  => c.alu_op := A_MAXU;
                            when others => c.illegal := '1';
                        end case;
                    when "0000100" =>
                        if f3 = "100" and r2 = "00000" then
                            c.alu_op := A_ZEXTH; c.rs2 := "000000";
                        else
                            c.illegal := '1';
                        end if;
                    when "0110000" =>
                        if f3 = "001" then
                            c.alu_op := A_ROL;
                        elsif f3 = "101" then
                            c.alu_op := A_ROR;
                        else
                            c.illegal := '1';
                        end if;
                    when "0100100" =>
                        if f3 = "001" then
                            c.alu_op := A_BCLR;
                        elsif f3 = "101" then
                            c.alu_op := A_BEXT;
                        else
                            c.illegal := '1';
                        end if;
                    when "0110100" =>
                        if f3 = "001" then
                            c.alu_op := A_BINV;
                        else
                            c.illegal := '1';
                        end if;
                    when "0010100" =>
                        if f3 = "001" then
                            c.alu_op := A_BSET;
                        else
                            c.illegal := '1';
                        end if;
                    when "0000111" =>
                        if f3 = "101" then
                            c.alu_op := A_CZEQZ;
                        elsif f3 = "111" then
                            c.alu_op := A_CZNEZ;
                        else
                            c.illegal := '1';
                        end if;
                    when others =>
                        c.illegal := '1';
                end case;
            when "0001111" =>
                null; -- FENCE and friends execute as NOP
            when "1110011" =>
                if f3 = "000" then
                    if ins = x"00000073" then
                        c.ecall := '1';
                    elsif ins = x"00100073" then
                        c.ebreak := '1';
                    elsif ins = x"30200073" then
                        c.mret := '1';
                    elsif ins = x"10500073" then
                        null; -- WFI as NOP
                    else
                        c.illegal := '1';
                    end if;
                elsif f3 = "100" then
                    c.illegal := '1';
                else
                    c.csr := '1'; c.res_sel := R_CSR; c.rd := xrd;
                    if f3(2) = '0' then
                        c.rs1 := xr1;
                    end if;
                end if;
            when "0000111" =>
                if f3 = "010" then
                    c.load := '1'; c.b_imm := '1'; c.rs1 := xr1; c.rd := frd; c.fp_any := '1';
                else
                    c.illegal := '1';
                end if;
            when "0100111" =>
                if f3 = "010" then
                    c.store := '1'; c.b_imm := '1'; c.rs1 := xr1; c.rs2 := fr2; c.fp_any := '1';
                else
                    c.illegal := '1';
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                if ins(26 downto 25) = "00" then
                    c.fpu := '1'; c.fp_any := '1'; c.fp_rm := '1'; c.res_sel := R_FPU;
                    c.rs1 := fr1; c.rs2 := fr2; c.rs3 := fr3; c.rd := frd;
                else
                    c.illegal := '1';
                end if;
            when "1010011" =>
                c.fpu := '1'; c.fp_any := '1'; c.res_sel := R_FPU;
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        c.fp_rm := '1'; c.rs1 := fr1; c.rs2 := fr2; c.rd := frd;
                    when "0101100" =>
                        if r2 = "00000" then
                            c.fp_rm := '1'; c.rs1 := fr1; c.rd := frd;
                        else
                            c.illegal := '1';
                        end if;
                    when "0010000" =>
                        if f3 = "000" or f3 = "001" or f3 = "010" then
                            c.rs1 := fr1; c.rs2 := fr2; c.rd := frd;
                        else
                            c.illegal := '1';
                        end if;
                    when "0010100" =>
                        if f3 = "000" or f3 = "001" then
                            c.rs1 := fr1; c.rs2 := fr2; c.rd := frd;
                        else
                            c.illegal := '1';
                        end if;
                    when "1010000" =>
                        if f3 = "000" or f3 = "001" or f3 = "010" then
                            c.rs1 := fr1; c.rs2 := fr2; c.rd := xrd;
                        else
                            c.illegal := '1';
                        end if;
                    when "1100000" =>
                        if r2 = "00000" or r2 = "00001" then
                            c.fp_rm := '1'; c.rs1 := fr1; c.rd := xrd;
                        else
                            c.illegal := '1';
                        end if;
                    when "1101000" =>
                        if r2 = "00000" or r2 = "00001" then
                            c.fp_rm := '1'; c.rs1 := xr1; c.rd := frd;
                        else
                            c.illegal := '1';
                        end if;
                    when "1110000" =>
                        if r2 = "00000" and (f3 = "000" or f3 = "001") then
                            c.rs1 := fr1; c.rd := xrd;
                        else
                            c.illegal := '1';
                        end if;
                    when "1111000" =>
                        if r2 = "00000" and f3 = "000" then
                            c.rs1 := xr1; c.rd := frd;
                        else
                            c.illegal := '1';
                        end if;
                    when others =>
                        c.illegal := '1';
                end case;
            when others =>
                c.illegal := '1';
        end case;
        if c.illegal = '1' then
            c := CTRL_NOP;
            c.valid := '1';
            c.illegal := '1';
        end if;
        return c;
    end function;

    ---------------------------------------------------------------------
    -- Integer ALU
    ---------------------------------------------------------------------
    function alu(op : alu_op_t; a, b : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable r      : std_logic_vector(31 downto 0);
        variable sh     : natural range 0 to 31;
        variable ua, ub : unsigned(31 downto 0);
        variable v33    : std_logic_vector(32 downto 0);
        variable sa33, sb33 : signed(32 downto 0);
        variable p      : signed(65 downto 0);
        variable n      : natural range 0 to 32;
        variable onehot : std_logic_vector(31 downto 0);
    begin
        r := (others => '0');
        ua := unsigned(a);
        ub := unsigned(b);
        sh := to_integer(ub(4 downto 0));
        onehot := (others => '0');
        onehot(sh) := '1';
        case op is
            when A_ADD  => r := std_logic_vector(ua + ub);
            when A_SUB  => r := std_logic_vector(ua - ub);
            when A_SLL  => r := std_logic_vector(shift_left(ua, sh));
            when A_SLT  => r(0) := b2s(signed(a) < signed(b));
            when A_SLTU => r(0) := b2s(ua < ub);
            when A_XOR  => r := a xor b;
            when A_SRL  => r := std_logic_vector(shift_right(ua, sh));
            when A_SRA  => r := std_logic_vector(shift_right(signed(a), sh));
            when A_OR   => r := a or b;
            when A_AND  => r := a and b;
            when A_MUL | A_MULH | A_MULHSU | A_MULHU =>
                if op = A_MULHU then
                    v33 := '0' & a;
                    sa33 := signed(v33);
                else
                    sa33 := resize(signed(a), 33);
                end if;
                if op = A_MULH then
                    sb33 := resize(signed(b), 33);
                else
                    v33 := '0' & b;
                    sb33 := signed(v33);
                end if;
                p := sa33 * sb33;
                if op = A_MUL then
                    r := std_logic_vector(p(31 downto 0));
                else
                    r := std_logic_vector(p(63 downto 32));
                end if;
            when A_SH1ADD => r := std_logic_vector(shift_left(ua, 1) + ub);
            when A_SH2ADD => r := std_logic_vector(shift_left(ua, 2) + ub);
            when A_SH3ADD => r := std_logic_vector(shift_left(ua, 3) + ub);
            when A_ANDN => r := a and (not b);
            when A_ORN  => r := a or (not b);
            when A_XNOR => r := not (a xor b);
            when A_MIN =>
                if signed(a) < signed(b) then r := a; else r := b; end if;
            when A_MINU =>
                if ua < ub then r := a; else r := b; end if;
            when A_MAX =>
                if signed(a) < signed(b) then r := b; else r := a; end if;
            when A_MAXU =>
                if ua < ub then r := b; else r := a; end if;
            when A_ZEXTH => r := x"0000" & a(15 downto 0);
            when A_ROL => r := std_logic_vector(rotate_left(ua, sh));
            when A_ROR => r := std_logic_vector(rotate_right(ua, sh));
            when A_CLZ =>
                n := clz_u(ua);
                r := std_logic_vector(to_unsigned(n, 32));
            when A_CTZ =>
                n := ctz_u(ua);
                r := std_logic_vector(to_unsigned(n, 32));
            when A_CPOP =>
                n := 0;
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        n := n + 1;
                    end if;
                end loop;
                r := std_logic_vector(to_unsigned(n, 32));
            when A_SEXTB => r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
            when A_SEXTH => r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
            when A_ORCB =>
                for i in 0 to 3 loop
                    if a(8 * i + 7 downto 8 * i) /= "00000000" then
                        r(8 * i + 7 downto 8 * i) := "11111111";
                    end if;
                end loop;
            when A_REV8 =>
                r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
            when A_BCLR => r := a and (not onehot);
            when A_BEXT => r(0) := a(sh);
            when A_BINV => r := a xor onehot;
            when A_BSET => r := a or onehot;
            when A_CZEQZ =>
                if b = ZERO32 then r := ZERO32; else r := a; end if;
            when A_CZNEZ =>
                if b /= ZERO32 then r := ZERO32; else r := a; end if;
        end case;
        return r;
    end function;

    function load_ext(f3 : std_logic_vector(2 downto 0); a : std_logic_vector(1 downto 0);
                      d : std_logic_vector(31 downto 0)) return std_logic_vector is
        variable bt : std_logic_vector(7 downto 0);
        variable hw : std_logic_vector(15 downto 0);
        variable r  : std_logic_vector(31 downto 0);
    begin
        case a is
            when "00"   => bt := d(7 downto 0);
            when "01"   => bt := d(15 downto 8);
            when "10"   => bt := d(23 downto 16);
            when others => bt := d(31 downto 24);
        end case;
        if a(1) = '0' then
            hw := d(15 downto 0);
        else
            hw := d(31 downto 16);
        end if;
        case f3 is
            when "000"  => r := std_logic_vector(resize(signed(bt), 32));
            when "001"  => r := std_logic_vector(resize(signed(hw), 32));
            when "100"  => r := std_logic_vector(resize(unsigned(bt), 32));
            when "101"  => r := std_logic_vector(resize(unsigned(hw), 32));
            when others => r := d;
        end case;
        return r;
    end function;

    ---------------------------------------------------------------------
    -- Signals
    ---------------------------------------------------------------------
    -- IF
    signal pc          : std_logic_vector(31 downto 0);
    signal pc_next     : std_logic_vector(31 downto 0);
    signal if_dec      : std_logic_vector(32 downto 0);
    signal if_comp     : std_logic;
    signal if_illegal  : std_logic;
    signal if_instr    : std_logic_vector(31 downto 0);
    signal if_raw      : std_logic_vector(31 downto 0);
    -- IF/ID
    signal ifid_valid   : std_logic;
    signal ifid_pc      : std_logic_vector(31 downto 0);
    signal ifid_instr   : std_logic_vector(31 downto 0);
    signal ifid_raw     : std_logic_vector(31 downto 0);
    signal ifid_comp    : std_logic;
    signal ifid_illegal : std_logic;
    -- ID
    signal id_ctrl : ctrl_t;
    signal id_imm  : std_logic_vector(31 downto 0);
    signal id_a, id_b, id_c : std_logic_vector(31 downto 0);
    signal id_lu   : std_logic;
    -- ID/EX
    signal idex       : ctrl_t;
    signal idex_pc    : std_logic_vector(31 downto 0);
    signal idex_instr : std_logic_vector(31 downto 0);
    signal idex_raw   : std_logic_vector(31 downto 0);
    signal idex_comp  : std_logic;
    signal idex_imm   : std_logic_vector(31 downto 0);
    signal idex_a, idex_b, idex_c : std_logic_vector(31 downto 0);
    -- EX
    signal fwd_a, fwd_b, fwd_c : std_logic_vector(31 downto 0);
    signal ex_alu_res  : std_logic_vector(31 downto 0);
    signal ex_link     : std_logic_vector(31 downto 0);
    signal ex_result   : std_logic_vector(31 downto 0);
    signal ex_target   : std_logic_vector(31 downto 0);
    signal ex_flow     : std_logic;
    signal ex_redirect : std_logic;
    signal ex_trap     : std_logic;
    signal ex_cause    : std_logic_vector(31 downto 0);
    signal ex_tval     : std_logic_vector(31 downto 0);
    signal ex_stall    : std_logic;
    signal ex_commit   : std_logic;
    signal rm_eff      : std_logic_vector(2 downto 0);
    signal csr_rdata   : std_logic_vector(31 downto 0);
    signal csr_exists  : std_logic;
    signal csr_wen     : std_logic;
    signal csr_wval    : std_logic_vector(31 downto 0);
    -- EX/MEM
    signal exmem_rd    : std_logic_vector(5 downto 0);
    signal exmem_res   : std_logic_vector(31 downto 0);
    signal exmem_load  : std_logic;
    signal exmem_store : std_logic;
    signal exmem_f3    : std_logic_vector(2 downto 0);
    signal exmem_sdata : std_logic_vector(31 downto 0);
    -- MEM/WB
    signal memwb_rd  : std_logic_vector(5 downto 0);
    signal memwb_val : std_logic_vector(31 downto 0);
    -- Register files
    signal xregs : reg_array_t;
    signal fregs : reg_array_t;
    -- CSRs
    signal ms_mie, ms_mpie : std_logic;
    signal ms_fs    : std_logic_vector(1 downto 0);
    signal mie_reg  : std_logic_vector(31 downto 0);
    signal mtvec    : std_logic_vector(31 downto 0);
    signal mscratch : std_logic_vector(31 downto 0);
    signal mepc     : std_logic_vector(31 downto 0);
    signal mcause   : std_logic_vector(31 downto 0);
    signal mtval    : std_logic_vector(31 downto 0);
    signal mcycle   : unsigned(63 downto 0);
    signal minstret : unsigned(63 downto 0);
    signal fflags   : std_logic_vector(4 downto 0);
    signal frm      : std_logic_vector(2 downto 0);
    -- Integer divider
    signal div_state  : div_state_t;
    signal div_start  : std_logic;
    signal div_rem    : unsigned(31 downto 0);
    signal div_quo    : unsigned(31 downto 0);
    signal div_dvs    : unsigned(31 downto 0);
    signal div_a      : std_logic_vector(31 downto 0);
    signal div_bz     : std_logic;
    signal div_negq   : std_logic;
    signal div_negr   : std_logic;
    signal div_isrem  : std_logic;
    signal div_cnt    : integer range 0 to 32;
    signal div_result : std_logic_vector(31 downto 0);
    -- FPU
    signal fpu_state : fpu_state_t;
    signal fpu_start : std_logic;
    signal f_ins     : std_logic_vector(31 downto 0);
    signal f_a, f_b, f_c : std_logic_vector(31 downto 0);
    signal f_rm      : std_logic_vector(2 downto 0);
    signal f_res     : std_logic_vector(31 downto 0);
    signal f_flags   : std_logic_vector(4 downto 0);
    signal r_sign    : std_logic;
    signal r_m       : unsigned(FW - 1 downto 0);
    signal r_e       : integer range -1023 to 1023;
    signal f_cnt     : integer range 0 to 31;
    signal dv_rem    : unsigned(25 downto 0);
    signal dv_div    : unsigned(23 downto 0);
    signal dv_q      : unsigned(27 downto 0);
    signal sq_rad    : unsigned(53 downto 0);
    signal sq_rem    : unsigned(29 downto 0);
    signal sq_root   : unsigned(26 downto 0);

begin

    ---------------------------------------------------------------------
    -- IF stage
    ---------------------------------------------------------------------
    instr_addr <= pc;
    if_dec     <= decompress(instr_data(15 downto 0));
    if_comp    <= '0' when instr_data(1 downto 0) = "11" else '1';
    if_instr   <= if_dec(31 downto 0) when if_comp = '1' else instr_data;
    if_illegal <= if_dec(32) and if_comp;
    if_raw     <= (x"0000" & instr_data(15 downto 0)) when if_comp = '1' else instr_data;
    pc_next    <= std_logic_vector(unsigned(pc) + 2) when if_comp = '1'
                  else std_logic_vector(unsigned(pc) + 4);

    ---------------------------------------------------------------------
    -- ID stage
    ---------------------------------------------------------------------
    id_decode : process(all)
        variable c : ctrl_t;
    begin
        c := decode(ifid_instr);
        if ifid_illegal = '1' then
            c := CTRL_NOP;
            c.valid := '1';
            c.illegal := '1';
        end if;
        if ifid_valid = '0' then
            c := CTRL_NOP;
        end if;
        id_ctrl <= c;
    end process;

    id_imm <= imm_gen(ifid_instr);

    id_read : process(all)
        variable v : std_logic_vector(31 downto 0);
    begin
        if id_ctrl.rs1 = "000000" then
            v := ZERO32;
        elsif memwb_rd = id_ctrl.rs1 then
            v := memwb_val;
        elsif id_ctrl.rs1(5) = '0' then
            v := xregs(to_integer(unsigned(id_ctrl.rs1(4 downto 0))));
        else
            v := fregs(to_integer(unsigned(id_ctrl.rs1(4 downto 0))));
        end if;
        id_a <= v;

        if id_ctrl.rs2 = "000000" then
            v := ZERO32;
        elsif memwb_rd = id_ctrl.rs2 then
            v := memwb_val;
        elsif id_ctrl.rs2(5) = '0' then
            v := xregs(to_integer(unsigned(id_ctrl.rs2(4 downto 0))));
        else
            v := fregs(to_integer(unsigned(id_ctrl.rs2(4 downto 0))));
        end if;
        id_b <= v;

        if id_ctrl.rs3 = "000000" then
            v := ZERO32;
        elsif memwb_rd = id_ctrl.rs3 then
            v := memwb_val;
        elsif id_ctrl.rs3(5) = '0' then
            v := xregs(to_integer(unsigned(id_ctrl.rs3(4 downto 0))));
        else
            v := fregs(to_integer(unsigned(id_ctrl.rs3(4 downto 0))));
        end if;
        id_c <= v;
    end process;

    -- Load-use hazard (integer and floating-point registers)
    id_lu <= '1' when idex.valid = '1' and idex.load = '1' and idex.rd /= "000000" and
                      (idex.rd = id_ctrl.rs1 or idex.rd = id_ctrl.rs2 or idex.rd = id_ctrl.rs3)
             else '0';

    ---------------------------------------------------------------------
    -- EX stage: forwarding
    ---------------------------------------------------------------------
    ex_fwd : process(all)
        variable v : std_logic_vector(31 downto 0);
    begin
        v := idex_a;
        if idex.rs1 /= "000000" then
            if exmem_rd = idex.rs1 then
                v := exmem_res;
            elsif memwb_rd = idex.rs1 then
                v := memwb_val;
            end if;
        end if;
        fwd_a <= v;

        v := idex_b;
        if idex.rs2 /= "000000" then
            if exmem_rd = idex.rs2 then
                v := exmem_res;
            elsif memwb_rd = idex.rs2 then
                v := memwb_val;
            end if;
        end if;
        fwd_b <= v;

        v := idex_c;
        if idex.rs3 /= "000000" then
            if exmem_rd = idex.rs3 then
                v := exmem_res;
            elsif memwb_rd = idex.rs3 then
                v := memwb_val;
            end if;
        end if;
        fwd_c <= v;
    end process;

    ---------------------------------------------------------------------
    -- CSR read (combinational, addressed by the instruction in EX)
    ---------------------------------------------------------------------
    csr_read : process(all)
        variable addr : std_logic_vector(11 downto 0);
        variable a    : integer range 0 to 4095;
        variable r    : std_logic_vector(31 downto 0);
        variable ex   : std_logic;
    begin
        addr := idex_instr(31 downto 20);
        a := to_integer(unsigned(addr));
        r := (others => '0');
        ex := '1';
        case addr is
            when x"001" => r(4 downto 0) := fflags;
            when x"002" => r(2 downto 0) := frm;
            when x"003" => r(7 downto 5) := frm; r(4 downto 0) := fflags;
            when x"300" =>
                r(3) := ms_mie;
                r(7) := ms_mpie;
                r(12 downto 11) := "11";
                r(14 downto 13) := ms_fs;
            when x"301" => r := x"40001124";
            when x"304" => r := mie_reg;
            when x"305" => r := mtvec;
            when x"310" | x"320" | x"344" => null;
            when x"340" => r := mscratch;
            when x"341" => r := mepc;
            when x"342" => r := mcause;
            when x"343" => r := mtval;
            when x"B00" | x"C00" => r := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => r := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => r := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => r := std_logic_vector(minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => null;
            when others =>
                if (a >= 16#B03# and a <= 16#B1F#) or (a >= 16#B83# and a <= 16#B9F#) or
                   (a >= 16#323# and a <= 16#33F#) or (a >= 16#C03# and a <= 16#C1F#) or
                   (a >= 16#C83# and a <= 16#C9F#) then
                    null;
                else
                    ex := '0';
                end if;
        end case;
        csr_rdata <= r;
        csr_exists <= ex;
    end process;

    ---------------------------------------------------------------------
    -- EX stage: ALU, branches, traps
    ---------------------------------------------------------------------
    ex_main : process(all)
        variable opa, opb, res, src, pcimm : std_logic_vector(31 downto 0);
        variable f3     : std_logic_vector(2 downto 0);
        variable taken  : boolean;
        variable rm     : std_logic_vector(2 downto 0);
        variable ill, mis, wen, fpcsr, trap : std_logic;
        variable addr   : std_logic_vector(11 downto 0);
    begin
        f3 := idex_instr(14 downto 12);
        addr := idex_instr(31 downto 20);

        case idex.a_sel is
            when "01"   => opa := idex_pc;
            when "10"   => opa := ZERO32;
            when others => opa := fwd_a;
        end case;
        if idex.b_imm = '1' then
            opb := idex_imm;
        else
            opb := fwd_b;
        end if;
        res := alu(idex.alu_op, opa, opb);
        ex_alu_res <= res;

        if idex_comp = '1' then
            ex_link <= std_logic_vector(unsigned(idex_pc) + 2);
        else
            ex_link <= std_logic_vector(unsigned(idex_pc) + 4);
        end if;

        case f3 is
            when "000"  => taken := fwd_a = fwd_b;
            when "001"  => taken := fwd_a /= fwd_b;
            when "100"  => taken := signed(fwd_a) < signed(fwd_b);
            when "101"  => taken := signed(fwd_a) >= signed(fwd_b);
            when "110"  => taken := unsigned(fwd_a) < unsigned(fwd_b);
            when "111"  => taken := unsigned(fwd_a) >= unsigned(fwd_b);
            when others => taken := false;
        end case;

        -- Effective rounding mode
        if f3 = "111" then
            rm := frm;
        else
            rm := f3;
        end if;
        rm_eff <= rm;

        -- CSR access
        if f3(2) = '1' then
            src := x"000000" & "000" & idex_instr(19 downto 15);
        else
            src := fwd_a;
        end if;
        wen := '0';
        if f3(1 downto 0) = "01" or idex_instr(19 downto 15) /= "00000" then
            wen := '1';
        end if;
        csr_wen <= wen;
        case f3(1 downto 0) is
            when "10"   => csr_wval <= csr_rdata or src;
            when "11"   => csr_wval <= csr_rdata and (not src);
            when others => csr_wval <= src;
        end case;
        fpcsr := b2s(addr = x"001" or addr = x"002" or addr = x"003");

        -- Exceptions
        ill := idex.illegal;
        if idex.fp_any = '1' and ms_fs = "00" then
            ill := '1';
        end if;
        if idex.fp_rm = '1' and (rm = "101" or rm = "110" or rm = "111") then
            ill := '1';
        end if;
        if idex.csr = '1' then
            if csr_exists = '0' or (wen = '1' and addr(11 downto 10) = "11") or
               (fpcsr = '1' and ms_fs = "00") then
                ill := '1';
            end if;
        end if;
        mis := '0';
        if idex.load = '1' or idex.store = '1' then
            if f3(1 downto 0) = "01" and res(0) = '1' then
                mis := '1';
            elsif f3(1 downto 0) = "10" and res(1 downto 0) /= "00" then
                mis := '1';
            end if;
        end if;

        trap := idex.valid and (ill or idex.ecall or idex.ebreak or mis);
        ex_trap <= trap;

        ex_cause <= (others => '0');
        ex_tval <= (others => '0');
        if ill = '1' then
            ex_cause <= x"00000002";
            ex_tval <= idex_raw;
        elsif idex.ecall = '1' then
            ex_cause <= x"0000000B";
        elsif idex.ebreak = '1' then
            ex_cause <= x"00000003";
            ex_tval <= idex_pc;
        elsif idex.load = '1' then
            ex_cause <= x"00000004";
            ex_tval <= res;
        else
            ex_cause <= x"00000006";
            ex_tval <= res;
        end if;

        -- Control flow
        pcimm := std_logic_vector(unsigned(idex_pc) + unsigned(idex_imm));
        ex_flow <= '0';
        ex_target <= pcimm;
        if trap = '1' then
            ex_flow <= '1';
            ex_target <= mtvec(31 downto 2) & "00";
        elsif idex.valid = '1' then
            if idex.mret = '1' then
                ex_flow <= '1';
                ex_target <= mepc;
            elsif idex.jal = '1' then
                ex_flow <= '1';
            elsif idex.jalr = '1' then
                ex_flow <= '1';
                ex_target <= res(31 downto 1) & '0';
            elsif idex.branch = '1' and taken then
                ex_flow <= '1';
            end if;
        end if;
    end process;

    ex_stall <= '1' when idex.valid = '1' and
                         ((idex.divop = '1' and div_state /= D_DONE) or
                          (idex.fpu = '1' and ex_trap = '0' and fpu_state /= F_DONE))
                else '0';
    ex_commit   <= idex.valid and (not ex_stall);
    ex_redirect <= ex_flow and (not ex_stall);

    div_start <= '1' when idex.valid = '1' and idex.divop = '1' and div_state = D_IDLE else '0';
    fpu_start <= '1' when idex.valid = '1' and idex.fpu = '1' and ex_trap = '0' and
                          fpu_state = F_IDLE else '0';

    ex_res_mux : process(all)
    begin
        if idex.res_sel = R_LINK then
            ex_result <= ex_link;
        elsif idex.res_sel = R_CSR then
            ex_result <= csr_rdata;
        elsif idex.res_sel = R_DIV then
            ex_result <= div_result;
        elsif idex.res_sel = R_FPU then
            ex_result <= f_res;
        else
            ex_result <= ex_alu_res;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- MEM stage
    ---------------------------------------------------------------------
    data_addr       <= exmem_res;
    data_write      <= exmem_store and (not rst);
    data_width      <= exmem_f3(1 downto 0) when (exmem_load = '1' or exmem_store = '1') else "10";
    data_write_data <= exmem_sdata;

    ---------------------------------------------------------------------
    -- Pipeline registers, PC and register files
    ---------------------------------------------------------------------
    pipeline : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
            ifid_valid <= '0';
            ifid_pc <= (others => '0');
            ifid_instr <= x"00000013";
            ifid_raw <= x"00000013";
            ifid_comp <= '0';
            ifid_illegal <= '0';
            idex <= CTRL_NOP;
            idex_pc <= (others => '0');
            idex_instr <= x"00000013";
            idex_raw <= x"00000013";
            idex_comp <= '0';
            idex_imm <= (others => '0');
            idex_a <= (others => '0');
            idex_b <= (others => '0');
            idex_c <= (others => '0');
            exmem_rd <= (others => '0');
            exmem_res <= (others => '0');
            exmem_load <= '0';
            exmem_store <= '0';
            exmem_f3 <= "010";
            exmem_sdata <= (others => '0');
            memwb_rd <= (others => '0');
            memwb_val <= (others => '0');
            xregs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            -- WB: register file write
            if memwb_rd /= "000000" then
                if memwb_rd(5) = '0' then
                    xregs(to_integer(unsigned(memwb_rd(4 downto 0)))) <= memwb_val;
                else
                    fregs(to_integer(unsigned(memwb_rd(4 downto 0)))) <= memwb_val;
                end if;
            end if;

            -- MEM/WB
            memwb_rd <= exmem_rd;
            if exmem_load = '1' then
                memwb_val <= load_ext(exmem_f3, exmem_res(1 downto 0), data_read_data);
            else
                memwb_val <= exmem_res;
            end if;

            if ex_stall = '1' then
                -- Multi-cycle unit busy: hold PC, IF/ID, ID/EX; bubble into EX/MEM
                exmem_rd <= (others => '0');
                exmem_load <= '0';
                exmem_store <= '0';
                idex_a <= fwd_a;
                idex_b <= fwd_b;
                idex_c <= fwd_c;
            else
                -- EX/MEM
                if idex.valid = '1' and ex_trap = '0' then
                    exmem_rd <= idex.rd;
                    exmem_res <= ex_result;
                    exmem_load <= idex.load;
                    exmem_store <= idex.store;
                    exmem_f3 <= idex_instr(14 downto 12);
                    exmem_sdata <= fwd_b;
                else
                    exmem_rd <= (others => '0');
                    exmem_load <= '0';
                    exmem_store <= '0';
                end if;

                if ex_redirect = '1' then
                    pc <= ex_target;
                    ifid_valid <= '0';
                    idex <= CTRL_NOP;
                elsif id_lu = '1' then
                    idex <= CTRL_NOP;
                else
                    idex <= id_ctrl;
                    idex_pc <= ifid_pc;
                    idex_instr <= ifid_instr;
                    idex_raw <= ifid_raw;
                    idex_comp <= ifid_comp;
                    idex_imm <= id_imm;
                    idex_a <= id_a;
                    idex_b <= id_b;
                    idex_c <= id_c;
                    ifid_valid <= '1';
                    ifid_pc <= pc;
                    ifid_instr <= if_instr;
                    ifid_raw <= if_raw;
                    ifid_comp <= if_comp;
                    ifid_illegal <= if_illegal;
                    pc <= pc_next;
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- CSR state (committed when the instruction leaves EX)
    ---------------------------------------------------------------------
    csr_seq : process(clk, rst)
        variable addr : std_logic_vector(11 downto 0);
        variable newf : std_logic_vector(4 downto 0);
    begin
        if rst = '1' then
            ms_mie <= '0';
            ms_mpie <= '0';
            ms_fs <= "01";
            mie_reg <= (others => '0');
            mtvec <= (others => '0');
            mscratch <= (others => '0');
            mepc <= (others => '0');
            mcause <= (others => '0');
            mtval <= (others => '0');
            mcycle <= (others => '0');
            minstret <= (others => '0');
            fflags <= (others => '0');
            frm <= (others => '0');
        elsif rising_edge(clk) then
            mcycle <= mcycle + 1;
            if ex_commit = '1' then
                if ex_trap = '1' then
                    mepc <= idex_pc(31 downto 1) & '0';
                    mcause <= ex_cause;
                    mtval <= ex_tval;
                    ms_mpie <= ms_mie;
                    ms_mie <= '0';
                else
                    minstret <= minstret + 1;
                    if idex.mret = '1' then
                        ms_mie <= ms_mpie;
                        ms_mpie <= '1';
                    end if;
                    if idex.fpu = '1' then
                        fflags <= fflags or f_flags;
                        newf := f_flags and (not fflags);
                        if newf /= "00000" and ms_fs /= "00" then
                            ms_fs <= "11";
                        end if;
                    end if;
                    if idex.rd(5) = '1' and ms_fs /= "00" then
                        ms_fs <= "11";
                    end if;
                    if idex.csr = '1' and csr_wen = '1' then
                        addr := idex_instr(31 downto 20);
                        case addr is
                            when x"001" =>
                                fflags <= csr_wval(4 downto 0);
                                ms_fs <= "11";
                            when x"002" =>
                                frm <= csr_wval(2 downto 0);
                                ms_fs <= "11";
                            when x"003" =>
                                frm <= csr_wval(7 downto 5);
                                fflags <= csr_wval(4 downto 0);
                                ms_fs <= "11";
                            when x"300" =>
                                ms_mie <= csr_wval(3);
                                ms_mpie <= csr_wval(7);
                                ms_fs <= csr_wval(14 downto 13);
                            when x"304" => mie_reg <= csr_wval;
                            when x"305" => mtvec <= csr_wval(31 downto 2) & '0' & csr_wval(0);
                            when x"340" => mscratch <= csr_wval;
                            when x"341" => mepc <= csr_wval(31 downto 1) & '0';
                            when x"342" => mcause <= csr_wval;
                            when x"343" => mtval <= csr_wval;
                            when x"B00" => mcycle(31 downto 0) <= unsigned(csr_wval);
                            when x"B80" => mcycle(63 downto 32) <= unsigned(csr_wval);
                            when x"B02" => minstret(31 downto 0) <= unsigned(csr_wval);
                            when x"B82" => minstret(63 downto 32) <= unsigned(csr_wval);
                            when others => null;
                        end case;
                    end if;
                end if;
            end if;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- Iterative integer divider (restoring, 32 steps)
    ---------------------------------------------------------------------
    divider : process(clk, rst)
        variable t   : unsigned(32 downto 0);
        variable sgn : std_logic;
    begin
        if rst = '1' then
            div_state <= D_IDLE;
            div_rem <= (others => '0');
            div_quo <= (others => '0');
            div_dvs <= (others => '0');
            div_a <= (others => '0');
            div_bz <= '0';
            div_negq <= '0';
            div_negr <= '0';
            div_isrem <= '0';
            div_cnt <= 0;
        elsif rising_edge(clk) then
            case div_state is
                when D_IDLE =>
                    if div_start = '1' then
                        sgn := not idex_instr(12);
                        if sgn = '1' and fwd_a(31) = '1' then
                            div_quo <= unsigned(-signed(fwd_a));
                        else
                            div_quo <= unsigned(fwd_a);
                        end if;
                        if sgn = '1' and fwd_b(31) = '1' then
                            div_dvs <= unsigned(-signed(fwd_b));
                        else
                            div_dvs <= unsigned(fwd_b);
                        end if;
                        div_rem <= (others => '0');
                        div_a <= fwd_a;
                        div_bz <= b2s(fwd_b = ZERO32);
                        div_negq <= sgn and (fwd_a(31) xor fwd_b(31));
                        div_negr <= sgn and fwd_a(31);
                        div_isrem <= idex_instr(13);
                        div_cnt <= 32;
                        div_state <= D_BUSY;
                    end if;
                when D_BUSY =>
                    t := div_rem & div_quo(31);
                    if t >= resize(div_dvs, 33) then
                        t := t - resize(div_dvs, 33);
                        div_quo <= div_quo(30 downto 0) & '1';
                    else
                        div_quo <= div_quo(30 downto 0) & '0';
                    end if;
                    div_rem <= t(31 downto 0);
                    if div_cnt = 1 then
                        div_state <= D_DONE;
                    end if;
                    if div_cnt /= 0 then
                        div_cnt <= div_cnt - 1;
                    end if;
                when D_DONE =>
                    div_state <= D_IDLE;
            end case;
        end if;
    end process;

    div_out : process(all)
        variable q, r : std_logic_vector(31 downto 0);
    begin
        if div_bz = '1' then
            q := (others => '1');
            r := div_a;
        else
            if div_negq = '1' then
                q := std_logic_vector(-signed(div_quo));
            else
                q := std_logic_vector(div_quo);
            end if;
            if div_negr = '1' then
                r := std_logic_vector(-signed(div_rem));
            else
                r := std_logic_vector(div_rem);
            end if;
        end if;
        if div_isrem = '1' then
            div_result <= r;
        else
            div_result <= q;
        end if;
    end process;

    ---------------------------------------------------------------------
    -- Multi-cycle floating-point unit
    ---------------------------------------------------------------------
    fpu : process(clk, rst)
        variable fa, fb, fc : fp_t;
        variable va, vb, vc : std_logic_vector(31 downto 0);
        variable opc, f5    : std_logic_vector(4 downto 0);
        variable f3         : std_logic_vector(2 downto 0);
        variable do_fma     : boolean;
        variable negp, negc, mulm, sp, sc, sg : std_logic;
        variable res        : std_logic_vector(31 downto 0);
        variable flg        : std_logic_vector(4 downto 0);
        variable nxt        : fpu_state_t;
        variable prod       : unsigned(47 downto 0);
        variable fx, fy, fsum : unsigned(FW - 1 downto 0);
        variable ep, d, nd, sh1, fe, sx : integer;
        variable lza, lzb   : natural;
        variable mna        : unsigned(23 downto 0);
        variable m25        : unsigned(24 downto 0);
        variable v54        : unsigned(53 downto 0);
        variable both_zero  : boolean;
        variable uns        : std_logic;
        variable mag        : unsigned(32 downto 0);
        variable t50        : unsigned(49 downto 0);
        variable g, s, inv  : std_logic;
        variable mag32      : unsigned(31 downto 0);
        variable drem       : unsigned(25 downto 0);
        variable dq         : unsigned(27 downto 0);
        variable q29        : unsigned(28 downto 0);
        variable srem, strial : unsigned(29 downto 0);
        variable sroot      : unsigned(26 downto 0);
        variable r28        : unsigned(27 downto 0);
        variable rp         : std_logic_vector(36 downto 0);
    begin
        if rst = '1' then
            fpu_state <= F_IDLE;
            f_ins <= (others => '0');
            f_a <= (others => '0');
            f_b <= (others => '0');
            f_c <= (others => '0');
            f_rm <= "000";
            f_res <= (others => '0');
            f_flags <= (others => '0');
            r_sign <= '0';
            r_m <= (others => '0');
            r_e <= 0;
            f_cnt <= 0;
            dv_rem <= (others => '0');
            dv_div <= (others => '0');
            dv_q <= (others => '0');
            sq_rad <= (others => '0');
            sq_rem <= (others => '0');
            sq_root <= (others => '0');
        elsif rising_edge(clk) then
            case fpu_state is
                when F_IDLE =>
                    if fpu_start = '1' then
                        f_ins <= idex_instr;
                        f_a <= fwd_a;
                        f_b <= fwd_b;
                        f_c <= fwd_c;
                        f_rm <= rm_eff;
                        fpu_state <= F_EXEC;
                    end if;

                when F_EXEC =>
                    res := (others => '0');
                    flg := "00000";
                    nxt := F_DONE;
                    opc := f_ins(6 downto 2);
                    f5 := f_ins(31 downto 27);
                    f3 := f_ins(14 downto 12);
                    do_fma := false;
                    negp := '0';
                    negc := '0';
                    mulm := '0';
                    va := f_a;
                    vb := f_b;
                    vc := f_c;
                    if opc(4 downto 2) = "100" then
                        do_fma := true;
                        negp := f_ins(3);
                        negc := f_ins(2);
                    elsif f5 = "00000" then
                        do_fma := true;
                        vb := FP_ONE;
                        vc := f_b;
                    elsif f5 = "00001" then
                        do_fma := true;
                        vb := FP_ONE;
                        vc := f_b;
                        negc := '1';
                    elsif f5 = "00010" then
                        do_fma := true;
                        vc := ZERO32;
                        mulm := '1';
                    end if;
                    fa := unpack(va);
                    fb := unpack(vb);
                    fc := unpack(vc);

                    if do_fma then
                        sp := fa.sign xor fb.sign xor negp;
                        sc := fc.sign xor negc;
                        if mulm = '1' then
                            sc := sp;
                        end if;
                        if (fa.inf and fb.zero) = '1' or (fa.zero and fb.inf) = '1' then
                            res := QNAN;
                            flg(4) := '1';
                        elsif (fa.nan or fb.nan or fc.nan) = '1' then
                            res := QNAN;
                            flg(4) := fa.snan or fb.snan or fc.snan;
                        elsif (fa.inf or fb.inf) = '1' then
                            if fc.inf = '1' and sc /= sp then
                                res := QNAN;
                                flg(4) := '1';
                            else
                                res := sp & INF31;
                            end if;
                        elsif fc.inf = '1' then
                            res := sc & INF31;
                        elsif (fa.zero or fb.zero) = '1' then
                            if fc.zero = '1' then
                                if sp = sc then
                                    res := sp & ZERO31;
                                elsif f_rm = "010" then
                                    res := '1' & ZERO31;
                                else
                                    res := ZERO32;
                                end if;
                            else
                                res := sc & vc(30 downto 0);
                            end if;
                        else
                            prod := fa.mant * fb.mant;
                            ep := fa.exp + fb.exp - 300;
                            if fc.zero = '1' then
                                fx := resize(prod, FW);
                                fy := (others => '0');
                                fe := ep;
                            else
                                d := fc.exp - fa.exp - fb.exp + 150;
                                if d >= 0 then
                                    if d > 75 then
                                        sh1 := 75;
                                    else
                                        sh1 := d;
                                    end if;
                                    fx := srl_jam(resize(prod, FW), d - sh1);
                                    fy := shift_left(resize(fc.mant, FW), sh1);
                                    fe := ep + d - sh1;
                                else
                                    nd := -d;
                                    if nd > 27 then
                                        sh1 := 27;
                                    else
                                        sh1 := nd;
                                    end if;
                                    fx := shift_left(resize(prod, FW), sh1);
                                    fy := srl_jam(resize(fc.mant, FW), nd - sh1);
                                    fe := ep - sh1;
                                end if;
                            end if;
                            if sp = sc then
                                fsum := fx + fy;
                                sg := sp;
                            elsif fx >= fy then
                                fsum := fx - fy;
                                sg := sp;
                            else
                                fsum := fy - fx;
                                sg := sc;
                            end if;
                            if any1(fsum) = '0' then
                                if f_rm = "010" then
                                    res := '1' & ZERO31;
                                else
                                    res := ZERO32;
                                end if;
                            else
                                r_sign <= sg;
                                r_m <= fsum;
                                r_e <= fe;
                                nxt := F_ROUND;
                            end if;
                        end if;
                    else
                        case f5 is
                            when "00011" => -- FDIV
                                sg := fa.sign xor fb.sign;
                                if (fa.nan or fb.nan) = '1' then
                                    res := QNAN;
                                    flg(4) := fa.snan or fb.snan;
                                elsif (fa.inf and fb.inf) = '1' or (fa.zero and fb.zero) = '1' then
                                    res := QNAN;
                                    flg(4) := '1';
                                elsif fa.inf = '1' then
                                    res := sg & INF31;
                                elsif fb.inf = '1' then
                                    res := sg & ZERO31;
                                elsif fb.zero = '1' then
                                    res := sg & INF31;
                                    flg(3) := '1';
                                elsif fa.zero = '1' then
                                    res := sg & ZERO31;
                                else
                                    lza := clz_u(fa.mant);
                                    lzb := clz_u(fb.mant);
                                    dv_rem <= resize(shift_left(fa.mant, lza), 26);
                                    dv_div <= shift_left(fb.mant, lzb);
                                    dv_q <= (others => '0');
                                    r_sign <= sg;
                                    r_e <= (fa.exp - lza) - (fb.exp - lzb) - 28;
                                    f_cnt <= 28;
                                    nxt := F_DIV;
                                end if;
                            when "01011" => -- FSQRT
                                if fa.nan = '1' then
                                    res := QNAN;
                                    flg(4) := fa.snan;
                                elsif fa.zero = '1' then
                                    res := f_a;
                                elsif fa.sign = '1' then
                                    res := QNAN;
                                    flg(4) := '1';
                                elsif fa.inf = '1' then
                                    res := f_a;
                                else
                                    lza := clz_u(fa.mant);
                                    mna := shift_left(fa.mant, lza);
                                    sx := fa.exp - lza - 150;
                                    if (sx mod 2) /= 0 then
                                        m25 := mna & '0';
                                        sx := sx - 1;
                                    else
                                        m25 := '0' & mna;
                                    end if;
                                    v54 := (others => '0');
                                    v54(52 downto 28) := m25;
                                    sq_rad <= v54;
                                    sq_rem <= (others => '0');
                                    sq_root <= (others => '0');
                                    r_sign <= '0';
                                    r_e <= sx / 2 - 15;
                                    f_cnt <= 27;
                                    nxt := F_SQRT;
                                end if;
                            when "00100" => -- FSGNJ / FSGNJN / FSGNJX
                                if f3 = "000" then
                                    sg := f_b(31);
                                elsif f3 = "001" then
                                    sg := not f_b(31);
                                else
                                    sg := f_a(31) xor f_b(31);
                                end if;
                                res := sg & f_a(30 downto 0);
                            when "00101" => -- FMIN / FMAX
                                flg(4) := fa.snan or fb.snan;
                                if fa.nan = '1' and fb.nan = '1' then
                                    res := QNAN;
                                elsif fa.nan = '1' then
                                    res := f_b;
                                elsif fb.nan = '1' then
                                    res := f_a;
                                else
                                    both_zero := fa.zero = '1' and fb.zero = '1';
                                    if f3(0) = '0' then
                                        if fp_lt(f_a, f_b) or (both_zero and fa.sign = '1') then
                                            res := f_a;
                                        else
                                            res := f_b;
                                        end if;
                                    else
                                        if fp_lt(f_b, f_a) or (both_zero and fa.sign = '0') then
                                            res := f_a;
                                        else
                                            res := f_b;
                                        end if;
                                    end if;
                                end if;
                            when "10100" => -- FEQ / FLT / FLE
                                if (fa.nan or fb.nan) = '1' then
                                    if f3 = "010" then
                                        flg(4) := fa.snan or fb.snan;
                                    else
                                        flg(4) := '1';
                                    end if;
                                else
                                    if f3 = "010" then
                                        res(0) := b2s(fp_eq(f_a, f_b));
                                    elsif f3 = "001" then
                                        res(0) := b2s(fp_lt(f_a, f_b));
                                    else
                                        res(0) := b2s(fp_lt(f_a, f_b) or fp_eq(f_a, f_b));
                                    end if;
                                end if;
                            when "11000" => -- FCVT.W.S / FCVT.WU.S
                                uns := f_ins(20);
                                inv := '0';
                                g := '0';
                                s := '0';
                                mag := (others => '0');
                                if fa.nan = '1' then
                                    inv := '1';
                                    if uns = '1' then
                                        res := x"FFFFFFFF";
                                    else
                                        res := x"7FFFFFFF";
                                    end if;
                                elsif fa.inf = '1' or fa.exp > 158 then
                                    inv := '1';
                                    if fa.sign = '0' then
                                        if uns = '1' then
                                            res := x"FFFFFFFF";
                                        else
                                            res := x"7FFFFFFF";
                                        end if;
                                    else
                                        if uns = '1' then
                                            res := x"00000000";
                                        else
                                            res := x"80000000";
                                        end if;
                                    end if;
                                else
                                    sh1 := fa.exp - 150;
                                    if sh1 >= 0 then
                                        mag := shift_left(resize(fa.mant, 33), sh1);
                                    elsif sh1 < -26 then
                                        s := any1(fa.mant);
                                    else
                                        t50 := fa.mant & to_unsigned(0, 26);
                                        t50 := shift_right(t50, -sh1);
                                        mag := resize(t50(49 downto 26), 33);
                                        g := t50(25);
                                        s := any1(t50(24 downto 0));
                                    end if;
                                    if round_inc(f_rm, fa.sign, mag(0), g, s) = '1' then
                                        mag := mag + 1;
                                    end if;
                                    if uns = '1' then
                                        if fa.sign = '1' and any1(mag) = '1' then
                                            inv := '1';
                                            res := x"00000000";
                                        elsif mag(32) = '1' then
                                            inv := '1';
                                            res := x"FFFFFFFF";
                                        else
                                            res := std_logic_vector(mag(31 downto 0));
                                        end if;
                                    else
                                        if fa.sign = '0' then
                                            if mag(32 downto 31) /= "00" then
                                                inv := '1';
                                                res := x"7FFFFFFF";
                                            else
                                                res := std_logic_vector(mag(31 downto 0));
                                            end if;
                                        else
                                            if mag(32) = '1' or
                                               (mag(31) = '1' and any1(mag(30 downto 0)) = '1') then
                                                inv := '1';
                                                res := x"80000000";
                                            else
                                                res := std_logic_vector(-signed(mag(31 downto 0)));
                                            end if;
                                        end if;
                                    end if;
                                end if;
                                if inv = '1' then
                                    flg := "10000";
                                else
                                    flg(0) := g or s;
                                end if;
                            when "11010" => -- FCVT.S.W / FCVT.S.WU
                                if f_ins(20) = '0' and f_a(31) = '1' then
                                    sg := '1';
                                    mag32 := unsigned(-signed(f_a));
                                else
                                    sg := '0';
                                    mag32 := unsigned(f_a);
                                end if;
                                if any1(mag32) = '0' then
                                    res := ZERO32;
                                else
                                    r_sign <= sg;
                                    r_m <= resize(mag32, FW);
                                    r_e <= 0;
                                    nxt := F_ROUND;
                                end if;
                            when "11100" => -- FMV.X.W / FCLASS.S
                                if f3 = "000" then
                                    res := f_a;
                                else
                                    if fa.nan = '1' then
                                        if fa.snan = '1' then
                                            res(8) := '1';
                                        else
                                            res(9) := '1';
                                        end if;
                                    elsif fa.inf = '1' then
                                        if fa.sign = '1' then
                                            res(0) := '1';
                                        else
                                            res(7) := '1';
                                        end if;
                                    elsif fa.zero = '1' then
                                        if fa.sign = '1' then
                                            res(3) := '1';
                                        else
                                            res(4) := '1';
                                        end if;
                                    elsif f_a(30 downto 23) = "00000000" then
                                        if fa.sign = '1' then
                                            res(2) := '1';
                                        else
                                            res(5) := '1';
                                        end if;
                                    else
                                        if fa.sign = '1' then
                                            res(1) := '1';
                                        else
                                            res(6) := '1';
                                        end if;
                                    end if;
                                end if;
                            when "11110" => -- FMV.W.X
                                res := f_a;
                            when others =>
                                null;
                        end case;
                    end if;
                    f_res <= res;
                    f_flags <= flg;
                    fpu_state <= nxt;

                when F_DIV =>
                    if dv_rem >= resize(dv_div, 26) then
                        drem := dv_rem - resize(dv_div, 26);
                        dq := dv_q(26 downto 0) & '1';
                    else
                        drem := dv_rem;
                        dq := dv_q(26 downto 0) & '0';
                    end if;
                    dv_rem <= shift_left(drem, 1);
                    dv_q <= dq;
                    if f_cnt = 1 then
                        q29 := dq & any1(drem);
                        r_m <= resize(q29, FW);
                        fpu_state <= F_ROUND;
                    end if;
                    if f_cnt /= 0 then
                        f_cnt <= f_cnt - 1;
                    end if;

                when F_SQRT =>
                    srem := sq_rem(27 downto 0) & sq_rad(53 downto 52);
                    strial := (others => '0');
                    strial(28 downto 2) := sq_root;
                    strial(0) := '1';
                    if srem >= strial then
                        srem := srem - strial;
                        sroot := sq_root(25 downto 0) & '1';
                    else
                        sroot := sq_root(25 downto 0) & '0';
                    end if;
                    sq_rem <= srem;
                    sq_root <= sroot;
                    sq_rad <= sq_rad(51 downto 0) & "00";
                    if f_cnt = 1 then
                        r28 := sroot & any1(srem);
                        r_m <= resize(r28, FW);
                        fpu_state <= F_ROUND;
                    end if;
                    if f_cnt /= 0 then
                        f_cnt <= f_cnt - 1;
                    end if;

                when F_ROUND =>
                    rp := round_pack(r_sign, r_m, r_e, f_rm);
                    f_res <= rp(31 downto 0);
                    f_flags <= rp(36 downto 32);
                    fpu_state <= F_DONE;

                when F_DONE =>
                    fpu_state <= F_IDLE;
            end case;
        end if;
    end process;

end architecture rtl;
