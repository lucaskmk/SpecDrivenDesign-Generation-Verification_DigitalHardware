-- RV32IMFCB_Zicond_Zicsr five-stage pipelined CPU (IF / ID / EX / MEM / WB).
-- All architectural CSR side effects and all traps are committed in EX, so an
-- instruction in EX is never squashed by an older one and CSR state is exact.

--------------------------------------------------------------------------------
-- RV32C (Zca + Zcf) combinational decompressor
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decompressor is
    port(
        instr_in  : in  std_logic_vector(31 downto 0);
        instr_out : out std_logic_vector(31 downto 0);
        is_c      : out std_logic;
        illegal   : out std_logic
    );
end decompressor;

architecture rtl of decompressor is
begin
    process(all)
        variable ci     : std_logic_vector(15 downto 0);
        variable o      : std_logic_vector(31 downto 0);
        variable ill    : std_logic;
        variable rdp    : std_logic_vector(4 downto 0);
        variable rsp    : std_logic_vector(4 downto 0);
        variable rd     : std_logic_vector(4 downto 0);
        variable rs2    : std_logic_vector(4 downto 0);
        variable imm6   : std_logic_vector(5 downto 0);
        variable simm12 : std_logic_vector(11 downto 0);
        variable uimm   : std_logic_vector(11 downto 0);
        variable imm10  : std_logic_vector(9 downto 0);
        variable j12    : std_logic_vector(11 downto 0);
        variable jimm   : std_logic_vector(20 downto 0);
        variable b9     : std_logic_vector(8 downto 0);
        variable bimm   : std_logic_vector(12 downto 0);
        variable f3     : std_logic_vector(2 downto 0);
        variable quad   : std_logic_vector(1 downto 0);
        variable sub2   : std_logic_vector(1 downto 0);
    begin
        ci     := instr_in(15 downto 0);
        o      := (others => '0');
        ill    := '0';
        rdp    := "01" & ci(4 downto 2);
        rsp    := "01" & ci(9 downto 7);
        rd     := ci(11 downto 7);
        rs2    := ci(6 downto 2);
        imm6   := ci(12) & ci(6 downto 2);
        simm12 := std_logic_vector(resize(signed(imm6), 12));
        uimm   := (others => '0');
        imm10  := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        j12    := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11)
                  & ci(5 downto 3) & '0';
        jimm   := std_logic_vector(resize(signed(j12), 21));
        b9     := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        bimm   := std_logic_vector(resize(signed(b9), 13));
        f3     := ci(15 downto 13);
        quad   := ci(1 downto 0);
        sub2   := ci(6 downto 5);

        case quad is
            when "00" =>
                uimm := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                case f3 is
                    when "000" =>
                        uimm := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        o := uimm & "00010" & "000" & rdp & "0010011";
                        if ci(12 downto 5) = "00000000" then
                            ill := '1';
                        end if;
                    when "010" =>
                        o := uimm & rsp & "010" & rdp & "0000011";
                    when "011" =>
                        o := uimm & rsp & "010" & rdp & "0000111";
                    when "110" =>
                        o := uimm(11 downto 5) & rdp & rsp & "010" & uimm(4 downto 0) & "0100011";
                    when "111" =>
                        o := uimm(11 downto 5) & rdp & rsp & "010" & uimm(4 downto 0) & "0100111";
                    when others =>
                        ill := '1';
                end case;

            when "01" =>
                case f3 is
                    when "000" =>
                        o := simm12 & rd & "000" & rd & "0010011";
                    when "001" =>
                        o := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12)
                             & "00001" & "1101111";
                    when "010" =>
                        o := simm12 & "00000" & "000" & rd & "0010011";
                    when "011" =>
                        if imm6 = "000000" then
                            ill := '1';
                        elsif rd = "00010" then
                            o := std_logic_vector(resize(signed(imm10), 12))
                                 & "00010" & "000" & "00010" & "0010011";
                        else
                            o := std_logic_vector(resize(signed(imm6), 20)) & rd & "0110111";
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                o := "0000000" & rs2 & rsp & "101" & rsp & "0010011";
                                ill := ci(12);
                            when "01" =>
                                o := "0100000" & rs2 & rsp & "101" & rsp & "0010011";
                                ill := ci(12);
                            when "10" =>
                                o := simm12 & rsp & "111" & rsp & "0010011";
                            when others =>
                                ill := ci(12);
                                case sub2 is
                                    when "00" =>
                                        o := "0100000" & rdp & rsp & "000" & rsp & "0110011";
                                    when "01" =>
                                        o := "0000000" & rdp & rsp & "100" & rsp & "0110011";
                                    when "10" =>
                                        o := "0000000" & rdp & rsp & "110" & rsp & "0110011";
                                    when others =>
                                        o := "0000000" & rdp & rsp & "111" & rsp & "0110011";
                                end case;
                        end case;
                    when "101" =>
                        o := jimm(20) & jimm(10 downto 1) & jimm(11) & jimm(19 downto 12)
                             & "00000" & "1101111";
                    when "110" =>
                        o := bimm(12) & bimm(10 downto 5) & "00000" & rsp & "000"
                             & bimm(4 downto 1) & bimm(11) & "1100011";
                    when others =>
                        o := bimm(12) & bimm(10 downto 5) & "00000" & rsp & "001"
                             & bimm(4 downto 1) & bimm(11) & "1100011";
                end case;

            when "10" =>
                case f3 is
                    when "000" =>
                        o := "0000000" & rs2 & rd & "001" & rd & "0010011";
                        ill := ci(12);
                    when "010" =>
                        uimm := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        o := uimm & "00010" & "010" & rd & "0000011";
                        if rd = "00000" then
                            ill := '1';
                        end if;
                    when "011" =>
                        uimm := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        o := uimm & "00010" & "010" & rd & "0000111";
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 = "00000" then
                                o := x"000" & rd & "000" & "00000" & "1100111";
                                if rd = "00000" then
                                    ill := '1';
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
                        uimm := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        o := uimm(11 downto 5) & rs2 & "00010" & "010" & uimm(4 downto 0) & "0100011";
                    when "111" =>
                        uimm := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";
                        o := uimm(11 downto 5) & rs2 & "00010" & "010" & uimm(4 downto 0) & "0100111";
                    when others =>
                        ill := '1';
                end case;

            when others =>
                o := instr_in;
        end case;

        instr_out <= o;
        illegal   <= ill;
        if quad = "11" then
            is_c <= '0';
        else
            is_c <= '1';
        end if;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- Integer register file: 2 read ports, 1 write port, WB->ID bypass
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
end int_regfile;

architecture rtl of int_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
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

--------------------------------------------------------------------------------
-- FP register file: 3 read ports, 1 write port, WB->ID bypass, f0 is writable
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
end fp_regfile;

architecture rtl of fp_regfile is
    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);
    signal regs : reg_array_t := (others => (others => '0'));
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

--------------------------------------------------------------------------------
-- Integer ALU: RV32I + MUL* + Zba/Zbb/Zbs + Zicond
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
    port(
        op     : in  integer range 0 to 63;
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0)
    );
end alu;

architecture rtl of alu is
    constant ALU_ADD    : integer := 0;
    constant ALU_SUB    : integer := 1;
    constant ALU_SLL    : integer := 2;
    constant ALU_SLT    : integer := 3;
    constant ALU_SLTU   : integer := 4;
    constant ALU_XOR    : integer := 5;
    constant ALU_SRL    : integer := 6;
    constant ALU_SRA    : integer := 7;
    constant ALU_OR     : integer := 8;
    constant ALU_AND    : integer := 9;
    constant ALU_MUL    : integer := 10;
    constant ALU_MULH   : integer := 11;
    constant ALU_MULHSU : integer := 12;
    constant ALU_MULHU  : integer := 13;
    constant ALU_SH1ADD : integer := 14;
    constant ALU_SH2ADD : integer := 15;
    constant ALU_SH3ADD : integer := 16;
    constant ALU_ANDN   : integer := 17;
    constant ALU_ORN    : integer := 18;
    constant ALU_XNOR   : integer := 19;
    constant ALU_MIN    : integer := 20;
    constant ALU_MINU   : integer := 21;
    constant ALU_MAX    : integer := 22;
    constant ALU_MAXU   : integer := 23;
    constant ALU_ZEXTH  : integer := 24;
    constant ALU_ROL    : integer := 25;
    constant ALU_ROR    : integer := 26;
    constant ALU_CLZ    : integer := 27;
    constant ALU_CTZ    : integer := 28;
    constant ALU_CPOP   : integer := 29;
    constant ALU_SEXTB  : integer := 30;
    constant ALU_SEXTH  : integer := 31;
    constant ALU_ORCB   : integer := 32;
    constant ALU_REV8   : integer := 33;
    constant ALU_BCLR   : integer := 34;
    constant ALU_BEXT   : integer := 35;
    constant ALU_BINV   : integer := 36;
    constant ALU_BSET   : integer := 37;
    constant ALU_CZEQZ  : integer := 38;
    constant ALU_CZNEZ  : integer := 39;
    constant ALU_PASSB  : integer := 40;

    signal mul_a : signed(32 downto 0);
    signal mul_b : signed(32 downto 0);
    signal prod  : signed(65 downto 0);
begin
    process(all)
        variable sa : std_logic;
        variable sb : std_logic;
    begin
        sa := '0';
        sb := '0';
        if op = ALU_MULH or op = ALU_MULHSU then
            sa := a(31);
        end if;
        if op = ALU_MULH then
            sb := b(31);
        end if;
        mul_a <= signed(std_logic_vector'(sa & a));
        mul_b <= signed(std_logic_vector'(sb & b));
    end process;

    prod <= mul_a * mul_b;

    process(all)
        variable r      : std_logic_vector(31 downto 0);
        variable sh     : integer range 0 to 31;
        variable mask   : std_logic_vector(31 downto 0);
        variable lts    : boolean;
        variable ltu    : boolean;
        variable cnt    : integer range 0 to 32;
    begin
        r    := (others => '0');
        sh   := to_integer(unsigned(b(4 downto 0)));
        mask := std_logic_vector(shift_left(to_unsigned(1, 32), sh));
        lts  := signed(a) < signed(b);
        ltu  := unsigned(a) < unsigned(b);
        cnt  := 0;

        case op is
            when ALU_ADD =>
                r := std_logic_vector(unsigned(a) + unsigned(b));
            when ALU_SUB =>
                r := std_logic_vector(unsigned(a) - unsigned(b));
            when ALU_SLL =>
                r := std_logic_vector(shift_left(unsigned(a), sh));
            when ALU_SLT =>
                if lts then
                    r(0) := '1';
                end if;
            when ALU_SLTU =>
                if ltu then
                    r(0) := '1';
                end if;
            when ALU_XOR =>
                r := a xor b;
            when ALU_SRL =>
                r := std_logic_vector(shift_right(unsigned(a), sh));
            when ALU_SRA =>
                r := std_logic_vector(shift_right(signed(a), sh));
            when ALU_OR =>
                r := a or b;
            when ALU_AND =>
                r := a and b;
            when ALU_MUL =>
                r := std_logic_vector(prod(31 downto 0));
            when ALU_MULH | ALU_MULHSU | ALU_MULHU =>
                r := std_logic_vector(prod(63 downto 32));
            when ALU_SH1ADD =>
                r := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
            when ALU_SH2ADD =>
                r := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
            when ALU_SH3ADD =>
                r := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
            when ALU_ANDN =>
                r := a and (not b);
            when ALU_ORN =>
                r := a or (not b);
            when ALU_XNOR =>
                r := not (a xor b);
            when ALU_MIN =>
                if lts then
                    r := a;
                else
                    r := b;
                end if;
            when ALU_MINU =>
                if ltu then
                    r := a;
                else
                    r := b;
                end if;
            when ALU_MAX =>
                if lts then
                    r := b;
                else
                    r := a;
                end if;
            when ALU_MAXU =>
                if ltu then
                    r := b;
                else
                    r := a;
                end if;
            when ALU_ZEXTH =>
                r := x"0000" & a(15 downto 0);
            when ALU_ROL =>
                r := std_logic_vector(rotate_left(unsigned(a), sh));
            when ALU_ROR =>
                r := std_logic_vector(rotate_right(unsigned(a), sh));
            when ALU_CLZ =>
                cnt := 32;
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        cnt := 31 - i;
                    end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when ALU_CTZ =>
                cnt := 32;
                for i in 31 downto 0 loop
                    if a(i) = '1' then
                        cnt := i;
                    end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when ALU_CPOP =>
                for i in 0 to 31 loop
                    if a(i) = '1' then
                        cnt := cnt + 1;
                    end if;
                end loop;
                r := std_logic_vector(to_unsigned(cnt, 32));
            when ALU_SEXTB =>
                r := std_logic_vector(resize(signed(a(7 downto 0)), 32));
            when ALU_SEXTH =>
                r := std_logic_vector(resize(signed(a(15 downto 0)), 32));
            when ALU_ORCB =>
                for i in 0 to 3 loop
                    if a(8*i+7 downto 8*i) /= x"00" then
                        r(8*i+7 downto 8*i) := x"FF";
                    end if;
                end loop;
            when ALU_REV8 =>
                r := a(7 downto 0) & a(15 downto 8) & a(23 downto 16) & a(31 downto 24);
            when ALU_BCLR =>
                r := a and (not mask);
            when ALU_BEXT =>
                r(0) := a(sh);
            when ALU_BINV =>
                r := a xor mask;
            when ALU_BSET =>
                r := a or mask;
            when ALU_CZEQZ =>
                if b /= x"00000000" then
                    r := a;
                end if;
            when ALU_CZNEZ =>
                if b = x"00000000" then
                    r := a;
                end if;
            when ALU_PASSB =>
                r := b;
            when others =>
                r := (others => '0');
        end case;
        result <= r;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- Iterative integer divider (restoring, 1 bit per cycle)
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
        is_rem    : in  std_logic;
        a         : in  std_logic_vector(31 downto 0);
        b         : in  std_logic_vector(31 downto 0);
        busy      : out std_logic;
        done      : out std_logic;
        result    : out std_logic_vector(31 downto 0)
    );
end int_divider;

architecture rtl of int_divider is
    type state_t is (S_IDLE, S_RUN, S_DONE);
    signal state   : state_t := S_IDLE;
    signal cnt     : integer range 0 to 31 := 0;
    signal quo     : unsigned(31 downto 0) := (others => '0');
    signal remd    : unsigned(31 downto 0) := (others => '0');
    signal dvs     : unsigned(31 downto 0) := (others => '0');
    signal neg_q   : std_logic := '0';
    signal neg_r   : std_logic := '0';
    signal sel_rem : std_logic := '0';
begin
    process(clk, rst)
        variable t : unsigned(32 downto 0);
    begin
        if rst = '1' then
            state   <= S_IDLE;
            cnt     <= 0;
            quo     <= (others => '0');
            remd    <= (others => '0');
            dvs     <= (others => '0');
            neg_q   <= '0';
            neg_r   <= '0';
            sel_rem <= '0';
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        state   <= S_RUN;
                        cnt     <= 31;
                        remd    <= (others => '0');
                        sel_rem <= is_rem;
                        quo     <= unsigned(a);
                        dvs     <= unsigned(b);
                        neg_q   <= '0';
                        neg_r   <= '0';
                        if is_signed = '1' then
                            if a(31) = '1' then
                                quo   <= unsigned(not a) + 1;
                                neg_r <= '1';
                            end if;
                            if b(31) = '1' then
                                dvs <= unsigned(not b) + 1;
                            end if;
                            if b /= x"00000000" then
                                neg_q <= a(31) xor b(31);
                            end if;
                        end if;
                    end if;
                when S_RUN =>
                    t := remd & quo(31);
                    if t >= resize(dvs, 33) then
                        t   := t - resize(dvs, 33);
                        quo <= quo(30 downto 0) & '1';
                    else
                        quo <= quo(30 downto 0) & '0';
                    end if;
                    remd <= t(31 downto 0);
                    if cnt = 0 then
                        state <= S_DONE;
                    else
                        cnt <= cnt - 1;
                    end if;
                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;

    busy <= '1' when state = S_RUN else '0';
    done <= '1' when state = S_DONE else '0';

    process(all)
    begin
        if sel_rem = '1' then
            if neg_r = '1' then
                result <= std_logic_vector((not remd) + 1);
            else
                result <= std_logic_vector(remd);
            end if;
        else
            if neg_q = '1' then
                result <= std_logic_vector((not quo) + 1);
            else
                result <= std_logic_vector(quo);
            end if;
        end if;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- Single-cycle FP operations: sign injection, min/max, compare, class, moves
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_simple is
    port(
        op     : in  integer range 0 to 15;
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        x      : in  std_logic_vector(31 downto 0);
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_simple;

architecture rtl of fpu_simple is
    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
begin
    process(all)
        variable r         : std_logic_vector(31 downto 0);
        variable f         : std_logic_vector(4 downto 0);
        variable a_nan     : boolean;
        variable b_nan     : boolean;
        variable a_snan    : boolean;
        variable b_snan    : boolean;
        variable both_zero : boolean;
        variable lt_raw    : boolean;
        variable is_eq     : boolean;
        variable e_ones    : boolean;
        variable e_zero    : boolean;
        variable f_zero    : boolean;
    begin
        r := (others => '0');
        f := (others => '0');
        a_nan     := a(30 downto 23) = x"FF" and unsigned(a(22 downto 0)) /= 0;
        b_nan     := b(30 downto 23) = x"FF" and unsigned(b(22 downto 0)) /= 0;
        a_snan    := a_nan and a(22) = '0';
        b_snan    := b_nan and b(22) = '0';
        both_zero := unsigned(a(30 downto 0)) = 0 and unsigned(b(30 downto 0)) = 0;
        is_eq     := (a = b) or both_zero;
        e_ones    := a(30 downto 23) = x"FF";
        e_zero    := a(30 downto 23) = x"00";
        f_zero    := unsigned(a(22 downto 0)) = 0;
        if a(31) /= b(31) then
            lt_raw := a(31) = '1';
        elsif a(31) = '0' then
            lt_raw := unsigned(a(30 downto 0)) < unsigned(b(30 downto 0));
        else
            lt_raw := unsigned(a(30 downto 0)) > unsigned(b(30 downto 0));
        end if;

        case op is
            when 0 =>
                r := b(31) & a(30 downto 0);
            when 1 =>
                r := (not b(31)) & a(30 downto 0);
            when 2 =>
                r := (a(31) xor b(31)) & a(30 downto 0);
            when 3 | 4 =>
                if a_snan or b_snan then
                    f(4) := '1';
                end if;
                if a_nan and b_nan then
                    r := QNAN;
                elsif a_nan then
                    r := b;
                elsif b_nan then
                    r := a;
                elsif lt_raw = (op = 3) then
                    r := a;
                else
                    r := b;
                end if;
            when 5 =>
                if a_snan or b_snan then
                    f(4) := '1';
                end if;
                if is_eq and not a_nan and not b_nan then
                    r(0) := '1';
                end if;
            when 6 =>
                if a_nan or b_nan then
                    f(4) := '1';
                elsif lt_raw and not both_zero then
                    r(0) := '1';
                end if;
            when 7 =>
                if a_nan or b_nan then
                    f(4) := '1';
                elsif lt_raw or is_eq then
                    r(0) := '1';
                end if;
            when 8 =>
                r := a;
            when 9 =>
                r := x;
            when 10 =>
                if a_nan then
                    if a_snan then
                        r(8) := '1';
                    else
                        r(9) := '1';
                    end if;
                elsif e_ones then
                    if a(31) = '1' then
                        r(0) := '1';
                    else
                        r(7) := '1';
                    end if;
                elsif e_zero and f_zero then
                    if a(31) = '1' then
                        r(3) := '1';
                    else
                        r(4) := '1';
                    end if;
                elsif e_zero then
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
                r := (others => '0');
        end case;
        result <= r;
        flags  <= f;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- Multicycle FP arithmetic: fused multiply-add, add, mul, div, sqrt, conversions
-- op: 0 FMADD 1 FMSUB 2 FNMSUB 3 FNMADD 4 FADD 5 FSUB 6 FMUL 7 FDIV 8 FSQRT
--     9 FCVT.W.S 10 FCVT.WU.S 11 FCVT.S.W 12 FCVT.S.WU
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity fpu_arith is
    port(
        clk    : in  std_logic;
        rst    : in  std_logic;
        start  : in  std_logic;
        op     : in  integer range 0 to 15;
        rm     : in  std_logic_vector(2 downto 0);
        a      : in  std_logic_vector(31 downto 0);
        b      : in  std_logic_vector(31 downto 0);
        c      : in  std_logic_vector(31 downto 0);
        x      : in  std_logic_vector(31 downto 0);
        busy   : out std_logic;
        done   : out std_logic;
        result : out std_logic_vector(31 downto 0);
        flags  : out std_logic_vector(4 downto 0)
    );
end fpu_arith;

architecture rtl of fpu_arith is
    constant QNAN : std_logic_vector(31 downto 0) := x"7FC00000";
    constant ONE  : std_logic_vector(31 downto 0) := x"3F800000";

    type state_t is (S_IDLE, S_UNPACK, S_EXEC, S_ALIGN, S_ADD, S_ITER, S_ITEND,
                     S_NORM, S_DENORM, S_ROUND, S_CVT, S_DONE);

    subtype exp_t is integer range -1024 to 1023;

    type fp_t is record
        sign : std_logic;
        exp  : exp_t;
        man  : unsigned(23 downto 0);
        zero : boolean;
        inf  : boolean;
        nan  : boolean;
        snan : boolean;
    end record;

    constant FP_ZERO : fp_t := (
        sign => '0', exp => 0, man => (others => '0'),
        zero => true, inf => false, nan => false, snan => false);

    function clz(v : unsigned) return natural is
        variable n : natural;
    begin
        n := v'length;
        for i in v'low to v'high loop
            if v(i) = '1' then
                n := v'high - i;
            end if;
        end loop;
        return n;
    end function;

    -- Logical right shift that ORs every lost bit into the result LSB
    function shr_jam(v : unsigned; n : natural) return unsigned is
        variable src : unsigned(v'length - 1 downto 0);
        variable r   : unsigned(v'length - 1 downto 0);
    begin
        src := v;
        if n >= v'length then
            r := (others => '0');
            if src /= 0 then
                r(0) := '1';
            end if;
        else
            r := shift_right(src, n);
            if shift_left(r, n) /= src then
                r(0) := '1';
            end if;
        end if;
        return r;
    end function;

    function unpack(v : std_logic_vector(31 downto 0)) return fp_t is
        variable r  : fp_t;
        variable m  : unsigned(23 downto 0);
        variable lz : natural range 0 to 24;
        variable e  : integer range 0 to 255;
    begin
        r      := FP_ZERO;
        e      := to_integer(unsigned(v(30 downto 23)));
        r.sign := v(31);
        r.zero := false;
        if e = 0 then
            m      := '0' & unsigned(v(22 downto 0));
            lz     := clz(m);
            r.man  := shift_left(m, lz);
            r.exp  := -126 - lz;
            r.zero := m = 0;
        else
            r.man := '1' & unsigned(v(22 downto 0));
            r.exp := e - 127;
        end if;
        if e = 255 then
            r.inf  := unsigned(v(22 downto 0)) = 0;
            r.nan  := unsigned(v(22 downto 0)) /= 0;
            r.snan := unsigned(v(22 downto 0)) /= 0 and v(22) = '0';
        end if;
        return r;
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

    function any_set(v : unsigned) return std_logic is
    begin
        if v /= 0 then
            return '1';
        end if;
        return '0';
    end function;

    signal state    : state_t := S_IDLE;
    signal r_op     : integer range 0 to 15 := 0;
    signal r_rm     : std_logic_vector(2 downto 0) := "000";
    signal r_a      : std_logic_vector(31 downto 0) := (others => '0');
    signal r_b      : std_logic_vector(31 downto 0) := (others => '0');
    signal r_c      : std_logic_vector(31 downto 0) := (others => '0');
    signal r_x      : std_logic_vector(31 downto 0) := (others => '0');
    signal ua       : fp_t := FP_ZERO;
    signal ub       : fp_t := FP_ZERO;
    signal uc       : fp_t := FP_ZERO;
    signal prod     : unsigned(47 downto 0) := (others => '0');
    signal pexp     : exp_t := 0;
    signal psign    : std_logic := '0';
    signal opx      : unsigned(51 downto 0) := (others => '0');
    signal opy      : unsigned(51 downto 0) := (others => '0');
    signal sx       : std_logic := '0';
    signal sy       : std_logic := '0';
    signal mag      : unsigned(51 downto 0) := (others => '0');
    signal sgn      : std_logic := '0';
    signal ex       : exp_t := 0;  -- exponent weight of mag(51)
    signal is_sub   : std_logic := '0';
    signal tiny     : std_logic := '0';
    signal fix      : unsigned(55 downto 0) := (others => '0');
    signal cnt      : integer range 0 to 31 := 0;
    signal it_rem   : unsigned(29 downto 0) := (others => '0');
    signal it_q     : unsigned(26 downto 0) := (others => '0');
    signal it_rad   : unsigned(51 downto 0) := (others => '0');
    signal r_result : std_logic_vector(31 downto 0) := (others => '0');
    signal r_flags  : std_logic_vector(4 downto 0) := (others => '0');
begin
    busy   <= '0' when state = S_IDLE or state = S_DONE else '1';
    done   <= '1' when state = S_DONE else '0';
    result <= r_result;
    flags  <= r_flags;

    process(clk, rst)
        variable ps      : std_logic;
        variable d       : integer range -2048 to 2047;
        variable pf      : unsigned(51 downto 0);
        variable cf      : unsigned(51 downto 0);
        variable lz      : natural range 0 to 52;
        variable inc     : std_logic;
        variable g       : std_logic;
        variable s       : std_logic;
        variable packed  : unsigned(30 downto 0);
        variable eb      : unsigned(7 downto 0);
        variable ovf     : boolean;
        variable to_inf  : boolean;
        variable t       : unsigned(29 downto 0);
        variable trial   : unsigned(29 downto 0);
        variable rad25   : unsigned(24 downto 0);
        variable ival    : unsigned(32 downto 0);
        variable imag    : unsigned(31 downto 0);
        variable bad     : boolean;
        variable any_nan : boolean;
        variable any_sn  : boolean;
    begin
        if rst = '1' then
            state    <= S_IDLE;
            r_op     <= 0;
            r_rm     <= "000";
            r_a      <= (others => '0');
            r_b      <= (others => '0');
            r_c      <= (others => '0');
            r_x      <= (others => '0');
            ua       <= FP_ZERO;
            ub       <= FP_ZERO;
            uc       <= FP_ZERO;
            prod     <= (others => '0');
            pexp     <= 0;
            psign    <= '0';
            opx      <= (others => '0');
            opy      <= (others => '0');
            sx       <= '0';
            sy       <= '0';
            mag      <= (others => '0');
            sgn      <= '0';
            ex       <= 0;
            is_sub   <= '0';
            tiny     <= '0';
            fix      <= (others => '0');
            cnt      <= 0;
            it_rem   <= (others => '0');
            it_q     <= (others => '0');
            it_rad   <= (others => '0');
            r_result <= (others => '0');
            r_flags  <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when S_IDLE =>
                    if start = '1' then
                        state   <= S_UNPACK;
                        r_op    <= op;
                        r_rm    <= rm;
                        r_x     <= x;
                        r_a     <= a;
                        r_b     <= b;
                        r_c     <= c;
                        r_flags <= (others => '0');
                        case op is
                            when 0 =>
                                null;
                            when 1 =>
                                r_c(31) <= not c(31);
                            when 2 =>
                                r_a(31) <= not a(31);
                            when 3 =>
                                r_a(31) <= not a(31);
                                r_c(31) <= not c(31);
                            when 4 =>
                                r_b <= ONE;
                                r_c <= b;
                            when 5 =>
                                r_b <= ONE;
                                r_c <= (not b(31)) & b(30 downto 0);
                            when 6 =>
                                -- zero addend carrying the product sign
                                r_c     <= (others => '0');
                                r_c(31) <= a(31) xor b(31);
                            when 7 =>
                                r_c <= (others => '0');
                            when others =>
                                r_b <= ONE;
                                r_c <= (others => '0');
                        end case;
                    end if;

                when S_UNPACK =>
                    ua    <= unpack(r_a);
                    ub    <= unpack(r_b);
                    uc    <= unpack(r_c);
                    state <= S_EXEC;

                when S_EXEC =>
                    ps      := ua.sign xor ub.sign;
                    psign   <= ps;
                    prod    <= ua.man * ub.man;
                    pexp    <= ua.exp + ub.exp;
                    any_nan := ua.nan or ub.nan or uc.nan;
                    any_sn  := ua.snan or ub.snan or uc.snan;
                    case r_op is
                        when 0 | 1 | 2 | 3 | 4 | 5 | 6 =>
                            state <= S_DONE;
                            if any_sn or (ua.inf and ub.zero) or (ua.zero and ub.inf) then
                                r_result   <= QNAN;
                                r_flags(4) <= '1';
                            elsif any_nan then
                                r_result <= QNAN;
                            elsif ua.inf or ub.inf then
                                if uc.inf and uc.sign /= ps then
                                    r_result   <= QNAN;
                                    r_flags(4) <= '1';
                                else
                                    r_result <= ps & x"FF" & "000" & x"00000";
                                end if;
                            elsif uc.inf then
                                r_result <= uc.sign & x"FF" & "000" & x"00000";
                            else
                                state <= S_ALIGN;
                            end if;

                        when 7 =>
                            state <= S_DONE;
                            sgn   <= ps;
                            if any_sn or (ua.inf and ub.inf)
                               or (ua.zero and ub.zero) then
                                r_result   <= QNAN;
                                r_flags(4) <= '1';
                            elsif any_nan then
                                r_result <= QNAN;
                            elsif ua.inf then
                                r_result <= ps & x"FF" & "000" & x"00000";
                            elsif ub.zero then
                                r_result   <= ps & x"FF" & "000" & x"00000";
                                r_flags(3) <= '1';
                            elsif ua.zero or ub.inf then
                                r_result     <= (others => '0');
                                r_result(31) <= ps;
                            else
                                it_rem <= resize(ua.man, 30);
                                it_q   <= (others => '0');
                                cnt    <= 26;
                                ex     <= ua.exp - ub.exp;
                                state  <= S_ITER;
                            end if;

                        when 8 =>
                            state <= S_DONE;
                            sgn   <= '0';
                            if ua.snan then
                                r_result   <= QNAN;
                                r_flags(4) <= '1';
                            elsif ua.nan then
                                r_result <= QNAN;
                            elsif ua.zero then
                                r_result <= r_a;
                            elsif ua.sign = '1' then
                                r_result   <= QNAN;
                                r_flags(4) <= '1';
                            elsif ua.inf then
                                r_result <= r_a;
                            else
                                if (ua.exp mod 2) = 1 then
                                    rad25 := ua.man & '0';
                                    ex    <= (ua.exp - 1) / 2;
                                else
                                    rad25 := '0' & ua.man;
                                    ex    <= ua.exp / 2;
                                end if;
                                it_rad               <= (others => '0');
                                it_rad(51 downto 27) <= rad25;
                                it_rem               <= (others => '0');
                                it_q                 <= (others => '0');
                                cnt                  <= 25;
                                state                <= S_ITER;
                            end if;

                        when 9 | 10 =>
                            if ua.nan or ua.exp >= 32 then
                                state      <= S_DONE;
                                r_flags(4) <= '1';
                                if ua.nan or ua.sign = '0' then
                                    if r_op = 9 then
                                        r_result <= x"7FFFFFFF";
                                    else
                                        r_result <= x"FFFFFFFF";
                                    end if;
                                else
                                    if r_op = 9 then
                                        r_result <= x"80000000";
                                    else
                                        r_result <= x"00000000";
                                    end if;
                                end if;
                            else
                                fix   <= shr_jam(ua.man & x"00000000", 31 - ua.exp);
                                state <= S_CVT;
                            end if;

                        when others =>
                            imag := unsigned(r_x);
                            sgn  <= '0';
                            if r_op = 11 and r_x(31) = '1' then
                                imag := unsigned(not r_x) + 1;
                                sgn  <= '1';
                            end if;
                            mag   <= imag & x"00000";
                            ex    <= 31;
                            state <= S_NORM;
                    end case;

                when S_ALIGN =>
                    pf := '0' & prod & "000";
                    cf := (others => '0');
                    cf(49 downto 26) := uc.man;
                    d  := pexp - uc.exp;
                    if ua.zero or ub.zero then
                        opx <= cf;
                        opy <= (others => '0');
                        sx  <= uc.sign;
                        sy  <= psign;
                        ex  <= uc.exp + 2;
                    elsif uc.zero then
                        opx <= pf;
                        opy <= (others => '0');
                        sx  <= psign;
                        sy  <= uc.sign;
                        ex  <= pexp + 2;
                    elsif d >= 0 then
                        opx <= pf;
                        opy <= shr_jam(cf, d);
                        sx  <= psign;
                        sy  <= uc.sign;
                        ex  <= pexp + 2;
                    else
                        opx <= cf;
                        opy <= shr_jam(pf, -d);
                        sx  <= uc.sign;
                        sy  <= psign;
                        ex  <= uc.exp + 2;
                    end if;
                    state <= S_ADD;

                when S_ADD =>
                    if sx = sy then
                        mag <= opx + opy;
                        sgn <= sx;
                    elsif opx > opy then
                        mag <= opx - opy;
                        sgn <= sx;
                    elsif opx < opy then
                        mag <= opy - opx;
                        sgn <= sy;
                    else
                        mag <= (others => '0');
                        if r_rm = "010" then
                            sgn <= '1';
                        else
                            sgn <= '0';
                        end if;
                    end if;
                    state <= S_NORM;

                when S_ITER =>
                    if r_op = 7 then
                        t := it_rem;
                        if t >= resize(ub.man, 30) then
                            t    := t - resize(ub.man, 30);
                            it_q <= it_q(25 downto 0) & '1';
                        else
                            it_q <= it_q(25 downto 0) & '0';
                        end if;
                        it_rem <= t(28 downto 0) & '0';
                    else
                        t     := it_rem(27 downto 0) & it_rad(51 downto 50);
                        trial := '0' & it_q & "01";
                        if t >= trial then
                            t    := t - trial;
                            it_q <= it_q(25 downto 0) & '1';
                        else
                            it_q <= it_q(25 downto 0) & '0';
                        end if;
                        it_rem <= t;
                        it_rad <= it_rad(49 downto 0) & "00";
                    end if;
                    if cnt = 0 then
                        state <= S_ITEND;
                    else
                        cnt <= cnt - 1;
                    end if;

                when S_ITEND =>
                    mag <= (others => '0');
                    if r_op = 7 then
                        mag(51 downto 25) <= it_q;
                        mag(24)           <= any_set(it_rem);
                    else
                        mag(51 downto 26) <= it_q(25 downto 0);
                        mag(25)           <= any_set(it_rem);
                    end if;
                    state <= S_NORM;

                when S_NORM =>
                    if mag = 0 then
                        r_result     <= (others => '0');
                        r_result(31) <= sgn;
                        state        <= S_DONE;
                    else
                        lz    := clz(mag);
                        mag   <= shift_left(mag, lz);
                        ex    <= ex - lz;
                        state <= S_DENORM;
                    end if;

                when S_DENORM =>
                    -- Tininess is detected after rounding with unbounded exponent
                    inc := round_up(r_rm, sgn, mag(28), mag(27), any_set(mag(26 downto 0)));
                    is_sub <= '0';
                    tiny   <= '0';
                    if ex < -126 then
                        is_sub <= '1';
                        tiny   <= '1';
                        if ex = -127 and inc = '1' and mag(51 downto 28) = x"FFFFFF" then
                            tiny <= '0';
                        end if;
                        mag <= shr_jam(mag, -126 - ex);
                    end if;
                    state <= S_ROUND;

                when S_ROUND =>
                    g   := mag(27);
                    s   := any_set(mag(26 downto 0));
                    inc := round_up(r_rm, sgn, mag(28), g, s);
                    ovf := false;
                    eb  := (others => '0');
                    if is_sub = '0' then
                        if ex > 127 then
                            ovf := true;
                        else
                            eb := to_unsigned(ex + 127, 8);
                        end if;
                    end if;
                    packed := eb & mag(50 downto 28);
                    if inc = '1' then
                        packed := packed + 1;
                    end if;
                    if packed(30 downto 23) = x"FF" then
                        ovf := true;
                    end if;
                    if ovf then
                        to_inf := r_rm = "000" or r_rm = "100"
                                  or (r_rm = "010" and sgn = '1')
                                  or (r_rm = "011" and sgn = '0');
                        if to_inf then
                            r_result <= sgn & "111" & x"F800000";
                        else
                            r_result <= sgn & "111" & x"F7FFFFF";
                        end if;
                        r_flags <= "00101";
                    else
                        r_result   <= sgn & std_logic_vector(packed);
                        r_flags    <= (others => '0');
                        r_flags(1) <= tiny and (g or s);
                        r_flags(0) <= g or s;
                    end if;
                    state <= S_DONE;

                when S_CVT =>
                    g    := fix(23);
                    s    := any_set(fix(22 downto 0));
                    inc  := round_up(r_rm, ua.sign, fix(24), g, s);
                    ival := '0' & fix(55 downto 24);
                    if inc = '1' then
                        ival := ival + 1;
                    end if;
                    bad := false;
                    if r_op = 9 then
                        if ua.sign = '1' then
                            bad := ival > unsigned'('0' & x"80000000");
                            r_result <= std_logic_vector((not ival(31 downto 0)) + 1);
                            if bad then
                                r_result <= x"80000000";
                            end if;
                        else
                            bad := ival(32 downto 31) /= "00";
                            r_result <= std_logic_vector(ival(31 downto 0));
                            if bad then
                                r_result <= x"7FFFFFFF";
                            end if;
                        end if;
                    else
                        if ua.sign = '1' then
                            bad := ival /= 0;
                            r_result <= (others => '0');
                        else
                            bad := ival(32) = '1';
                            r_result <= std_logic_vector(ival(31 downto 0));
                            if bad then
                                r_result <= x"FFFFFFFF";
                            end if;
                        end if;
                    end if;
                    r_flags <= (others => '0');
                    if bad then
                        r_flags(4) <= '1';
                    else
                        r_flags(0) <= g or s;
                    end if;
                    state <= S_DONE;

                when S_DONE =>
                    state <= S_IDLE;
            end case;
        end if;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- CSR unit: Zicsr access, M-mode trap state, fcsr, counters
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity csr_unit is
    port(
        clk         : in  std_logic;
        rst         : in  std_logic;
        csr_addr    : in  std_logic_vector(11 downto 0);
        csr_funct3  : in  std_logic_vector(2 downto 0);
        csr_src     : in  std_logic_vector(31 downto 0);
        csr_src_x0  : in  std_logic;
        csr_commit  : in  std_logic;
        csr_rdata   : out std_logic_vector(31 downto 0);
        csr_illegal : out std_logic;
        trap        : in  std_logic;
        trap_cause  : in  std_logic_vector(3 downto 0);
        trap_pc     : in  std_logic_vector(31 downto 0);
        trap_val    : in  std_logic_vector(31 downto 0);
        mret        : in  std_logic;
        retire      : in  std_logic;
        fp_flags    : in  std_logic_vector(4 downto 0);
        fp_dirty    : in  std_logic;
        frm_out     : out std_logic_vector(2 downto 0);
        fs_off      : out std_logic;
        tvec_out    : out std_logic_vector(31 downto 0);
        epc_out     : out std_logic_vector(31 downto 0)
    );
end csr_unit;

architecture rtl of csr_unit is
    signal mie      : std_logic := '0';
    signal mpie     : std_logic := '0';
    signal fs       : std_logic_vector(1 downto 0) := "01";
    signal fflags   : std_logic_vector(4 downto 0) := (others => '0');
    signal frm      : std_logic_vector(2 downto 0) := (others => '0');
    signal mtvec    : std_logic_vector(31 downto 0) := (others => '0');
    signal mscratch : std_logic_vector(31 downto 0) := (others => '0');
    signal mepc     : std_logic_vector(31 downto 0) := (others => '0');
    signal mcause   : std_logic_vector(31 downto 0) := (others => '0');
    signal mtval    : std_logic_vector(31 downto 0) := (others => '0');
    signal mcycle   : unsigned(63 downto 0) := (others => '0');
    signal minstret : unsigned(63 downto 0) := (others => '0');
    signal rdata    : std_logic_vector(31 downto 0);
    signal wdata    : std_logic_vector(31 downto 0);
    signal wr_req   : std_logic;
begin
    frm_out   <= frm;
    fs_off    <= '1' when fs = "00" else '0';
    tvec_out  <= mtvec(31 downto 2) & "00";
    epc_out   <= mepc;
    csr_rdata <= rdata;

    -- CSRRW/CSRRWI always write; set/clear forms write only if the source is not x0/0
    wr_req <= '1' when csr_funct3(1 downto 0) = "01" or csr_src_x0 = '0' else '0';

    process(all)
        variable r      : std_logic_vector(31 downto 0);
        variable exists : boolean;
        variable is_fp  : boolean;
    begin
        r      := (others => '0');
        exists := true;
        is_fp  := false;
        case csr_addr is
            when x"001" =>
                r(4 downto 0) := fflags;
                is_fp := true;
            when x"002" =>
                r(2 downto 0) := frm;
                is_fp := true;
            when x"003" =>
                r(7 downto 0) := frm & fflags;
                is_fp := true;
            when x"300" =>
                r(3)            := mie;
                r(7)            := mpie;
                r(12 downto 11) := "11";
                r(14 downto 13) := fs;
            when x"301" =>
                r := x"40001124";
            when x"304" | x"310" | x"344" =>
                r := (others => '0');
            when x"305" =>
                r := mtvec;
            when x"340" =>
                r := mscratch;
            when x"341" =>
                r := mepc;
            when x"342" =>
                r := mcause;
            when x"343" =>
                r := mtval;
            when x"B00" | x"C00" =>
                r := std_logic_vector(mcycle(31 downto 0));
            when x"B80" | x"C80" =>
                r := std_logic_vector(mcycle(63 downto 32));
            when x"B02" | x"C02" =>
                r := std_logic_vector(minstret(31 downto 0));
            when x"B82" | x"C82" =>
                r := std_logic_vector(minstret(63 downto 32));
            when x"F11" | x"F12" | x"F13" | x"F14" | x"F15" =>
                r := (others => '0');
            when others =>
                exists := false;
        end case;
        rdata <= r;

        csr_illegal <= '0';
        if not exists then
            csr_illegal <= '1';
        elsif csr_addr(11 downto 10) = "11" and wr_req = '1' then
            csr_illegal <= '1';
        elsif is_fp and fs = "00" then
            csr_illegal <= '1';
        end if;

        case csr_funct3(1 downto 0) is
            when "10"   => wdata <= r or csr_src;
            when "11"   => wdata <= r and (not csr_src);
            when others => wdata <= csr_src;
        end case;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            mie      <= '0';
            mpie     <= '0';
            fs       <= "01";
            fflags   <= (others => '0');
            frm      <= (others => '0');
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
            elsif csr_commit = '1' and wr_req = '1' then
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
                        mie  <= wdata(3);
                        mpie <= wdata(7);
                        fs   <= wdata(14 downto 13);
                    when x"305" =>
                        mtvec <= wdata;
                    when x"340" =>
                        mscratch <= wdata;
                    when x"341" =>
                        mepc <= wdata(31 downto 1) & '0';
                    when x"342" =>
                        mcause <= wdata;
                    when x"343" =>
                        mtval <= wdata;
                    when x"B00" =>
                        mcycle <= mcycle(63 downto 32) & unsigned(wdata);
                    when x"B80" =>
                        mcycle <= unsigned(wdata) & mcycle(31 downto 0);
                    when x"B02" =>
                        minstret <= minstret(63 downto 32) & unsigned(wdata);
                    when x"B82" =>
                        minstret <= unsigned(wdata) & minstret(31 downto 0);
                    when others =>
                        null;
                end case;
            end if;
        end if;
    end process;
end rtl;

--------------------------------------------------------------------------------
-- Top level: five-stage pipeline
--------------------------------------------------------------------------------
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
    constant ALU_ADD    : integer := 0;
    constant ALU_SUB    : integer := 1;
    constant ALU_SLL    : integer := 2;
    constant ALU_SLT    : integer := 3;
    constant ALU_SLTU   : integer := 4;
    constant ALU_XOR    : integer := 5;
    constant ALU_SRL    : integer := 6;
    constant ALU_SRA    : integer := 7;
    constant ALU_OR     : integer := 8;
    constant ALU_AND    : integer := 9;
    constant ALU_MUL    : integer := 10;
    constant ALU_MULH   : integer := 11;
    constant ALU_MULHSU : integer := 12;
    constant ALU_MULHU  : integer := 13;
    constant ALU_SH1ADD : integer := 14;
    constant ALU_SH2ADD : integer := 15;
    constant ALU_SH3ADD : integer := 16;
    constant ALU_ANDN   : integer := 17;
    constant ALU_ORN    : integer := 18;
    constant ALU_XNOR   : integer := 19;
    constant ALU_MIN    : integer := 20;
    constant ALU_MINU   : integer := 21;
    constant ALU_MAX    : integer := 22;
    constant ALU_MAXU   : integer := 23;
    constant ALU_ZEXTH  : integer := 24;
    constant ALU_ROL    : integer := 25;
    constant ALU_ROR    : integer := 26;
    constant ALU_CLZ    : integer := 27;
    constant ALU_CTZ    : integer := 28;
    constant ALU_CPOP   : integer := 29;
    constant ALU_SEXTB  : integer := 30;
    constant ALU_SEXTH  : integer := 31;
    constant ALU_ORCB   : integer := 32;
    constant ALU_REV8   : integer := 33;
    constant ALU_BCLR   : integer := 34;
    constant ALU_BEXT   : integer := 35;
    constant ALU_BINV   : integer := 36;
    constant ALU_BSET   : integer := 37;
    constant ALU_CZEQZ  : integer := 38;
    constant ALU_CZNEZ  : integer := 39;
    constant ALU_PASSB  : integer := 40;

    type ifid_t is record
        valid   : std_logic;
        pc      : std_logic_vector(31 downto 0);
        instr   : std_logic_vector(31 downto 0);
        raw     : std_logic_vector(31 downto 0);
        is_c    : std_logic;
        illegal : std_logic;
    end record;

    constant IFID_BUBBLE : ifid_t := (
        valid => '0', pc => (others => '0'), instr => x"00000013",
        raw => x"00000013", is_c => '0', illegal => '0');

    type idex_t is record
        valid    : std_logic;
        pc       : std_logic_vector(31 downto 0);
        raw      : std_logic_vector(31 downto 0);
        is_c     : std_logic;
        rd       : std_logic_vector(4 downto 0);
        rs1      : std_logic_vector(4 downto 0);
        rs2      : std_logic_vector(4 downto 0);
        rs3      : std_logic_vector(4 downto 0);
        funct3   : std_logic_vector(2 downto 0);
        csr_addr : std_logic_vector(11 downto 0);
        x1       : std_logic_vector(31 downto 0);
        x2       : std_logic_vector(31 downto 0);
        f1       : std_logic_vector(31 downto 0);
        f2       : std_logic_vector(31 downto 0);
        f3       : std_logic_vector(31 downto 0);
        imm      : std_logic_vector(31 downto 0);
        alu_op   : integer range 0 to 63;
        fp_op    : integer range 0 to 15;
        a_pc     : std_logic;
        b_imm    : std_logic;
        branch   : std_logic;
        jal      : std_logic;
        jalr     : std_logic;
        load     : std_logic;
        store    : std_logic;
        store_f  : std_logic;
        csr      : std_logic;
        ecall    : std_logic;
        ebreak   : std_logic;
        mret     : std_logic;
        div      : std_logic;
        fsimple  : std_logic;
        farith   : std_logic;
        uses_fp  : std_logic;
        x_we     : std_logic;
        f_we     : std_logic;
        illegal  : std_logic;
    end record;

    constant IDEX_BUBBLE : idex_t := (
        valid => '0', pc => (others => '0'), raw => (others => '0'), is_c => '0',
        rd => (others => '0'), rs1 => (others => '0'), rs2 => (others => '0'),
        rs3 => (others => '0'), funct3 => (others => '0'), csr_addr => (others => '0'),
        x1 => (others => '0'), x2 => (others => '0'), f1 => (others => '0'),
        f2 => (others => '0'), f3 => (others => '0'), imm => (others => '0'),
        alu_op => 0, fp_op => 0, a_pc => '0', b_imm => '0', branch => '0', jal => '0',
        jalr => '0', load => '0', store => '0', store_f => '0', csr => '0',
        ecall => '0', ebreak => '0', mret => '0', div => '0', fsimple => '0',
        farith => '0', uses_fp => '0', x_we => '0', f_we => '0', illegal => '0');

    type exmem_t is record
        valid  : std_logic;
        x_we   : std_logic;
        f_we   : std_logic;
        load   : std_logic;
        store  : std_logic;
        funct3 : std_logic_vector(2 downto 0);
        rd     : std_logic_vector(4 downto 0);
        result : std_logic_vector(31 downto 0);
        wdata  : std_logic_vector(31 downto 0);
    end record;

    constant EXMEM_BUBBLE : exmem_t := (
        valid => '0', x_we => '0', f_we => '0', load => '0', store => '0',
        funct3 => "010", rd => (others => '0'), result => (others => '0'),
        wdata => (others => '0'));

    type memwb_t is record
        valid : std_logic;
        x_we  : std_logic;
        f_we  : std_logic;
        rd    : std_logic_vector(4 downto 0);
        value : std_logic_vector(31 downto 0);
    end record;

    constant MEMWB_BUBBLE : memwb_t := (
        valid => '0', x_we => '0', f_we => '0', rd => (others => '0'),
        value => (others => '0'));

    signal pc    : std_logic_vector(31 downto 0) := (others => '0');
    signal ifid  : ifid_t  := IFID_BUBBLE;
    signal idex  : idex_t  := IDEX_BUBBLE;
    signal exmem : exmem_t := EXMEM_BUBBLE;
    signal memwb : memwb_t := MEMWB_BUBBLE;

    -- IF
    signal if_instr   : std_logic_vector(31 downto 0);
    signal if_is_c    : std_logic;
    signal if_illegal : std_logic;
    signal if_raw     : std_logic_vector(31 downto 0);
    signal if_next_pc : std_logic_vector(31 downto 0);

    -- ID
    signal id_dec   : idex_t;
    signal id_ux1   : std_logic;
    signal id_ux2   : std_logic;
    signal id_uf1   : std_logic;
    signal id_uf2   : std_logic;
    signal id_uf3   : std_logic;
    signal rf_x1    : std_logic_vector(31 downto 0);
    signal rf_x2    : std_logic_vector(31 downto 0);
    signal rf_f1    : std_logic_vector(31 downto 0);
    signal rf_f2    : std_logic_vector(31 downto 0);
    signal rf_f3    : std_logic_vector(31 downto 0);
    signal load_use : std_logic;

    -- EX
    signal ex_x1       : std_logic_vector(31 downto 0);
    signal ex_x2       : std_logic_vector(31 downto 0);
    signal ex_f1       : std_logic_vector(31 downto 0);
    signal ex_f2       : std_logic_vector(31 downto 0);
    signal ex_f3       : std_logic_vector(31 downto 0);
    signal ex_a        : std_logic_vector(31 downto 0);
    signal ex_b        : std_logic_vector(31 downto 0);
    signal ex_alu      : std_logic_vector(31 downto 0);
    signal ex_base     : std_logic_vector(31 downto 0);
    signal ex_sum      : std_logic_vector(31 downto 0);
    signal ex_link     : std_logic_vector(31 downto 0);
    signal ex_result   : std_logic_vector(31 downto 0);
    signal ex_taken    : std_logic;
    signal ex_rm       : std_logic_vector(2 downto 0);
    signal ex_trap     : std_logic;
    signal ex_cause    : std_logic_vector(3 downto 0);
    signal ex_tval     : std_logic_vector(31 downto 0);
    signal ex_stall    : std_logic;
    signal ex_commit   : std_logic;
    signal ex_redirect : std_logic;
    signal ex_target   : std_logic_vector(31 downto 0);
    signal ex_flags    : std_logic_vector(4 downto 0);
    signal ex_dirty    : std_logic;

    signal div_start   : std_logic;
    signal div_signed  : std_logic;
    signal div_busy    : std_logic;
    signal div_done    : std_logic;
    signal div_result  : std_logic_vector(31 downto 0);
    signal fa_start    : std_logic;
    signal fa_busy     : std_logic;
    signal fa_done     : std_logic;
    signal fa_result   : std_logic_vector(31 downto 0);
    signal fa_flags    : std_logic_vector(4 downto 0);
    signal fs_result   : std_logic_vector(31 downto 0);
    signal fs_flags    : std_logic_vector(4 downto 0);

    signal csr_src     : std_logic_vector(31 downto 0);
    signal csr_src_x0  : std_logic;
    signal csr_commit  : std_logic;
    signal csr_rdata   : std_logic_vector(31 downto 0);
    signal csr_illegal : std_logic;
    signal csr_mret    : std_logic;
    signal csr_frm     : std_logic_vector(2 downto 0);
    signal csr_fs_off  : std_logic;
    signal csr_tvec    : std_logic_vector(31 downto 0);
    signal csr_epc     : std_logic_vector(31 downto 0);

    -- MEM
    signal mem_value : std_logic_vector(31 downto 0);
begin
    ----------------------------------------------------------------------------
    -- IF
    ----------------------------------------------------------------------------
    instr_addr <= pc;

    u_decomp : entity work.decompressor
        port map(
            instr_in  => instr_data,
            instr_out => if_instr,
            is_c      => if_is_c,
            illegal   => if_illegal
        );

    if_raw <= x"0000" & instr_data(15 downto 0) when if_is_c = '1' else instr_data;
    if_next_pc <= std_logic_vector(unsigned(pc) + 2) when if_is_c = '1'
                  else std_logic_vector(unsigned(pc) + 4);

    ----------------------------------------------------------------------------
    -- ID
    ----------------------------------------------------------------------------
    u_xrf : entity work.int_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb.x_we,
            waddr  => memwb.rd,
            wdata  => memwb.value,
            raddr1 => ifid.instr(19 downto 15),
            raddr2 => ifid.instr(24 downto 20),
            rdata1 => rf_x1,
            rdata2 => rf_x2
        );

    u_frf : entity work.fp_regfile
        port map(
            clk    => clk,
            rst    => rst,
            we     => memwb.f_we,
            waddr  => memwb.rd,
            wdata  => memwb.value,
            raddr1 => ifid.instr(19 downto 15),
            raddr2 => ifid.instr(24 downto 20),
            raddr3 => ifid.instr(31 downto 27),
            rdata1 => rf_f1,
            rdata2 => rf_f2,
            rdata3 => rf_f3
        );

    decode : process(all)
        variable d    : idex_t;
        variable i    : std_logic_vector(31 downto 0);
        variable op   : std_logic_vector(6 downto 0);
        variable f3   : std_logic_vector(2 downto 0);
        variable f7   : std_logic_vector(6 downto 0);
        variable r2   : std_logic_vector(4 downto 0);
        variable ux1  : std_logic;
        variable ux2  : std_logic;
        variable uf1  : std_logic;
        variable uf2  : std_logic;
        variable uf3  : std_logic;
        variable s12  : std_logic_vector(11 downto 0);
        variable b13  : std_logic_vector(12 downto 0);
        variable j21  : std_logic_vector(20 downto 0);
    begin
        i   := ifid.instr;
        op  := i(6 downto 0);
        f3  := i(14 downto 12);
        f7  := i(31 downto 25);
        r2  := i(24 downto 20);
        s12 := i(31 downto 25) & i(11 downto 7);
        b13 := i(31) & i(7) & i(30 downto 25) & i(11 downto 8) & '0';
        j21 := i(31) & i(19 downto 12) & i(20) & i(30 downto 21) & '0';
        ux1 := '0';
        ux2 := '0';
        uf1 := '0';
        uf2 := '0';
        uf3 := '0';

        d          := IDEX_BUBBLE;
        d.valid    := ifid.valid;
        d.pc       := ifid.pc;
        d.raw      := ifid.raw;
        d.is_c     := ifid.is_c;
        d.rd       := i(11 downto 7);
        d.rs1      := i(19 downto 15);
        d.rs2      := r2;
        d.rs3      := i(31 downto 27);
        d.funct3   := f3;
        d.csr_addr := i(31 downto 20);
        d.x1       := rf_x1;
        d.x2       := rf_x2;
        d.f1       := rf_f1;
        d.f2       := rf_f2;
        d.f3       := rf_f3;
        d.imm      := std_logic_vector(resize(signed(i(31 downto 20)), 32));

        case op is
            when "0110111" =>  -- LUI
                d.imm    := i(31 downto 12) & x"000";
                d.alu_op := ALU_PASSB;
                d.b_imm  := '1';
                d.x_we   := '1';

            when "0010111" =>  -- AUIPC
                d.imm    := i(31 downto 12) & x"000";
                d.alu_op := ALU_ADD;
                d.a_pc   := '1';
                d.b_imm  := '1';
                d.x_we   := '1';

            when "1101111" =>  -- JAL
                d.imm  := std_logic_vector(resize(signed(j21), 32));
                d.jal  := '1';
                d.x_we := '1';

            when "1100111" =>  -- JALR
                d.jalr := '1';
                d.x_we := '1';
                ux1    := '1';
                if f3 /= "000" then
                    d.illegal := '1';
                end if;

            when "1100011" =>  -- branches
                d.imm    := std_logic_vector(resize(signed(b13), 32));
                d.branch := '1';
                ux1      := '1';
                ux2      := '1';
                if f3(2 downto 1) = "01" then
                    d.illegal := '1';
                end if;

            when "0000011" =>  -- integer loads
                d.load := '1';
                d.x_we := '1';
                ux1    := '1';
                if f3 = "011" or f3 = "110" or f3 = "111" then
                    d.illegal := '1';
                end if;

            when "0100011" =>  -- integer stores
                d.imm   := std_logic_vector(resize(signed(s12), 32));
                d.store := '1';
                ux1     := '1';
                ux2     := '1';
                if f3(2) = '1' or f3 = "011" then
                    d.illegal := '1';
                end if;

            when "0000111" =>  -- FLW
                d.load    := '1';
                d.f_we    := '1';
                d.uses_fp := '1';
                ux1       := '1';
                if f3 /= "010" then
                    d.illegal := '1';
                end if;

            when "0100111" =>  -- FSW
                d.imm     := std_logic_vector(resize(signed(s12), 32));
                d.store   := '1';
                d.store_f := '1';
                d.uses_fp := '1';
                ux1       := '1';
                uf2       := '1';
                if f3 /= "010" then
                    d.illegal := '1';
                end if;

            when "0010011" =>  -- OP-IMM
                d.b_imm := '1';
                d.x_we  := '1';
                ux1     := '1';
                case f3 is
                    when "000" => d.alu_op := ALU_ADD;
                    when "010" => d.alu_op := ALU_SLT;
                    when "011" => d.alu_op := ALU_SLTU;
                    when "100" => d.alu_op := ALU_XOR;
                    when "110" => d.alu_op := ALU_OR;
                    when "111" => d.alu_op := ALU_AND;
                    when "001" =>
                        case f7 is
                            when "0000000" => d.alu_op := ALU_SLL;
                            when "0100100" => d.alu_op := ALU_BCLR;
                            when "0110100" => d.alu_op := ALU_BINV;
                            when "0010100" => d.alu_op := ALU_BSET;
                            when "0110000" =>
                                case r2 is
                                    when "00000" => d.alu_op := ALU_CLZ;
                                    when "00001" => d.alu_op := ALU_CTZ;
                                    when "00010" => d.alu_op := ALU_CPOP;
                                    when "00100" => d.alu_op := ALU_SEXTB;
                                    when "00101" => d.alu_op := ALU_SEXTH;
                                    when others  => d.illegal := '1';
                                end case;
                            when others => d.illegal := '1';
                        end case;
                    when others =>
                        case f7 is
                            when "0000000" => d.alu_op := ALU_SRL;
                            when "0100000" => d.alu_op := ALU_SRA;
                            when "0110000" => d.alu_op := ALU_ROR;
                            when "0100100" => d.alu_op := ALU_BEXT;
                            when "0010100" =>
                                d.alu_op := ALU_ORCB;
                                if r2 /= "00111" then
                                    d.illegal := '1';
                                end if;
                            when "0110100" =>
                                d.alu_op := ALU_REV8;
                                if r2 /= "11000" then
                                    d.illegal := '1';
                                end if;
                            when others => d.illegal := '1';
                        end case;
                end case;

            when "0110011" =>  -- OP
                d.x_we := '1';
                ux1    := '1';
                ux2    := '1';
                case f7 is
                    when "0000000" =>
                        case f3 is
                            when "000"  => d.alu_op := ALU_ADD;
                            when "001"  => d.alu_op := ALU_SLL;
                            when "010"  => d.alu_op := ALU_SLT;
                            when "011"  => d.alu_op := ALU_SLTU;
                            when "100"  => d.alu_op := ALU_XOR;
                            when "101"  => d.alu_op := ALU_SRL;
                            when "110"  => d.alu_op := ALU_OR;
                            when others => d.alu_op := ALU_AND;
                        end case;
                    when "0100000" =>
                        case f3 is
                            when "000"  => d.alu_op := ALU_SUB;
                            when "101"  => d.alu_op := ALU_SRA;
                            when "111"  => d.alu_op := ALU_ANDN;
                            when "110"  => d.alu_op := ALU_ORN;
                            when "100"  => d.alu_op := ALU_XNOR;
                            when others => d.illegal := '1';
                        end case;
                    when "0000001" =>
                        case f3 is
                            when "000"  => d.alu_op := ALU_MUL;
                            when "001"  => d.alu_op := ALU_MULH;
                            when "010"  => d.alu_op := ALU_MULHSU;
                            when "011"  => d.alu_op := ALU_MULHU;
                            when others => d.div := '1';
                        end case;
                    when "0010000" =>
                        case f3 is
                            when "010"  => d.alu_op := ALU_SH1ADD;
                            when "100"  => d.alu_op := ALU_SH2ADD;
                            when "110"  => d.alu_op := ALU_SH3ADD;
                            when others => d.illegal := '1';
                        end case;
                    when "0000101" =>
                        case f3 is
                            when "100"  => d.alu_op := ALU_MIN;
                            when "101"  => d.alu_op := ALU_MINU;
                            when "110"  => d.alu_op := ALU_MAX;
                            when "111"  => d.alu_op := ALU_MAXU;
                            when others => d.illegal := '1';
                        end case;
                    when "0000100" =>
                        d.alu_op := ALU_ZEXTH;
                        if f3 /= "100" or r2 /= "00000" then
                            d.illegal := '1';
                        end if;
                    when "0110000" =>
                        case f3 is
                            when "001"  => d.alu_op := ALU_ROL;
                            when "101"  => d.alu_op := ALU_ROR;
                            when others => d.illegal := '1';
                        end case;
                    when "0100100" =>
                        case f3 is
                            when "001"  => d.alu_op := ALU_BCLR;
                            when "101"  => d.alu_op := ALU_BEXT;
                            when others => d.illegal := '1';
                        end case;
                    when "0110100" =>
                        d.alu_op := ALU_BINV;
                        if f3 /= "001" then
                            d.illegal := '1';
                        end if;
                    when "0010100" =>
                        d.alu_op := ALU_BSET;
                        if f3 /= "001" then
                            d.illegal := '1';
                        end if;
                    when "0000111" =>
                        case f3 is
                            when "101"  => d.alu_op := ALU_CZEQZ;
                            when "111"  => d.alu_op := ALU_CZNEZ;
                            when others => d.illegal := '1';
                        end case;
                    when others =>
                        d.illegal := '1';
                end case;

            when "0001111" =>  -- FENCE executes as NOP
                if f3 /= "000" then
                    d.illegal := '1';
                end if;

            when "1110011" =>  -- SYSTEM
                if f3 = "000" then
                    if i = x"00000073" then
                        d.ecall := '1';
                    elsif i = x"00100073" then
                        d.ebreak := '1';
                    elsif i = x"30200073" then
                        d.mret := '1';
                    else
                        d.illegal := '1';
                    end if;
                elsif f3 = "100" then
                    d.illegal := '1';
                else
                    d.csr  := '1';
                    d.x_we := '1';
                    ux1    := not f3(2);
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>  -- fused multiply-add
                d.farith  := '1';
                d.uses_fp := '1';
                d.f_we    := '1';
                uf1       := '1';
                uf2       := '1';
                uf3       := '1';
                case op(3 downto 2) is
                    when "00"   => d.fp_op := 0;
                    when "01"   => d.fp_op := 1;
                    when "10"   => d.fp_op := 2;
                    when others => d.fp_op := 3;
                end case;
                if i(26 downto 25) /= "00" then
                    d.illegal := '1';
                end if;

            when "1010011" =>  -- OP-FP
                d.uses_fp := '1';
                case f7 is
                    when "0000000" | "0000100" | "0001000" | "0001100" =>
                        d.farith := '1';
                        d.f_we   := '1';
                        uf1      := '1';
                        uf2      := '1';
                        case f7(3 downto 2) is
                            when "00"   => d.fp_op := 4;
                            when "01"   => d.fp_op := 5;
                            when "10"   => d.fp_op := 6;
                            when others => d.fp_op := 7;
                        end case;
                    when "0101100" =>
                        d.farith := '1';
                        d.f_we   := '1';
                        d.fp_op  := 8;
                        uf1      := '1';
                        if r2 /= "00000" then
                            d.illegal := '1';
                        end if;
                    when "0010000" =>
                        d.fsimple := '1';
                        d.f_we    := '1';
                        uf1       := '1';
                        uf2       := '1';
                        case f3 is
                            when "000"  => d.fp_op := 0;
                            when "001"  => d.fp_op := 1;
                            when "010"  => d.fp_op := 2;
                            when others => d.illegal := '1';
                        end case;
                    when "0010100" =>
                        d.fsimple := '1';
                        d.f_we    := '1';
                        uf1       := '1';
                        uf2       := '1';
                        case f3 is
                            when "000"  => d.fp_op := 3;
                            when "001"  => d.fp_op := 4;
                            when others => d.illegal := '1';
                        end case;
                    when "1010000" =>
                        d.fsimple := '1';
                        d.x_we    := '1';
                        uf1       := '1';
                        uf2       := '1';
                        case f3 is
                            when "010"  => d.fp_op := 5;
                            when "001"  => d.fp_op := 6;
                            when "000"  => d.fp_op := 7;
                            when others => d.illegal := '1';
                        end case;
                    when "1100000" =>
                        d.farith := '1';
                        d.x_we   := '1';
                        uf1      := '1';
                        if r2 = "00000" then
                            d.fp_op := 9;
                        elsif r2 = "00001" then
                            d.fp_op := 10;
                        else
                            d.illegal := '1';
                        end if;
                    when "1101000" =>
                        d.farith := '1';
                        d.f_we   := '1';
                        ux1      := '1';
                        if r2 = "00000" then
                            d.fp_op := 11;
                        elsif r2 = "00001" then
                            d.fp_op := 12;
                        else
                            d.illegal := '1';
                        end if;
                    when "1110000" =>
                        d.fsimple := '1';
                        d.x_we    := '1';
                        uf1       := '1';
                        if r2 = "00000" and f3 = "000" then
                            d.fp_op := 8;
                        elsif r2 = "00000" and f3 = "001" then
                            d.fp_op := 10;
                        else
                            d.illegal := '1';
                        end if;
                    when "1111000" =>
                        d.fsimple := '1';
                        d.f_we    := '1';
                        d.fp_op   := 9;
                        ux1       := '1';
                        if r2 /= "00000" or f3 /= "000" then
                            d.illegal := '1';
                        end if;
                    when others =>
                        d.illegal := '1';
                end case;

            when others =>
                d.illegal := '1';
        end case;

        if ifid.illegal = '1' then
            d.illegal := '1';
        end if;
        -- x0 is never a write or forwarding source
        if d.rd = "00000" then
            d.x_we := '0';
        end if;

        id_dec <= d;
        id_ux1 <= ux1;
        id_ux2 <= ux2;
        id_uf1 <= uf1;
        id_uf2 <= uf2;
        id_uf3 <= uf3;
    end process;

    hazard : process(all)
    begin
        load_use <= '0';
        if ifid.valid = '1' and idex.valid = '1' and idex.load = '1' then
            if idex.x_we = '1' then
                if (id_ux1 = '1' and id_dec.rs1 = idex.rd)
                   or (id_ux2 = '1' and id_dec.rs2 = idex.rd) then
                    load_use <= '1';
                end if;
            end if;
            if idex.f_we = '1' then
                if (id_uf1 = '1' and id_dec.rs1 = idex.rd)
                   or (id_uf2 = '1' and id_dec.rs2 = idex.rd)
                   or (id_uf3 = '1' and id_dec.rs3 = idex.rd) then
                    load_use <= '1';
                end if;
            end if;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: operand forwarding
    ----------------------------------------------------------------------------
    ex_x1 <= exmem.result when exmem.x_we = '1' and exmem.rd = idex.rs1 else
             memwb.value  when memwb.x_we = '1' and memwb.rd = idex.rs1 else
             idex.x1;
    ex_x2 <= exmem.result when exmem.x_we = '1' and exmem.rd = idex.rs2 else
             memwb.value  when memwb.x_we = '1' and memwb.rd = idex.rs2 else
             idex.x2;
    ex_f1 <= exmem.result when exmem.f_we = '1' and exmem.rd = idex.rs1 else
             memwb.value  when memwb.f_we = '1' and memwb.rd = idex.rs1 else
             idex.f1;
    ex_f2 <= exmem.result when exmem.f_we = '1' and exmem.rd = idex.rs2 else
             memwb.value  when memwb.f_we = '1' and memwb.rd = idex.rs2 else
             idex.f2;
    ex_f3 <= exmem.result when exmem.f_we = '1' and exmem.rd = idex.rs3 else
             memwb.value  when memwb.f_we = '1' and memwb.rd = idex.rs3 else
             idex.f3;

    ex_a <= idex.pc when idex.a_pc = '1' else ex_x1;
    ex_b <= idex.imm when idex.b_imm = '1' else ex_x2;

    u_alu : entity work.alu
        port map(
            op     => idex.alu_op,
            a      => ex_a,
            b      => ex_b,
            result => ex_alu
        );

    -- Shared adder for memory addresses and control-flow targets
    ex_base <= ex_x1 when idex.load = '1' or idex.store = '1' or idex.jalr = '1'
               else idex.pc;
    ex_sum  <= std_logic_vector(unsigned(ex_base) + unsigned(idex.imm));
    ex_link <= std_logic_vector(unsigned(idex.pc) + 2) when idex.is_c = '1'
               else std_logic_vector(unsigned(idex.pc) + 4);

    branch_cmp : process(all)
        variable t : boolean;
    begin
        case idex.funct3 is
            when "000"  => t := ex_x1 = ex_x2;
            when "001"  => t := ex_x1 /= ex_x2;
            when "100"  => t := signed(ex_x1) < signed(ex_x2);
            when "101"  => t := signed(ex_x1) >= signed(ex_x2);
            when "110"  => t := unsigned(ex_x1) < unsigned(ex_x2);
            when "111"  => t := unsigned(ex_x1) >= unsigned(ex_x2);
            when others => t := false;
        end case;
        if t then
            ex_taken <= '1';
        else
            ex_taken <= '0';
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- EX: multicycle and FP units
    ----------------------------------------------------------------------------
    div_start  <= idex.valid and idex.div and (not ex_trap);
    div_signed <= not idex.funct3(0);

    u_div : entity work.int_divider
        port map(
            clk       => clk,
            rst       => rst,
            start     => div_start,
            is_signed => div_signed,
            is_rem    => idex.funct3(1),
            a         => ex_x1,
            b         => ex_x2,
            busy      => div_busy,
            done      => div_done,
            result    => div_result
        );

    ex_rm    <= csr_frm when idex.funct3 = "111" else idex.funct3;
    fa_start <= idex.valid and idex.farith and (not ex_trap);

    u_farith : entity work.fpu_arith
        port map(
            clk    => clk,
            rst    => rst,
            start  => fa_start,
            op     => idex.fp_op,
            rm     => ex_rm,
            a      => ex_f1,
            b      => ex_f2,
            c      => ex_f3,
            x      => ex_x1,
            busy   => fa_busy,
            done   => fa_done,
            result => fa_result,
            flags  => fa_flags
        );

    u_fsimple : entity work.fpu_simple
        port map(
            op     => idex.fp_op,
            a      => ex_f1,
            b      => ex_f2,
            x      => ex_x1,
            result => fs_result,
            flags  => fs_flags
        );

    ----------------------------------------------------------------------------
    -- EX: CSRs, traps and commit control
    ----------------------------------------------------------------------------
    csr_src <= std_logic_vector(resize(unsigned(idex.rs1), 32)) when idex.funct3(2) = '1'
               else ex_x1;
    csr_src_x0 <= '1' when idex.rs1 = "00000" else '0';
    csr_commit <= ex_commit and idex.csr;
    csr_mret   <= ex_commit and idex.mret;

    u_csr : entity work.csr_unit
        port map(
            clk         => clk,
            rst         => rst,
            csr_addr    => idex.csr_addr,
            csr_funct3  => idex.funct3,
            csr_src     => csr_src,
            csr_src_x0  => csr_src_x0,
            csr_commit  => csr_commit,
            csr_rdata   => csr_rdata,
            csr_illegal => csr_illegal,
            trap        => ex_trap,
            trap_cause  => ex_cause,
            trap_pc     => idex.pc,
            trap_val    => ex_tval,
            mret        => csr_mret,
            retire      => ex_commit,
            fp_flags    => ex_flags,
            fp_dirty    => ex_dirty,
            frm_out     => csr_frm,
            fs_off      => csr_fs_off,
            tvec_out    => csr_tvec,
            epc_out     => csr_epc
        );

    trap_detect : process(all)
        variable ill        : boolean;
        variable misaligned : boolean;
    begin
        ill := idex.illegal = '1'
               or (idex.uses_fp = '1' and csr_fs_off = '1')
               or (idex.farith = '1' and (ex_rm = "101" or ex_rm = "110" or ex_rm = "111"))
               or (idex.csr = '1' and csr_illegal = '1');
        misaligned := (idex.funct3(1 downto 0) = "01" and ex_sum(0) = '1')
                      or (idex.funct3(1 downto 0) = "10" and ex_sum(1 downto 0) /= "00");

        ex_trap  <= '0';
        ex_cause <= "0000";
        ex_tval  <= (others => '0');
        if idex.valid = '1' then
            if ill then
                ex_trap  <= '1';
                ex_cause <= "0010";
                ex_tval  <= idex.raw;
            elsif idex.ecall = '1' then
                ex_trap  <= '1';
                ex_cause <= "1011";
            elsif idex.ebreak = '1' then
                ex_trap  <= '1';
                ex_cause <= "0011";
                ex_tval  <= idex.pc;
            elsif idex.load = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0100";
                ex_tval  <= ex_sum;
            elsif idex.store = '1' and misaligned then
                ex_trap  <= '1';
                ex_cause <= "0110";
                ex_tval  <= ex_sum;
            end if;
        end if;
    end process;

    ex_stall <= '1' when idex.valid = '1' and ex_trap = '0'
                         and ((idex.div = '1' and div_done = '0')
                              or (idex.farith = '1' and fa_done = '0'))
                else '0';
    ex_commit <= idex.valid and (not ex_trap) and (not ex_stall);

    fp_status : process(all)
        variable fl : std_logic_vector(4 downto 0);
    begin
        fl := (others => '0');
        if ex_commit = '1' then
            if idex.farith = '1' then
                fl := fa_flags;
            elsif idex.fsimple = '1' then
                fl := fs_flags;
            end if;
        end if;
        ex_flags <= fl;
        ex_dirty <= '0';
        if ex_commit = '1' and (idex.f_we = '1' or fl /= "00000") then
            ex_dirty <= '1';
        end if;
    end process;

    redirect : process(all)
    begin
        ex_redirect <= '0';
        ex_target   <= ex_sum(31 downto 1) & '0';
        if ex_trap = '1' then
            ex_redirect <= '1';
            ex_target   <= csr_tvec;
        elsif idex.valid = '1' then
            if idex.mret = '1' then
                ex_redirect <= '1';
                ex_target   <= csr_epc;
            elsif idex.jal = '1' or idex.jalr = '1' then
                ex_redirect <= '1';
            elsif idex.branch = '1' and ex_taken = '1' then
                ex_redirect <= '1';
            end if;
        end if;
    end process;

    ex_result <= ex_link    when idex.jal = '1' or idex.jalr = '1' else
                 ex_sum     when idex.load = '1' or idex.store = '1' else
                 csr_rdata  when idex.csr = '1' else
                 div_result when idex.div = '1' else
                 fa_result  when idex.farith = '1' else
                 fs_result  when idex.fsimple = '1' else
                 ex_alu;

    ----------------------------------------------------------------------------
    -- MEM
    ----------------------------------------------------------------------------
    data_addr       <= exmem.result;
    data_write      <= exmem.valid and exmem.store and (not rst);
    data_width      <= exmem.funct3(1 downto 0) when exmem.load = '1' or exmem.store = '1'
                       else "10";
    data_write_data <= exmem.wdata;

    load_align : process(all)
        variable b : std_logic_vector(7 downto 0);
        variable h : std_logic_vector(15 downto 0);
    begin
        case exmem.result(1 downto 0) is
            when "00"   => b := data_read_data(7 downto 0);
            when "01"   => b := data_read_data(15 downto 8);
            when "10"   => b := data_read_data(23 downto 16);
            when others => b := data_read_data(31 downto 24);
        end case;
        if exmem.result(1) = '1' then
            h := data_read_data(31 downto 16);
        else
            h := data_read_data(15 downto 0);
        end if;
        mem_value <= exmem.result;
        if exmem.load = '1' then
            case exmem.funct3 is
                when "000"  => mem_value <= std_logic_vector(resize(signed(b), 32));
                when "001"  => mem_value <= std_logic_vector(resize(signed(h), 32));
                when "100"  => mem_value <= std_logic_vector(resize(unsigned(b), 32));
                when "101"  => mem_value <= std_logic_vector(resize(unsigned(h), 32));
                when others => mem_value <= data_read_data;
            end case;
        end if;
    end process;

    ----------------------------------------------------------------------------
    -- Pipeline registers
    ----------------------------------------------------------------------------
    pipeline : process(clk, rst)
    begin
        if rst = '1' then
            pc    <= (others => '0');
            ifid  <= IFID_BUBBLE;
            idex  <= IDEX_BUBBLE;
            exmem <= EXMEM_BUBBLE;
            memwb <= MEMWB_BUBBLE;
        elsif rising_edge(clk) then
            memwb.valid <= exmem.valid;
            memwb.x_we  <= exmem.x_we;
            memwb.f_we  <= exmem.f_we;
            memwb.rd    <= exmem.rd;
            memwb.value <= mem_value;

            if ex_stall = '1' then
                exmem <= EXMEM_BUBBLE;
                -- keep forwarded operands while their producers drain
                idex.x1 <= ex_x1;
                idex.x2 <= ex_x2;
                idex.f1 <= ex_f1;
                idex.f2 <= ex_f2;
                idex.f3 <= ex_f3;
            else
                if ex_commit = '1' then
                    exmem.valid  <= '1';
                    exmem.x_we   <= idex.x_we;
                    exmem.f_we   <= idex.f_we;
                    exmem.load   <= idex.load;
                    exmem.store  <= idex.store;
                    exmem.funct3 <= idex.funct3;
                    exmem.rd     <= idex.rd;
                    exmem.result <= ex_result;
                    if idex.store_f = '1' then
                        exmem.wdata <= ex_f2;
                    else
                        exmem.wdata <= ex_x2;
                    end if;
                else
                    exmem <= EXMEM_BUBBLE;
                end if;

                if ex_redirect = '1' then
                    pc   <= ex_target;
                    ifid <= IFID_BUBBLE;
                    idex <= IDEX_BUBBLE;
                elsif load_use = '1' then
                    idex <= IDEX_BUBBLE;
                else
                    if ifid.valid = '1' then
                        idex <= id_dec;
                    else
                        idex <= IDEX_BUBBLE;
                    end if;
                    ifid.valid   <= '1';
                    ifid.pc      <= pc;
                    ifid.instr   <= if_instr;
                    ifid.raw     <= if_raw;
                    ifid.is_c    <= if_is_c;
                    ifid.illegal <= if_illegal;
                    pc           <= if_next_pc;
                end if;
            end if;
        end if;
    end process;
end rtl;
