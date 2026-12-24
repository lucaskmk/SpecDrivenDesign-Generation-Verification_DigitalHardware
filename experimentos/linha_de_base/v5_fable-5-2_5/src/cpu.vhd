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
    subtype regid is std_logic_vector(5 downto 0);  -- bit 5 = FP bank, "000000" = none
    type word_array is array (0 to 31) of word;

    constant ZERO32 : word := (others => '0');
    constant NOREG  : regid := (others => '0');
    constant QNAN   : word := x"7FC00000";

    type kind_t is (K_ALU, K_LOAD, K_STORE, K_BRANCH, K_JAL, K_JALR, K_CSR,
                    K_ECALL, K_EBREAK, K_MRET, K_DIV, K_FPMC, K_FPCOMB);

    type dec_t is record
        illegal : std_logic;
        kind    : kind_t;
        rs1     : regid;
        rs2     : regid;
        rs3     : regid;
        rd      : regid;
        imm     : word;
        is_fp   : std_logic;
        use_rm  : std_logic;
    end record;

    type fres_t is record
        val   : word;
        flags : std_logic_vector(4 downto 0);  -- NV DZ OF UF NX
    end record;

    type mc_state_t is (MC_IDLE, MC_PREP, MC_DIV, MC_FDIV, MC_FSQRT, MC_ROUND, MC_DONE);

    ------------------------------------------------------------------
    -- Compressed instruction expander (Zca + Zcf)
    ------------------------------------------------------------------
    function decompress(ci : std_logic_vector(15 downto 0)) return std_logic_vector is
        variable r     : word := (others => '0');
        variable ill   : std_logic := '0';
        variable op    : std_logic_vector(1 downto 0);
        variable f3    : std_logic_vector(2 downto 0);
        variable sel2  : std_logic_vector(1 downto 0);
        variable sel3  : std_logic_vector(1 downto 0);
        variable rdp, rs1p, rfull, rs2f : std_logic_vector(4 downto 0);
        variable imm6  : std_logic_vector(5 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable j12   : std_logic_vector(11 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
        variable b9    : std_logic_vector(8 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable sp10  : std_logic_vector(9 downto 0);
        variable u20   : std_logic_vector(19 downto 0);
    begin
        op := ci(1 downto 0);
        f3 := ci(15 downto 13);
        sel2 := ci(11 downto 10);
        sel3 := ci(6 downto 5);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rfull := ci(11 downto 7);
        rs2f := ci(6 downto 2);
        imm6 := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(imm6), 12));
        j12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        j21 := std_logic_vector(resize(signed(j12), 21));
        b9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b13 := std_logic_vector(resize(signed(b9), 13));
        case op is
            when "00" =>
                case f3 is
                    when "000" =>
                        imm12 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        r := imm12 & "00010" & "000" & rdp & "0010011";
                        if ci(12 downto 5) = "00000000" then
                            ill := '1';
                        end if;
                    when "010" | "011" =>
                        imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                        r := imm12 & rs1p & "010" & rdp & "0000011";
                        if f3 = "011" then
                            r(6 downto 0) := "0000111";
                        end if;
                    when "110" | "111" =>
                        imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                        r := imm12(11 downto 5) & rdp & rs1p & "010" & imm12(4 downto 0) & "0100011";
                        if f3 = "111" then
                            r(6 downto 0) := "0100111";
                        end if;
                    when others =>
                        ill := '1';
                end case;
            when "01" =>
                case f3 is
                    when "000" =>
                        r := imm12 & rfull & "000" & rfull & "0010011";
                    when "001" | "101" =>
                        r := j21(20) & j21(10 downto 1) & j21(11) & j21(19 downto 12) & "00001" & "1101111";
                        if f3 = "101" then
                            r(11 downto 7) := "00000";
                        end if;
                    when "010" =>
                        r := imm12 & "00000" & "000" & rfull & "0010011";
                    when "011" =>
                        if rfull = "00010" then
                            sp10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                            imm12 := std_logic_vector(resize(signed(sp10), 12));
                            r := imm12 & "00010" & "000" & "00010" & "0010011";
                        else
                            u20 := std_logic_vector(resize(signed(imm6), 20));
                            r := u20 & rfull & "0110111";
                        end if;
                        if imm6 = "000000" then
                            ill := '1';
                        end if;
                    when "100" =>
                        case sel2 is
                            when "00" | "01" =>
                                r := "0000000" & rs2f & rs1p & "101" & rs1p & "0010011";
                                if sel2 = "01" then
                                    r(30) := '1';
                                end if;
                                if ci(12) = '1' then
                                    ill := '1';
                                end if;
                            when "10" =>
                                r := imm12 & rs1p & "111" & rs1p & "0010011";
                            when others =>
                                case sel3 is
                                    when "00" => r := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                                    when "01" => r := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                                    when "10" => r := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                                    when others => r := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                                end case;
                                if ci(12) = '1' then
                                    ill := '1';
                                end if;
                        end case;
                    when others =>  -- "110" C.BEQZ, "111" C.BNEZ
                        r := b13(12) & b13(10 downto 5) & "00000" & rs1p & "000" & b13(4 downto 1) & b13(11) & "1100011";
                        if f3 = "111" then
                            r(12) := '1';
                        end if;
                end case;
            when "10" =>
                case f3 is
                    when "000" =>
                        r := "0000000" & rs2f & rfull & "001" & rfull & "0010011";
                        if ci(12) = '1' then
                            ill := '1';
                        end if;
                    when "010" | "011" =>
                        imm12 := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        r := imm12 & "00010" & "010" & rfull & "0000011";
                        if f3 = "011" then
                            r(6 downto 0) := "0000111";
                        elsif rfull = "00000" then
                            ill := '1';
                        end if;
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2f = "00000" then
                                r := x"000" & rfull & "000" & "00000" & "1100111";
                                if rfull = "00000" then
                                    ill := '1';
                                end if;
                            else
                                r := "0000000" & rs2f & "00000" & "000" & rfull & "0110011";
                            end if;
                        else
                            if rs2f = "00000" then
                                if rfull = "00000" then
                                    r := x"00100073";
                                else
                                    r := x"000" & rfull & "000" & "00001" & "1100111";
                                end if;
                            else
                                r := "0000000" & rs2f & rfull & "000" & rfull & "0110011";
                            end if;
                        end if;
                    when "110" | "111" =>
                        imm12 := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        r := imm12(11 downto 5) & rs2f & "00010" & "010" & imm12(4 downto 0) & "0100011";
                        if f3 = "111" then
                            r(6 downto 0) := "0100111";
                        end if;
                    when others =>
                        ill := '1';
                end case;
            when others =>
                null;
        end case;
        return ill & r;
    end function;

    ------------------------------------------------------------------
    -- Instruction decoder
    ------------------------------------------------------------------
    function decode(i : word) return dec_t is
        variable d   : dec_t;
        variable opc : std_logic_vector(6 downto 0);
        variable f3  : std_logic_vector(2 downto 0);
        variable f7  : std_logic_vector(6 downto 0);
        variable r2  : std_logic_vector(4 downto 0);
        variable xr1, xr2, xrd, fr1, fr2, fr3, frd : regid;
        variable rm_ok : boolean;
        variable ok  : boolean;
        variable i12 : std_logic_vector(11 downto 0);
        variable s12 : std_logic_vector(11 downto 0);
        variable b13 : std_logic_vector(12 downto 0);
        variable j21 : std_logic_vector(20 downto 0);
    begin
        opc := i(6 downto 0);
        f3 := i(14 downto 12);
        f7 := i(31 downto 25);
        r2 := i(24 downto 20);
        xr1 := '0' & i(19 downto 15);
        xr2 := '0' & i(24 downto 20);
        xrd := '0' & i(11 downto 7);
        fr1 := '1' & i(19 downto 15);
        fr2 := '1' & i(24 downto 20);
        fr3 := '1' & i(31 downto 27);
        frd := '1' & i(11 downto 7);
        i12 := i(31 downto 20);
        s12 := i(31 downto 25) & i(11 downto 7);
        b13 := i(31) & i(7) & i(30 downto 25) & i(11 downto 8) & '0';
        j21 := i(31) & i(19 downto 12) & i(20) & i(30 downto 21) & '0';
        rm_ok := (f3 /= "101") and (f3 /= "110");
        ok := true;
        d.illegal := '0';
        d.kind := K_ALU;
        d.rs1 := NOREG;
        d.rs2 := NOREG;
        d.rs3 := NOREG;
        d.rd := NOREG;
        d.imm := std_logic_vector(resize(signed(i12), 32));
        d.is_fp := '0';
        d.use_rm := '0';
        case opc is
            when "0110111" | "0010111" =>
                d.rd := xrd;
                d.imm := i(31 downto 12) & x"000";
            when "1101111" =>
                d.kind := K_JAL;
                d.rd := xrd;
                d.imm := std_logic_vector(resize(signed(j21), 32));
            when "1100111" =>
                d.kind := K_JALR;
                d.rs1 := xr1;
                d.rd := xrd;
                ok := (f3 = "000");
            when "1100011" =>
                d.kind := K_BRANCH;
                d.rs1 := xr1;
                d.rs2 := xr2;
                d.imm := std_logic_vector(resize(signed(b13), 32));
                ok := (f3 /= "010") and (f3 /= "011");
            when "0000011" =>
                d.kind := K_LOAD;
                d.rs1 := xr1;
                d.rd := xrd;
                ok := (f3 = "000") or (f3 = "001") or (f3 = "010") or (f3 = "100") or (f3 = "101");
            when "0100011" =>
                d.kind := K_STORE;
                d.rs1 := xr1;
                d.rs2 := xr2;
                d.imm := std_logic_vector(resize(signed(s12), 32));
                ok := (f3 = "000") or (f3 = "001") or (f3 = "010");
            when "0010011" =>
                d.rs1 := xr1;
                d.rd := xrd;
                if f3 = "001" then
                    case f7 is
                        when "0000000" | "0100100" | "0110100" | "0010100" => null;
                        when "0110000" =>
                            ok := (r2 = "00000") or (r2 = "00001") or (r2 = "00010") or (r2 = "00100") or (r2 = "00101");
                        when others => ok := false;
                    end case;
                elsif f3 = "101" then
                    case f7 is
                        when "0000000" | "0100000" | "0110000" | "0100100" => null;
                        when "0010100" => ok := (r2 = "00111");
                        when "0110100" => ok := (r2 = "11000");
                        when others => ok := false;
                    end case;
                end if;
            when "0110011" =>
                d.rs1 := xr1;
                d.rs2 := xr2;
                d.rd := xrd;
                case f7 is
                    when "0000000" | "0000001" => null;
                    when "0100000" =>
                        ok := (f3 = "000") or (f3 = "101") or (f3 = "111") or (f3 = "110") or (f3 = "100");
                    when "0010000" =>
                        ok := (f3 = "010") or (f3 = "100") or (f3 = "110");
                    when "0000101" =>
                        ok := (f3(2) = '1');
                    when "0000100" =>
                        ok := (f3 = "100") and (r2 = "00000");
                    when "0110000" | "0100100" =>
                        ok := (f3 = "001") or (f3 = "101");
                    when "0110100" | "0010100" =>
                        ok := (f3 = "001");
                    when "0000111" =>
                        ok := (f3 = "101") or (f3 = "111");
                    when others => ok := false;
                end case;
                if f7 = "0000001" and f3(2) = '1' then
                    d.kind := K_DIV;
                end if;
            when "0001111" =>
                ok := (f3 = "000") or (f3 = "001");
            when "1110011" =>
                if f3 = "000" then
                    if i = x"00000073" then
                        d.kind := K_ECALL;
                    elsif i = x"00100073" then
                        d.kind := K_EBREAK;
                    elsif i = x"30200073" then
                        d.kind := K_MRET;
                    elsif i = x"10500073" then
                        null;  -- WFI executes as NOP
                    else
                        ok := false;
                    end if;
                elsif f3 = "100" then
                    ok := false;
                else
                    d.kind := K_CSR;
                    d.rd := xrd;
                    if f3(2) = '0' then
                        d.rs1 := xr1;
                    end if;
                end if;
            when "0000111" =>
                d.kind := K_LOAD;
                d.rs1 := xr1;
                d.rd := frd;
                d.is_fp := '1';
                ok := (f3 = "010");
            when "0100111" =>
                d.kind := K_STORE;
                d.rs1 := xr1;
                d.rs2 := fr2;
                d.imm := std_logic_vector(resize(signed(s12), 32));
                d.is_fp := '1';
                ok := (f3 = "010");
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                d.kind := K_FPMC;
                d.rs1 := fr1;
                d.rs2 := fr2;
                d.rs3 := fr3;
                d.rd := frd;
                d.is_fp := '1';
                d.use_rm := '1';
                ok := rm_ok and (i(26 downto 25) = "00");
            when "1010011" =>
                d.is_fp := '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        d.kind := K_FPMC;
                        d.rs1 := fr1;
                        d.rs2 := fr2;
                        d.rd := frd;
                        d.use_rm := '1';
                        ok := rm_ok;
                    when "0101100" =>
                        d.kind := K_FPMC;
                        d.rs1 := fr1;
                        d.rd := frd;
                        d.use_rm := '1';
                        ok := rm_ok and (r2 = "00000");
                    when "0010000" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := fr1;
                        d.rs2 := fr2;
                        d.rd := frd;
                        ok := (f3 = "000") or (f3 = "001") or (f3 = "010");
                    when "0010100" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := fr1;
                        d.rs2 := fr2;
                        d.rd := frd;
                        ok := (f3 = "000") or (f3 = "001");
                    when "1010000" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := fr1;
                        d.rs2 := fr2;
                        d.rd := xrd;
                        ok := (f3 = "000") or (f3 = "001") or (f3 = "010");
                    when "1100000" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := fr1;
                        d.rd := xrd;
                        d.use_rm := '1';
                        ok := rm_ok and ((r2 = "00000") or (r2 = "00001"));
                    when "1101000" =>
                        d.kind := K_FPMC;
                        d.rs1 := xr1;
                        d.rd := frd;
                        d.use_rm := '1';
                        ok := rm_ok and ((r2 = "00000") or (r2 = "00001"));
                    when "1110000" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := fr1;
                        d.rd := xrd;
                        ok := (r2 = "00000") and ((f3 = "000") or (f3 = "001"));
                    when "1111000" =>
                        d.kind := K_FPCOMB;
                        d.rs1 := xr1;
                        d.rd := frd;
                        ok := (r2 = "00000") and (f3 = "000");
                    when others =>
                        ok := false;
                end case;
            when others =>
                ok := false;
        end case;
        if not ok then
            d.illegal := '1';
        end if;
        return d;
    end function;

    ------------------------------------------------------------------
    -- Integer ALU (RV32I + MUL* + Zba/Zbb/Zbs + Zicond)
    ------------------------------------------------------------------
    function alu_op(i : word; a : word; b : word) return word is
        variable r      : word := (others => '0');
        variable f3     : std_logic_vector(2 downto 0);
        variable f7     : std_logic_vector(6 downto 0);
        variable r2     : std_logic_vector(4 downto 0);
        variable is_imm : boolean;
        variable is_m   : boolean;
        variable sh     : natural range 0 to 31;
        variable ua, ub : unsigned(31 downto 0);
        variable sa, sb : signed(31 downto 0);
        variable ma, mb : signed(32 downto 0);
        variable mp     : signed(65 downto 0);
        variable cnt    : natural range 0 to 32;
        variable onehot : std_logic_vector(31 downto 0);
    begin
        f3 := i(14 downto 12);
        f7 := i(31 downto 25);
        r2 := i(24 downto 20);
        is_imm := (i(5) = '0');
        is_m := (not is_imm) and (f7 = "0000001");
        sh := to_integer(unsigned(b(4 downto 0)));
        ua := unsigned(a);
        ub := unsigned(b);
        sa := signed(a);
        sb := signed(b);
        onehot := std_logic_vector(shift_left(to_unsigned(1, 32), sh));
        ma(31 downto 0) := sa;
        ma(32) := '0';
        if f3 /= "011" then
            ma(32) := a(31);
        end if;
        mb(31 downto 0) := sb;
        mb(32) := '0';
        if f3(1) = '0' then
            mb(32) := b(31);
        end if;
        mp := ma * mb;
        case f3 is
            when "000" =>
                if is_m then
                    r := std_logic_vector(mp(31 downto 0));
                elsif (not is_imm) and f7 = "0100000" then
                    r := std_logic_vector(ua - ub);
                else
                    r := std_logic_vector(ua + ub);
                end if;
            when "001" =>
                if is_m then
                    r := std_logic_vector(mp(63 downto 32));
                elsif f7 = "0110000" then
                    if is_imm then
                        case r2 is
                            when "00000" =>
                                cnt := 32;
                                for k in 0 to 31 loop
                                    if a(k) = '1' then
                                        cnt := 31 - k;
                                    end if;
                                end loop;
                                r := std_logic_vector(to_unsigned(cnt, 32));
                            when "00001" =>
                                cnt := 32;
                                for k in 31 downto 0 loop
                                    if a(k) = '1' then
                                        cnt := k;
                                    end if;
                                end loop;
                                r := std_logic_vector(to_unsigned(cnt, 32));
                            when "00010" =>
                                cnt := 0;
                                for k in 0 to 31 loop
                                    if a(k) = '1' then
                                        cnt := cnt + 1;
                                    end if;
                                end loop;
                                r := std_logic_vector(to_unsigned(cnt, 32));
                            when "00100" =>
                                r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                            when others =>
                                r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                        end case;
                    else
                        r := std_logic_vector(rotate_left(ua, sh));
                    end if;
                elsif f7 = "0100100" then
                    r := a and (not onehot);
                elsif f7 = "0110100" then
                    r := a xor onehot;
                elsif f7 = "0010100" then
                    r := a or onehot;
                else
                    r := std_logic_vector(shift_left(ua, sh));
                end if;
            when "010" =>
                if is_m then
                    r := std_logic_vector(mp(63 downto 32));
                elsif (not is_imm) and f7 = "0010000" then
                    r := std_logic_vector(shift_left(ua, 1) + ub);
                elsif sa < sb then
                    r(0) := '1';
                end if;
            when "011" =>
                if is_m then
                    r := std_logic_vector(mp(63 downto 32));
                elsif ua < ub then
                    r(0) := '1';
                end if;
            when "100" =>
                if is_imm or f7 = "0000000" then
                    r := a xor b;
                elsif f7 = "0100000" then
                    r := not (a xor b);
                elsif f7 = "0010000" then
                    r := std_logic_vector(shift_left(ua, 2) + ub);
                elsif f7 = "0000101" then
                    if sa < sb then
                        r := a;
                    else
                        r := b;
                    end if;
                elsif f7 = "0000100" then
                    r := x"0000" & a(15 downto 0);
                else
                    r := a xor b;
                end if;
            when "101" =>
                if f7 = "0100000" then
                    r := std_logic_vector(shift_right(sa, sh));
                elsif f7 = "0110000" then
                    r := std_logic_vector(rotate_right(ua, sh));
                elsif f7 = "0100100" then
                    r(0) := a(sh);
                elsif is_imm and f7 = "0010100" then
                    for k in 0 to 3 loop
                        if a(8 * k + 7 downto 8 * k) /= x"00" then
                            r(8 * k + 7 downto 8 * k) := x"FF";
                        end if;
                    end loop;
                elsif is_imm and f7 = "0110100" then
                    r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                elsif (not is_imm) and f7 = "0000101" then
                    if ua < ub then
                        r := a;
                    else
                        r := b;
                    end if;
                elsif (not is_imm) and f7 = "0000111" then
                    if b = ZERO32 then
                        r := ZERO32;
                    else
                        r := a;
                    end if;
                else
                    r := std_logic_vector(shift_right(ua, sh));
                end if;
            when "110" =>
                if is_imm or f7 = "0000000" then
                    r := a or b;
                elsif f7 = "0100000" then
                    r := a or (not b);
                elsif f7 = "0010000" then
                    r := std_logic_vector(shift_left(ua, 3) + ub);
                elsif f7 = "0000101" then
                    if sa < sb then
                        r := b;
                    else
                        r := a;
                    end if;
                else
                    r := a or b;
                end if;
            when others =>
                if is_imm or f7 = "0000000" then
                    r := a and b;
                elsif f7 = "0100000" then
                    r := a and (not b);
                elsif f7 = "0000101" then
                    if ua < ub then
                        r := b;
                    else
                        r := a;
                    end if;
                elsif f7 = "0000111" then
                    if b = ZERO32 then
                        r := a;
                    else
                        r := ZERO32;
                    end if;
                else
                    r := a and b;
                end if;
        end case;
        return r;
    end function;

    ------------------------------------------------------------------
    -- Floating-point helpers
    ------------------------------------------------------------------
    function is_nan(x : word) return boolean is
    begin
        return (x(30 downto 23) = "11111111") and (unsigned(x(22 downto 0)) /= 0);
    end function;

    function is_snan(x : word) return boolean is
    begin
        return is_nan(x) and (x(22) = '0');
    end function;

    function is_inf(x : word) return boolean is
    begin
        return (x(30 downto 23) = "11111111") and (unsigned(x(22 downto 0)) = 0);
    end function;

    function is_zero(x : word) return boolean is
    begin
        return unsigned(x(30 downto 0)) = 0;
    end function;

    function fp_lt(a : word; b : word) return boolean is
    begin
        if a(31) /= b(31) then
            return (a(31) = '1') and not (is_zero(a) and is_zero(b));
        elsif a(31) = '0' then
            return unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            return unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;
    end function;

    function fp_eq(a : word; b : word) return boolean is
    begin
        return (a = b) or (is_zero(a) and is_zero(b));
    end function;

    -- Logical right shift with sticky bit ORed into the LSB
    function srl_jam(x : unsigned; n : natural) return unsigned is
        variable xv : unsigned(x'length - 1 downto 0);
        variable r  : unsigned(x'length - 1 downto 0);
        variable st : std_logic;
    begin
        xv := x;
        st := '0';
        if n >= x'length then
            r := (others => '0');
            if xv /= 0 then
                r(0) := '1';
            end if;
        else
            r := shift_right(xv, n);
            for k in 0 to x'length - 1 loop
                if k < n and xv(k) = '1' then
                    st := '1';
                end if;
            end loop;
            r(0) := r(0) or st;
        end if;
        return r;
    end function;

    function lzc24(m : unsigned(23 downto 0)) return natural is
        variable n : natural range 0 to 24;
    begin
        n := 24;
        for k in 0 to 23 loop
            if m(k) = '1' then
                n := 23 - k;
            end if;
        end loop;
        return n;
    end function;

    function round_inc(rm : std_logic_vector(2 downto 0); sign, lsb, g, s : std_logic) return std_logic is
    begin
        case rm is
            when "000" => return g and (s or lsb);
            when "010" => return sign and (g or s);
            when "011" => return (not sign) and (g or s);
            when "100" => return g;
            when others => return '0';
        end case;
    end function;

    -- Round and pack; sig has its leading one at bit 30, exp = biased exponent - 1
    function round_pack(sign : std_logic; exp_in : integer; sig_in : unsigned(30 downto 0);
                        rm : std_logic_vector(2 downto 0)) return fres_t is
        variable r     : fres_t;
        variable exp   : integer;
        variable sig   : unsigned(31 downto 0);
        variable inc   : unsigned(31 downto 0);
        variable sum   : unsigned(31 downto 0);
        variable frac  : unsigned(31 downto 0);
        variable rbits : unsigned(6 downto 0);
        variable tiny  : boolean;
    begin
        r.flags := "00000";
        r.val := (others => '0');
        exp := exp_in;
        sig := '0' & sig_in;
        inc := (others => '0');
        if rm = "000" or rm = "100" then
            inc(6) := '1';
        elsif (rm = "010" and sign = '1') or (rm = "011" and sign = '0') then
            inc(6 downto 0) := "1111111";
        end if;
        if exp < 0 then
            sum := sig + inc;
            tiny := (exp < -1) or (sum(31) = '0');
            sig := srl_jam(sig, -exp);
            exp := 0;
            if tiny and (sig(6 downto 0) /= 0) then
                r.flags(1) := '1';
            end if;
        elsif exp >= 253 then
            sum := sig + inc;
            if exp > 253 or sum(31) = '1' then
                r.flags(2) := '1';
                r.flags(0) := '1';
                if inc = 0 then
                    r.val := x"7F7FFFFF";
                else
                    r.val := x"7F800000";
                end if;
                r.val(31) := sign;
                return r;
            end if;
        end if;
        rbits := sig(6 downto 0);
        sum := sig + inc;
        frac := shift_right(sum, 7);
        if rbits /= 0 then
            r.flags(0) := '1';
        end if;
        if rbits = "1000000" and rm = "000" then
            frac(0) := '0';
        end if;
        if frac = 0 then
            exp := 0;
        end if;
        r.val := std_logic_vector(shift_left(to_unsigned(exp, 32), 23) + frac);
        r.val(31) := sign;
        return r;
    end function;

    -- Normalize an exact value sig * 2^e_lsb and round it once
    function norm_round(sign : std_logic; e_lsb : integer; sig : unsigned(79 downto 0);
                        rm : std_logic_vector(2 downto 0)) return fres_t is
        variable r   : fres_t;
        variable p   : integer;
        variable sh  : unsigned(79 downto 0);
        variable s31 : unsigned(30 downto 0);
    begin
        p := -1;
        for k in 0 to 79 loop
            if sig(k) = '1' then
                p := k;
            end if;
        end loop;
        if p < 0 then
            r.val := (others => '0');
            r.val(31) := sign;
            r.flags := "00000";
            return r;
        end if;
        sh := shift_left(sig, 79 - p);
        s31 := sh(79 downto 49);
        if sh(48 downto 0) /= 0 then
            s31(0) := '1';
        end if;
        return round_pack(sign, p + e_lsb + 126, s31, rm);
    end function;

    -- FCVT.W.S / FCVT.WU.S
    function f2i(a : word; uns : std_logic; rm : std_logic_vector(2 downto 0)) return fres_t is
        variable r    : fres_t;
        variable e    : integer range 0 to 255;
        variable ee   : integer range 0 to 255;
        variable m    : unsigned(23 downto 0);
        variable t    : unsigned(55 downto 0);
        variable ip   : unsigned(32 downto 0);
        variable g, s, inc, sign : std_logic;
        variable ovf  : boolean;
    begin
        r.flags := "00000";
        r.val := (others => '0');
        sign := a(31);
        e := to_integer(unsigned(a(30 downto 23)));
        m(22 downto 0) := unsigned(a(22 downto 0));
        if e = 0 then
            m(23) := '0';
            ee := 1;
        else
            m(23) := '1';
            ee := e;
        end if;
        if is_nan(a) then
            r.flags(4) := '1';
            if uns = '1' then
                r.val := x"FFFFFFFF";
            else
                r.val := x"7FFFFFFF";
            end if;
        elsif ee >= 159 then
            r.flags(4) := '1';
            if sign = '0' then
                if uns = '1' then
                    r.val := x"FFFFFFFF";
                else
                    r.val := x"7FFFFFFF";
                end if;
            else
                if uns = '1' then
                    r.val := x"00000000";
                else
                    r.val := x"80000000";
                end if;
            end if;
        else
            if ee >= 126 then
                t := shift_left(resize(m, 56), ee - 126);
            else
                t := srl_jam(resize(m, 56), 126 - ee);
            end if;
            ip := '0' & t(55 downto 24);
            g := t(23);
            s := '0';
            if t(22 downto 0) /= 0 then
                s := '1';
            end if;
            inc := round_inc(rm, sign, t(24), g, s);
            if inc = '1' then
                ip := ip + 1;
            end if;
            ovf := false;
            if uns = '1' then
                if sign = '0' then
                    if ip(32) = '1' then
                        ovf := true;
                        r.val := x"FFFFFFFF";
                    else
                        r.val := std_logic_vector(ip(31 downto 0));
                    end if;
                else
                    if ip /= 0 then
                        ovf := true;
                    end if;
                    r.val := x"00000000";
                end if;
            else
                if sign = '0' then
                    if ip(32) = '1' or ip(31) = '1' then
                        ovf := true;
                        r.val := x"7FFFFFFF";
                    else
                        r.val := std_logic_vector(ip(31 downto 0));
                    end if;
                else
                    if ip(32) = '1' or (ip(31) = '1' and ip(30 downto 0) /= 0) then
                        ovf := true;
                        r.val := x"80000000";
                    else
                        r.val := std_logic_vector(to_unsigned(0, 32) - ip(31 downto 0));
                    end if;
                end if;
            end if;
            if ovf then
                r.flags(4) := '1';
            elsif g = '1' or s = '1' then
                r.flags(0) := '1';
            end if;
        end if;
        return r;
    end function;

    -- Single-cycle FP operations (sign injection, min/max, compare, to-int, move, classify)
    function fp_comb(i : word; a : word; b : word; rm : std_logic_vector(2 downto 0)) return fres_t is
        variable r  : fres_t;
        variable f7 : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable a_nan, b_nan, a_snan, b_snan, lt, eq : boolean;
    begin
        r.val := a;
        r.flags := "00000";
        f7 := i(31 downto 25);
        f3 := i(14 downto 12);
        a_nan := is_nan(a);
        b_nan := is_nan(b);
        a_snan := is_snan(a);
        b_snan := is_snan(b);
        lt := fp_lt(a, b);
        eq := fp_eq(a, b);
        case f7 is
            when "0010000" =>
                r.val := a;
                case f3 is
                    when "000" => r.val(31) := b(31);
                    when "001" => r.val(31) := not b(31);
                    when others => r.val(31) := a(31) xor b(31);
                end case;
            when "0010100" =>
                if a_snan or b_snan then
                    r.flags(4) := '1';
                end if;
                if a_nan and b_nan then
                    r.val := QNAN;
                elsif a_nan then
                    r.val := b;
                elsif b_nan then
                    r.val := a;
                elsif f3(0) = '0' then
                    if lt or (a(31) = '1' and b(31) = '0') then
                        r.val := a;
                    else
                        r.val := b;
                    end if;
                else
                    if fp_lt(b, a) or (a(31) = '0' and b(31) = '1') then
                        r.val := a;
                    else
                        r.val := b;
                    end if;
                end if;
            when "1010000" =>
                r.val := (others => '0');
                if a_nan or b_nan then
                    if f3 = "010" then
                        if a_snan or b_snan then
                            r.flags(4) := '1';
                        end if;
                    else
                        r.flags(4) := '1';
                    end if;
                else
                    case f3 is
                        when "010" =>
                            if eq then
                                r.val(0) := '1';
                            end if;
                        when "001" =>
                            if lt then
                                r.val(0) := '1';
                            end if;
                        when others =>
                            if lt or eq then
                                r.val(0) := '1';
                            end if;
                    end case;
                end if;
            when "1100000" =>
                r := f2i(a, i(20), rm);
            when "1110000" =>
                if f3(0) = '1' then
                    r.val := (others => '0');
                    if a_nan then
                        if a(22) = '1' then
                            r.val(9) := '1';
                        else
                            r.val(8) := '1';
                        end if;
                    elsif is_inf(a) then
                        if a(31) = '1' then
                            r.val(0) := '1';
                        else
                            r.val(7) := '1';
                        end if;
                    elsif is_zero(a) then
                        if a(31) = '1' then
                            r.val(3) := '1';
                        else
                            r.val(4) := '1';
                        end if;
                    elsif a(30 downto 23) = "00000000" then
                        if a(31) = '1' then
                            r.val(2) := '1';
                        else
                            r.val(5) := '1';
                        end if;
                    else
                        if a(31) = '1' then
                            r.val(1) := '1';
                        else
                            r.val(6) := '1';
                        end if;
                    end if;
                else
                    r.val := a;
                end if;
            when others =>
                r.val := a;
        end case;
        return r;
    end function;

    ------------------------------------------------------------------
    -- Signals
    ------------------------------------------------------------------
    signal pc : word;
    signal xregs : word_array;
    signal fregs : word_array;

    -- IF
    signal if_c     : std_logic;
    signal if_instr : word;
    signal if_orig  : word;
    signal if_cill  : std_logic;

    -- IF/ID
    signal ifid_valid : std_logic;
    signal ifid_pc    : word;
    signal ifid_instr : word;
    signal ifid_orig  : word;
    signal ifid_c     : std_logic;
    signal ifid_cill  : std_logic;

    -- ID
    signal id_dec   : dec_t;
    signal id_v1    : word;
    signal id_v2    : word;
    signal id_v3    : word;
    signal load_use : std_logic;

    -- ID/EX
    signal idex_valid : std_logic;
    signal idex_pc    : word;
    signal idex_instr : word;
    signal idex_orig  : word;
    signal idex_imm   : word;
    signal idex_v1    : word;
    signal idex_v2    : word;
    signal idex_v3    : word;
    signal idex_c     : std_logic;
    signal idex_ill   : std_logic;
    signal idex_isfp  : std_logic;
    signal idex_userm : std_logic;
    signal idex_kind  : kind_t;
    signal idex_rs1   : regid;
    signal idex_rs2   : regid;
    signal idex_rs3   : regid;
    signal idex_rd    : regid;

    -- EX
    signal fwd_a       : word;
    signal fwd_b       : word;
    signal fwd_c       : word;
    signal ex_res      : word;
    signal ex_trap     : std_logic;
    signal ex_cause    : word;
    signal ex_tval     : word;
    signal ex_redirect : std_logic;
    signal ex_target   : word;
    signal ex_fire     : std_logic;
    signal ex_busy     : std_logic;
    signal mc_req      : std_logic;
    signal ex_flags    : std_logic_vector(4 downto 0);
    signal csr_wen     : std_logic;
    signal csr_new     : word;
    signal rm_eff      : std_logic_vector(2 downto 0);

    -- EX/MEM
    signal exmem_rd    : regid;
    signal exmem_res   : word;
    signal exmem_sdata : word;
    signal exmem_load  : std_logic;
    signal exmem_store : std_logic;
    signal exmem_f3    : std_logic_vector(2 downto 0);

    -- MEM
    signal mem_val : word;

    -- MEM/WB
    signal memwb_rd  : regid;
    signal memwb_val : word;

    -- CSRs
    signal csr_mie      : std_logic;
    signal csr_mpie     : std_logic;
    signal csr_fs       : std_logic_vector(1 downto 0);
    signal csr_mtvec    : word;
    signal csr_mscratch : word;
    signal csr_mepc     : word;
    signal csr_mcause   : word;
    signal csr_mtval    : word;
    signal csr_mier     : word;
    signal csr_mcycle   : unsigned(63 downto 0);
    signal csr_minstret : unsigned(63 downto 0);
    signal csr_fflags   : std_logic_vector(4 downto 0);
    signal csr_frm      : std_logic_vector(2 downto 0);

    -- Multi-cycle unit (integer divide, FP arithmetic)
    signal mc_state : mc_state_t;
    signal mc_res   : word;
    signal mc_flags : std_logic_vector(4 downto 0);
    signal op_a     : word;
    signal op_b     : word;
    signal op_c     : word;
    signal mc_cnt   : integer range 0 to 63;
    signal dv_q     : unsigned(31 downto 0);
    signal dv_r     : unsigned(31 downto 0);
    signal dv_d     : unsigned(31 downto 0);
    signal dv_qneg  : std_logic;
    signal dv_rneg  : std_logic;
    signal fp_sig   : unsigned(79 downto 0);
    signal fp_exp   : integer range -2048 to 2047;
    signal fp_sign  : std_logic;
    signal fd_rem   : unsigned(24 downto 0);
    signal fd_d     : unsigned(23 downto 0);
    signal fd_q     : unsigned(26 downto 0);
    signal sq_x     : unsigned(55 downto 0);
    signal sq_rem   : unsigned(31 downto 0);
    signal sq_root  : unsigned(27 downto 0);

begin

    ------------------------------------------------------------------
    -- IF stage
    ------------------------------------------------------------------
    instr_addr <= pc;
    if_c <= '1' when instr_data(1 downto 0) /= "11" else '0';

    if_proc : process(all)
        variable dc : std_logic_vector(32 downto 0);
    begin
        dc := decompress(instr_data(15 downto 0));
        if if_c = '1' then
            if_instr <= dc(31 downto 0);
            if_cill <= dc(32);
            if_orig <= x"0000" & instr_data(15 downto 0);
        else
            if_instr <= instr_data;
            if_cill <= '0';
            if_orig <= instr_data;
        end if;
    end process;

    ------------------------------------------------------------------
    -- ID stage
    ------------------------------------------------------------------
    id_dec <= decode(ifid_instr);

    id_proc : process(all)
    begin
        if id_dec.rs1 /= NOREG and id_dec.rs1 = memwb_rd then
            id_v1 <= memwb_val;
        elsif id_dec.rs1(5) = '1' then
            id_v1 <= fregs(to_integer(unsigned(id_dec.rs1(4 downto 0))));
        else
            id_v1 <= xregs(to_integer(unsigned(id_dec.rs1(4 downto 0))));
        end if;

        if id_dec.rs2 /= NOREG and id_dec.rs2 = memwb_rd then
            id_v2 <= memwb_val;
        elsif id_dec.rs2(5) = '1' then
            id_v2 <= fregs(to_integer(unsigned(id_dec.rs2(4 downto 0))));
        else
            id_v2 <= xregs(to_integer(unsigned(id_dec.rs2(4 downto 0))));
        end if;

        if id_dec.rs3 /= NOREG and id_dec.rs3 = memwb_rd then
            id_v3 <= memwb_val;
        elsif id_dec.rs3(5) = '1' then
            id_v3 <= fregs(to_integer(unsigned(id_dec.rs3(4 downto 0))));
        else
            id_v3 <= xregs(to_integer(unsigned(id_dec.rs3(4 downto 0))));
        end if;

        load_use <= '0';
        if ifid_valid = '1' and idex_valid = '1' and idex_kind = K_LOAD and idex_rd /= NOREG then
            if idex_rd = id_dec.rs1 or idex_rd = id_dec.rs2 or idex_rd = id_dec.rs3 then
                load_use <= '1';
            end if;
        end if;
    end process;

    ------------------------------------------------------------------
    -- EX stage (combinational)
    ------------------------------------------------------------------
    ex_comb : process(all)
        variable a, b, c   : word;
        variable opb       : word;
        variable opc       : std_logic_vector(6 downto 0);
        variable f3        : std_logic_vector(2 downto 0);
        variable res       : word;
        variable trap      : std_logic;
        variable cause     : word;
        variable tval      : word;
        variable addr      : word;
        variable link      : word;
        variable btarget   : word;
        variable taken     : boolean;
        variable mis       : boolean;
        variable csr_a     : std_logic_vector(11 downto 0);
        variable crd       : word;
        variable cok       : boolean;
        variable cfp       : boolean;
        variable cwen      : boolean;
        variable cwd       : word;
        variable cnew      : word;
        variable rm        : std_logic_vector(2 downto 0);
        variable fr        : fres_t;
        variable req       : std_logic;
        variable busy      : std_logic;
        variable fire      : std_logic;
        variable flags     : std_logic_vector(4 downto 0);
    begin
        -- forwarding
        a := idex_v1;
        if idex_rs1 /= NOREG then
            if exmem_rd = idex_rs1 then
                a := exmem_res;
            elsif memwb_rd = idex_rs1 then
                a := memwb_val;
            end if;
        end if;
        b := idex_v2;
        if idex_rs2 /= NOREG then
            if exmem_rd = idex_rs2 then
                b := exmem_res;
            elsif memwb_rd = idex_rs2 then
                b := memwb_val;
            end if;
        end if;
        c := idex_v3;
        if idex_rs3 /= NOREG then
            if exmem_rd = idex_rs3 then
                c := exmem_res;
            elsif memwb_rd = idex_rs3 then
                c := memwb_val;
            end if;
        end if;

        opc := idex_instr(6 downto 0);
        f3 := idex_instr(14 downto 12);
        rm := f3;
        if rm = "111" then
            rm := csr_frm;
        end if;

        addr := std_logic_vector(unsigned(a) + unsigned(idex_imm));
        btarget := std_logic_vector(unsigned(idex_pc) + unsigned(idex_imm));
        if idex_c = '1' then
            link := std_logic_vector(unsigned(idex_pc) + 2);
        else
            link := std_logic_vector(unsigned(idex_pc) + 4);
        end if;

        -- CSR read
        csr_a := idex_instr(31 downto 20);
        crd := (others => '0');
        cok := true;
        cfp := false;
        case csr_a is
            when x"001" =>
                crd(4 downto 0) := csr_fflags;
                cfp := true;
            when x"002" =>
                crd(2 downto 0) := csr_frm;
                cfp := true;
            when x"003" =>
                crd(7 downto 5) := csr_frm;
                crd(4 downto 0) := csr_fflags;
                cfp := true;
            when x"300" =>
                crd(3) := csr_mie;
                crd(7) := csr_mpie;
                crd(12 downto 11) := "11";
                crd(14 downto 13) := csr_fs;
                if csr_fs = "11" then
                    crd(31) := '1';
                end if;
            when x"301" => crd := x"40001124";
            when x"304" => crd := csr_mier;
            when x"305" => crd := csr_mtvec;
            when x"310" => crd := (others => '0');
            when x"340" => crd := csr_mscratch;
            when x"341" => crd := csr_mepc;
            when x"342" => crd := csr_mcause;
            when x"343" => crd := csr_mtval;
            when x"344" => crd := (others => '0');
            when x"B00" | x"C00" => crd := std_logic_vector(csr_mcycle(31 downto 0));
            when x"B80" | x"C80" => crd := std_logic_vector(csr_mcycle(63 downto 32));
            when x"B02" | x"C02" => crd := std_logic_vector(csr_minstret(31 downto 0));
            when x"B82" | x"C82" => crd := std_logic_vector(csr_minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => crd := (others => '0');
            when others =>
                if (csr_a(11 downto 5) = "1011000" or csr_a(11 downto 5) = "1011100" or
                    csr_a(11 downto 5) = "1100000" or csr_a(11 downto 5) = "1100100" or
                    csr_a(11 downto 5) = "0011001") and unsigned(csr_a(4 downto 0)) >= 3 then
                    crd := (others => '0');
                else
                    cok := false;
                end if;
        end case;

        if f3(2) = '1' then
            cwd := x"000000" & "000" & idex_instr(19 downto 15);
        else
            cwd := a;
        end if;
        cwen := (f3(1 downto 0) = "01") or (idex_instr(19 downto 15) /= "00000");
        case f3(1 downto 0) is
            when "10" => cnew := crd or cwd;
            when "11" => cnew := crd and (not cwd);
            when others => cnew := cwd;
        end case;

        -- branch condition
        case f3 is
            when "000" => taken := (a = b);
            when "001" => taken := (a /= b);
            when "100" => taken := signed(a) < signed(b);
            when "101" => taken := signed(a) >= signed(b);
            when "110" => taken := unsigned(a) < unsigned(b);
            when others => taken := unsigned(a) >= unsigned(b);
        end case;

        mis := (f3(1 downto 0) = "01" and addr(0) = '1') or
               (f3(1 downto 0) = "10" and addr(1 downto 0) /= "00");

        -- synchronous exceptions
        trap := '0';
        cause := (others => '0');
        tval := (others => '0');
        if idex_ill = '1' or (idex_isfp = '1' and csr_fs = "00") or
           (idex_userm = '1' and f3 = "111" and unsigned(csr_frm) > 4) then
            trap := '1';
            cause := x"00000002";
            tval := idex_orig;
        elsif idex_kind = K_CSR and ((not cok) or (cfp and csr_fs = "00") or
                                     (cwen and csr_a(11 downto 10) = "11")) then
            trap := '1';
            cause := x"00000002";
            tval := idex_orig;
        elsif idex_kind = K_ECALL then
            trap := '1';
            cause := x"0000000B";
        elsif idex_kind = K_EBREAK then
            trap := '1';
            cause := x"00000003";
            tval := idex_pc;
        elsif idex_kind = K_LOAD and mis then
            trap := '1';
            cause := x"00000004";
            tval := addr;
        elsif idex_kind = K_STORE and mis then
            trap := '1';
            cause := x"00000006";
            tval := addr;
        end if;
        if idex_valid = '0' then
            trap := '0';
        end if;

        -- result
        if opc = "0010011" then
            opb := idex_imm;
        else
            opb := b;
        end if;
        fr := fp_comb(idex_instr, a, b, rm);
        res := (others => '0');
        flags := "00000";
        case idex_kind is
            when K_ALU =>
                case opc is
                    when "0110111" => res := idex_imm;
                    when "0010111" => res := btarget;
                    when "0010011" | "0110011" => res := alu_op(idex_instr, a, opb);
                    when others => res := (others => '0');
                end case;
            when K_LOAD | K_STORE =>
                res := addr;
            when K_JAL | K_JALR =>
                res := link;
            when K_CSR =>
                res := crd;
            when K_DIV =>
                res := mc_res;
            when K_FPMC =>
                res := mc_res;
                flags := mc_flags;
            when K_FPCOMB =>
                res := fr.val;
                flags := fr.flags;
            when others =>
                res := (others => '0');
        end case;

        req := '0';
        if idex_valid = '1' and trap = '0' and (idex_kind = K_DIV or idex_kind = K_FPMC) then
            req := '1';
        end if;
        busy := '0';
        if req = '1' and mc_state /= MC_DONE then
            busy := '1';
        end if;
        fire := idex_valid and (not trap) and (not busy);

        ex_redirect <= '0';
        ex_target <= csr_mtvec(31 downto 2) & "00";
        if trap = '1' then
            ex_redirect <= '1';
        elsif fire = '1' then
            case idex_kind is
                when K_MRET =>
                    ex_redirect <= '1';
                    ex_target <= csr_mepc;
                when K_JAL =>
                    ex_redirect <= '1';
                    ex_target <= btarget;
                when K_JALR =>
                    ex_redirect <= '1';
                    ex_target <= addr(31 downto 1) & '0';
                when K_BRANCH =>
                    if taken then
                        ex_redirect <= '1';
                        ex_target <= btarget;
                    end if;
                when others =>
                    null;
            end case;
        end if;

        if fire = '0' then
            flags := "00000";
        end if;

        fwd_a <= a;
        fwd_b <= b;
        fwd_c <= c;
        ex_res <= res;
        ex_trap <= trap;
        ex_cause <= cause;
        ex_tval <= tval;
        ex_fire <= fire;
        ex_busy <= busy;
        mc_req <= req;
        ex_flags <= flags;
        csr_new <= cnew;
        if cwen then
            csr_wen <= '1';
        else
            csr_wen <= '0';
        end if;
        rm_eff <= rm;
    end process;

    ------------------------------------------------------------------
    -- MEM stage
    ------------------------------------------------------------------
    data_addr <= exmem_res;
    data_write <= exmem_store and (not rst);
    data_width <= exmem_f3(1 downto 0) when (exmem_load = '1' or exmem_store = '1') else "10";
    data_write_data <= exmem_sdata;

    mem_proc : process(all)
        variable sh : word;
        variable ld : word;
    begin
        sh := std_logic_vector(shift_right(unsigned(data_read_data),
                                           8 * to_integer(unsigned(exmem_res(1 downto 0)))));
        case exmem_f3 is
            when "000" => ld := std_logic_vector(resize(signed(sh(7 downto 0)), 32));
            when "001" => ld := std_logic_vector(resize(signed(sh(15 downto 0)), 32));
            when "100" => ld := x"000000" & sh(7 downto 0);
            when "101" => ld := x"0000" & sh(15 downto 0);
            when others => ld := data_read_data;
        end case;
        if exmem_load = '1' then
            mem_val <= ld;
        else
            mem_val <= exmem_res;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Pipeline registers, PC and register files
    ------------------------------------------------------------------
    pipe_proc : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
            xregs <= (others => (others => '0'));
            fregs <= (others => (others => '0'));
            ifid_valid <= '0';
            ifid_pc <= (others => '0');
            ifid_instr <= x"00000013";
            ifid_orig <= x"00000013";
            ifid_c <= '0';
            ifid_cill <= '0';
            idex_valid <= '0';
            idex_pc <= (others => '0');
            idex_instr <= x"00000013";
            idex_orig <= x"00000013";
            idex_imm <= (others => '0');
            idex_v1 <= (others => '0');
            idex_v2 <= (others => '0');
            idex_v3 <= (others => '0');
            idex_c <= '0';
            idex_ill <= '0';
            idex_isfp <= '0';
            idex_userm <= '0';
            idex_kind <= K_ALU;
            idex_rs1 <= NOREG;
            idex_rs2 <= NOREG;
            idex_rs3 <= NOREG;
            idex_rd <= NOREG;
            exmem_rd <= NOREG;
            exmem_res <= (others => '0');
            exmem_sdata <= (others => '0');
            exmem_load <= '0';
            exmem_store <= '0';
            exmem_f3 <= "010";
            memwb_rd <= NOREG;
            memwb_val <= (others => '0');
        elsif rising_edge(clk) then
            -- WB
            if memwb_rd /= NOREG then
                if memwb_rd(5) = '1' then
                    fregs(to_integer(unsigned(memwb_rd(4 downto 0)))) <= memwb_val;
                else
                    xregs(to_integer(unsigned(memwb_rd(4 downto 0)))) <= memwb_val;
                end if;
            end if;

            -- MEM/WB
            memwb_rd <= exmem_rd;
            memwb_val <= mem_val;

            -- EX/MEM
            if ex_fire = '1' then
                exmem_rd <= idex_rd;
                exmem_res <= ex_res;
                exmem_sdata <= fwd_b;
                exmem_f3 <= idex_instr(14 downto 12);
                if idex_kind = K_LOAD then
                    exmem_load <= '1';
                else
                    exmem_load <= '0';
                end if;
                if idex_kind = K_STORE then
                    exmem_store <= '1';
                else
                    exmem_store <= '0';
                end if;
            else
                exmem_rd <= NOREG;
                exmem_load <= '0';
                exmem_store <= '0';
                exmem_f3 <= "010";
            end if;

            -- ID/EX
            if ex_redirect = '1' then
                idex_valid <= '0';
                idex_kind <= K_ALU;
                idex_rd <= NOREG;
                idex_rs1 <= NOREG;
                idex_rs2 <= NOREG;
                idex_rs3 <= NOREG;
                idex_ill <= '0';
                idex_isfp <= '0';
                idex_userm <= '0';
            elsif ex_busy = '1' then
                -- hold; keep operands fresh while producers drain
                idex_v1 <= fwd_a;
                idex_v2 <= fwd_b;
                idex_v3 <= fwd_c;
            elsif load_use = '1' or ifid_valid = '0' then
                idex_valid <= '0';
                idex_kind <= K_ALU;
                idex_rd <= NOREG;
                idex_rs1 <= NOREG;
                idex_rs2 <= NOREG;
                idex_rs3 <= NOREG;
                idex_ill <= '0';
                idex_isfp <= '0';
                idex_userm <= '0';
            else
                idex_valid <= '1';
                idex_pc <= ifid_pc;
                idex_instr <= ifid_instr;
                idex_orig <= ifid_orig;
                idex_imm <= id_dec.imm;
                idex_v1 <= id_v1;
                idex_v2 <= id_v2;
                idex_v3 <= id_v3;
                idex_c <= ifid_c;
                idex_ill <= id_dec.illegal or ifid_cill;
                idex_isfp <= id_dec.is_fp;
                idex_userm <= id_dec.use_rm;
                idex_kind <= id_dec.kind;
                idex_rs1 <= id_dec.rs1;
                idex_rs2 <= id_dec.rs2;
                idex_rs3 <= id_dec.rs3;
                idex_rd <= id_dec.rd;
            end if;

            -- PC and IF/ID
            if ex_redirect = '1' then
                pc <= ex_target;
                ifid_valid <= '0';
            elsif ex_busy = '1' or load_use = '1' then
                null;
            else
                ifid_valid <= '1';
                ifid_pc <= pc;
                ifid_instr <= if_instr;
                ifid_orig <= if_orig;
                ifid_c <= if_c;
                ifid_cill <= if_cill;
                if if_c = '1' then
                    pc <= std_logic_vector(unsigned(pc) + 2);
                else
                    pc <= std_logic_vector(unsigned(pc) + 4);
                end if;
            end if;
        end if;
    end process;

    ------------------------------------------------------------------
    -- CSR state (committed when the instruction leaves EX)
    ------------------------------------------------------------------
    csr_proc : process(clk, rst)
        variable ca : std_logic_vector(11 downto 0);
    begin
        if rst = '1' then
            csr_mie <= '0';
            csr_mpie <= '0';
            csr_fs <= "01";
            csr_mtvec <= (others => '0');
            csr_mscratch <= (others => '0');
            csr_mepc <= (others => '0');
            csr_mcause <= (others => '0');
            csr_mtval <= (others => '0');
            csr_mier <= (others => '0');
            csr_mcycle <= (others => '0');
            csr_minstret <= (others => '0');
            csr_fflags <= (others => '0');
            csr_frm <= (others => '0');
        elsif rising_edge(clk) then
            ca := idex_instr(31 downto 20);
            csr_mcycle <= csr_mcycle + 1;
            if ex_trap = '1' then
                csr_mepc <= idex_pc(31 downto 1) & '0';
                csr_mcause <= ex_cause;
                csr_mtval <= ex_tval;
                csr_mpie <= csr_mie;
                csr_mie <= '0';
            elsif ex_fire = '1' then
                csr_minstret <= csr_minstret + 1;
                if idex_kind = K_MRET then
                    csr_mie <= csr_mpie;
                    csr_mpie <= '1';
                end if;
                if ex_flags /= "00000" then
                    csr_fflags <= csr_fflags or ex_flags;
                end if;
                if csr_fs /= "00" and (idex_rd(5) = '1' or ((csr_fflags or ex_flags) /= csr_fflags)) then
                    csr_fs <= "11";
                end if;
                if idex_kind = K_CSR and csr_wen = '1' then
                    case ca is
                        when x"001" =>
                            csr_fflags <= csr_new(4 downto 0);
                            csr_fs <= "11";
                        when x"002" =>
                            csr_frm <= csr_new(2 downto 0);
                            csr_fs <= "11";
                        when x"003" =>
                            csr_frm <= csr_new(7 downto 5);
                            csr_fflags <= csr_new(4 downto 0);
                            csr_fs <= "11";
                        when x"300" =>
                            csr_mie <= csr_new(3);
                            csr_mpie <= csr_new(7);
                            csr_fs <= csr_new(14 downto 13);
                        when x"304" =>
                            csr_mier <= csr_new and x"00000888";
                        when x"305" =>
                            csr_mtvec(31 downto 2) <= csr_new(31 downto 2);
                            if csr_new(1) = '0' then
                                csr_mtvec(1 downto 0) <= csr_new(1 downto 0);
                            end if;
                        when x"340" =>
                            csr_mscratch <= csr_new;
                        when x"341" =>
                            csr_mepc <= csr_new(31 downto 1) & '0';
                        when x"342" =>
                            csr_mcause <= csr_new;
                        when x"343" =>
                            csr_mtval <= csr_new;
                        when x"B00" =>
                            csr_mcycle(31 downto 0) <= unsigned(csr_new);
                        when x"B80" =>
                            csr_mcycle(63 downto 32) <= unsigned(csr_new);
                        when x"B02" =>
                            csr_minstret(31 downto 0) <= unsigned(csr_new);
                        when x"B82" =>
                            csr_minstret(63 downto 32) <= unsigned(csr_new);
                        when others =>
                            null;
                    end case;
                end if;
            end if;
        end if;
    end process;

    ------------------------------------------------------------------
    -- Multi-cycle unit: iterative integer divide, FP add/mul/fma,
    -- iterative FP divide / square root, int-to-float; one rounding.
    ------------------------------------------------------------------
    mc_proc : process(clk, rst)
        variable opc  : std_logic_vector(6 downto 0);
        variable f75  : std_logic_vector(4 downto 0);
        variable fop  : integer range 0 to 3;
        variable x, y, z : word;
        variable ex_i, ey_i, ez_i : integer range 0 to 255;
        variable eex, eey, eez : integer range 0 to 255;
        variable mx, my, mz : unsigned(23 downto 0);
        variable x_nan, y_nan, z_nan, x_inf, y_inf, z_inf, x_zero, y_zero : boolean;
        variable any_snan : boolean;
        variable sp, sc, sgn : std_logic;
        variable prod : unsigned(47 downto 0);
        variable ep, ec, d, ew, shamt : integer;
        variable av, cb, cal, sv : unsigned(79 downto 0);
        variable infv : word;
        variable mag  : unsigned(31 downto 0);
        variable lz1, lz2 : natural range 0 to 24;
        variable n1, n2 : unsigned(23 downto 0);
        variable n25  : unsigned(24 downto 0);
        variable es   : signed(11 downto 0);
        variable sa, sb : std_logic;
        variable t33  : unsigned(32 downto 0);
        variable d33  : unsigned(32 downto 0);
        variable q32  : unsigned(31 downto 0);
        variable rr   : unsigned(31 downto 0);
        variable qb   : std_logic;
        variable neg  : std_logic;
        variable t25  : unsigned(24 downto 0);
        variable d25  : unsigned(24 downto 0);
        variable q27  : unsigned(26 downto 0);
        variable q28  : unsigned(27 downto 0);
        variable r32  : unsigned(31 downto 0);
        variable t30  : unsigned(29 downto 0);
        variable t32  : unsigned(31 downto 0);
        variable rt   : unsigned(27 downto 0);
        variable rt29 : unsigned(28 downto 0);
        variable stk  : std_logic;
        variable fr   : fres_t;
    begin
        if rst = '1' then
            mc_state <= MC_IDLE;
            mc_res <= (others => '0');
            mc_flags <= (others => '0');
            op_a <= (others => '0');
            op_b <= (others => '0');
            op_c <= (others => '0');
            mc_cnt <= 0;
            dv_q <= (others => '0');
            dv_r <= (others => '0');
            dv_d <= (others => '0');
            dv_qneg <= '0';
            dv_rneg <= '0';
            fp_sig <= (others => '0');
            fp_exp <= 0;
            fp_sign <= '0';
            fd_rem <= (others => '0');
            fd_d <= (others => '0');
            fd_q <= (others => '0');
            sq_x <= (others => '0');
            sq_rem <= (others => '0');
            sq_root <= (others => '0');
        elsif rising_edge(clk) then
            case mc_state is
                when MC_IDLE =>
                    if mc_req = '1' then
                        op_a <= fwd_a;
                        op_b <= fwd_b;
                        op_c <= fwd_c;
                        mc_state <= MC_PREP;
                    end if;

                when MC_PREP =>
                    mc_flags <= "00000";
                    if idex_kind = K_DIV then
                        if op_b = ZERO32 then
                            if idex_instr(13) = '0' then
                                mc_res <= (others => '1');
                            else
                                mc_res <= op_a;
                            end if;
                            mc_state <= MC_DONE;
                        else
                            sa := '0';
                            sb := '0';
                            if idex_instr(12) = '0' then
                                sa := op_a(31);
                                sb := op_b(31);
                            end if;
                            if sa = '1' then
                                dv_q <= unsigned(-signed(op_a));
                            else
                                dv_q <= unsigned(op_a);
                            end if;
                            if sb = '1' then
                                dv_d <= unsigned(-signed(op_b));
                            else
                                dv_d <= unsigned(op_b);
                            end if;
                            dv_r <= (others => '0');
                            dv_qneg <= sa xor sb;
                            dv_rneg <= sa;
                            mc_cnt <= 32;
                            mc_state <= MC_DIV;
                        end if;
                    else
                        opc := idex_instr(6 downto 0);
                        f75 := idex_instr(31 downto 27);
                        x := op_a;
                        y := op_b;
                        z := op_c;
                        fop := 0;
                        if opc(6 downto 4) = "100" then
                            if opc(3) = '1' then
                                x(31) := not x(31);
                            end if;
                            if opc(2) = '1' then
                                z(31) := not z(31);
                            end if;
                        else
                            case f75 is
                                when "00000" =>
                                    y := x"3F800000";
                                    z := op_b;
                                when "00001" =>
                                    y := x"3F800000";
                                    z := op_b;
                                    z(31) := not op_b(31);
                                when "00010" =>
                                    z := (others => '0');
                                    z(31) := op_a(31) xor op_b(31);
                                when "00011" =>
                                    fop := 1;
                                when "01011" =>
                                    fop := 2;
                                when others =>
                                    fop := 3;
                            end case;
                        end if;

                        ex_i := to_integer(unsigned(x(30 downto 23)));
                        ey_i := to_integer(unsigned(y(30 downto 23)));
                        ez_i := to_integer(unsigned(z(30 downto 23)));
                        mx(22 downto 0) := unsigned(x(22 downto 0));
                        my(22 downto 0) := unsigned(y(22 downto 0));
                        mz(22 downto 0) := unsigned(z(22 downto 0));
                        if ex_i = 0 then
                            mx(23) := '0';
                            eex := 1;
                        else
                            mx(23) := '1';
                            eex := ex_i;
                        end if;
                        if ey_i = 0 then
                            my(23) := '0';
                            eey := 1;
                        else
                            my(23) := '1';
                            eey := ey_i;
                        end if;
                        if ez_i = 0 then
                            mz(23) := '0';
                            eez := 1;
                        else
                            mz(23) := '1';
                            eez := ez_i;
                        end if;
                        x_nan := is_nan(x);
                        y_nan := is_nan(y);
                        z_nan := is_nan(z);
                        x_inf := is_inf(x);
                        y_inf := is_inf(y);
                        z_inf := is_inf(z);
                        x_zero := is_zero(x);
                        y_zero := is_zero(y);
                        sp := x(31) xor y(31);
                        sc := z(31);
                        infv := x"7F800000";

                        if fop = 0 then
                            -- fused multiply-add datapath (also FADD/FSUB/FMUL)
                            any_snan := is_snan(x) or is_snan(y) or is_snan(z);
                            if (x_inf and y_zero) or (x_zero and y_inf) then
                                mc_res <= QNAN;
                                mc_flags <= "10000";
                                mc_state <= MC_DONE;
                            elsif x_nan or y_nan or z_nan then
                                mc_res <= QNAN;
                                if any_snan then
                                    mc_flags <= "10000";
                                end if;
                                mc_state <= MC_DONE;
                            elsif x_inf or y_inf then
                                if z_inf and sc /= sp then
                                    mc_res <= QNAN;
                                    mc_flags <= "10000";
                                else
                                    infv(31) := sp;
                                    mc_res <= infv;
                                end if;
                                mc_state <= MC_DONE;
                            elsif z_inf then
                                mc_res <= z;
                                mc_state <= MC_DONE;
                            else
                                prod := mx * my;
                                ep := eex + eey - 300;
                                ec := eez - 150;
                                d := ec - ep;
                                av := shift_left(resize(prod, 80), 5);
                                cb := shift_left(resize(mz, 80), 55);
                                if prod = 0 or (d > 50 and mz /= 0) then
                                    shamt := 0;
                                    ew := ec - 55;
                                else
                                    shamt := 50 - d;
                                    ew := ep - 5;
                                end if;
                                if shamt < 0 then
                                    shamt := 0;
                                end if;
                                cal := srl_jam(cb, shamt);
                                if sp = sc then
                                    sv := av + cal;
                                    sgn := sp;
                                elsif av >= cal then
                                    sv := av - cal;
                                    sgn := sp;
                                else
                                    sv := cal - av;
                                    sgn := sc;
                                end if;
                                if sv = 0 then
                                    if sp = sc then
                                        sgn := sp;
                                    elsif rm_eff = "010" then
                                        sgn := '1';
                                    else
                                        sgn := '0';
                                    end if;
                                end if;
                                fp_sig <= sv;
                                fp_exp <= ew;
                                fp_sign <= sgn;
                                mc_state <= MC_ROUND;
                            end if;

                        elsif fop = 1 then
                            -- FDIV.S
                            if x_nan or y_nan or (x_inf and y_inf) or (x_zero and y_zero) then
                                mc_res <= QNAN;
                                if is_snan(x) or is_snan(y) or (x_inf and y_inf) or (x_zero and y_zero) then
                                    mc_flags <= "10000";
                                end if;
                                mc_state <= MC_DONE;
                            elsif x_inf then
                                infv(31) := sp;
                                mc_res <= infv;
                                mc_state <= MC_DONE;
                            elsif y_inf then
                                infv := (others => '0');
                                infv(31) := sp;
                                mc_res <= infv;
                                mc_state <= MC_DONE;
                            elsif y_zero then
                                infv(31) := sp;
                                mc_res <= infv;
                                mc_flags <= "01000";
                                mc_state <= MC_DONE;
                            elsif x_zero then
                                infv := (others => '0');
                                infv(31) := sp;
                                mc_res <= infv;
                                mc_state <= MC_DONE;
                            else
                                lz1 := lzc24(mx);
                                lz2 := lzc24(my);
                                n1 := shift_left(mx, lz1);
                                n2 := shift_left(my, lz2);
                                fd_rem <= '0' & n1;
                                fd_d <= n2;
                                fd_q <= (others => '0');
                                mc_cnt <= 27;
                                fp_exp <= (eex - lz1) - (eey - lz2) - 27;
                                fp_sign <= sp;
                                mc_state <= MC_FDIV;
                            end if;

                        elsif fop = 2 then
                            -- FSQRT.S
                            if x_nan then
                                mc_res <= QNAN;
                                if is_snan(x) then
                                    mc_flags <= "10000";
                                end if;
                                mc_state <= MC_DONE;
                            elsif x_zero then
                                mc_res <= x;
                                mc_state <= MC_DONE;
                            elsif x(31) = '1' then
                                mc_res <= QNAN;
                                mc_flags <= "10000";
                                mc_state <= MC_DONE;
                            elsif x_inf then
                                mc_res <= x;
                                mc_state <= MC_DONE;
                            else
                                lz1 := lzc24(mx);
                                n1 := shift_left(mx, lz1);
                                es := to_signed(eex - 150 - lz1, 12);
                                if es(0) = '1' then
                                    n25 := n1 & '0';
                                    es := es - 1;
                                else
                                    n25 := '0' & n1;
                                end if;
                                sq_x <= shift_left(resize(n25, 56), 30);
                                sq_rem <= (others => '0');
                                sq_root <= (others => '0');
                                mc_cnt <= 28;
                                fp_exp <= to_integer(shift_right(es, 1)) - 16;
                                fp_sign <= '0';
                                mc_state <= MC_FSQRT;
                            end if;

                        else
                            -- FCVT.S.W / FCVT.S.WU
                            if idex_instr(20) = '0' and op_a(31) = '1' then
                                mag := unsigned(-signed(op_a));
                                sgn := '1';
                            else
                                mag := unsigned(op_a);
                                sgn := '0';
                            end if;
                            fp_sig <= resize(mag, 80);
                            fp_exp <= 0;
                            fp_sign <= sgn;
                            mc_state <= MC_ROUND;
                        end if;
                    end if;

                when MC_DIV =>
                    t33 := dv_r & dv_q(31);
                    d33 := '0' & dv_d;
                    if t33 >= d33 then
                        t33 := t33 - d33;
                        qb := '1';
                    else
                        qb := '0';
                    end if;
                    q32 := dv_q(30 downto 0) & qb;
                    dv_q <= q32;
                    dv_r <= t33(31 downto 0);
                    if mc_cnt = 1 then
                        if idex_instr(13) = '0' then
                            rr := q32;
                            neg := dv_qneg;
                        else
                            rr := t33(31 downto 0);
                            neg := dv_rneg;
                        end if;
                        if neg = '1' then
                            rr := to_unsigned(0, 32) - rr;
                        end if;
                        mc_res <= std_logic_vector(rr);
                        mc_state <= MC_DONE;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_FDIV =>
                    t25 := fd_rem;
                    d25 := '0' & fd_d;
                    if t25 >= d25 then
                        t25 := t25 - d25;
                        qb := '1';
                    else
                        qb := '0';
                    end if;
                    q27 := fd_q(25 downto 0) & qb;
                    fd_q <= q27;
                    fd_rem <= t25(23 downto 0) & '0';
                    if mc_cnt = 1 then
                        stk := '0';
                        if t25 /= 0 then
                            stk := '1';
                        end if;
                        q28 := q27 & stk;
                        fp_sig <= resize(q28, 80);
                        mc_state <= MC_ROUND;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_FSQRT =>
                    r32 := sq_rem(29 downto 0) & sq_x(55 downto 54);
                    t30 := sq_root & "01";
                    t32 := resize(t30, 32);
                    if r32 >= t32 then
                        r32 := r32 - t32;
                        rt := sq_root(26 downto 0) & '1';
                    else
                        rt := sq_root(26 downto 0) & '0';
                    end if;
                    sq_rem <= r32;
                    sq_root <= rt;
                    sq_x <= sq_x(53 downto 0) & "00";
                    if mc_cnt = 1 then
                        stk := '0';
                        if r32 /= 0 then
                            stk := '1';
                        end if;
                        rt29 := rt & stk;
                        fp_sig <= resize(rt29, 80);
                        mc_state <= MC_ROUND;
                    else
                        mc_cnt <= mc_cnt - 1;
                    end if;

                when MC_ROUND =>
                    fr := norm_round(fp_sign, fp_exp, fp_sig, rm_eff);
                    mc_res <= fr.val;
                    mc_flags <= fr.flags;
                    mc_state <= MC_DONE;

                when MC_DONE =>
                    mc_state <= MC_IDLE;
            end case;
        end if;
    end process;

end rtl;
