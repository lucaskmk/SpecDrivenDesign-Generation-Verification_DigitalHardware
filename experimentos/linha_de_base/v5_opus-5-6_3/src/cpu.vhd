-- RV32IMFCB_Zicond_Zicsr five-stage pipelined CPU (IF / ID / EX / MEM / WB).
-- EX is the single commit point: traps, CSR writes, fflags, mstatus.FS and
-- minstret are all resolved there in program order, so CSR / FP hazards
-- cannot be observed by software.

------------------------------------------------------------------------------
-- Compressed instruction expander (Zca + Zcf). Illegal encodings expand to 0.
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_expander is
    port(
        c     : in  std_logic_vector(15 downto 0);
        instr : out std_logic_vector(31 downto 0)
    );
end rvc_expander;

architecture rtl of rvc_expander is
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_FLOAD  : std_logic_vector(6 downto 0) := "0000111";
    constant OP_IMM    : std_logic_vector(6 downto 0) := "0010011";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_FSTORE : std_logic_vector(6 downto 0) := "0100111";
    constant OP_REG    : std_logic_vector(6 downto 0) := "0110011";
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant X0        : std_logic_vector(4 downto 0) := "00000";
    constant X1        : std_logic_vector(4 downto 0) := "00001";
    constant X2        : std_logic_vector(4 downto 0) := "00010";

    function enc_i(imm : std_logic_vector(11 downto 0);
                   rs1 : std_logic_vector(4 downto 0);
                   f3  : std_logic_vector(2 downto 0);
                   rd  : std_logic_vector(4 downto 0);
                   op  : std_logic_vector(6 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm & rs1 & f3 & rd & op;
        return r;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0);
                   rs2 : std_logic_vector(4 downto 0);
                   rs1 : std_logic_vector(4 downto 0);
                   f3  : std_logic_vector(2 downto 0);
                   op  : std_logic_vector(6 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := imm(11 downto 5) & rs2 & rs1 & f3 & imm(4 downto 0) & op;
        return r;
    end function;

    function enc_r(f7  : std_logic_vector(6 downto 0);
                   rs2 : std_logic_vector(4 downto 0);
                   rs1 : std_logic_vector(4 downto 0);
                   f3  : std_logic_vector(2 downto 0);
                   rd  : std_logic_vector(4 downto 0)) return std_logic_vector is
        variable r : std_logic_vector(31 downto 0);
    begin
        r := f7 & rs2 & rs1 & f3 & rd & OP_REG;
        return r;
    end function;
begin
    process(all)
        variable r      : std_logic_vector(31 downto 0);
        variable rd     : std_logic_vector(4 downto 0);
        variable rs2    : std_logic_vector(4 downto 0);
        variable rdp    : std_logic_vector(4 downto 0);
        variable rs2p   : std_logic_vector(4 downto 0);
        variable raw6   : std_logic_vector(5 downto 0);
        variable imm6   : std_logic_vector(11 downto 0);
        variable imm_lw : std_logic_vector(11 downto 0);
        variable imm_ls : std_logic_vector(11 downto 0);
        variable imm_ss : std_logic_vector(11 downto 0);
        variable imm_4  : std_logic_vector(11 downto 0);
        variable raw10  : std_logic_vector(9 downto 0);
        variable imm_16 : std_logic_vector(11 downto 0);
        variable imm_u  : std_logic_vector(19 downto 0);
        variable raw12  : std_logic_vector(11 downto 0);
        variable imm_j  : std_logic_vector(20 downto 0);
        variable raw9   : std_logic_vector(8 downto 0);
        variable imm_b  : std_logic_vector(12 downto 0);
        variable jlink  : std_logic_vector(4 downto 0);
    begin
        r      := (others => '0');
        rd     := c(11 downto 7);
        rs2    := c(6 downto 2);
        rdp    := "01" & c(9 downto 7);
        rs2p   := "01" & c(4 downto 2);
        raw6   := c(12) & c(6 downto 2);
        imm6   := std_logic_vector(resize(signed(raw6), 12));
        imm_u  := std_logic_vector(resize(signed(raw6), 20));
        imm_lw := "00000" & c(5) & c(12 downto 10) & c(6) & "00";
        imm_ls := "0000" & c(3 downto 2) & c(12) & c(6 downto 4) & "00";
        imm_ss := "0000" & c(8 downto 7) & c(12 downto 9) & "00";
        imm_4  := "00" & c(10 downto 7) & c(12 downto 11) & c(5) & c(6) & "00";
        raw10  := c(12) & c(4 downto 3) & c(5) & c(2) & c(6) & "0000";
        imm_16 := std_logic_vector(resize(signed(raw10), 12));
        raw12  := c(12) & c(8) & c(10 downto 9) & c(6) & c(7) & c(2) & c(11)
                  & c(5 downto 3) & '0';
        imm_j  := std_logic_vector(resize(signed(raw12), 21));
        raw9   := c(12) & c(6 downto 5) & c(2) & c(11 downto 10) & c(4 downto 3) & '0';
        imm_b  := std_logic_vector(resize(signed(raw9), 13));
        jlink  := X0;

        case c(1 downto 0) is
            when "00" =>
                case c(15 downto 13) is
                    when "000" =>
                        if c(12 downto 5) /= "00000000" then
                            r := enc_i(imm_4, X2, "000", rs2p, OP_IMM);
                        end if;
                    when "010" => r := enc_i(imm_lw, rdp, "010", rs2p, OP_LOAD);
                    when "011" => r := enc_i(imm_lw, rdp, "010", rs2p, OP_FLOAD);
                    when "110" => r := enc_s(imm_lw, rs2p, rdp, "010", OP_STORE);
                    when "111" => r := enc_s(imm_lw, rs2p, rdp, "010", OP_FSTORE);
                    when others => null;
                end case;

            when "01" =>
                case c(15 downto 13) is
                    when "000" => r := enc_i(imm6, rd, "000", rd, OP_IMM);
                    when "001" | "101" =>
                        if c(15) = '0' then
                            jlink := X1;
                        end if;
                        r := imm_j(20) & imm_j(10 downto 1) & imm_j(11)
                             & imm_j(19 downto 12) & jlink & OP_JAL;
                    when "010" => r := enc_i(imm6, X0, "000", rd, OP_IMM);
                    when "011" =>
                        if raw6 /= "000000" then
                            if rd = X2 then
                                r := enc_i(imm_16, X2, "000", X2, OP_IMM);
                            else
                                r := imm_u & rd & OP_LUI;
                            end if;
                        end if;
                    when "100" =>
                        case c(11 downto 10) is
                            when "00" =>
                                if c(12) = '0' then
                                    r := enc_i("0000000" & rs2, rdp, "101", rdp, OP_IMM);
                                end if;
                            when "01" =>
                                if c(12) = '0' then
                                    r := enc_i("0100000" & rs2, rdp, "101", rdp, OP_IMM);
                                end if;
                            when "10" => r := enc_i(imm6, rdp, "111", rdp, OP_IMM);
                            when others =>
                                if c(12) = '0' then
                                    case c(6 downto 5) is
                                        when "00" =>
                                            r := enc_r("0100000", rs2p, rdp, "000", rdp);
                                        when "01" =>
                                            r := enc_r("0000000", rs2p, rdp, "100", rdp);
                                        when "10" =>
                                            r := enc_r("0000000", rs2p, rdp, "110", rdp);
                                        when others =>
                                            r := enc_r("0000000", rs2p, rdp, "111", rdp);
                                    end case;
                                end if;
                        end case;
                    when others =>
                        -- C.BEQZ (110) / C.BNEZ (111)
                        r := imm_b(12) & imm_b(10 downto 5) & X0 & rdp & "00" & c(13)
                             & imm_b(4 downto 1) & imm_b(11) & OP_BRANCH;
                end case;

            when "10" =>
                case c(15 downto 13) is
                    when "000" =>
                        if c(12) = '0' then
                            r := enc_i("0000000" & rs2, rd, "001", rd, OP_IMM);
                        end if;
                    when "010" =>
                        if rd /= X0 then
                            r := enc_i(imm_ls, X2, "010", rd, OP_LOAD);
                        end if;
                    when "011" => r := enc_i(imm_ls, X2, "010", rd, OP_FLOAD);
                    when "100" =>
                        if c(12) = '0' then
                            if rs2 = X0 then
                                if rd /= X0 then
                                    r := enc_i(x"000", rd, "000", X0, OP_JALR);
                                end if;
                            else
                                r := enc_r("0000000", rs2, X0, "000", rd);
                            end if;
                        else
                            if rs2 = X0 then
                                if rd = X0 then
                                    r := x"00100073";
                                else
                                    r := enc_i(x"000", rd, "000", X1, OP_JALR);
                                end if;
                            else
                                r := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        end if;
                    when "110" => r := enc_s(imm_ss, rs2, X2, "010", OP_STORE);
                    when "111" => r := enc_s(imm_ss, rs2, X2, "010", OP_FSTORE);
                    when others => null;
                end case;

            when others => null;
        end case;
        instr <= r;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Integer register file (x0 hardwired to zero) with WB to ID bypass.
------------------------------------------------------------------------------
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

    process(all)
    begin
        rdata1 <= regs(to_integer(unsigned(raddr1)));
        rdata2 <= regs(to_integer(unsigned(raddr2)));
        if we = '1' and waddr = raddr1 then
            rdata1 <= wdata;
        end if;
        if we = '1' and waddr = raddr2 then
            rdata2 <= wdata;
        end if;
        if raddr1 = "00000" then
            rdata1 <= (others => '0');
        end if;
        if raddr2 = "00000" then
            rdata2 <= (others => '0');
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Floating-point register file (f0 is writable) with WB to ID bypass.
------------------------------------------------------------------------------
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

    process(all)
    begin
        rdata1 <= regs(to_integer(unsigned(raddr1)));
        rdata2 <= regs(to_integer(unsigned(raddr2)));
        rdata3 <= regs(to_integer(unsigned(raddr3)));
        if we = '1' and waddr = raddr1 then
            rdata1 <= wdata;
        end if;
        if we = '1' and waddr = raddr2 then
            rdata2 <= wdata;
        end if;
        if we = '1' and waddr = raddr3 then
            rdata3 <= wdata;
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Integer ALU: RV32I, multiplication, Zba, Zbb, Zbs and Zicond.
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_alu is
    port(
        is_imm : in  std_logic;
        f7     : in  std_logic_vector(6 downto 0);
        f3     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end int_alu;

architecture rtl of int_alu is
begin
    process(all)
        variable r    : std_logic_vector(31 downto 0);
        variable sel  : std_logic_vector(6 downto 0);
        variable sh   : natural range 0 to 31;
        variable mask : std_logic_vector(31 downto 0);
        variable ma   : signed(32 downto 0);
        variable mb   : signed(32 downto 0);
        variable prod : signed(65 downto 0);
        variable cnt  : natural range 0 to 32;
        variable lts  : boolean;
        variable ltu  : boolean;
    begin
        r    := (others => '0');
        sh   := to_integer(unsigned(b(4 downto 0)));
        mask := std_logic_vector(shift_left(to_unsigned(1, 32), sh));
        cnt  := 0;
        lts  := signed(a) < signed(b);
        ltu  := unsigned(a) < unsigned(b);

        -- MULH: both signed, MULHSU: only a signed, MUL/MULHU: unsigned
        if f3 = "001" or f3 = "010" then
            ma := resize(signed(a), 33);
        else
            ma := signed('0' & a);
        end if;
        if f3 = "001" then
            mb := resize(signed(b), 33);
        else
            mb := signed('0' & b);
        end if;
        prod := ma * mb;

        sel := f7;
        if is_imm = '1' and f3 /= "001" and f3 /= "101" then
            sel := "0000000";
        end if;

        case sel is
            when "0000000" =>
                case f3 is
                    when "000" => r := std_logic_vector(unsigned(a) + unsigned(b));
                    when "001" => r := std_logic_vector(shift_left(unsigned(a), sh));
                    when "010" =>
                        if lts then
                            r(0) := '1';
                        end if;
                    when "011" =>
                        if ltu then
                            r(0) := '1';
                        end if;
                    when "100" => r := a xor b;
                    when "101" => r := std_logic_vector(shift_right(unsigned(a), sh));
                    when "110" => r := a or b;
                    when others => r := a and b;
                end case;
            when "0100000" =>
                case f3 is
                    when "000" => r := std_logic_vector(unsigned(a) - unsigned(b));
                    when "101" => r := std_logic_vector(shift_right(signed(a), sh));
                    when "111" => r := a and (not b);
                    when "110" => r := a or (not b);
                    when others => r := not (a xor b);
                end case;
            when "0000001" =>
                if f3 = "000" then
                    r := std_logic_vector(prod(31 downto 0));
                else
                    r := std_logic_vector(prod(63 downto 32));
                end if;
            when "0010000" =>
                case f3 is
                    when "010" =>
                        r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                    when "100" =>
                        r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                    when others =>
                        r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                end case;
            when "0000101" =>
                r := b;
                case f3 is
                    when "100" =>
                        if lts then
                            r := a;
                        end if;
                    when "101" =>
                        if ltu then
                            r := a;
                        end if;
                    when "110" =>
                        if not lts then
                            r := a;
                        end if;
                    when others =>
                        if not ltu then
                            r := a;
                        end if;
                end case;
            when "0000100" =>
                r := x"0000" & a(15 downto 0);
            when "0110000" =>
                if f3 = "101" then
                    r := std_logic_vector(rotate_right(unsigned(a), sh));
                elsif is_imm = '0' then
                    r := std_logic_vector(rotate_left(unsigned(a), sh));
                else
                    case b(2 downto 0) is
                        when "000" =>
                            cnt := 32;
                            for i in 0 to 31 loop
                                if a(i) = '1' then
                                    cnt := 31 - i;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "001" =>
                            cnt := 32;
                            for i in 31 downto 0 loop
                                if a(i) = '1' then
                                    cnt := i;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "010" =>
                            for i in 0 to 31 loop
                                if a(i) = '1' then
                                    cnt := cnt + 1;
                                end if;
                            end loop;
                            r := std_logic_vector(to_unsigned(cnt, 32));
                        when "100" =>
                            r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
                        when others =>
                            r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
                    end case;
                end if;
            when "0010100" =>
                if f3 = "001" then
                    r := a or mask;
                else
                    for i in 0 to 3 loop
                        if a(8 * i + 7 downto 8 * i) /= "00000000" then
                            r(8 * i + 7 downto 8 * i) := "11111111";
                        end if;
                    end loop;
                end if;
            when "0110100" =>
                if f3 = "001" then
                    r := a xor mask;
                else
                    r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
                end if;
            when "0100100" =>
                if f3 = "001" then
                    r := a and (not mask);
                else
                    r(0) := a(sh);
                end if;
            when "0000111" =>
                if f3 = "101" then
                    if b /= x"00000000" then
                        r := a;
                    end if;
                else
                    if b = x"00000000" then
                        r := a;
                    end if;
                end if;
            when others => null;
        end case;
        result <= r;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Iterative restoring integer divider. req is held until done pulses.
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity int_divider is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        req    : in  std_logic;
        op     : in  std_logic_vector(1 downto 0); -- 00 div, 01 divu, 10 rem, 11 remu
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state   : state_t;
    signal cnt     : natural range 0 to 31;
    signal rem_r   : unsigned(31 downto 0);
    signal quo_r   : unsigned(31 downto 0);
    signal dvs_r   : unsigned(31 downto 0);
    signal neg_q   : std_logic;
    signal neg_r   : std_logic;
    signal sel_rem : std_logic;
begin
    process(clk, rst)
        variable t : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state   <= S_IDLE;
            cnt     <= 0;
            rem_r   <= (others => '0');
            quo_r   <= (others => '0');
            dvs_r   <= (others => '0');
            neg_q   <= '0';
            neg_r   <= '0';
            sel_rem <= '0';
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if req = '1' then
                        state   <= S_RUN;
                        cnt     <= 0;
                        rem_r   <= (others => '0');
                        quo_r   <= unsigned(a);
                        dvs_r   <= unsigned(b);
                        neg_q   <= '0';
                        neg_r   <= '0';
                        sel_rem <= op(1);
                        if op(0) = '0' then
                            if a(31) = '1' then
                                quo_r <= 0 - unsigned(a);
                            end if;
                            if b(31) = '1' then
                                dvs_r <= 0 - unsigned(b);
                            end if;
                            neg_r <= a(31);
                            if b /= x"00000000" then
                                neg_q <= a(31) xor b(31);
                            end if;
                        end if;
                    end if;
                when S_RUN =>
                    t := rem_r & quo_r(31);
                    if t >= resize(dvs_r, 33) then
                        t     := t - resize(dvs_r, 33);
                        quo_r <= quo_r(30 downto 0) & '1';
                    else
                        quo_r <= quo_r(30 downto 0) & '0';
                    end if;
                    rem_r <= t(31 downto 0);
                    if cnt = 31 then
                        state <= S_DONE;
                    else
                        cnt <= cnt + 1;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    done <= '1' when state = S_DONE else '0';

    process(all)
    begin
        if sel_rem = '1' then
            if neg_r = '1' then
                result <= std_logic_vector(0 - rem_r);
            else
                result <= std_logic_vector(rem_r);
            end if;
        else
            if neg_q = '1' then
                result <= std_logic_vector(0 - quo_r);
            else
                result <= std_logic_vector(quo_r);
            end if;
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Single-cycle FP operations: sign injection, min/max, compare, class, moves.
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_misc is
    port(
        f7     : in  std_logic_vector(6 downto 0);
        f3     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        xa     : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_misc;

architecture rtl of fpu_misc is
begin
    process(all)
        variable r         : std_logic_vector(31 downto 0);
        variable nv        : std_logic;
        variable nan_a     : boolean;
        variable nan_b     : boolean;
        variable snan_any  : boolean;
        variable zero_a    : boolean;
        variable zero_b    : boolean;
        variable lt_total  : boolean;
        variable exp_ones  : boolean;
        variable exp_zero  : boolean;
        variable frac_zero : boolean;
    begin
        r         := (others => '0');
        nv        := '0';
        exp_ones  := a(30 downto 23) = "11111111";
        exp_zero  := a(30 downto 23) = "00000000";
        frac_zero := unsigned(a(22 downto 0)) = 0;
        nan_a     := exp_ones and not frac_zero;
        nan_b     := b(30 downto 23) = "11111111" and unsigned(b(22 downto 0)) /= 0;
        snan_any  := (nan_a and a(22) = '0') or (nan_b and b(22) = '0');
        zero_a    := unsigned(a(30 downto 0)) = 0;
        zero_b    := unsigned(b(30 downto 0)) = 0;
        if a(31) /= b(31) then
            lt_total := a(31) = '1';
        elsif a(31) = '0' then
            lt_total := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            lt_total := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;

        case f7 is
            when "0010000" =>
                r := a;
                case f3 is
                    when "000"  => r(31) := b(31);
                    when "001"  => r(31) := not b(31);
                    when others => r(31) := a(31) xor b(31);
                end case;
            when "0010100" =>
                if snan_any then
                    nv := '1';
                end if;
                if nan_a and nan_b then
                    r := x"7FC00000";
                elsif nan_a then
                    r := b;
                elsif nan_b then
                    r := a;
                elsif lt_total = (f3(0) = '0') then
                    r := a;
                else
                    r := b;
                end if;
            when "1010000" =>
                if nan_a or nan_b then
                    if snan_any or f3 /= "010" then
                        nv := '1';
                    end if;
                else
                    case f3 is
                        when "010" =>
                            if a = b or (zero_a and zero_b) then
                                r(0) := '1';
                            end if;
                        when "001" =>
                            if lt_total and not (zero_a and zero_b) then
                                r(0) := '1';
                            end if;
                        when others =>
                            if lt_total or a = b or (zero_a and zero_b) then
                                r(0) := '1';
                            end if;
                    end case;
                end if;
            when "1110000" =>
                if f3 = "000" then
                    r := a;
                elsif nan_a then
                    if a(22) = '1' then
                        r(9) := '1';
                    else
                        r(8) := '1';
                    end if;
                elsif exp_ones then
                    if a(31) = '1' then
                        r(0) := '1';
                    else
                        r(7) := '1';
                    end if;
                elsif zero_a then
                    if a(31) = '1' then
                        r(3) := '1';
                    else
                        r(4) := '1';
                    end if;
                elsif exp_zero then
                    if a(31) = '1' then
                        r(2) := '1';
                    else
                        r(5) := '1';
                    end if;
                else
                    if a(31) = '1' then
                        r(1) := '1';
                    else
                        r(6) := '1';
                    end if;
                end if;
            when others =>
                r := xa;
        end case;
        result <= r;
        flags  <= nv & "0000";
    end process;
end rtl;

------------------------------------------------------------------------------
-- Multicycle FP arithmetic: fused multiply-add family, add, sub, mul, div,
-- sqrt and integer conversions. req is held until done pulses.
-- op: 0 fmadd, 1 fmsub, 2 fnmsub, 3 fnmadd, 4 add, 5 sub, 6 mul, 7 div,
--     8 sqrt, 9 cvt.s.w, 10 cvt.s.wu, 11 cvt.w.s, 12 cvt.wu.s
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_arith is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        req    : in  std_logic;
        op     : in  std_logic_vector(3 downto 0);
        rm     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_arith;

architecture rtl of fpu_arith is
    type state_t is (S_IDLE, S_UNPACK, S_EXEC, S_ALIGN, S_ADD, S_DIV, S_SQRT,
                     S_CVTI, S_NORM, S_DENORM, S_ROUND, S_DONE);

    type fp_t is record
        sgn  : std_logic;
        e    : integer range -256 to 255;
        m    : unsigned(23 downto 0);
        zero : boolean;
        inf  : boolean;
        nan  : boolean;
        snan : boolean;
    end record;

    constant FP_ZERO : fp_t := (sgn => '0', e => 0, m => (others => '0'),
                                zero => true, inf => false, nan => false, snan => false);
    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant ONE  : std_logic_vector(31 downto 0) := x"3F800000";
    constant INF31 : std_logic_vector(30 downto 0) := "1111111100000000000000000000000";
    constant MAX31 : std_logic_vector(30 downto 0) := "1111111011111111111111111111111";
    constant ZERO31 : std_logic_vector(30 downto 0) := (others => '0');

    function clz(v : unsigned) return natural is
        variable r : unsigned(v'length - 1 downto 0);
        variable n : natural range 0 to 64;
    begin
        r := v;
        n := v'length;
        for i in 0 to v'length - 1 loop
            if r(i) = '1' then
                n := v'length - 1 - i;
            end if;
        end loop;
        return n;
    end function;

    -- Logical right shift that ORs every lost bit into bit 0
    function shr_jam(v : unsigned; amount : natural) return unsigned is
        variable r  : unsigned(v'length - 1 downto 0);
        variable n  : unsigned(5 downto 0);
        variable st : std_logic;
    begin
        r  := v;
        st := '0';
        if amount > 63 then
            n := "111111";
        else
            n := to_unsigned(amount, 6);
        end if;
        for k in 0 to 5 loop
            if n(k) = '1' then
                for i in 0 to v'length - 1 loop
                    if i < 2 ** k then
                        st := st or r(i);
                    end if;
                end loop;
                r := shift_right(r, 2 ** k);
            end if;
        end loop;
        r(0) := r(0) or st;
        return r;
    end function;

    function unpack(v : std_logic_vector(31 downto 0)) return fp_t is
        variable r  : fp_t;
        variable m  : unsigned(23 downto 0);
        variable lz : natural range 0 to 64;
    begin
        r     := FP_ZERO;
        r.sgn := v(31);
        r.zero := false;
        if v(30 downto 23) = "11111111" then
            r.m := unsigned('1' & v(22 downto 0));
            if unsigned(v(22 downto 0)) = 0 then
                r.inf := true;
            else
                r.nan  := true;
                r.snan := v(22) = '0';
            end if;
        elsif v(30 downto 23) = "00000000" then
            m := unsigned('0' & v(22 downto 0));
            if m = 0 then
                r.zero := true;
            else
                lz  := clz(m);
                r.m := shift_left(m, lz);
                r.e := -126 - lz;
            end if;
        else
            r.m := unsigned('1' & v(22 downto 0));
            r.e := to_integer(unsigned(v(30 downto 23))) - 127;
        end if;
        return r;
    end function;

    function round_up(mode : std_logic_vector(2 downto 0);
                      s, lsb, g, r : std_logic) return std_logic is
    begin
        case mode is
            when "000"  => return g and (r or lsb);
            when "010"  => return s and (g or r);
            when "011"  => return (not s) and (g or r);
            when "100"  => return g;
            when others => return '0';
        end case;
    end function;

    signal state   : state_t;
    signal op_r    : natural range 0 to 15;
    signal rm_r    : std_logic_vector(2 downto 0);
    signal xr      : std_logic_vector(31 downto 0);
    signal yr      : std_logic_vector(31 downto 0);
    signal zr      : std_logic_vector(31 downto 0);
    signal x       : fp_t;
    signal y       : fp_t;
    signal z       : fp_t;
    signal prod    : unsigned(47 downto 0);
    signal sp      : std_logic;
    signal big     : unsigned(51 downto 0);
    signal small   : unsigned(51 downto 0);
    signal s_big   : std_logic;
    signal s_small : std_logic;
    signal sum     : unsigned(52 downto 0);
    signal e0      : integer range -2048 to 2047;
    signal sgn     : std_logic;
    signal rem_r   : unsigned(31 downto 0);
    signal quo     : unsigned(27 downto 0);
    signal rad     : unsigned(53 downto 0);
    signal cnt     : natural range 0 to 31;
    signal fix     : unsigned(55 downto 0);
    signal sig     : unsigned(26 downto 0);
    signal exp_n   : integer range -2048 to 2047;
    signal bexp    : unsigned(7 downto 0);
    signal tiny    : std_logic;
    signal res_r   : std_logic_vector(31 downto 0);
    signal flg_r   : std_logic_vector(4 downto 0);
begin
    done   <= '1' when state = S_DONE else '0';
    result <= res_r;
    flags  <= flg_r;

    process(clk, rst)
        variable ep     : integer range -2048 to 2047;
        variable ez     : integer range -2048 to 2047;
        variable p52    : unsigned(51 downto 0);
        variable z52    : unsigned(51 downto 0);
        variable s53    : unsigned(52 downto 0);
        variable n53    : unsigned(52 downto 0);
        variable lz     : natural range 0 to 64;
        variable t      : unsigned(31 downto 0);
        variable trial  : unsigned(31 downto 0);
        variable st     : std_logic;
        variable inc    : std_logic;
        variable g      : std_logic;
        variable rs     : std_logic;
        variable mag    : unsigned(32 downto 0);
        variable mag32  : unsigned(31 downto 0);
        variable packed : unsigned(30 downto 0);
        variable odd    : integer range 0 to 1;
        variable bad    : boolean;
        variable ps     : std_logic;
    begin
        if rst = '1' then
            state   <= S_IDLE;
            op_r    <= 0;
            rm_r    <= (others => '0');
            xr      <= (others => '0');
            yr      <= (others => '0');
            zr      <= (others => '0');
            x       <= FP_ZERO;
            y       <= FP_ZERO;
            z       <= FP_ZERO;
            prod    <= (others => '0');
            sp      <= '0';
            big     <= (others => '0');
            small   <= (others => '0');
            s_big   <= '0';
            s_small <= '0';
            sum     <= (others => '0');
            e0      <= 0;
            sgn     <= '0';
            rem_r   <= (others => '0');
            quo     <= (others => '0');
            rad     <= (others => '0');
            cnt     <= 0;
            fix     <= (others => '0');
            sig     <= (others => '0');
            exp_n   <= 0;
            bexp    <= (others => '0');
            tiny    <= '0';
            res_r   <= (others => '0');
            flg_r   <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if req = '1' then
                        state <= S_UNPACK;
                        op_r  <= to_integer(unsigned(op));
                        rm_r  <= rm;
                        flg_r <= (others => '0');
                        xr    <= a;
                        yr    <= b;
                        zr    <= c;
                        case op is
                            when "0000" => null;
                            when "0001" => zr(31) <= not c(31);
                            when "0010" => xr(31) <= not a(31);
                            when "0011" =>
                                xr(31) <= not a(31);
                                zr(31) <= not c(31);
                            when "0100" =>
                                yr <= ONE;
                                zr <= b;
                            when "0101" =>
                                yr <= ONE;
                                zr <= (not b(31)) & b(30 downto 0);
                            when "0110" =>
                                zr <= (a(31) xor b(31)) & ZERO31;
                            when "0111" =>
                                zr <= (others => '0');
                            when others =>
                                yr <= ONE;
                                zr <= (others => '0');
                        end case;
                    end if;

                when S_UNPACK =>
                    x     <= unpack(xr);
                    y     <= unpack(yr);
                    z     <= unpack(zr);
                    state <= S_EXEC;

                when S_EXEC =>
                    ps  := x.sgn xor y.sgn;
                    cnt <= 0;
                    quo <= (others => '0');
                    case op_r is
                        when 9 | 10 =>
                            -- Integer to float
                            mag32 := unsigned(xr);
                            sgn   <= '0';
                            if op_r = 9 and xr(31) = '1' then
                                mag32 := 0 - unsigned(xr);
                                sgn   <= '1';
                            end if;
                            sum <= mag32 & to_unsigned(0, 21);
                            e0  <= 31;
                            if mag32 = 0 then
                                res_r <= (others => '0');
                                state <= S_DONE;
                            else
                                state <= S_NORM;
                            end if;

                        when 11 | 12 =>
                            -- Float to integer: 32 integer and 24 fraction bits
                            if x.nan or x.inf or x.e > 31 then
                                flg_r <= "10000";
                                state <= S_DONE;
                                if x.sgn = '1' and not x.nan then
                                    if op_r = 11 then
                                        res_r <= x"80000000";
                                    else
                                        res_r <= x"00000000";
                                    end if;
                                else
                                    if op_r = 11 then
                                        res_r <= x"7FFFFFFF";
                                    else
                                        res_r <= x"FFFFFFFF";
                                    end if;
                                end if;
                            else
                                if x.zero then
                                    fix <= (others => '0');
                                elsif x.e < -1 then
                                    fix <= to_unsigned(1, 56);
                                else
                                    fix <= shift_left(resize(x.m, 56), x.e + 1);
                                end if;
                                state <= S_CVTI;
                            end if;

                        when 8 =>
                            -- Square root
                            state <= S_DONE;
                            if x.nan then
                                res_r <= QNAN;
                                if x.snan then
                                    flg_r <= "10000";
                                end if;
                            elsif x.zero then
                                res_r <= xr;
                            elsif x.sgn = '1' then
                                res_r <= QNAN;
                                flg_r <= "10000";
                            elsif x.inf then
                                res_r <= xr;
                            else
                                odd := x.e mod 2;
                                if odd = 1 then
                                    rad <= x.m & to_unsigned(0, 30);
                                else
                                    rad <= '0' & x.m & to_unsigned(0, 29);
                                end if;
                                e0    <= (x.e - odd) / 2;
                                sgn   <= '0';
                                rem_r <= (others => '0');
                                state <= S_SQRT;
                            end if;

                        when 7 =>
                            -- Division
                            state <= S_DONE;
                            sgn   <= ps;
                            if x.nan or y.nan then
                                res_r <= QNAN;
                                if x.snan or y.snan then
                                    flg_r <= "10000";
                                end if;
                            elsif (x.inf and y.inf) or (x.zero and y.zero) then
                                res_r <= QNAN;
                                flg_r <= "10000";
                            elsif x.inf then
                                res_r <= ps & INF31;
                            elsif y.zero then
                                res_r <= ps & INF31;
                                flg_r <= "01000";
                            elsif x.zero or y.inf then
                                res_r <= ps & ZERO31;
                            else
                                rem_r <= resize(x.m, 32);
                                e0    <= x.e - y.e;
                                state <= S_DIV;
                            end if;

                        when others =>
                            -- Fused multiply-add family
                            sp    <= ps;
                            prod  <= x.m * y.m;
                            state <= S_DONE;
                            bad   := (x.inf and y.zero) or (x.zero and y.inf);
                            if x.nan or y.nan or z.nan or bad then
                                res_r <= QNAN;
                                if x.snan or y.snan or z.snan or bad then
                                    flg_r <= "10000";
                                end if;
                            elsif x.inf or y.inf then
                                if z.inf and z.sgn /= ps then
                                    res_r <= QNAN;
                                    flg_r <= "10000";
                                else
                                    res_r <= ps & INF31;
                                end if;
                            elsif z.inf then
                                res_r <= z.sgn & INF31;
                            else
                                state <= S_ALIGN;
                            end if;
                    end case;

                when S_ALIGN =>
                    p52 := prod & "0000";
                    z52 := z.m & to_unsigned(0, 28);
                    if x.zero or y.zero then
                        ep := -1000;
                    else
                        ep := x.e + y.e + 1;
                    end if;
                    if z.zero then
                        ez := -1000;
                    else
                        ez := z.e;
                    end if;
                    if ep >= ez then
                        big     <= p52;
                        small   <= shr_jam(z52, ep - ez);
                        s_big   <= sp;
                        s_small <= z.sgn;
                        e0      <= ep + 1;
                    else
                        big     <= z52;
                        small   <= shr_jam(p52, ez - ep);
                        s_big   <= z.sgn;
                        s_small <= sp;
                        e0      <= ez + 1;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if s_big = s_small then
                        s53 := resize(big, 53) + resize(small, 53);
                        sgn <= s_big;
                    elsif big >= small then
                        s53 := resize(big, 53) - resize(small, 53);
                        sgn <= s_big;
                    else
                        s53 := resize(small, 53) - resize(big, 53);
                        sgn <= s_small;
                    end if;
                    sum <= s53;
                    if s53 = 0 then
                        res_r <= (others => '0');
                        if s_big = s_small then
                            res_r(31) <= s_big;
                        elsif rm_r = "010" then
                            res_r(31) <= '1';
                        end if;
                        state <= S_DONE;
                    else
                        state <= S_NORM;
                    end if;

                when S_DIV =>
                    if cnt = 28 then
                        st := '0';
                        if rem_r /= 0 then
                            st := '1';
                        end if;
                        sum   <= quo & st & to_unsigned(0, 24);
                        state <= S_NORM;
                    else
                        t := rem_r;
                        if t >= resize(y.m, 32) then
                            t   := t - resize(y.m, 32);
                            quo <= quo(26 downto 0) & '1';
                        else
                            quo <= quo(26 downto 0) & '0';
                        end if;
                        rem_r <= shift_left(t, 1);
                        cnt   <= cnt + 1;
                    end if;

                when S_SQRT =>
                    if cnt = 27 then
                        st := '0';
                        if rem_r /= 0 then
                            st := '1';
                        end if;
                        sum   <= quo(26 downto 0) & st & to_unsigned(0, 25);
                        state <= S_NORM;
                    else
                        t     := rem_r(29 downto 0) & rad(53 downto 52);
                        trial := "000" & quo(26 downto 0) & "01";
                        if t >= trial then
                            t   := t - trial;
                            quo <= quo(26 downto 0) & '1';
                        else
                            quo <= quo(26 downto 0) & '0';
                        end if;
                        rem_r <= t;
                        rad   <= shift_left(rad, 2);
                        cnt   <= cnt + 1;
                    end if;

                when S_CVTI =>
                    g  := fix(23);
                    rs := '0';
                    if fix(22 downto 0) /= 0 then
                        rs := '1';
                    end if;
                    inc := round_up(rm_r, x.sgn, fix(24), g, rs);
                    mag := resize(fix(55 downto 24), 33);
                    if inc = '1' then
                        mag := mag + 1;
                    end if;
                    flg_r <= "0000" & (g or rs);
                    if x.sgn = '1' then
                        res_r <= std_logic_vector(0 - mag(31 downto 0));
                    else
                        res_r <= std_logic_vector(mag(31 downto 0));
                    end if;
                    if op_r = 11 then
                        if x.sgn = '1' then
                            if mag(32) = '1' or
                               (mag(31) = '1' and mag(30 downto 0) /= 0) then
                                res_r <= x"80000000";
                                flg_r <= "10000";
                            end if;
                        elsif mag(32) = '1' or mag(31) = '1' then
                            res_r <= x"7FFFFFFF";
                            flg_r <= "10000";
                        end if;
                    else
                        if x.sgn = '1' then
                            if mag /= 0 then
                                res_r <= x"00000000";
                                flg_r <= "10000";
                            end if;
                        elsif mag(32) = '1' then
                            res_r <= x"FFFFFFFF";
                            flg_r <= "10000";
                        end if;
                    end if;
                    state <= S_DONE;

                when S_NORM =>
                    lz  := clz(sum);
                    n53 := shift_left(sum, lz);
                    sig <= n53(52 downto 26);
                    if n53(25 downto 0) /= 0 then
                        sig(0) <= '1';
                    end if;
                    exp_n <= e0 - lz;
                    state <= S_DENORM;

                when S_DENORM =>
                    tiny <= '0';
                    if exp_n > 127 then
                        bexp <= (others => '1');
                    elsif exp_n < -126 then
                        -- Tininess is detected after rounding
                        tiny <= '1';
                        inc  := round_up(rm_r, sgn, sig(3), sig(2), sig(1) or sig(0));
                        if exp_n = -127 and inc = '1'
                           and sig(26 downto 3) = to_unsigned(16777215, 24) then
                            tiny <= '0';
                        end if;
                        bexp <= (others => '0');
                        sig  <= shr_jam(sig, -126 - exp_n);
                    else
                        bexp <= to_unsigned(exp_n + 127, 8);
                    end if;
                    state <= S_ROUND;

                when S_ROUND =>
                    g      := sig(2);
                    rs     := sig(1) or sig(0);
                    inc    := round_up(rm_r, sgn, sig(3), g, rs);
                    packed := bexp & sig(25 downto 3);
                    if inc = '1' and bexp /= 255 then
                        packed := packed + 1;
                    end if;
                    if packed(30 downto 23) = 255 then
                        flg_r <= "00101";
                        if rm_r = "001" or (rm_r = "010" and sgn = '0')
                           or (rm_r = "011" and sgn = '1') then
                            res_r <= sgn & MAX31;
                        else
                            res_r <= sgn & INF31;
                        end if;
                    else
                        flg_r <= "000" & (tiny and (g or rs)) & (g or rs);
                        res_r <= sgn & std_logic_vector(packed);
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Machine-mode and floating-point CSRs.
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk        : in  std_logic;
        rst        : in  std_logic;
        addr       : in  std_logic_vector(11 downto 0);
        rdata      : out std_logic_vector(31 downto 0);
        present    : out std_logic;
        is_fp      : out std_logic;
        we         : in  std_logic;
        wdata      : in  std_logic_vector(31 downto 0);
        trap       : in  std_logic;
        trap_pc    : in  std_logic_vector(31 downto 0);
        trap_cause : in  std_logic_vector(3 downto 0);
        trap_val   : in  std_logic_vector(31 downto 0);
        mret       : in  std_logic;
        retire     : in  std_logic;
        fp_flags   : in  std_logic_vector(4 downto 0);
        fp_dirty   : in  std_logic;
        frm_o      : out std_logic_vector(2 downto 0);
        fs_o       : out std_logic_vector(1 downto 0);
        mtvec_o    : out std_logic_vector(31 downto 0);
        mepc_o     : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    signal fflags   : std_logic_vector(4 downto 0);
    signal frm      : std_logic_vector(2 downto 0);
    signal fs       : std_logic_vector(1 downto 0);
    signal mie      : std_logic;
    signal mpie     : std_logic;
    signal mtvec    : std_logic_vector(31 downto 0);
    signal mscratch : std_logic_vector(31 downto 0);
    signal mepc     : std_logic_vector(31 downto 0);
    signal mcause   : std_logic_vector(31 downto 0);
    signal mtval    : std_logic_vector(31 downto 0);
    signal mcycle   : unsigned(63 downto 0);
    signal minstret : unsigned(63 downto 0);
begin
    frm_o   <= frm;
    fs_o    <= fs;
    mtvec_o <= mtvec;
    mepc_o  <= mepc;

    process(all)
        variable r : std_logic_vector(31 downto 0);
    begin
        r       := (others => '0');
        present <= '1';
        is_fp   <= '0';
        case addr is
            when x"001" =>
                r(4 downto 0) := fflags;
                is_fp <= '1';
            when x"002" =>
                r(2 downto 0) := frm;
                is_fp <= '1';
            when x"003" =>
                r(7 downto 0) := frm & fflags;
                is_fp <= '1';
            when x"300" =>
                r(14 downto 13) := fs;
                r(12 downto 11) := "11";
                r(7) := mpie;
                r(3) := mie;
            when x"301" => r := x"40001126";
            when x"305" => r := mtvec;
            when x"340" => r := mscratch;
            when x"341" => r := mepc;
            when x"342" => r := mcause;
            when x"343" => r := mtval;
            when x"B00" | x"C00" => r := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" => r := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" => r := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" => r := std_logic_vector(minstret(63 downto 32));
            when x"F14" => null;
            when others => present <= '0';
        end case;
        rdata <= r;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            fflags   <= (others => '0');
            frm      <= (others => '0');
            fs       <= "01";
            mie      <= '0';
            mpie     <= '0';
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
            if fp_dirty = '1' then
                fs <= "11";
            end if;

            if trap = '1' then
                mepc   <= trap_pc(31 downto 1) & '0';
                mcause <= x"0000000" & trap_cause;
                mtval  <= trap_val;
                mpie   <= mie;
                mie    <= '0';
            elsif mret = '1' then
                mie  <= mpie;
                mpie <= '1';
            elsif we = '1' then
                case addr is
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
                        fs   <= wdata(14 downto 13);
                        mpie <= wdata(7);
                        mie  <= wdata(3);
                    when x"305" => mtvec    <= wdata;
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
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Instruction decoder (operates on canonical 32-bit instructions).
------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr     : in  std_logic_vector(31 downto 0);
        imm       : out std_logic_vector(31 downto 0);
        illegal   : out std_logic;
        is_lui    : out std_logic;
        is_auipc  : out std_logic;
        is_jal    : out std_logic;
        is_jalr   : out std_logic;
        is_branch : out std_logic;
        is_load   : out std_logic;
        is_store  : out std_logic;
        alu_imm   : out std_logic;
        is_div    : out std_logic;
        is_csr    : out std_logic;
        is_ecall  : out std_logic;
        is_ebreak : out std_logic;
        is_mret   : out std_logic;
        is_fp     : out std_logic;
        fp_arith  : out std_logic;
        fp_misc   : out std_logic;
        fp_from_x : out std_logic;
        fp_op     : out std_logic_vector(3 downto 0);
        rd_we     : out std_logic;
        frd_we    : out std_logic;
        use_x1    : out std_logic;
        use_x2    : out std_logic;
        use_f     : out std_logic
    );
end decoder;

architecture rtl of decoder is
begin
    process(all)
        variable opc   : std_logic_vector(6 downto 0);
        variable f3    : std_logic_vector(2 downto 0);
        variable f7    : std_logic_vector(6 downto 0);
        variable r2    : std_logic_vector(4 downto 0);
        variable legal : boolean;
        variable wx    : std_logic;
        variable raw_b : std_logic_vector(12 downto 0);
        variable raw_j : std_logic_vector(20 downto 0);
        variable raw_s : std_logic_vector(11 downto 0);
    begin
        opc   := instr(6 downto 0);
        f3    := instr(14 downto 12);
        f7    := instr(31 downto 25);
        r2    := instr(24 downto 20);
        legal := false;
        wx    := '0';
        raw_s := instr(31 downto 25) & instr(11 downto 7);
        raw_b := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        raw_j := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';

        imm       <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        is_lui    <= '0';
        is_auipc  <= '0';
        is_jal    <= '0';
        is_jalr   <= '0';
        is_branch <= '0';
        is_load   <= '0';
        is_store  <= '0';
        alu_imm   <= '0';
        is_div    <= '0';
        is_csr    <= '0';
        is_ecall  <= '0';
        is_ebreak <= '0';
        is_mret   <= '0';
        is_fp     <= '0';
        fp_arith  <= '0';
        fp_misc   <= '0';
        fp_from_x <= '0';
        fp_op     <= "0000";
        frd_we    <= '0';
        use_x1    <= '1';
        use_x2    <= '0';
        use_f     <= '0';

        case opc is
            when "0110111" =>
                legal  := true;
                is_lui <= '1';
                wx     := '1';
                use_x1 <= '0';
                imm    <= instr(31 downto 12) & x"000";
            when "0010111" =>
                legal    := true;
                is_auipc <= '1';
                wx       := '1';
                use_x1   <= '0';
                imm      <= instr(31 downto 12) & x"000";
            when "1101111" =>
                legal  := true;
                is_jal <= '1';
                wx     := '1';
                use_x1 <= '0';
                imm    <= std_logic_vector(resize(signed(raw_j), 32));
            when "1100111" =>
                legal   := f3 = "000";
                is_jalr <= '1';
                wx      := '1';
            when "1100011" =>
                legal     := f3(2 downto 1) /= "01";
                is_branch <= '1';
                use_x2    <= '1';
                imm       <= std_logic_vector(resize(signed(raw_b), 32));
            when "0000011" =>
                legal   := f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101";
                is_load <= '1';
                wx      := '1';
            when "0100011" =>
                legal    := f3 = "000" or f3 = "001" or f3 = "010";
                is_store <= '1';
                use_x2   <= '1';
                imm      <= std_logic_vector(resize(signed(raw_s), 32));
            when "0010011" =>
                alu_imm <= '1';
                wx      := '1';
                if f3 = "001" then
                    case f7 is
                        when "0000000" | "0010100" | "0110100" | "0100100" =>
                            legal := true;
                        when "0110000" =>
                            legal := r2 = "00000" or r2 = "00001" or r2 = "00010"
                                     or r2 = "00100" or r2 = "00101";
                        when others => null;
                    end case;
                elsif f3 = "101" then
                    case f7 is
                        when "0000000" | "0100000" | "0110000" | "0100100" =>
                            legal := true;
                        when "0010100" => legal := r2 = "00111";
                        when "0110100" => legal := r2 = "11000";
                        when others => null;
                    end case;
                else
                    legal := true;
                end if;
            when "0110011" =>
                wx     := '1';
                use_x2 <= '1';
                case f7 is
                    when "0000000" => legal := true;
                    when "0100000" =>
                        legal := f3 = "000" or f3 = "101" or f3 = "111"
                                 or f3 = "110" or f3 = "100";
                    when "0000001" =>
                        legal  := true;
                        is_div <= f3(2);
                    when "0010000" => legal := f3 = "010" or f3 = "100" or f3 = "110";
                    when "0000101" => legal := f3(2) = '1';
                    when "0000100" => legal := f3 = "100" and r2 = "00000";
                    when "0110000" | "0100100" => legal := f3 = "001" or f3 = "101";
                    when "0010100" | "0110100" => legal := f3 = "001";
                    when "0000111" => legal := f3 = "101" or f3 = "111";
                    when others => null;
                end case;
            when "0001111" =>
                -- FENCE and its hints are NOPs
                legal  := f3 = "000";
                use_x1 <= '0';
            when "1110011" =>
                if f3 = "000" then
                    if instr = x"00000073" then
                        legal    := true;
                        is_ecall <= '1';
                    elsif instr = x"00100073" then
                        legal     := true;
                        is_ebreak <= '1';
                    elsif instr = x"30200073" then
                        legal   := true;
                        is_mret <= '1';
                    end if;
                elsif f3 /= "100" then
                    legal  := true;
                    is_csr <= '1';
                    wx     := '1';
                end if;
            when "0000111" =>
                legal   := f3 = "010";
                is_fp   <= '1';
                is_load <= '1';
                frd_we  <= '1';
            when "0100111" =>
                legal    := f3 = "010";
                is_fp    <= '1';
                is_store <= '1';
                use_f    <= '1';
                imm      <= std_logic_vector(resize(signed(raw_s), 32));
            when "1000011" | "1000111" | "1001011" | "1001111" =>
                legal    := instr(26 downto 25) = "00";
                is_fp    <= '1';
                fp_arith <= '1';
                fp_op    <= "00" & opc(3 downto 2);
                frd_we   <= '1';
                use_f    <= '1';
                use_x1   <= '0';
            when "1010011" =>
                is_fp <= '1';
                use_f <= '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        legal    := true;
                        fp_arith <= '1';
                        fp_op    <= "01" & f7(3 downto 2);
                        frd_we   <= '1';
                    when "0101100" =>
                        legal    := r2 = "00000";
                        fp_arith <= '1';
                        fp_op    <= "1000";
                        frd_we   <= '1';
                    when "0010000" =>
                        legal   := f3 = "000" or f3 = "001" or f3 = "010";
                        fp_misc <= '1';
                        frd_we  <= '1';
                    when "0010100" =>
                        legal   := f3 = "000" or f3 = "001";
                        fp_misc <= '1';
                        frd_we  <= '1';
                    when "1010000" =>
                        legal   := f3 = "000" or f3 = "001" or f3 = "010";
                        fp_misc <= '1';
                        wx      := '1';
                    when "1100000" =>
                        legal    := r2(4 downto 1) = "0000";
                        fp_arith <= '1';
                        wx       := '1';
                        if r2(0) = '0' then
                            fp_op <= "1011";
                        else
                            fp_op <= "1100";
                        end if;
                    when "1101000" =>
                        legal     := r2(4 downto 1) = "0000";
                        fp_arith  <= '1';
                        fp_from_x <= '1';
                        frd_we    <= '1';
                        if r2(0) = '0' then
                            fp_op <= "1001";
                        else
                            fp_op <= "1010";
                        end if;
                    when "1110000" =>
                        legal   := r2 = "00000" and (f3 = "000" or f3 = "001");
                        fp_misc <= '1';
                        wx      := '1';
                    when "1111000" =>
                        legal   := r2 = "00000" and f3 = "000";
                        fp_misc <= '1';
                        frd_we  <= '1';
                    when others => null;
                end case;
            when others => null;
        end case;

        if instr(11 downto 7) = "00000" then
            wx := '0';
        end if;
        rd_we <= wx;
        if legal then
            illegal <= '0';
        else
            illegal <= '1';
        end if;
    end process;
end rtl;

------------------------------------------------------------------------------
-- Top level: five-stage pipeline.
------------------------------------------------------------------------------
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
    subtype word_t is std_logic_vector(31 downto 0);
    constant ZERO_WORD : word_t := (others => '0');
    constant NOP_INSTR : word_t := x"00000013";

    type ctrl_t is record
        illegal   : std_logic;
        is_lui    : std_logic;
        is_auipc  : std_logic;
        is_jal    : std_logic;
        is_jalr   : std_logic;
        is_branch : std_logic;
        is_load   : std_logic;
        is_store  : std_logic;
        alu_imm   : std_logic;
        is_div    : std_logic;
        is_csr    : std_logic;
        is_ecall  : std_logic;
        is_ebreak : std_logic;
        is_mret   : std_logic;
        is_fp     : std_logic;
        fp_arith  : std_logic;
        fp_misc   : std_logic;
        fp_from_x : std_logic;
        fp_op     : std_logic_vector(3 downto 0);
        rd_we     : std_logic;
        frd_we    : std_logic;
    end record;
    constant CTRL_NOP : ctrl_t := (fp_op => "0000", others => '0');

    type ifid_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        comp  : std_logic;
    end record;
    constant IFID_NOP : ifid_t := (valid => '0', pc => ZERO_WORD, instr => NOP_INSTR,
                                   raw => ZERO_WORD, comp => '0');

    type idex_t is record
        valid : std_logic;
        pc    : word_t;
        instr : word_t;
        raw   : word_t;
        comp  : std_logic;
        ctrl  : ctrl_t;
        imm   : word_t;
        xa    : word_t;
        xb    : word_t;
        fa    : word_t;
        fb    : word_t;
        fc    : word_t;
    end record;
    constant IDEX_NOP : idex_t := (valid => '0', pc => ZERO_WORD, instr => NOP_INSTR,
                                   raw => ZERO_WORD, comp => '0', ctrl => CTRL_NOP,
                                   imm => ZERO_WORD, xa => ZERO_WORD, xb => ZERO_WORD,
                                   fa => ZERO_WORD, fb => ZERO_WORD, fc => ZERO_WORD);

    type exmem_t is record
        rd_we    : std_logic;
        frd_we   : std_logic;
        rd       : std_logic_vector(4 downto 0);
        is_load  : std_logic;
        is_store : std_logic;
        f3       : std_logic_vector(2 downto 0);
        result   : word_t;
        sdata    : word_t;
    end record;
    constant EXMEM_NOP : exmem_t := (rd_we => '0', frd_we => '0', rd => "00000",
                                     is_load => '0', is_store => '0', f3 => "000",
                                     result => ZERO_WORD, sdata => ZERO_WORD);

    type memwb_t is record
        rd_we  : std_logic;
        frd_we : std_logic;
        rd     : std_logic_vector(4 downto 0);
        data   : word_t;
    end record;
    constant MEMWB_NOP : memwb_t := (rd_we => '0', frd_we => '0', rd => "00000",
                                     data => ZERO_WORD);

    signal pc    : word_t;
    signal ifid  : ifid_t;
    signal idex  : idex_t;
    signal exmem : exmem_t;
    signal memwb : memwb_t;

    -- IF
    signal if_expanded : word_t;
    signal if_comp     : std_logic;
    signal if_instr    : word_t;
    signal if_raw      : word_t;
    signal if_next_pc  : word_t;

    -- ID
    signal id_ctrl   : ctrl_t;
    signal id_imm    : word_t;
    signal id_xa     : word_t;
    signal id_xb     : word_t;
    signal id_fa     : word_t;
    signal id_fb     : word_t;
    signal id_fc     : word_t;
    signal id_use_x1 : std_logic;
    signal id_use_x2 : std_logic;
    signal id_use_f  : std_logic;
    signal load_use  : std_logic;

    -- EX
    signal ex_xa        : word_t;
    signal ex_xb        : word_t;
    signal ex_fa        : word_t;
    signal ex_fb        : word_t;
    signal ex_fc        : word_t;
    signal ex_f3        : std_logic_vector(2 downto 0);
    signal ex_alu_b     : word_t;
    signal ex_alu       : word_t;
    signal ex_addr      : word_t;
    signal ex_link      : word_t;
    signal ex_taken     : std_logic;
    signal ex_result    : word_t;
    signal ex_sdata     : word_t;
    signal ex_rm        : std_logic_vector(2 downto 0);
    signal ex_trap      : std_logic;
    signal ex_cause     : std_logic_vector(3 downto 0);
    signal ex_tval      : word_t;
    signal ex_stall     : std_logic;
    signal ex_commit    : std_logic;
    signal ex_redirect  : std_logic;
    signal ex_target    : word_t;
    signal ex_flags     : std_logic_vector(4 downto 0);
    signal ex_fp_dirty  : std_logic;
    signal ex_mret      : std_logic;
    signal div_req      : std_logic;
    signal div_done     : std_logic;
    signal div_result   : word_t;
    signal fpu_req      : std_logic;
    signal fpu_done     : std_logic;
    signal fpu_a        : word_t;
    signal fpu_result   : word_t;
    signal fpu_flags    : std_logic_vector(4 downto 0);
    signal misc_result  : word_t;
    signal misc_flags   : std_logic_vector(4 downto 0);

    -- CSR
    signal csr_rdata   : word_t;
    signal csr_wdata   : word_t;
    signal csr_present : std_logic;
    signal csr_is_fp   : std_logic;
    signal csr_wants_w : std_logic;
    signal csr_we      : std_logic;
    signal frm         : std_logic_vector(2 downto 0);
    signal fs          : std_logic_vector(1 downto 0);
    signal mtvec       : word_t;
    signal mepc        : word_t;

    -- MEM
    signal mem_data : word_t;
begin
    ------------------------------------------------------------------ IF
    instr_addr <= pc;

    u_expand : entity work.rvc_expander
        port map(c => instr_data(15 downto 0), instr => if_expanded);

    process(all)
    begin
        if instr_data(1 downto 0) = "11" then
            if_comp    <= '0';
            if_instr   <= instr_data;
            if_raw     <= instr_data;
            if_next_pc <= std_logic_vector(unsigned(pc) + 4);
        else
            if_comp    <= '1';
            if_instr   <= if_expanded;
            if_raw     <= x"0000" & instr_data(15 downto 0);
            if_next_pc <= std_logic_vector(unsigned(pc) + 2);
        end if;
    end process;

    ------------------------------------------------------------------ ID
    u_decoder : entity work.decoder
        port map(
            instr     => ifid.instr,
            imm       => id_imm,
            illegal   => id_ctrl.illegal,
            is_lui    => id_ctrl.is_lui,
            is_auipc  => id_ctrl.is_auipc,
            is_jal    => id_ctrl.is_jal,
            is_jalr   => id_ctrl.is_jalr,
            is_branch => id_ctrl.is_branch,
            is_load   => id_ctrl.is_load,
            is_store  => id_ctrl.is_store,
            alu_imm   => id_ctrl.alu_imm,
            is_div    => id_ctrl.is_div,
            is_csr    => id_ctrl.is_csr,
            is_ecall  => id_ctrl.is_ecall,
            is_ebreak => id_ctrl.is_ebreak,
            is_mret   => id_ctrl.is_mret,
            is_fp     => id_ctrl.is_fp,
            fp_arith  => id_ctrl.fp_arith,
            fp_misc   => id_ctrl.fp_misc,
            fp_from_x => id_ctrl.fp_from_x,
            fp_op     => id_ctrl.fp_op,
            rd_we     => id_ctrl.rd_we,
            frd_we    => id_ctrl.frd_we,
            use_x1    => id_use_x1,
            use_x2    => id_use_x2,
            use_f     => id_use_f
        );

    u_xregs : entity work.int_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb.rd_we,
            waddr  => memwb.rd,
            wdata  => memwb.data,
            raddr1 => ifid.instr(19 downto 15),
            raddr2 => ifid.instr(24 downto 20),
            rdata1 => id_xa,
            rdata2 => id_xb
        );

    u_fregs : entity work.fp_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb.frd_we,
            waddr  => memwb.rd,
            wdata  => memwb.data,
            raddr1 => ifid.instr(19 downto 15),
            raddr2 => ifid.instr(24 downto 20),
            raddr3 => ifid.instr(31 downto 27),
            rdata1 => id_fa,
            rdata2 => id_fb,
            rdata3 => id_fc
        );

    process(all)
        variable rd : std_logic_vector(4 downto 0);
    begin
        rd       := idex.instr(11 downto 7);
        load_use <= '0';
        if ifid.valid = '1' and idex.valid = '1' and idex.ctrl.is_load = '1' then
            if idex.ctrl.rd_we = '1' then
                if (id_use_x1 = '1' and ifid.instr(19 downto 15) = rd)
                   or (id_use_x2 = '1' and ifid.instr(24 downto 20) = rd) then
                    load_use <= '1';
                end if;
            end if;
            if idex.ctrl.frd_we = '1' and id_use_f = '1' then
                if ifid.instr(19 downto 15) = rd or ifid.instr(24 downto 20) = rd
                   or ifid.instr(31 downto 27) = rd then
                    load_use <= '1';
                end if;
            end if;
        end if;
    end process;

    ------------------------------------------------------------------ EX
    -- Forwarding: EX/MEM has priority over MEM/WB
    process(all)
        variable r1 : std_logic_vector(4 downto 0);
        variable r2 : std_logic_vector(4 downto 0);
        variable r3 : std_logic_vector(4 downto 0);
    begin
        r1 := idex.instr(19 downto 15);
        r2 := idex.instr(24 downto 20);
        r3 := idex.instr(31 downto 27);

        ex_xa <= idex.xa;
        if exmem.rd_we = '1' and exmem.rd = r1 then
            ex_xa <= exmem.result;
        elsif memwb.rd_we = '1' and memwb.rd = r1 then
            ex_xa <= memwb.data;
        end if;

        ex_xb <= idex.xb;
        if exmem.rd_we = '1' and exmem.rd = r2 then
            ex_xb <= exmem.result;
        elsif memwb.rd_we = '1' and memwb.rd = r2 then
            ex_xb <= memwb.data;
        end if;

        ex_fa <= idex.fa;
        if exmem.frd_we = '1' and exmem.rd = r1 then
            ex_fa <= exmem.result;
        elsif memwb.frd_we = '1' and memwb.rd = r1 then
            ex_fa <= memwb.data;
        end if;

        ex_fb <= idex.fb;
        if exmem.frd_we = '1' and exmem.rd = r2 then
            ex_fb <= exmem.result;
        elsif memwb.frd_we = '1' and memwb.rd = r2 then
            ex_fb <= memwb.data;
        end if;

        ex_fc <= idex.fc;
        if exmem.frd_we = '1' and exmem.rd = r3 then
            ex_fc <= exmem.result;
        elsif memwb.frd_we = '1' and memwb.rd = r3 then
            ex_fc <= memwb.data;
        end if;
    end process;

    ex_f3    <= idex.instr(14 downto 12);
    ex_alu_b <= idex.imm when idex.ctrl.alu_imm = '1' else ex_xb;
    ex_addr  <= std_logic_vector(unsigned(ex_xa) + unsigned(idex.imm));
    ex_link  <= std_logic_vector(unsigned(idex.pc) + 2) when idex.comp = '1'
                else std_logic_vector(unsigned(idex.pc) + 4);
    ex_sdata <= ex_fb when idex.ctrl.is_fp = '1' else ex_xb;
    ex_rm    <= frm when ex_f3 = "111" else ex_f3;
    fpu_a    <= ex_xa when idex.ctrl.fp_from_x = '1' else ex_fa;

    u_alu : entity work.int_alu
        port map(
            is_imm => idex.ctrl.alu_imm,
            f7     => idex.instr(31 downto 25),
            f3     => ex_f3,
            a      => ex_xa,
            b      => ex_alu_b,
            result => ex_alu
        );

    u_div : entity work.int_divider
        port map(
            clk    => clk,
            rst    => rst,
            req    => div_req,
            op     => ex_f3(1 downto 0),
            a      => ex_xa,
            b      => ex_xb,
            done   => div_done,
            result => div_result
        );

    u_fpu : entity work.fpu_arith
        port map(
            clk    => clk,
            rst    => rst,
            req    => fpu_req,
            op     => idex.ctrl.fp_op,
            rm     => ex_rm,
            a      => fpu_a,
            b      => ex_fb,
            c      => ex_fc,
            done   => fpu_done,
            result => fpu_result,
            flags  => fpu_flags
        );

    u_misc : entity work.fpu_misc
        port map(
            f7     => idex.instr(31 downto 25),
            f3     => ex_f3,
            a      => ex_fa,
            b      => ex_fb,
            xa     => ex_xa,
            result => misc_result,
            flags  => misc_flags
        );

    u_csr : entity work.csr_unit
        port map(
            clk        => clk,
            rst        => rst,
            addr       => idex.instr(31 downto 20),
            rdata      => csr_rdata,
            present    => csr_present,
            is_fp      => csr_is_fp,
            we         => csr_we,
            wdata      => csr_wdata,
            trap       => ex_trap,
            trap_pc    => idex.pc,
            trap_cause => ex_cause,
            trap_val   => ex_tval,
            mret       => ex_mret,
            retire     => ex_commit,
            fp_flags   => ex_flags,
            fp_dirty   => ex_fp_dirty,
            frm_o      => frm,
            fs_o       => fs,
            mtvec_o    => mtvec,
            mepc_o     => mepc
        );

    -- CSR write value
    process(all)
        variable src : word_t;
    begin
        if ex_f3(2) = '1' then
            src := "000000000000000000000000000" & idex.instr(19 downto 15);
        else
            src := ex_xa;
        end if;
        case ex_f3(1 downto 0) is
            when "10"   => csr_wdata <= csr_rdata or src;
            when "11"   => csr_wdata <= csr_rdata and (not src);
            when others => csr_wdata <= src;
        end case;
        if ex_f3(1 downto 0) = "01" or idex.instr(19 downto 15) /= "00000" then
            csr_wants_w <= '1';
        else
            csr_wants_w <= '0';
        end if;
    end process;

    -- Synchronous exception detection
    process(all)
        variable ill        : boolean;
        variable misaligned : boolean;
    begin
        ill := idex.ctrl.illegal = '1';
        if idex.ctrl.is_fp = '1' and fs = "00" then
            ill := true;
        end if;
        if idex.ctrl.fp_arith = '1'
           and (ex_rm = "101" or ex_rm = "110" or ex_rm = "111") then
            ill := true;
        end if;
        if idex.ctrl.is_csr = '1' then
            if csr_present = '0'
               or (csr_wants_w = '1' and idex.instr(31 downto 30) = "11")
               or (csr_is_fp = '1' and fs = "00") then
                ill := true;
            end if;
        end if;

        misaligned := (ex_f3(1 downto 0) = "01" and ex_addr(0) = '1')
                      or (ex_f3(1 downto 0) = "10" and ex_addr(1 downto 0) /= "00");

        ex_trap  <= '0';
        ex_cause <= "0000";
        ex_tval  <= ZERO_WORD;
        if idex.valid = '1' then
            if ill then
                ex_trap  <= '1';
                ex_cause <= "0010";
                ex_tval  <= idex.raw;
            elsif idex.ctrl.is_ecall = '1' then
                ex_trap  <= '1';
                ex_cause <= "1011";
            elsif idex.ctrl.is_ebreak = '1' then
                ex_trap  <= '1';
                ex_cause <= "0011";
                ex_tval  <= idex.pc;
            elsif idex.ctrl.is_load = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0100";
                ex_tval  <= ex_addr;
            elsif idex.ctrl.is_store = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0110";
                ex_tval  <= ex_addr;
            end if;
        end if;
    end process;

    div_req   <= idex.valid and idex.ctrl.is_div and not ex_trap;
    fpu_req   <= idex.valid and idex.ctrl.fp_arith and not ex_trap;
    ex_stall  <= (div_req and not div_done) or (fpu_req and not fpu_done);
    ex_commit <= idex.valid and (not ex_trap) and (not ex_stall);
    csr_we    <= ex_commit and idex.ctrl.is_csr and csr_wants_w;
    ex_mret   <= ex_commit and idex.ctrl.is_mret;

    -- FP flag accrual and mstatus.FS tracking
    process(all)
        variable fl : std_logic_vector(4 downto 0);
    begin
        fl := "00000";
        if ex_commit = '1' then
            if idex.ctrl.fp_arith = '1' then
                fl := fpu_flags;
            elsif idex.ctrl.fp_misc = '1' then
                fl := misc_flags;
            end if;
        end if;
        ex_flags    <= fl;
        ex_fp_dirty <= '0';
        if fl /= "00000" or (ex_commit = '1' and idex.ctrl.frd_we = '1') then
            ex_fp_dirty <= '1';
        end if;
    end process;

    -- Branch condition
    process(all)
        variable cond : std_logic;
    begin
        cond := '0';
        case ex_f3(2 downto 1) is
            when "10" =>
                if signed(ex_xa) < signed(ex_xb) then
                    cond := '1';
                end if;
            when "11" =>
                if unsigned(ex_xa) < unsigned(ex_xb) then
                    cond := '1';
                end if;
            when others =>
                if ex_xa = ex_xb then
                    cond := '1';
                end if;
        end case;
        ex_taken <= cond xor ex_f3(0);
    end process;

    -- Next PC redirection: trap, MRET, jumps, taken branches
    process(all)
    begin
        ex_redirect <= '0';
        ex_target   <= std_logic_vector(unsigned(idex.pc) + unsigned(idex.imm));
        if ex_trap = '1' then
            ex_redirect <= '1';
            ex_target   <= mtvec(31 downto 2) & "00";
        elsif ex_commit = '1' then
            if idex.ctrl.is_mret = '1' then
                ex_redirect <= '1';
                ex_target   <= mepc;
            elsif idex.ctrl.is_jalr = '1' then
                ex_redirect <= '1';
                ex_target   <= ex_addr(31 downto 1) & '0';
            elsif idex.ctrl.is_jal = '1'
                  or (idex.ctrl.is_branch = '1' and ex_taken = '1') then
                ex_redirect <= '1';
            end if;
        end if;
    end process;

    -- Result selection (effective address for memory operations)
    process(all)
    begin
        if idex.ctrl.is_lui = '1' then
            ex_result <= idex.imm;
        elsif idex.ctrl.is_auipc = '1' then
            ex_result <= std_logic_vector(unsigned(idex.pc) + unsigned(idex.imm));
        elsif idex.ctrl.is_jal = '1' or idex.ctrl.is_jalr = '1' then
            ex_result <= ex_link;
        elsif idex.ctrl.is_load = '1' or idex.ctrl.is_store = '1' then
            ex_result <= ex_addr;
        elsif idex.ctrl.is_csr = '1' then
            ex_result <= csr_rdata;
        elsif idex.ctrl.is_div = '1' then
            ex_result <= div_result;
        elsif idex.ctrl.fp_arith = '1' then
            ex_result <= fpu_result;
        elsif idex.ctrl.fp_misc = '1' then
            ex_result <= misc_result;
        else
            ex_result <= ex_alu;
        end if;
    end process;

    ------------------------------------------------------------------ MEM
    data_write      <= exmem.is_store and not rst;
    data_addr       <= exmem.result when exmem.is_load = '1' or exmem.is_store = '1'
                       else ZERO_WORD;
    data_width      <= exmem.f3(1 downto 0) when exmem.is_load = '1' or exmem.is_store = '1'
                       else "10";
    data_write_data <= exmem.sdata;

    process(all)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case exmem.result(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;
        if exmem.result(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;
        mem_data <= exmem.result;
        if exmem.is_load = '1' then
            case exmem.f3 is
                when "000"  => mem_data <= std_logic_vector(resize(signed(byte_v), 32));
                when "001"  => mem_data <= std_logic_vector(resize(signed(half_v), 32));
                when "100"  => mem_data <= x"000000" & byte_v;
                when "101"  => mem_data <= x"0000" & half_v;
                when others => mem_data <= data_read_data;
            end case;
        end if;
    end process;

    ------------------------------------------------------------------ Pipeline registers
    process(clk, rst)
    begin
        if rst = '1' then
            pc    <= ZERO_WORD;
            ifid  <= IFID_NOP;
            idex  <= IDEX_NOP;
            exmem <= EXMEM_NOP;
            memwb <= MEMWB_NOP;
        elsif rising_edge(clk) then
            -- MEM/WB
            memwb.rd_we  <= exmem.rd_we;
            memwb.frd_we <= exmem.frd_we;
            memwb.rd     <= exmem.rd;
            memwb.data   <= mem_data;

            -- EX/MEM
            if ex_commit = '1' then
                exmem.rd_we    <= idex.ctrl.rd_we;
                exmem.frd_we   <= idex.ctrl.frd_we;
                exmem.rd       <= idex.instr(11 downto 7);
                exmem.is_load  <= idex.ctrl.is_load;
                exmem.is_store <= idex.ctrl.is_store;
                exmem.f3       <= ex_f3;
                exmem.result   <= ex_result;
                exmem.sdata    <= ex_sdata;
            else
                exmem <= EXMEM_NOP;
            end if;

            -- PC, IF/ID and ID/EX
            if ex_stall = '1' then
                -- Keep forwarded operands: their producers retire meanwhile
                idex.xa <= ex_xa;
                idex.xb <= ex_xb;
                idex.fa <= ex_fa;
                idex.fb <= ex_fb;
                idex.fc <= ex_fc;
            elsif ex_redirect = '1' then
                pc   <= ex_target;
                ifid <= IFID_NOP;
                idex <= IDEX_NOP;
            elsif load_use = '1' then
                idex <= IDEX_NOP;
            else
                pc         <= if_next_pc;
                ifid.valid <= '1';
                ifid.pc    <= pc;
                ifid.instr <= if_instr;
                ifid.raw   <= if_raw;
                ifid.comp  <= if_comp;
                if ifid.valid = '1' then
                    idex.valid <= '1';
                    idex.pc    <= ifid.pc;
                    idex.instr <= ifid.instr;
                    idex.raw   <= ifid.raw;
                    idex.comp  <= ifid.comp;
                    idex.ctrl  <= id_ctrl;
                    idex.imm   <= id_imm;
                    idex.xa    <= id_xa;
                    idex.xb    <= id_xb;
                    idex.fa    <= id_fa;
                    idex.fb    <= id_fb;
                    idex.fc    <= id_fc;
                else
                    idex <= IDEX_NOP;
                end if;
            end if;
        end if;
    end process;
end rtl;
