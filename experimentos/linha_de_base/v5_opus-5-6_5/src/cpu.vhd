-- RV32IMFCB_Zicond_Zicsr five-stage pipeline CPU (IF / ID / EX / MEM / WB).
-- Every synchronous exception, CSR access and control transfer is resolved in
-- EX, which is therefore the architectural commit point.

---------------------------------------------------------------------------
-- RV32C (Zca + Zcf) decompressor, purely combinational
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decompressor is
    port(
        instr_in      : in  std_logic_vector(31 downto 0);
        instr_out     : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic
    );
end decompressor;

architecture rtl of decompressor is
    constant OP_IMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OP_REG  : std_logic_vector(6 downto 0) := "0110011";
    constant OP_LW   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_FLW  : std_logic_vector(6 downto 0) := "0000111";
    constant OP_SW   : std_logic_vector(6 downto 0) := "0100011";
    constant OP_FSW  : std_logic_vector(6 downto 0) := "0100111";
    constant OP_JALR : std_logic_vector(6 downto 0) := "1100111";

    function enc_i(
        imm : std_logic_vector(11 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0);
        op  : std_logic_vector(6 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm & rs1 & f3 & rd & op;
        return r;
    end function;

    function enc_s(
        imm : std_logic_vector(11 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        op  : std_logic_vector(6 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm(11 downto 5) & rs2 & rs1 & "010" & imm(4 downto 0) & op;
        return r;
    end function;

    function enc_r(
        f7  : std_logic_vector(6 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := f7 & rs2 & rs1 & f3 & rd & OP_REG;
        return r;
    end function;

    function enc_b(
        imm : std_logic_vector(12 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm(12) & imm(10 downto 5) & "00000" & rs1 & f3 &
             imm(4 downto 1) & imm(11) & "1100011";
        return r;
    end function;

    function enc_j(
        imm : std_logic_vector(20 downto 0);
        rd  : std_logic_vector(4 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm(20) & imm(10 downto 1) & imm(11) & imm(19 downto 12) & rd & "1101111";
        return r;
    end function;
begin
    process(all)
        variable ci     : std_logic_vector(15 downto 0);
        variable o      : std_logic_vector(31 downto 0);
        variable rdp    : std_logic_vector(4 downto 0);
        variable rs1p   : std_logic_vector(4 downto 0);
        variable rd     : std_logic_vector(4 downto 0);
        variable rs2    : std_logic_vector(4 downto 0);
        variable imm6   : std_logic_vector(5 downto 0);
        variable imm6x  : std_logic_vector(11 downto 0);
        variable imm_lw : std_logic_vector(11 downto 0);
        variable imm_ls : std_logic_vector(11 downto 0);
        variable imm_ss : std_logic_vector(11 downto 0);
        variable imm_4s : std_logic_vector(11 downto 0);
        variable imm_16 : std_logic_vector(9 downto 0);
        variable imm_cj : std_logic_vector(11 downto 0);
        variable imm_cb : std_logic_vector(8 downto 0);
        variable imm_u  : std_logic_vector(19 downto 0);
        variable shimm  : std_logic_vector(11 downto 0);
    begin
        ci     := instr_in(15 downto 0);
        o      := (others => '0');   -- all zeros is an illegal instruction
        rdp    := "01" & ci(4 downto 2);
        rs1p   := "01" & ci(9 downto 7);
        rd     := ci(11 downto 7);
        rs2    := ci(6 downto 2);
        imm6   := ci(12) & ci(6 downto 2);
        imm6x  := std_logic_vector(resize(signed(imm6), 12));
        imm_4s := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
        imm_lw := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        imm_ls := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        imm_ss := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
        imm_16 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        imm_cj := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) &
                  ci(11) & ci(5 downto 3) & '0';
        imm_cb := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        imm_u  := std_logic_vector(resize(signed(imm6), 20));
        shimm  := "0000000" & ci(6 downto 2);

        case ci(1 downto 0) is
            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>
                        if imm_4s /= x"000" then
                            o := enc_i(imm_4s, "00010", "000", rdp, OP_IMM);
                        end if;
                    when "010" => o := enc_i(imm_lw, rs1p, "010", rdp, OP_LW);
                    when "011" => o := enc_i(imm_lw, rs1p, "010", rdp, OP_FLW);
                    when "110" => o := enc_s(imm_lw, rdp, rs1p, OP_SW);
                    when "111" => o := enc_s(imm_lw, rdp, rs1p, OP_FSW);
                    when others => null;
                end case;
            when "01" =>
                case ci(15 downto 13) is
                    when "000" => o := enc_i(imm6x, rd, "000", rd, OP_IMM);
                    when "001" =>
                        o := enc_j(std_logic_vector(resize(signed(imm_cj), 21)), "00001");
                    when "010" => o := enc_i(imm6x, "00000", "000", rd, OP_IMM);
                    when "011" =>
                        if imm6 /= "000000" then
                            if rd = "00010" then
                                o := enc_i(std_logic_vector(resize(signed(imm_16), 12)),
                                           "00010", "000", "00010", OP_IMM);
                            else
                                o := imm_u & rd & "0110111";
                            end if;
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                if ci(12) = '0' then
                                    o := enc_i(shimm, rs1p, "101", rs1p, OP_IMM);
                                end if;
                            when "01" =>
                                if ci(12) = '0' then
                                    shimm(10) := '1';
                                    o := enc_i(shimm, rs1p, "101", rs1p, OP_IMM);
                                end if;
                            when "10" =>
                                o := enc_i(imm6x, rs1p, "111", rs1p, OP_IMM);
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => o := enc_r("0100000", rdp, rs1p, "000", rs1p);
                                        when "01" => o := enc_r("0000000", rdp, rs1p, "100", rs1p);
                                        when "10" => o := enc_r("0000000", rdp, rs1p, "110", rs1p);
                                        when others => o := enc_r("0000000", rdp, rs1p, "111", rs1p);
                                    end case;
                                end if;
                        end case;
                    when "101" =>
                        o := enc_j(std_logic_vector(resize(signed(imm_cj), 21)), "00000");
                    when "110" =>
                        o := enc_b(std_logic_vector(resize(signed(imm_cb), 13)), rs1p, "000");
                    when others =>
                        o := enc_b(std_logic_vector(resize(signed(imm_cb), 13)), rs1p, "001");
                end case;
            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>
                        if ci(12) = '0' then
                            o := enc_i(shimm, rd, "001", rd, OP_IMM);
                        end if;
                    when "010" =>
                        if rd /= "00000" then
                            o := enc_i(imm_ls, "00010", "010", rd, OP_LW);
                        end if;
                    when "011" => o := enc_i(imm_ls, "00010", "010", rd, OP_FLW);
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                if rd /= "00000" then
                                    o := enc_i(x"000", rd, "000", "00000", OP_JALR);
                                end if;
                            else
                                o := enc_r("0000000", rs2, "00000", "000", rd);
                            end if;
                        else
                            if rs2 = "00000" then
                                if rd = "00000" then
                                    o := x"00100073";
                                else
                                    o := enc_i(x"000", rd, "000", "00001", OP_JALR);
                                end if;
                            else
                                o := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        end if;
                    when "110" => o := enc_s(imm_ss, rs2, "00010", OP_SW);
                    when "111" => o := enc_s(imm_ss, rs2, "00010", OP_FSW);
                    when others => null;
                end case;
            when others => null;
        end case;

        if instr_in(1 downto 0) = "11" then
            instr_out     <= instr_in;
            is_compressed <= '0';
        else
            instr_out     <= o;
            is_compressed <= '1';
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Integer register file with WB->ID bypass
---------------------------------------------------------------------------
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
end int_regfile;

architecture rtl of int_regfile is
    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array := (others => (others => '0'));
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

    process(all)
    begin
        if raddr1 = "00000" then
            rdata1 <= (others => '0');
        elsif we = '1' and waddr = raddr1 then
            rdata1 <= wdata;
        else
            rdata1 <= regs(to_integer(unsigned(raddr1)));
        end if;
        if raddr2 = "00000" then
            rdata2 <= (others => '0');
        elsif we = '1' and waddr = raddr2 then
            rdata2 <= wdata;
        else
            rdata2 <= regs(to_integer(unsigned(raddr2)));
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Floating-point register file (f0 is an ordinary register)
---------------------------------------------------------------------------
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
end fp_regfile;

architecture rtl of fp_regfile is
    type reg_array is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array := (others => (others => '0'));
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

    process(all)
    begin
        if we = '1' and waddr = raddr1 then
            rdata1 <= wdata;
        else
            rdata1 <= regs(to_integer(unsigned(raddr1)));
        end if;
        if we = '1' and waddr = raddr2 then
            rdata2 <= wdata;
        else
            rdata2 <= regs(to_integer(unsigned(raddr2)));
        end if;
        if we = '1' and waddr = raddr3 then
            rdata3 <= wdata;
        else
            rdata3 <= regs(to_integer(unsigned(raddr3)));
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Integer ALU: RV32I + MUL* + Zba/Zbb/Zbs + Zicond
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_alu is
    port(
        a       : in  std_logic_vector(31 downto 0);
        b       : in  std_logic_vector(31 downto 0);
        is_imm  : in  std_logic;
        funct3  : in  std_logic_vector(2 downto 0);
        funct7  : in  std_logic_vector(6 downto 0);
        rs2_fld : in  std_logic_vector(4 downto 0);
        result  : out std_logic_vector(31 downto 0)
    );
end int_alu;

architecture rtl of int_alu is
begin
    process(all)
        variable f7   : std_logic_vector(6 downto 0);
        variable sh   : natural range 0 to 31;
        variable r    : std_logic_vector(31 downto 0);
        variable bitm : std_logic_vector(31 downto 0);
        variable ma   : signed(32 downto 0);
        variable mb   : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable cnt  : natural range 0 to 32;
        variable lts  : boolean;
        variable ltu  : boolean;
    begin
        f7 := funct7;
        if is_imm = '1' and funct3 /= "001" and funct3 /= "101" then
            f7 := "0000000";
        end if;
        sh   := to_integer(unsigned(b(4 downto 0)));
        r    := (others => '0');
        bitm := std_logic_vector(shift_left(to_unsigned(1, 32), sh));
        lts  := signed(a) < signed(b);
        ltu  := unsigned(a) < unsigned(b);
        cnt  := 0;

        ma := signed(resize(unsigned(a), 33));
        mb := signed(resize(unsigned(b), 33));
        if funct3 = "001" or funct3 = "010" then
            ma := resize(signed(a), 33);
        end if;
        if funct3 = "001" then
            mb := resize(signed(b), 33);
        end if;
        prod := ma * mb;

        case f7 is
            when "0000000" =>
                case funct3 is
                    when "000" => r := std_logic_vector(unsigned(a) + unsigned(b));
                    when "001" => r := std_logic_vector(shift_left(unsigned(a), sh));
                    when "010" => if lts then r(0) := '1'; end if;
                    when "011" => if ltu then r(0) := '1'; end if;
                    when "100" => r := a xor b;
                    when "101" => r := std_logic_vector(shift_right(unsigned(a), sh));
                    when "110" => r := a or b;
                    when others => r := a and b;
                end case;
            when "0100000" =>
                case funct3 is
                    when "000" => r := std_logic_vector(unsigned(a) - unsigned(b));
                    when "100" => r := not (a xor b);
                    when "101" => r := std_logic_vector(shift_right(signed(a), sh));
                    when "110" => r := a or (not b);
                    when "111" => r := a and (not b);
                    when others => null;
                end case;
            when "0000001" =>
                if funct3 = "000" then
                    r := std_logic_vector(prod(31 downto 0));
                else
                    r := std_logic_vector(prod(63 downto 32));
                end if;
            when "0010000" =>
                case funct3 is
                    when "010" => r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                    when "100" => r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                    when "110" => r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                    when others => null;
                end case;
            when "0000101" =>
                case funct3 is
                    when "100" => if lts then r := a; else r := b; end if;
                    when "101" => if ltu then r := a; else r := b; end if;
                    when "110" => if lts then r := b; else r := a; end if;
                    when "111" => if ltu then r := b; else r := a; end if;
                    when others => null;
                end case;
            when "0000100" =>
                r := x"0000" & a(15 downto 0);
            when "0110000" =>
                if funct3 = "101" then
                    r := std_logic_vector(rotate_right(unsigned(a), sh));
                elsif is_imm = '0' then
                    r := std_logic_vector(rotate_left(unsigned(a), sh));
                else
                    case rs2_fld is
                        when "00000" =>
                            cnt := 32;
                            for i in 0 to 31 loop
                                if a(i) = '1' then
                                    cnt := 31 - i;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "00001" =>
                            cnt := 32;
                            for i in 31 downto 0 loop
                                if a(i) = '1' then
                                    cnt := i;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "00010" =>
                            for i in 0 to 31 loop
                                if a(i) = '1' then
                                    cnt := cnt + 1;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "00100" =>
                            r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                        when "00101" =>
                            r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                        when others => null;
                    end case;
                end if;
            when "0010100" =>
                if funct3 = "001" then
                    r := a or bitm;
                else
                    for i in 0 to 3 loop
                        if a(8 * i + 7 downto 8 * i) /= x"00" then
                            r(8 * i + 7 downto 8 * i) := x"FF";
                        end if;
                    end loop;
                end if;
            when "0100100" =>
                if funct3 = "001" then
                    r := a and (not bitm);
                elsif (a and bitm) /= x"00000000" then
                    r(0) := '1';
                end if;
            when "0110100" =>
                if funct3 = "001" then
                    r := a xor bitm;
                else
                    r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                end if;
            when "0000111" =>
                if funct3 = "101" then
                    if b /= x"00000000" then r := a; end if;
                else
                    if b = x"00000000" then r := a; end if;
                end if;
            when others => null;
        end case;
        result <= r;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Iterative integer divider (restoring, one bit per cycle)
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_div is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        funct3 : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        busy   : out std_logic;
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end int_div;

architecture rtl of int_div is
    type state_t is (S_IDLE, S_RUN, S_FIX, S_DONE);
    signal state   : state_t := S_IDLE;
    signal quo     : unsigned(31 downto 0) := (others => '0');
    signal remd    : unsigned(32 downto 0) := (others => '0');
    signal dvs     : unsigned(32 downto 0) := (others => '0');
    signal cnt     : unsigned(4 downto 0) := (others => '0');
    signal neg_q   : std_logic := '0';
    signal neg_r   : std_logic := '0';
    signal sel_rem : std_logic := '0';
    signal res     : std_logic_vector(31 downto 0) := (others => '0');
begin
    busy   <= '1' when state = S_RUN or state = S_FIX else '0';
    done   <= '1' when state = S_DONE else '0';
    result <= res;

    process(clk, rst)
        variable r : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state   <= S_IDLE;
            quo     <= (others => '0');
            remd    <= (others => '0');
            dvs     <= (others => '0');
            cnt     <= (others => '0');
            neg_q   <= '0';
            neg_r   <= '0';
            sel_rem <= '0';
            res     <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        quo     <= unsigned(a);
                        dvs     <= resize(unsigned(b), 33);
                        neg_q   <= '0';
                        neg_r   <= '0';
                        sel_rem <= funct3(1);
                        if funct3(0) = '0' then
                            if a(31) = '1' then
                                quo   <= unsigned(not a) + 1;
                                neg_r <= '1';
                            end if;
                            if b(31) = '1' then
                                dvs <= resize(unsigned(not b) + 1, 33);
                            end if;
                            if b /= x"00000000" then
                                neg_q <= a(31) xor b(31);
                            end if;
                        end if;
                        remd  <= (others => '0');
                        cnt   <= (others => '0');
                        state <= S_RUN;
                    end if;
                when S_RUN =>
                    r := remd(31 downto 0) & quo(31);
                    if r >= dvs then
                        r   := r - dvs;
                        quo <= quo(30 downto 0) & '1';
                    else
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    remd <= r;
                    cnt  <= cnt + 1;
                    if cnt = 31 then
                        state <= S_FIX;
                    end if;
                when S_FIX =>
                    if sel_rem = '1' then
                        if neg_r = '1' then
                            res <= std_logic_vector((not remd(31 downto 0)) + 1);
                        else
                            res <= std_logic_vector(remd(31 downto 0));
                        end if;
                    else
                        if neg_q = '1' then
                            res <= std_logic_vector((not quo) + 1);
                        else
                            res <= std_logic_vector(quo);
                        end if;
                    end if;
                    state <= S_DONE;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Single-cycle FP operations: sign injection, min/max, compare, class, moves
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_simple is
    port(
        funct5 : in  std_logic_vector(4 downto 0);
        funct3 : in  std_logic_vector(2 downto 0);
        fa     : in  std_logic_vector(31 downto 0);
        fb     : in  std_logic_vector(31 downto 0);
        xa     : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_simple;

architecture rtl of fpu_simple is
begin
    process(all)
        variable r         : std_logic_vector(31 downto 0);
        variable nv        : std_logic;
        variable a_nan     : boolean;
        variable b_nan     : boolean;
        variable a_snan    : boolean;
        variable b_snan    : boolean;
        variable both_zero : boolean;
        variable less      : boolean;  -- total order with -0 < +0
        variable equal     : boolean;
        variable e_zero    : boolean;
        variable e_ones    : boolean;
        variable f_zero    : boolean;
    begin
        r  := (others => '0');
        nv := '0';
        e_zero := fa(30 downto 23) = x"00";
        e_ones := fa(30 downto 23) = x"FF";
        f_zero := unsigned(fa(22 downto 0)) = 0;
        a_nan  := e_ones and not f_zero;
        b_nan  := fb(30 downto 23) = x"FF" and unsigned(fb(22 downto 0)) /= 0;
        a_snan := a_nan and fa(22) = '0';
        b_snan := b_nan and fb(22) = '0';
        both_zero := unsigned(fa(30 downto 0)) = 0 and unsigned(fb(30 downto 0)) = 0;
        equal     := fa = fb or both_zero;
        if fa(31) /= fb(31) then
            less := fa(31) = '1';
        elsif fa(31) = '0' then
            less := unsigned(fa(30 downto 0)) < unsigned(fb(30 downto 0));
        else
            less := unsigned(fa(30 downto 0)) > unsigned(fb(30 downto 0));
        end if;

        case funct5 is
            when "00100" =>
                r := fa;
                case funct3 is
                    when "000"  => r(31) := fb(31);
                    when "001"  => r(31) := not fb(31);
                    when others => r(31) := fa(31) xor fb(31);
                end case;
            when "00101" =>
                if a_snan or b_snan then
                    nv := '1';
                end if;
                if a_nan and b_nan then
                    r := x"7FC00000";
                elsif a_nan then
                    r := fb;
                elsif b_nan then
                    r := fa;
                elsif less = (funct3(0) = '0') then
                    r := fa;
                else
                    r := fb;
                end if;
            when "10100" =>
                if a_nan or b_nan then
                    if funct3 /= "010" or a_snan or b_snan then
                        nv := '1';
                    end if;
                else
                    case funct3 is
                        when "010" =>
                            if equal then r(0) := '1'; end if;
                        when "001" =>
                            if less and not both_zero then r(0) := '1'; end if;
                        when others =>
                            if less or equal then r(0) := '1'; end if;
                    end case;
                end if;
            when "11100" =>
                if funct3 = "000" then
                    r := fa;
                elsif a_nan then
                    if a_snan then r(8) := '1'; else r(9) := '1'; end if;
                elsif e_ones then
                    if fa(31) = '1' then r(0) := '1'; else r(7) := '1'; end if;
                elsif e_zero and f_zero then
                    if fa(31) = '1' then r(3) := '1'; else r(4) := '1'; end if;
                elsif e_zero then
                    if fa(31) = '1' then r(2) := '1'; else r(5) := '1'; end if;
                else
                    if fa(31) = '1' then r(1) := '1'; else r(6) := '1'; end if;
                end if;
            when others =>
                r := xa;
        end case;
        result <= r;
        flags  <= nv & "0000";
    end process;
end rtl;

---------------------------------------------------------------------------
-- Multicycle FP arithmetic: add/sub/mul/fma, div, sqrt, conversions.
-- op: 0 add, 1 sub, 2 mul, 3 div, 4 sqrt, 5 cvt.w.s, 6 cvt.wu.s,
--     7 cvt.s.w, 8 cvt.s.wu, 9 fmadd, 10 fmsub, 11 fnmsub, 12 fnmadd
-- Internal value convention: mant / 2**55 * 2**exp_r
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_arith is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  std_logic_vector(3 downto 0);
        rm     : in  std_logic_vector(2 downto 0);
        fa     : in  std_logic_vector(31 downto 0);
        fb     : in  std_logic_vector(31 downto 0);
        fc     : in  std_logic_vector(31 downto 0);
        xa     : in  std_logic_vector(31 downto 0);
        busy   : out std_logic;
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_arith;

architecture rtl of fpu_arith is
    type state_t is (S_IDLE, S_UNPACK, S_MUL, S_ALIGN, S_ADD, S_DIV, S_SQRT,
                     S_NORM, S_DENORM, S_ROUND, S_ISHIFT, S_IROUND, S_DONE);
    subtype exp_t is integer range -4096 to 4095;
    constant QNAN     : std_logic_vector(31 downto 0) := x"7FC00000";
    constant ZERO_EXP : integer := -1000;

    signal state   : state_t := S_IDLE;
    signal op_r    : std_logic_vector(3 downto 0) := (others => '0');
    signal rm_r    : std_logic_vector(2 downto 0) := (others => '0');
    signal a_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal b_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal c_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal siga    : unsigned(23 downto 0) := (others => '0');
    signal sigb    : unsigned(23 downto 0) := (others => '0');
    signal sigc    : unsigned(23 downto 0) := (others => '0');
    signal expa    : exp_t := 0;
    signal expb    : exp_t := 0;
    signal expc    : exp_t := 0;
    signal prod    : unsigned(47 downto 0) := (others => '0');
    signal opx     : unsigned(55 downto 0) := (others => '0');
    signal opy     : unsigned(55 downto 0) := (others => '0');
    signal signx   : std_logic := '0';
    signal signy   : std_logic := '0';
    signal mant    : unsigned(55 downto 0) := (others => '0');
    signal exp_r   : exp_t := 0;
    signal sign_r  : std_logic := '0';
    signal biased  : unsigned(7 downto 0) := (others => '0');
    signal tiny    : std_logic := '0';
    signal ovf     : std_logic := '0';
    signal it_rem  : unsigned(30 downto 0) := (others => '0');
    signal it_quo  : unsigned(26 downto 0) := (others => '0');
    signal it_rad  : unsigned(53 downto 0) := (others => '0');
    signal cnt     : unsigned(4 downto 0) := (others => '0');
    signal res     : std_logic_vector(31 downto 0) := (others => '0');
    signal flg     : std_logic_vector(4 downto 0) := (others => '0');

    function or_red(v : unsigned) return std_logic is
        variable r : std_logic := '0';
    begin
        for i in v'range loop
            r := r or v(i);
        end loop;
        return r;
    end function;

    function shr_jam(v : unsigned(55 downto 0); n : natural) return unsigned is
        variable r : unsigned(55 downto 0);
        variable s : std_logic;
        variable k : unsigned(5 downto 0);
    begin
        r := v;
        s := '0';
        if n >= 56 then
            s := or_red(v);
            r := (others => '0');
        else
            k := to_unsigned(n, 6);
            for i in 0 to 5 loop
                if k(i) = '1' then
                    s := s or or_red(r(2 ** i - 1 downto 0));
                    r := shift_right(r, 2 ** i);
                end if;
            end loop;
        end if;
        r(0) := r(0) or s;
        return r;
    end function;

    function round_up(
        mode : std_logic_vector(2 downto 0);
        sgn  : std_logic;
        lsb  : std_logic;
        g    : std_logic;
        s    : std_logic) return std_logic is
    begin
        case mode is
            when "000"  => return g and (s or lsb);
            when "010"  => return sgn and (g or s);
            when "011"  => return (not sgn) and (g or s);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    procedure unpack(
        x    : in  std_logic_vector(31 downto 0);
        sig  : out unsigned(23 downto 0);
        e    : out integer;
        zero : out boolean;
        inf  : out boolean;
        nan  : out boolean;
        snan : out boolean) is
        variable m  : unsigned(23 downto 0);
        variable lz : natural range 0 to 24;
        variable fz : boolean;
    begin
        m    := '0' & unsigned(x(22 downto 0));
        fz   := m = 0;
        zero := false;
        inf  := false;
        nan  := false;
        snan := false;
        lz   := 0;
        if x(30 downto 23) = x"00" then
            if fz then
                zero := true;
                e    := ZERO_EXP;
            else
                for i in 0 to 23 loop
                    if m(i) = '1' then
                        lz := 23 - i;
                    end if;
                end loop;
                m := shift_left(m, lz);
                e := -126 - lz;
            end if;
        else
            m(23) := '1';
            e     := to_integer(unsigned(x(30 downto 23))) - 127;
            if x(30 downto 23) = x"FF" then
                inf  := fz;
                nan  := not fz;
                snan := (not fz) and x(22) = '0';
            end if;
        end if;
        sig := m;
    end procedure;
begin
    busy   <= '0' when state = S_IDLE or state = S_DONE else '1';
    done   <= '1' when state = S_DONE else '0';
    result <= res;
    flags  <= flg;

    process(clk, rst)
        variable va, vb, vc             : unsigned(23 downto 0);
        variable ea, eb, ec             : integer;
        variable az, ai, an, asn        : boolean;
        variable bz, bi, bn, bsn        : boolean;
        variable cz, cinf, cn, csn      : boolean;
        variable sp                     : std_logic;
        variable pm, cm                 : unsigned(55 downto 0);
        variable ep, ecx                : integer;
        variable sm                     : unsigned(55 downto 0);
        variable lz                     : natural range 0 to 56;
        variable r                      : unsigned(30 downto 0);
        variable t                      : unsigned(30 downto 0);
        variable q                      : unsigned(26 downto 0);
        variable es                     : signed(12 downto 0);
        variable g, s, inc              : std_logic;
        variable pk                     : unsigned(31 downto 0);
        variable to_inf                 : boolean;
        variable mag                    : unsigned(32 downto 0);
        variable inv                    : boolean;
    begin
        if rst = '1' then
            state  <= S_IDLE;
            op_r   <= (others => '0');
            rm_r   <= (others => '0');
            a_r    <= (others => '0');
            b_r    <= (others => '0');
            c_r    <= (others => '0');
            siga   <= (others => '0');
            sigb   <= (others => '0');
            sigc   <= (others => '0');
            expa   <= 0;
            expb   <= 0;
            expc   <= 0;
            prod   <= (others => '0');
            opx    <= (others => '0');
            opy    <= (others => '0');
            signx  <= '0';
            signy  <= '0';
            mant   <= (others => '0');
            exp_r  <= 0;
            sign_r <= '0';
            biased <= (others => '0');
            tiny   <= '0';
            ovf    <= '0';
            it_rem <= (others => '0');
            it_quo <= (others => '0');
            it_rad <= (others => '0');
            cnt    <= (others => '0');
            res    <= (others => '0');
            flg    <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        op_r <= op;
                        rm_r <= rm;
                        a_r  <= fa;
                        b_r  <= fb;
                        c_r  <= fc;
                        case op is
                            when "0000" =>              -- a * 1.0 + b
                                b_r <= x"3F800000";
                                c_r <= fb;
                            when "0001" =>              -- a * 1.0 - b
                                b_r <= x"3F800000";
                                c_r <= (not fb(31)) & fb(30 downto 0);
                            when "0010" =>              -- a * b + (zero with product sign)
                                c_r     <= (others => '0');
                                c_r(31) <= fa(31) xor fb(31);
                            when "0111" | "1000" =>
                                a_r <= xa;
                            when "1010" =>
                                c_r(31) <= not fc(31);
                            when "1011" =>
                                a_r(31) <= not fa(31);
                            when "1100" =>
                                a_r(31) <= not fa(31);
                                c_r(31) <= not fc(31);
                            when others => null;
                        end case;
                        state <= S_UNPACK;
                    end if;

                when S_UNPACK =>
                    unpack(a_r, va, ea, az, ai, an, asn);
                    unpack(b_r, vb, eb, bz, bi, bn, bsn);
                    unpack(c_r, vc, ec, cz, cinf, cn, csn);
                    siga <= va;
                    sigb <= vb;
                    sigc <= vc;
                    expa <= ea;
                    expb <= eb;
                    expc <= ec;
                    sp   := a_r(31) xor b_r(31);
                    flg  <= "00000";
                    cnt  <= (others => '0');
                    it_quo <= (others => '0');
                    case op_r is
                        when "0011" =>
                            sign_r <= sp;
                            it_rem <= resize(va, 31);
                            exp_r  <= ea - eb;
                            state  <= S_DONE;
                            if an or bn then
                                res <= QNAN;
                                if asn or bsn then flg <= "10000"; end if;
                            elsif (az and bz) or (ai and bi) then
                                res <= QNAN;
                                flg <= "10000";
                            elsif ai then
                                res <= sp & "1111111100000000000000000000000";
                            elsif bz then
                                res <= sp & "1111111100000000000000000000000";
                                flg <= "01000";
                            elsif az or bi then
                                res <= sp & "0000000000000000000000000000000";
                            else
                                state <= S_DIV;
                            end if;
                        when "0100" =>
                            sign_r <= '0';
                            es     := to_signed(ea, 13);
                            exp_r  <= to_integer(shift_right(es, 1));
                            it_rem <= (others => '0');
                            it_rad <= (others => '0');
                            if es(0) = '1' then
                                it_rad(53 downto 30) <= va;
                            else
                                it_rad(52 downto 29) <= va;
                            end if;
                            state <= S_DONE;
                            if an then
                                res <= QNAN;
                                if asn then flg <= "10000"; end if;
                            elsif az then
                                res <= a_r;
                            elsif a_r(31) = '1' then
                                res <= QNAN;
                                flg <= "10000";
                            elsif ai then
                                res <= a_r;
                            else
                                state <= S_SQRT;
                            end if;
                        when "0101" | "0110" =>
                            sign_r <= a_r(31);
                            mant   <= (others => '0');
                            mant(55 downto 32) <= va;
                            if an or ai or ea > 31 then
                                flg <= "10000";
                                if a_r(31) = '1' and not an then
                                    if op_r = "0101" then
                                        res <= x"80000000";
                                    else
                                        res <= x"00000000";
                                    end if;
                                else
                                    if op_r = "0101" then
                                        res <= x"7FFFFFFF";
                                    else
                                        res <= x"FFFFFFFF";
                                    end if;
                                end if;
                                state <= S_DONE;
                            else
                                state <= S_ISHIFT;
                            end if;
                        when "0111" | "1000" =>
                            mant  <= (others => '0');
                            exp_r <= 31;
                            if op_r = "0111" and a_r(31) = '1' then
                                sign_r <= '1';
                                mant(55 downto 24) <= unsigned(not a_r) + 1;
                            else
                                sign_r <= '0';
                                mant(55 downto 24) <= unsigned(a_r);
                            end if;
                            state <= S_NORM;
                        when others =>
                            state <= S_DONE;
                            if (ai and bz) or (az and bi) then
                                res <= QNAN;
                                flg <= "10000";
                            elsif an or bn or cn then
                                res <= QNAN;
                                if asn or bsn or csn then flg <= "10000"; end if;
                            elsif ai or bi then
                                if cinf and c_r(31) /= sp then
                                    res <= QNAN;
                                    flg <= "10000";
                                else
                                    res <= sp & "1111111100000000000000000000000";
                                end if;
                            elsif cinf then
                                res <= c_r;
                            else
                                state <= S_MUL;
                            end if;
                    end case;

                when S_MUL =>
                    prod  <= siga * sigb;
                    state <= S_ALIGN;

                when S_ALIGN =>
                    pm := (others => '0');
                    cm := (others => '0');
                    pm(54 downto 7)  := prod;
                    cm(54 downto 31) := sigc;
                    ep  := expa + expb + 2;
                    ecx := expc + 1;
                    sp  := a_r(31) xor b_r(31);
                    if ep >= ecx then
                        opx   <= pm;
                        signx <= sp;
                        opy   <= shr_jam(cm, ep - ecx);
                        signy <= c_r(31);
                        exp_r <= ep;
                    else
                        opx   <= cm;
                        signx <= c_r(31);
                        opy   <= shr_jam(pm, ecx - ep);
                        signy <= sp;
                        exp_r <= ecx;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if signx = signy then
                        mant   <= opx + opy;
                        sign_r <= signx;
                    elsif opx > opy then
                        mant   <= opx - opy;
                        sign_r <= signx;
                    elsif opx < opy then
                        mant   <= opy - opx;
                        sign_r <= signy;
                    else
                        mant <= (others => '0');
                        if rm_r = "010" then
                            sign_r <= '1';
                        else
                            sign_r <= '0';
                        end if;
                    end if;
                    state <= S_NORM;

                when S_DIV =>
                    r := it_rem;
                    if r >= resize(sigb, 31) then
                        r := r - resize(sigb, 31);
                        q := it_quo(25 downto 0) & '1';
                    else
                        q := it_quo(25 downto 0) & '0';
                    end if;
                    it_quo <= q;
                    it_rem <= r(29 downto 0) & '0';
                    cnt    <= cnt + 1;
                    if cnt = 26 then
                        mant <= (others => '0');
                        mant(55 downto 29) <= q;
                        mant(28) <= or_red(r);
                        state <= S_NORM;
                    end if;

                when S_SQRT =>
                    r := it_rem(28 downto 0) & it_rad(53 downto 52);
                    t := resize(it_quo & "01", 31);
                    if r >= t then
                        r := r - t;
                        q := it_quo(25 downto 0) & '1';
                    else
                        q := it_quo(25 downto 0) & '0';
                    end if;
                    it_quo <= q;
                    it_rem <= r;
                    it_rad <= shift_left(it_rad, 2);
                    cnt    <= cnt + 1;
                    if cnt = 26 then
                        mant <= (others => '0');
                        mant(55 downto 29) <= q;
                        mant(28) <= or_red(r);
                        state <= S_NORM;
                    end if;

                when S_NORM =>
                    if mant = 0 then
                        res   <= sign_r & "0000000000000000000000000000000";
                        flg   <= "00000";
                        state <= S_DONE;
                    else
                        lz := 0;
                        for i in 0 to 55 loop
                            if mant(i) = '1' then
                                lz := 55 - i;
                            end if;
                        end loop;
                        mant  <= shift_left(mant, lz);
                        exp_r <= exp_r - lz;
                        state <= S_DENORM;
                    end if;

                when S_DENORM =>
                    tiny   <= '0';
                    ovf    <= '0';
                    biased <= (others => '0');
                    if exp_r < -126 then
                        -- tininess is detected after rounding (unbounded exponent)
                        inc := round_up(rm_r, sign_r, mant(32), mant(31),
                                        or_red(mant(30 downto 0)));
                        if exp_r = -127 and inc = '1' and
                           mant(55 downto 32) = x"FFFFFF" then
                            tiny <= '0';
                        else
                            tiny <= '1';
                        end if;
                        mant <= shr_jam(mant, -126 - exp_r);
                    elsif exp_r > 127 then
                        ovf <= '1';
                    else
                        biased <= to_unsigned(exp_r + 127, 8);
                    end if;
                    state <= S_ROUND;

                when S_ROUND =>
                    g   := mant(31);
                    s   := or_red(mant(30 downto 0));
                    inc := round_up(rm_r, sign_r, mant(32), g, s);
                    pk  := '0' & biased & mant(54 downto 32);
                    if inc = '1' then
                        pk := pk + 1;
                    end if;
                    if ovf = '1' or pk(30 downto 23) = x"FF" then
                        case rm_r is
                            when "001"  => to_inf := false;
                            when "010"  => to_inf := sign_r = '1';
                            when "011"  => to_inf := sign_r = '0';
                            when others => to_inf := true;
                        end case;
                        if to_inf then
                            res <= sign_r & "1111111100000000000000000000000";
                        else
                            res <= sign_r & "1111111011111111111111111111111";
                        end if;
                        flg <= "00101";
                    else
                        res <= sign_r & std_logic_vector(pk(30 downto 0));
                        flg <= "000" & (tiny and (g or s)) & (g or s);
                    end if;
                    state <= S_DONE;

                when S_ISHIFT =>
                    mant  <= shr_jam(mant, 31 - expa);
                    state <= S_IROUND;

                when S_IROUND =>
                    g   := mant(23);
                    s   := or_red(mant(22 downto 0));
                    inc := round_up(rm_r, sign_r, mant(24), g, s);
                    mag := '0' & mant(55 downto 24);
                    if inc = '1' then
                        mag := mag + 1;
                    end if;
                    inv := false;
                    if op_r = "0101" then
                        if sign_r = '0' then
                            inv := mag(32) = '1' or mag(31) = '1';
                            res <= std_logic_vector(mag(31 downto 0));
                            if inv then res <= x"7FFFFFFF"; end if;
                        else
                            inv := mag(32) = '1' or
                                   (mag(31) = '1' and mag(30 downto 0) /= 0);
                            res <= std_logic_vector((not mag(31 downto 0)) + 1);
                            if inv then res <= x"80000000"; end if;
                        end if;
                    else
                        if sign_r = '0' then
                            inv := mag(32) = '1';
                            res <= std_logic_vector(mag(31 downto 0));
                            if inv then res <= x"FFFFFFFF"; end if;
                        else
                            inv := mag /= 0;
                            res <= x"00000000";
                        end if;
                    end if;
                    if inv then
                        flg <= "10000";
                    else
                        flg <= "0000" & (g or s);
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- CSR file and M-mode trap state
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        csr_addr    : in  std_logic_vector(11 downto 0);
        csr_op      : in  std_logic_vector(1 downto 0);
        csr_src     : in  std_logic_vector(31 downto 0);
        csr_write   : in  std_logic;
        csr_commit  : in  std_logic;
        csr_rdata   : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        trap        : in  std_logic;
        trap_pc     : in  std_logic_vector(31 downto 0);
        trap_cause  : in  std_logic_vector(31 downto 0);
        trap_tval   : in  std_logic_vector(31 downto 0);
        mret        : in  std_logic;
        retire      : in  std_logic;
        fp_flags    : in  std_logic_vector(4 downto 0);
        fp_dirty    : in  std_logic;
        frm_out     : out std_logic_vector(2 downto 0);
        fs_out      : out std_logic_vector(1 downto 0);
        trap_vector : out std_logic_vector(31 downto 0);
        mepc_out    : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    signal fflags   : std_logic_vector(4 downto 0) := (others => '0');
    signal frm      : std_logic_vector(2 downto 0) := (others => '0');
    signal fs       : std_logic_vector(1 downto 0) := "01";
    signal mie_bit  : std_logic := '0';
    signal mpie_bit : std_logic := '0';
    signal mtvec    : std_logic_vector(31 downto 0) := (others => '0');
    signal mscratch : std_logic_vector(31 downto 0) := (others => '0');
    signal mepc     : std_logic_vector(31 downto 0) := (others => '0');
    signal mcause   : std_logic_vector(31 downto 0) := (others => '0');
    signal mtval    : std_logic_vector(31 downto 0) := (others => '0');
    signal mcycle   : unsigned(63 downto 0) := (others => '0');
    signal minstret : unsigned(63 downto 0) := (others => '0');
    signal rd_val   : std_logic_vector(31 downto 0);
    signal wr_val   : std_logic_vector(31 downto 0);
begin
    frm_out     <= frm;
    fs_out      <= fs;
    trap_vector <= mtvec(31 downto 2) & "00";
    mepc_out    <= mepc;
    csr_rdata   <= rd_val;

    process(all)
        variable v      : std_logic_vector(31 downto 0);
        variable exists : std_logic;
        variable is_fp  : std_logic;
    begin
        v      := (others => '0');
        exists := '1';
        is_fp  := '0';
        case csr_addr is
            when x"001" =>
                v(4 downto 0) := fflags;
                is_fp := '1';
            when x"002" =>
                v(2 downto 0) := frm;
                is_fp := '1';
            when x"003" =>
                v(7 downto 0) := frm & fflags;
                is_fp := '1';
            when x"300" =>
                v(14 downto 13) := fs;
                v(12 downto 11) := "11";
                v(7) := mpie_bit;
                v(3) := mie_bit;
            when x"301" => v := x"40001126";          -- RV32 I M F C B
            when x"305" => v := mtvec;
            when x"340" => v := mscratch;
            when x"341" => v := mepc;
            when x"342" => v := mcause;
            when x"343" => v := mtval;
            when x"B00" | x"C00" => v := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => v := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => v := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => v := std_logic_vector(minstret(63 downto 32));
            -- mandatory M-mode registers hardwired to zero:
            -- mie, mstatush, mip, mvendorid, marchid, mimpid, mhartid, mconfigptr
            when x"304" | x"310" | x"344" => null;
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" => null;
            when others => exists := '0';
        end case;
        rd_val <= v;

        csr_illegal <= '0';
        if exists = '0' then
            csr_illegal <= '1';
        elsif is_fp = '1' and fs = "00" then
            csr_illegal <= '1';
        elsif csr_write = '1' and csr_addr(11 downto 10) = "11" then
            csr_illegal <= '1';
        end if;

        case csr_op is
            when "10"   => wr_val <= v or csr_src;
            when "11"   => wr_val <= v and (not csr_src);
            when others => wr_val <= csr_src;
        end case;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            fflags   <= (others => '0');
            frm      <= (others => '0');
            fs       <= "01";
            mie_bit  <= '0';
            mpie_bit <= '0';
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
            if fp_dirty = '1' and fs /= "00" then
                fs <= "11";
            end if;

            if csr_commit = '1' and csr_write = '1' then
                case csr_addr is
                    when x"001" =>
                        fflags <= wr_val(4 downto 0);
                        fs     <= "11";
                    when x"002" =>
                        frm <= wr_val(2 downto 0);
                        fs  <= "11";
                    when x"003" =>
                        fflags <= wr_val(4 downto 0);
                        frm    <= wr_val(7 downto 5);
                        fs     <= "11";
                    when x"300" =>
                        fs       <= wr_val(14 downto 13);
                        mpie_bit <= wr_val(7);
                        mie_bit  <= wr_val(3);
                    when x"305" => mtvec    <= wr_val(31 downto 2) & '0' & wr_val(0);
                    when x"340" => mscratch <= wr_val;
                    when x"341" => mepc     <= wr_val(31 downto 1) & '0';
                    when x"342" => mcause   <= wr_val;
                    when x"343" => mtval    <= wr_val;
                    when x"B00" => mcycle   <= mcycle(63 downto 32) & unsigned(wr_val);
                    when x"B80" => mcycle   <= unsigned(wr_val) & mcycle(31 downto 0);
                    when x"B02" => minstret <= minstret(63 downto 32) & unsigned(wr_val);
                    when x"B82" => minstret <= unsigned(wr_val) & minstret(31 downto 0);
                    when others => null;
                end case;
            end if;

            if trap = '1' then
                mepc     <= trap_pc(31 downto 1) & '0';
                mcause   <= trap_cause;
                mtval    <= trap_tval;
                mpie_bit <= mie_bit;
                mie_bit  <= '0';
            elsif mret = '1' then
                mie_bit  <= mpie_bit;
                mpie_bit <= '1';
            end if;
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Instruction decoder (ID stage), purely combinational
---------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr     : in  std_logic_vector(31 downto 0);
        imm       : out std_logic_vector(31 downto 0);
        res_sel   : out std_logic_vector(3 downto 0);
        reg_write : out std_logic;
        fp_write  : out std_logic;
        use_imm   : out std_logic;
        is_load   : out std_logic;
        is_store  : out std_logic;
        fp_store  : out std_logic;
        is_branch : out std_logic;
        is_jal    : out std_logic;
        is_jalr   : out std_logic;
        is_div    : out std_logic;
        is_fp     : out std_logic;
        is_fsimp  : out std_logic;
        is_farith : out std_logic;
        fp_op     : out std_logic_vector(3 downto 0);
        is_csr    : out std_logic;
        is_ecall  : out std_logic;
        is_ebreak : out std_logic;
        is_mret   : out std_logic;
        illegal   : out std_logic
    );
end decoder;

architecture rtl of decoder is
begin
    -- res_sel: 0 ALU, 1 imm, 2 pc+imm, 3 link, 4 address, 5 divider,
    --          6 CSR, 7 simple FP, 8 arithmetic FP
    process(all)
        variable f3    : std_logic_vector(2 downto 0);
        variable f7    : std_logic_vector(6 downto 0);
        variable r2    : std_logic_vector(4 downto 0);
        variable imm_i : std_logic_vector(31 downto 0);
        variable s12   : std_logic_vector(11 downto 0);
        variable b13   : std_logic_vector(12 downto 0);
        variable j21   : std_logic_vector(20 downto 0);
        variable ok    : boolean;
    begin
        f3    := instr(14 downto 12);
        f7    := instr(31 downto 25);
        r2    := instr(24 downto 20);
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        s12   := instr(31 downto 25) & instr(11 downto 7);
        b13   := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        j21   := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        ok    := false;

        imm       <= imm_i;
        res_sel   <= "0000";
        reg_write <= '0';
        fp_write  <= '0';
        use_imm   <= '0';
        is_load   <= '0';
        is_store  <= '0';
        fp_store  <= '0';
        is_branch <= '0';
        is_jal    <= '0';
        is_jalr   <= '0';
        is_div    <= '0';
        is_fp     <= '0';
        is_fsimp  <= '0';
        is_farith <= '0';
        fp_op     <= "0000";
        is_csr    <= '0';
        is_ecall  <= '0';
        is_ebreak <= '0';
        is_mret   <= '0';

        case instr(6 downto 0) is
            when "0110111" =>
                ok := true;
                imm       <= instr(31 downto 12) & x"000";
                res_sel   <= "0001";
                reg_write <= '1';
            when "0010111" =>
                ok := true;
                imm       <= instr(31 downto 12) & x"000";
                res_sel   <= "0010";
                reg_write <= '1';
            when "1101111" =>
                ok := true;
                imm       <= std_logic_vector(resize(signed(j21), 32));
                res_sel   <= "0011";
                reg_write <= '1';
                is_jal    <= '1';
            when "1100111" =>
                ok := f3 = "000";
                res_sel   <= "0011";
                reg_write <= '1';
                is_jalr   <= '1';
            when "1100011" =>
                ok := f3 /= "010" and f3 /= "011";
                imm       <= std_logic_vector(resize(signed(b13), 32));
                is_branch <= '1';
            when "0000011" =>
                ok := f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101";
                res_sel   <= "0100";
                reg_write <= '1';
                is_load   <= '1';
            when "0100011" =>
                ok := f3 = "000" or f3 = "001" or f3 = "010";
                imm      <= std_logic_vector(resize(signed(s12), 32));
                res_sel  <= "0100";
                is_store <= '1';
            when "0000111" =>
                ok := f3 = "010";
                res_sel  <= "0100";
                fp_write <= '1';
                is_load  <= '1';
                is_fp    <= '1';
            when "0100111" =>
                ok := f3 = "010";
                imm      <= std_logic_vector(resize(signed(s12), 32));
                res_sel  <= "0100";
                is_store <= '1';
                fp_store <= '1';
                is_fp    <= '1';
            when "0010011" =>
                use_imm   <= '1';
                reg_write <= '1';
                case f3 is
                    when "001" =>
                        case f7 is
                            when "0000000" | "0010100" | "0100100" | "0110100" => ok := true;
                            when "0110000" =>
                                ok := r2 = "00000" or r2 = "00001" or r2 = "00010" or
                                      r2 = "00100" or r2 = "00101";
                            when others => ok := false;
                        end case;
                    when "101" =>
                        case f7 is
                            when "0000000" | "0100000" | "0110000" | "0100100" => ok := true;
                            when "0010100" => ok := r2 = "00111";
                            when "0110100" => ok := r2 = "11000";
                            when others => ok := false;
                        end case;
                    when others => ok := true;
                end case;
            when "0110011" =>
                reg_write <= '1';
                case f7 is
                    when "0000000" => ok := true;
                    when "0100000" =>
                        ok := f3 = "000" or f3 = "100" or f3 = "101" or f3 = "110" or f3 = "111";
                    when "0000001" =>
                        ok := true;
                        if f3(2) = '1' then
                            is_div  <= '1';
                            res_sel <= "0101";
                        end if;
                    when "0010000" => ok := f3 = "010" or f3 = "100" or f3 = "110";
                    when "0000101" => ok := f3(2) = '1';
                    when "0000100" => ok := f3 = "100" and r2 = "00000";
                    when "0110000" | "0100100" => ok := f3 = "001" or f3 = "101";
                    when "0010100" | "0110100" => ok := f3 = "001";
                    when "0000111" => ok := f3 = "101" or f3 = "111";
                    when others => ok := false;
                end case;
            when "0001111" =>
                ok := f3 = "000";                     -- FENCE executes as NOP
            when "1110011" =>
                if f3 = "000" then
                    if instr = x"00000073" then
                        ok := true;
                        is_ecall <= '1';
                    elsif instr = x"00100073" then
                        ok := true;
                        is_ebreak <= '1';
                    elsif instr = x"30200073" then
                        ok := true;
                        is_mret <= '1';
                    end if;
                elsif f3 /= "100" then
                    ok := true;
                    is_csr    <= '1';
                    reg_write <= '1';
                    res_sel   <= "0110";
                end if;
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                ok := instr(26 downto 25) = "00";
                is_fp     <= '1';
                is_farith <= '1';
                fp_write  <= '1';
                res_sel   <= "1000";
                case instr(3 downto 2) is
                    when "00"   => fp_op <= "1001";
                    when "01"   => fp_op <= "1010";
                    when "10"   => fp_op <= "1011";
                    when others => fp_op <= "1100";
                end case;
            when "1010011" =>
                is_fp <= '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        ok := true;
                        is_farith <= '1';
                        fp_write  <= '1';
                        res_sel   <= "1000";
                        fp_op     <= "00" & f7(3 downto 2);
                    when "0101100" =>
                        ok := r2 = "00000";
                        is_farith <= '1';
                        fp_write  <= '1';
                        res_sel   <= "1000";
                        fp_op     <= "0100";
                    when "1100000" =>
                        ok := r2 = "00000" or r2 = "00001";
                        is_farith <= '1';
                        reg_write <= '1';
                        res_sel   <= "1000";
                        if r2(0) = '0' then fp_op <= "0101"; else fp_op <= "0110"; end if;
                    when "1101000" =>
                        ok := r2 = "00000" or r2 = "00001";
                        is_farith <= '1';
                        fp_write  <= '1';
                        res_sel   <= "1000";
                        if r2(0) = '0' then fp_op <= "0111"; else fp_op <= "1000"; end if;
                    when "0010000" =>
                        ok := f3 = "000" or f3 = "001" or f3 = "010";
                        is_fsimp <= '1';
                        fp_write <= '1';
                        res_sel  <= "0111";
                    when "0010100" =>
                        ok := f3 = "000" or f3 = "001";
                        is_fsimp <= '1';
                        fp_write <= '1';
                        res_sel  <= "0111";
                    when "1010000" =>
                        ok := f3 = "000" or f3 = "001" or f3 = "010";
                        is_fsimp  <= '1';
                        reg_write <= '1';
                        res_sel   <= "0111";
                    when "1110000" =>
                        ok := r2 = "00000" and (f3 = "000" or f3 = "001");
                        is_fsimp  <= '1';
                        reg_write <= '1';
                        res_sel   <= "0111";
                    when "1111000" =>
                        ok := r2 = "00000" and f3 = "000";
                        is_fsimp <= '1';
                        fp_write <= '1';
                        res_sel  <= "0111";
                    when others => ok := false;
                end case;
            when others => ok := false;
        end case;

        if ok then
            illegal <= '0';
        else
            illegal   <= '1';
            reg_write <= '0';
            fp_write  <= '0';
            is_load   <= '0';
            is_store  <= '0';
            fp_store  <= '0';
            is_branch <= '0';
            is_jal    <= '0';
            is_jalr   <= '0';
            is_div    <= '0';
            is_fp     <= '0';
            is_fsimp  <= '0';
            is_farith <= '0';
            is_csr    <= '0';
        end if;
    end process;
end rtl;

---------------------------------------------------------------------------
-- Top level: pipeline registers, hazards, forwarding, commit logic
---------------------------------------------------------------------------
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
    type if_id_t is record
        valid : std_logic;
        pc    : std_logic_vector(31 downto 0);
        link  : std_logic_vector(31 downto 0);
        instr : std_logic_vector(31 downto 0);
        raw   : std_logic_vector(31 downto 0);
    end record;

    constant IF_ID_NOP : if_id_t := (
        valid => '0',
        pc    => (others => '0'),
        link  => (others => '0'),
        instr => x"00000013",
        raw   => x"00000013");

    type id_ex_t is record
        valid     : std_logic;
        pc        : std_logic_vector(31 downto 0);
        link      : std_logic_vector(31 downto 0);
        instr     : std_logic_vector(31 downto 0);
        raw       : std_logic_vector(31 downto 0);
        imm       : std_logic_vector(31 downto 0);
        a         : std_logic_vector(31 downto 0);
        b         : std_logic_vector(31 downto 0);
        fa        : std_logic_vector(31 downto 0);
        fb        : std_logic_vector(31 downto 0);
        fc        : std_logic_vector(31 downto 0);
        res_sel   : std_logic_vector(3 downto 0);
        reg_write : std_logic;
        fp_write  : std_logic;
        use_imm   : std_logic;
        is_load   : std_logic;
        is_store  : std_logic;
        fp_store  : std_logic;
        is_branch : std_logic;
        is_jal    : std_logic;
        is_jalr   : std_logic;
        is_div    : std_logic;
        is_fp     : std_logic;
        is_fsimp  : std_logic;
        is_farith : std_logic;
        fp_op     : std_logic_vector(3 downto 0);
        is_csr    : std_logic;
        is_ecall  : std_logic;
        is_ebreak : std_logic;
        is_mret   : std_logic;
        illegal   : std_logic;
    end record;

    constant ID_EX_NOP : id_ex_t := (
        valid     => '0',
        pc        => (others => '0'),
        link      => (others => '0'),
        instr     => x"00000013",
        raw       => x"00000013",
        imm       => (others => '0'),
        a         => (others => '0'),
        b         => (others => '0'),
        fa        => (others => '0'),
        fb        => (others => '0'),
        fc        => (others => '0'),
        res_sel   => (others => '0'),
        reg_write => '0',
        fp_write  => '0',
        use_imm   => '0',
        is_load   => '0',
        is_store  => '0',
        fp_store  => '0',
        is_branch => '0',
        is_jal    => '0',
        is_jalr   => '0',
        is_div    => '0',
        is_fp     => '0',
        is_fsimp  => '0',
        is_farith => '0',
        fp_op     => (others => '0'),
        is_csr    => '0',
        is_ecall  => '0',
        is_ebreak => '0',
        is_mret   => '0',
        illegal   => '0');

    type ex_mem_t is record
        reg_write  : std_logic;
        fp_write   : std_logic;
        is_load    : std_logic;
        is_store   : std_logic;
        funct3     : std_logic_vector(2 downto 0);
        rd         : std_logic_vector(4 downto 0);
        result     : std_logic_vector(31 downto 0);
        store_data : std_logic_vector(31 downto 0);
    end record;

    constant EX_MEM_NOP : ex_mem_t := (
        reg_write  => '0',
        fp_write   => '0',
        is_load    => '0',
        is_store   => '0',
        funct3     => "010",
        rd         => (others => '0'),
        result     => (others => '0'),
        store_data => (others => '0'));

    type mem_wb_t is record
        reg_write : std_logic;
        fp_write  : std_logic;
        rd        : std_logic_vector(4 downto 0);
        data      : std_logic_vector(31 downto 0);
    end record;

    constant MEM_WB_NOP : mem_wb_t := (
        reg_write => '0',
        fp_write  => '0',
        rd        => (others => '0'),
        data      => (others => '0'));

    signal pc     : std_logic_vector(31 downto 0) := (others => '0');
    signal if_id  : if_id_t  := IF_ID_NOP;
    signal id_ex  : id_ex_t  := ID_EX_NOP;
    signal ex_mem : ex_mem_t := EX_MEM_NOP;
    signal mem_wb : mem_wb_t := MEM_WB_NOP;

    -- IF
    signal if_instr   : std_logic_vector(31 downto 0);
    signal if_is_c    : std_logic;
    signal if_next_pc : std_logic_vector(31 downto 0);
    signal if_raw     : std_logic_vector(31 downto 0);

    -- ID
    signal id_next   : id_ex_t;
    signal d_imm     : std_logic_vector(31 downto 0);
    signal d_res_sel : std_logic_vector(3 downto 0);
    signal d_fp_op   : std_logic_vector(3 downto 0);
    signal d_reg_write, d_fp_write, d_use_imm           : std_logic;
    signal d_is_load, d_is_store, d_fp_store            : std_logic;
    signal d_is_branch, d_is_jal, d_is_jalr, d_is_div   : std_logic;
    signal d_is_fp, d_is_fsimp, d_is_farith, d_is_csr   : std_logic;
    signal d_is_ecall, d_is_ebreak, d_is_mret, d_illegal : std_logic;
    signal rf_a, rf_b          : std_logic_vector(31 downto 0);
    signal ff_a, ff_b, ff_c    : std_logic_vector(31 downto 0);
    signal load_use            : std_logic;

    -- EX
    signal ex_rs1, ex_rs2, ex_rs3, ex_rd : std_logic_vector(4 downto 0);
    signal ex_f3        : std_logic_vector(2 downto 0);
    signal op_a, op_b   : std_logic_vector(31 downto 0);
    signal fop_a        : std_logic_vector(31 downto 0);
    signal fop_b        : std_logic_vector(31 downto 0);
    signal fop_c        : std_logic_vector(31 downto 0);
    signal alu_b        : std_logic_vector(31 downto 0);
    signal alu_res      : std_logic_vector(31 downto 0);
    signal ex_addr      : std_logic_vector(31 downto 0);
    signal pc_imm       : std_logic_vector(31 downto 0);
    signal ex_result    : std_logic_vector(31 downto 0);
    signal div_start    : std_logic;
    signal div_busy     : std_logic;
    signal div_done     : std_logic;
    signal div_res      : std_logic_vector(31 downto 0);
    signal fs_res       : std_logic_vector(31 downto 0);
    signal fs_flags     : std_logic_vector(4 downto 0);
    signal fpa_start    : std_logic;
    signal fpa_busy     : std_logic;
    signal fpa_done     : std_logic;
    signal fpa_res      : std_logic_vector(31 downto 0);
    signal fpa_flags    : std_logic_vector(4 downto 0);
    signal eff_rm       : std_logic_vector(2 downto 0);
    signal ex_illegal   : std_logic;
    signal ex_trap      : std_logic;
    signal ex_cause     : std_logic_vector(31 downto 0);
    signal ex_tval      : std_logic_vector(31 downto 0);
    signal ex_stall     : std_logic;
    signal ex_commit    : std_logic;
    signal ex_mret      : std_logic;
    signal br_taken     : std_logic;
    signal redirect     : std_logic;
    signal redirect_pc  : std_logic_vector(31 downto 0);
    signal csr_src      : std_logic_vector(31 downto 0);
    signal csr_we       : std_logic;
    signal csr_commit   : std_logic;
    signal csr_rdata    : std_logic_vector(31 downto 0);
    signal csr_illegal  : std_logic;
    signal csr_frm      : std_logic_vector(2 downto 0);
    signal csr_fs       : std_logic_vector(1 downto 0);
    signal csr_tvec     : std_logic_vector(31 downto 0);
    signal csr_mepc     : std_logic_vector(31 downto 0);
    signal acc_flags    : std_logic_vector(4 downto 0);
    signal fp_dirty     : std_logic;

    -- MEM
    signal mem_data     : std_logic_vector(31 downto 0);
begin
    ------------------------------------------------------------------ IF
    instr_addr <= pc;

    u_decomp : entity work.decompressor
        port map(
            instr_in      => instr_data,
            instr_out     => if_instr,
            is_compressed => if_is_c);

    if_next_pc <= std_logic_vector(unsigned(pc) + 2) when if_is_c = '1'
                  else std_logic_vector(unsigned(pc) + 4);
    if_raw     <= x"0000" & instr_data(15 downto 0) when if_is_c = '1'
                  else instr_data;

    ------------------------------------------------------------------ ID
    u_dec : entity work.decoder
        port map(
            instr     => if_id.instr,
            imm       => d_imm,
            res_sel   => d_res_sel,
            reg_write => d_reg_write,
            fp_write  => d_fp_write,
            use_imm   => d_use_imm,
            is_load   => d_is_load,
            is_store  => d_is_store,
            fp_store  => d_fp_store,
            is_branch => d_is_branch,
            is_jal    => d_is_jal,
            is_jalr   => d_is_jalr,
            is_div    => d_is_div,
            is_fp     => d_is_fp,
            is_fsimp  => d_is_fsimp,
            is_farith => d_is_farith,
            fp_op     => d_fp_op,
            is_csr    => d_is_csr,
            is_ecall  => d_is_ecall,
            is_ebreak => d_is_ebreak,
            is_mret   => d_is_mret,
            illegal   => d_illegal);

    u_rf : entity work.int_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => mem_wb.reg_write,
            waddr  => mem_wb.rd,
            wdata  => mem_wb.data,
            raddr1 => if_id.instr(19 downto 15),
            raddr2 => if_id.instr(24 downto 20),
            rdata1 => rf_a,
            rdata2 => rf_b);

    u_frf : entity work.fp_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => mem_wb.fp_write,
            waddr  => mem_wb.rd,
            wdata  => mem_wb.data,
            raddr1 => if_id.instr(19 downto 15),
            raddr2 => if_id.instr(24 downto 20),
            raddr3 => if_id.instr(31 downto 27),
            rdata1 => ff_a,
            rdata2 => ff_b,
            rdata3 => ff_c);

    process(all)
        variable n : id_ex_t;
    begin
        n := ID_EX_NOP;
        if if_id.valid = '1' then
            n.valid     := '1';
            n.pc        := if_id.pc;
            n.link      := if_id.link;
            n.instr     := if_id.instr;
            n.raw       := if_id.raw;
            n.imm       := d_imm;
            n.a         := rf_a;
            n.b         := rf_b;
            n.fa        := ff_a;
            n.fb        := ff_b;
            n.fc        := ff_c;
            n.res_sel   := d_res_sel;
            n.reg_write := d_reg_write;
            n.fp_write  := d_fp_write;
            n.use_imm   := d_use_imm;
            n.is_load   := d_is_load;
            n.is_store  := d_is_store;
            n.fp_store  := d_fp_store;
            n.is_branch := d_is_branch;
            n.is_jal    := d_is_jal;
            n.is_jalr   := d_is_jalr;
            n.is_div    := d_is_div;
            n.is_fp     := d_is_fp;
            n.is_fsimp  := d_is_fsimp;
            n.is_farith := d_is_farith;
            n.fp_op     := d_fp_op;
            n.is_csr    := d_is_csr;
            n.is_ecall  := d_is_ecall;
            n.is_ebreak := d_is_ebreak;
            n.is_mret   := d_is_mret;
            n.illegal   := d_illegal;
        end if;
        id_next <= n;
    end process;

    -- Load-use hazard (conservative on register fields that may be unused)
    process(all)
    begin
        load_use <= '0';
        if id_ex.valid = '1' and id_ex.is_load = '1' and if_id.valid = '1' then
            if id_ex.fp_write = '1' then
                if ex_rd = if_id.instr(19 downto 15) or
                   ex_rd = if_id.instr(24 downto 20) or
                   ex_rd = if_id.instr(31 downto 27) then
                    load_use <= '1';
                end if;
            elsif ex_rd /= "00000" then
                if ex_rd = if_id.instr(19 downto 15) or
                   ex_rd = if_id.instr(24 downto 20) then
                    load_use <= '1';
                end if;
            end if;
        end if;
    end process;

    ------------------------------------------------------------------ EX
    ex_rd  <= id_ex.instr(11 downto 7);
    ex_f3  <= id_ex.instr(14 downto 12);
    ex_rs1 <= id_ex.instr(19 downto 15);
    ex_rs2 <= id_ex.instr(24 downto 20);
    ex_rs3 <= id_ex.instr(31 downto 27);

    -- Forwarding network
    process(all)
    begin
        op_a  <= id_ex.a;
        op_b  <= id_ex.b;
        fop_a <= id_ex.fa;
        fop_b <= id_ex.fb;
        fop_c <= id_ex.fc;

        if ex_rs1 /= "00000" then
            if ex_mem.reg_write = '1' and ex_mem.rd = ex_rs1 then
                op_a <= ex_mem.result;
            elsif mem_wb.reg_write = '1' and mem_wb.rd = ex_rs1 then
                op_a <= mem_wb.data;
            end if;
        end if;
        if ex_rs2 /= "00000" then
            if ex_mem.reg_write = '1' and ex_mem.rd = ex_rs2 then
                op_b <= ex_mem.result;
            elsif mem_wb.reg_write = '1' and mem_wb.rd = ex_rs2 then
                op_b <= mem_wb.data;
            end if;
        end if;

        if ex_mem.fp_write = '1' and ex_mem.rd = ex_rs1 then
            fop_a <= ex_mem.result;
        elsif mem_wb.fp_write = '1' and mem_wb.rd = ex_rs1 then
            fop_a <= mem_wb.data;
        end if;
        if ex_mem.fp_write = '1' and ex_mem.rd = ex_rs2 then
            fop_b <= ex_mem.result;
        elsif mem_wb.fp_write = '1' and mem_wb.rd = ex_rs2 then
            fop_b <= mem_wb.data;
        end if;
        if ex_mem.fp_write = '1' and ex_mem.rd = ex_rs3 then
            fop_c <= ex_mem.result;
        elsif mem_wb.fp_write = '1' and mem_wb.rd = ex_rs3 then
            fop_c <= mem_wb.data;
        end if;
    end process;

    alu_b   <= id_ex.imm when id_ex.use_imm = '1' else op_b;
    ex_addr <= std_logic_vector(unsigned(op_a) + unsigned(id_ex.imm));
    pc_imm  <= std_logic_vector(unsigned(id_ex.pc) + unsigned(id_ex.imm));

    u_alu : entity work.int_alu
        port map(
            a       => op_a,
            b       => alu_b,
            is_imm  => id_ex.use_imm,
            funct3  => ex_f3,
            funct7  => id_ex.instr(31 downto 25),
            rs2_fld => ex_rs2,
            result  => alu_res);

    div_start <= id_ex.valid and id_ex.is_div;

    u_div : entity work.int_div
        port map(
            clk    => clk,
            rst    => rst,
            start  => div_start,
            funct3 => ex_f3,
            a      => op_a,
            b      => op_b,
            busy   => div_busy,
            done   => div_done,
            result => div_res);

    u_fsimple : entity work.fpu_simple
        port map(
            funct5 => id_ex.instr(31 downto 27),
            funct3 => ex_f3,
            fa     => fop_a,
            fb     => fop_b,
            xa     => op_a,
            result => fs_res,
            flags  => fs_flags);

    eff_rm    <= csr_frm when ex_f3 = "111" else ex_f3;
    fpa_start <= id_ex.valid and id_ex.is_farith and not ex_illegal;

    u_farith : entity work.fpu_arith
        port map(
            clk    => clk,
            rst    => rst,
            start  => fpa_start,
            op     => id_ex.fp_op,
            rm     => eff_rm,
            fa     => fop_a,
            fb     => fop_b,
            fc     => fop_c,
            xa     => op_a,
            busy   => fpa_busy,
            done   => fpa_done,
            result => fpa_res,
            flags  => fpa_flags);

    csr_src <= std_logic_vector(resize(unsigned(ex_rs1), 32)) when ex_f3(2) = '1'
               else op_a;
    csr_we  <= '1' when id_ex.is_csr = '1' and
                        (ex_f3(1 downto 0) = "01" or ex_rs1 /= "00000")
               else '0';

    u_csr : entity work.csr_unit
        port map(
            clk         => clk,
            rst         => rst,
            csr_addr    => id_ex.instr(31 downto 20),
            csr_op      => ex_f3(1 downto 0),
            csr_src     => csr_src,
            csr_write   => csr_we,
            csr_commit  => csr_commit,
            csr_rdata   => csr_rdata,
            csr_illegal => csr_illegal,
            trap        => ex_trap,
            trap_pc     => id_ex.pc,
            trap_cause  => ex_cause,
            trap_tval   => ex_tval,
            mret        => ex_mret,
            retire      => ex_commit,
            fp_flags    => acc_flags,
            fp_dirty    => fp_dirty,
            frm_out     => csr_frm,
            fs_out      => csr_fs,
            trap_vector => csr_tvec,
            mepc_out    => csr_mepc);

    -- Illegal instruction conditions that depend on architectural state
    process(all)
    begin
        ex_illegal <= '0';
        if id_ex.valid = '1' then
            if id_ex.illegal = '1' then
                ex_illegal <= '1';
            elsif id_ex.is_fp = '1' and csr_fs = "00" then
                ex_illegal <= '1';
            elsif id_ex.is_farith = '1' and
                  (eff_rm = "101" or eff_rm = "110" or eff_rm = "111") then
                ex_illegal <= '1';
            elsif id_ex.is_csr = '1' and csr_illegal = '1' then
                ex_illegal <= '1';
            end if;
        end if;
    end process;

    -- Trap detection
    process(all)
        variable misaligned : boolean;
    begin
        misaligned := (ex_f3(1 downto 0) = "01" and ex_addr(0) = '1') or
                      (ex_f3(1 downto 0) = "10" and ex_addr(1 downto 0) /= "00");
        ex_trap  <= '0';
        ex_cause <= (others => '0');
        ex_tval  <= (others => '0');
        if id_ex.valid = '1' then
            if ex_illegal = '1' then
                ex_trap  <= '1';
                ex_cause <= x"00000002";
                ex_tval  <= id_ex.raw;
            elsif id_ex.is_ecall = '1' then
                ex_trap  <= '1';
                ex_cause <= x"0000000B";
            elsif id_ex.is_ebreak = '1' then
                ex_trap  <= '1';
                ex_cause <= x"00000003";
                ex_tval  <= id_ex.pc;
            elsif id_ex.is_load = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= x"00000004";
                ex_tval  <= ex_addr;
            elsif id_ex.is_store = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= x"00000006";
                ex_tval  <= ex_addr;
            end if;
        end if;
    end process;

    ex_stall   <= (div_start and not div_done) or (fpa_start and not fpa_done);
    ex_commit  <= id_ex.valid and (not ex_stall) and (not ex_trap);
    ex_mret    <= ex_commit and id_ex.is_mret;
    csr_commit <= ex_commit and id_ex.is_csr;

    -- Accrued exception flags and FS dirty tracking
    process(all)
        variable f : std_logic_vector(4 downto 0);
    begin
        f := "00000";
        if ex_commit = '1' then
            if id_ex.is_farith = '1' then
                f := fpa_flags;
            elsif id_ex.is_fsimp = '1' then
                f := fs_flags;
            end if;
        end if;
        acc_flags <= f;
        fp_dirty  <= '0';
        if ex_commit = '1' and (id_ex.fp_write = '1' or f /= "00000") then
            fp_dirty <= '1';
        end if;
    end process;

    -- Branch decision
    process(all)
        variable eq, lt, ltu : boolean;
        variable t           : boolean;
    begin
        eq  := op_a = op_b;
        lt  := signed(op_a) < signed(op_b);
        ltu := unsigned(op_a) < unsigned(op_b);
        case ex_f3 is
            when "000"  => t := eq;
            when "001"  => t := not eq;
            when "100"  => t := lt;
            when "101"  => t := not lt;
            when "110"  => t := ltu;
            when "111"  => t := not ltu;
            when others => t := false;
        end case;
        if t and id_ex.is_branch = '1' then
            br_taken <= '1';
        else
            br_taken <= '0';
        end if;
    end process;

    -- PC redirection: trap > mret > jumps > taken branch
    process(all)
    begin
        redirect    <= '0';
        redirect_pc <= pc_imm;
        if id_ex.valid = '1' then
            if ex_trap = '1' then
                redirect    <= '1';
                redirect_pc <= csr_tvec;
            elsif id_ex.is_mret = '1' then
                redirect    <= '1';
                redirect_pc <= csr_mepc;
            elsif id_ex.is_jalr = '1' then
                redirect    <= '1';
                redirect_pc <= ex_addr(31 downto 1) & '0';
            elsif id_ex.is_jal = '1' or br_taken = '1' then
                redirect <= '1';
            end if;
        end if;
    end process;

    -- Result selection
    process(all)
    begin
        case id_ex.res_sel is
            when "0001" => ex_result <= id_ex.imm;
            when "0010" => ex_result <= pc_imm;
            when "0011" => ex_result <= id_ex.link;
            when "0100" => ex_result <= ex_addr;
            when "0101" => ex_result <= div_res;
            when "0110" => ex_result <= csr_rdata;
            when "0111" => ex_result <= fs_res;
            when "1000" => ex_result <= fpa_res;
            when others => ex_result <= alu_res;
        end case;
    end process;

    ------------------------------------------------------------------ MEM
    data_addr       <= ex_mem.result;
    data_write      <= ex_mem.is_store and not rst;
    data_width      <= ex_mem.funct3(1 downto 0);
    data_write_data <= ex_mem.store_data;

    process(all)
        variable b : std_logic_vector(7 downto 0);
        variable h : std_logic_vector(15 downto 0);
    begin
        case ex_mem.result(1 downto 0) is
            when "00"   => b := data_read_data(7 downto 0);
            when "01"   => b := data_read_data(15 downto 8);
            when "10"   => b := data_read_data(23 downto 16);
            when others => b := data_read_data(31 downto 24);
        end case;
        if ex_mem.result(1) = '0' then
            h := data_read_data(15 downto 0);
        else
            h := data_read_data(31 downto 16);
        end if;
        if ex_mem.is_load = '1' then
            case ex_mem.funct3 is
                when "000"  => mem_data <= std_logic_vector(resize(signed(b), 32));
                when "001"  => mem_data <= std_logic_vector(resize(signed(h), 32));
                when "100"  => mem_data <= std_logic_vector(resize(unsigned(b), 32));
                when "101"  => mem_data <= std_logic_vector(resize(unsigned(h), 32));
                when others => mem_data <= data_read_data;
            end case;
        else
            mem_data <= ex_mem.result;
        end if;
    end process;

    ------------------------------------------------------------------ pipeline registers
    process(clk, rst)
    begin
        if rst = '1' then
            pc     <= (others => '0');
            if_id  <= IF_ID_NOP;
            id_ex  <= ID_EX_NOP;
            ex_mem <= EX_MEM_NOP;
            mem_wb <= MEM_WB_NOP;
        elsif rising_edge(clk) then
            -- PC and IF/ID
            if redirect = '1' then
                pc    <= redirect_pc;
                if_id <= IF_ID_NOP;
            elsif ex_stall = '0' and load_use = '0' then
                pc          <= if_next_pc;
                if_id.valid <= '1';
                if_id.pc    <= pc;
                if_id.link  <= if_next_pc;
                if_id.instr <= if_instr;
                if_id.raw   <= if_raw;
            end if;

            -- ID/EX
            if ex_stall = '1' then
                -- keep forwarded operands while their producers drain
                id_ex.a  <= op_a;
                id_ex.b  <= op_b;
                id_ex.fa <= fop_a;
                id_ex.fb <= fop_b;
                id_ex.fc <= fop_c;
            elsif redirect = '1' or load_use = '1' then
                id_ex <= ID_EX_NOP;
            else
                id_ex <= id_next;
            end if;

            -- EX/MEM
            if ex_commit = '1' then
                ex_mem.reg_write <= id_ex.reg_write;
                ex_mem.fp_write  <= id_ex.fp_write;
                ex_mem.is_load   <= id_ex.is_load;
                ex_mem.is_store  <= id_ex.is_store;
                ex_mem.rd        <= ex_rd;
                ex_mem.result    <= ex_result;
                if id_ex.is_load = '1' or id_ex.is_store = '1' then
                    ex_mem.funct3 <= ex_f3;
                else
                    ex_mem.funct3 <= "010";
                end if;
                if id_ex.fp_store = '1' then
                    ex_mem.store_data <= fop_b;
                else
                    ex_mem.store_data <= op_b;
                end if;
            else
                ex_mem <= EX_MEM_NOP;
            end if;

            -- MEM/WB
            mem_wb.reg_write <= ex_mem.reg_write;
            mem_wb.fp_write  <= ex_mem.fp_write;
            mem_wb.rd        <= ex_mem.rd;
            mem_wb.data      <= mem_data;
        end if;
    end process;
end rtl;
