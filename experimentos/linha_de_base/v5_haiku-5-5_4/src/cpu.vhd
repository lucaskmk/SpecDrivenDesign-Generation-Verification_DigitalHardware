-- ============================================================================
-- cpu.vhd : RV32I + M + Zba (sh*add) + Zicond, single-cycle datapath.
--
-- Scope of this file (see notes in the reply):
--   * RV32I base integer instructions (except FENCE/ECALL/EBREAK/CSR, see below)
--   * RV32M (MUL/MULH/MULHSU/MULHU/DIV/DIVU/REM/REMU), restoring-free
--     combinational implementation with the ISA special cases
--   * Zba SH1ADD/SH2ADD/SH3ADD, Zicond CZERO.EQZ/CZERO.NEZ
--   * FENCE and unsupported SYSTEM/OPCODE encodings execute as NOP
-- Not implemented here: RV32C, RV32F, Zbb/Zbs, Zicsr/M-mode traps, pipeline.
-- Only ieee.std_logic_1164 and ieee.numeric_std are used.
-- ============================================================================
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

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs    : reg_array_t := (others => (others => '0'));
    signal pc      : std_logic_vector(31 downto 0) := (others => '0');

    signal next_pc : std_logic_vector(31 downto 0);
    signal wb_en   : std_logic;
    signal wb_idx  : std_logic_vector(4 downto 0);
    signal wb_val  : std_logic_vector(31 downto 0);

    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
    constant ONE32  : std_logic_vector(31 downto 0) := x"00000001";

begin

    instr_addr <= pc;

    -- --------------------------------------------------------------------
    -- Sequential state: PC and integer register file (x0 is never written)
    -- --------------------------------------------------------------------
    seq : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if wb_en = '1' then
                regs(to_integer(unsigned(wb_idx))) <= wb_val;
            end if;
        end if;
    end process seq;

    -- --------------------------------------------------------------------
    -- Combinational: decode, execute, memory interface, next PC
    -- --------------------------------------------------------------------
    comb : process(all)
        variable ins      : std_logic_vector(31 downto 0);
        variable op       : std_logic_vector(6 downto 0);
        variable f3       : std_logic_vector(2 downto 0);
        variable f7       : std_logic_vector(6 downto 0);
        variable rd_i     : integer range 0 to 31;
        variable rs1_i    : integer range 0 to 31;
        variable rs2_i    : integer range 0 to 31;
        variable a        : std_logic_vector(31 downto 0);
        variable b        : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable pc_p4    : std_logic_vector(31 downto 0);
        variable res      : std_logic_vector(31 downto 0);
        variable npc      : std_logic_vector(31 downto 0);
        variable addr     : std_logic_vector(31 downto 0);
        variable sh       : std_logic_vector(31 downto 0);
        variable wen      : std_logic;
        variable mwr      : std_logic;
        variable mw       : std_logic_vector(1 downto 0);
        variable taken    : boolean;
        variable shamt    : natural range 0 to 31;
        variable lsh      : natural range 0 to 31;
        variable ss       : signed(63 downto 0);
        variable su       : signed(64 downto 0);
        variable uu       : unsigned(63 downto 0);
    begin
        -- defaults (avoid latches)
        ins    := instr_data;
        op     := ins(6 downto 0);
        f3     := ins(14 downto 12);
        f7     := ins(31 downto 25);
        rd_i   := to_integer(unsigned(ins(11 downto 7)));
        rs1_i  := to_integer(unsigned(ins(19 downto 15)));
        rs2_i  := to_integer(unsigned(ins(24 downto 20)));
        a      := regs(rs1_i);
        b      := regs(rs2_i);

        imm_i  := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s  := std_logic_vector(resize(signed(ins(31 downto 25) & ins(11 downto 7)), 32));
        imm_b  := std_logic_vector(resize(signed(ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0'), 32));
        imm_u  := ins(31 downto 12) & "000000000000";
        imm_j  := std_logic_vector(resize(signed(ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0'), 32));

        pc_p4  := std_logic_vector(unsigned(pc) + 4);
        res    := ZERO32;
        npc    := pc_p4;
        addr   := ZERO32;
        sh     := ZERO32;
        wen    := '0';
        mwr    := '0';
        mw     := "10";
        taken  := false;
        shamt  := 0;
        lsh    := 0;
        ss     := (others => '0');
        su     := (others => '0');
        uu     := (others => '0');

        if ins(1 downto 0) /= "11" then
            -- Compressed encodings are not supported in this file: treat as NOP.
            npc := std_logic_vector(unsigned(pc) + 2);
        else
            case op is

                when "0110111" => -- LUI
                    res := imm_u;
                    wen := '1';

                when "0010111" => -- AUIPC
                    res := std_logic_vector(unsigned(pc) + unsigned(imm_u));
                    wen := '1';

                when "1101111" => -- JAL
                    res := pc_p4;
                    wen := '1';
                    npc := std_logic_vector(unsigned(pc) + unsigned(imm_j));

                when "1100111" => -- JALR
                    res := pc_p4;
                    wen := '1';
                    npc := std_logic_vector(unsigned(a) + unsigned(imm_i)) and x"FFFFFFFE";

                when "1100011" => -- BRANCH
                    case f3 is
                        when "000" => taken := (a = b);
                        when "001" => taken := (a /= b);
                        when "100" => taken := (signed(a) < signed(b));
                        when "101" => taken := (signed(a) >= signed(b));
                        when "110" => taken := (unsigned(a) < unsigned(b));
                        when "111" => taken := (unsigned(a) >= unsigned(b));
                        when others => taken := false;
                    end case;
                    if taken then
                        npc := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                    end if;

                when "0000011" => -- LOAD
                    addr := std_logic_vector(unsigned(a) + unsigned(imm_i));
                    lsh  := to_integer(unsigned(addr(1 downto 0))) * 8;
                    sh   := std_logic_vector(shift_right(unsigned(data_read_data), lsh));
                    case f3 is
                        when "000" =>
                            res := std_logic_vector(resize(signed(sh(7 downto 0)), 32));
                            mw  := "00";
                        when "001" =>
                            res := std_logic_vector(resize(signed(sh(15 downto 0)), 32));
                            mw  := "01";
                        when "010" =>
                            res := sh;
                            mw  := "10";
                        when "100" =>
                            res := std_logic_vector(resize(unsigned(sh(7 downto 0)), 32));
                            mw  := "00";
                        when "101" =>
                            res := std_logic_vector(resize(unsigned(sh(15 downto 0)), 32));
                            mw  := "01";
                        when others =>
                            res := ZERO32;
                            mw  := "10";
                    end case;
                    wen := '1';

                when "0100011" => -- STORE
                    addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
                    mwr  := '1';
                    case f3 is
                        when "000"  => mw := "00";
                        when "001"  => mw := "01";
                        when others => mw := "10";
                    end case;

                when "0010011" => -- OP-IMM
                    wen   := '1';
                    shamt := to_integer(unsigned(ins(24 downto 20)));
                    case f3 is
                        when "000" =>
                            res := std_logic_vector(unsigned(a) + unsigned(imm_i));
                        when "001" =>
                            res := std_logic_vector(shift_left(unsigned(a), shamt));
                        when "010" =>
                            if signed(a) < signed(imm_i) then res := ONE32; else res := ZERO32; end if;
                        when "011" =>
                            if unsigned(a) < unsigned(imm_i) then res := ONE32; else res := ZERO32; end if;
                        when "100" =>
                            res := a xor imm_i;
                        when "101" =>
                            if ins(30) = '1' then
                                res := std_logic_vector(shift_right(signed(a), shamt));
                            else
                                res := std_logic_vector(shift_right(unsigned(a), shamt));
                            end if;
                        when "110" =>
                            res := a or imm_i;
                        when "111" =>
                            res := a and imm_i;
                        when others =>
                            res := ZERO32;
                    end case;

                when "0110011" => -- OP (base, M, Zba, Zicond)
                    wen   := '1';
                    shamt := to_integer(unsigned(b(4 downto 0)));

                    if f7 = "0000001" then
                        -- ---------------- RV32M ----------------
                        ss := signed(a) * signed(b);
                        su := signed(a) * signed('0' & b);
                        uu := unsigned(a) * unsigned(b);
                        case f3 is
                            when "000" => res := std_logic_vector(ss(31 downto 0));
                            when "001" => res := std_logic_vector(ss(63 downto 32));
                            when "010" => res := std_logic_vector(su(63 downto 32));
                            when "011" => res := std_logic_vector(uu(63 downto 32));
                            when "100" => -- DIV
                                if b = ZERO32 then
                                    res := (others => '1');
                                elsif a = x"80000000" and b = x"FFFFFFFF" then
                                    res := a;
                                else
                                    res := std_logic_vector(signed(a) / signed(b));
                                end if;
                            when "101" => -- DIVU
                                if b = ZERO32 then
                                    res := (others => '1');
                                else
                                    res := std_logic_vector(unsigned(a) / unsigned(b));
                                end if;
                            when "110" => -- REM
                                if b = ZERO32 then
                                    res := a;
                                elsif a = x"80000000" and b = x"FFFFFFFF" then
                                    res := ZERO32;
                                else
                                    res := std_logic_vector(signed(a) rem signed(b));
                                end if;
                            when others => -- REMU
                                if b = ZERO32 then
                                    res := a;
                                else
                                    res := std_logic_vector(unsigned(a) rem unsigned(b));
                                end if;
                        end case;

                    elsif f7 = "0000111" then
                        -- ---------------- Zicond ----------------
                        if f3 = "101" then -- CZERO.EQZ
                            if b = ZERO32 then res := ZERO32; else res := a; end if;
                        else               -- CZERO.NEZ (f3 = "111")
                            if b /= ZERO32 then res := ZERO32; else res := a; end if;
                        end if;

                    elsif f7 = "0010000" and (f3 = "010" or f3 = "100" or f3 = "110") then
                        -- ---------------- Zba ----------------
                        if f3 = "010" then
                            res := std_logic_vector(shift_left(unsigned(a), 1) + unsigned(b));
                        elsif f3 = "100" then
                            res := std_logic_vector(shift_left(unsigned(a), 2) + unsigned(b));
                        else
                            res := std_logic_vector(shift_left(unsigned(a), 3) + unsigned(b));
                        end if;

                    else
                        -- ---------------- RV32I register ops ----------------
                        case f3 is
                            when "000" =>
                                if f7(5) = '1' then
                                    res := std_logic_vector(unsigned(a) - unsigned(b));
                                else
                                    res := std_logic_vector(unsigned(a) + unsigned(b));
                                end if;
                            when "001" =>
                                res := std_logic_vector(shift_left(unsigned(a), shamt));
                            when "010" =>
                                if signed(a) < signed(b) then res := ONE32; else res := ZERO32; end if;
                            when "011" =>
                                if unsigned(a) < unsigned(b) then res := ONE32; else res := ZERO32; end if;
                            when "100" =>
                                res := a xor b;
                            when "101" =>
                                if f7(5) = '1' then
                                    res := std_logic_vector(shift_right(signed(a), shamt));
                                else
                                    res := std_logic_vector(shift_right(unsigned(a), shamt));
                                end if;
                            when "110" =>
                                res := a or b;
                            when others =>
                                res := a and b;
                        end case;
                    end if;

                when others =>
                    -- FENCE (0001111), SYSTEM (1110011) and unknown encodings:
                    -- executed as NOP in this file (no trap support).
                    wen := '0';

            end case;
        end if;

        -- outputs of the combinational stage
        if rd_i /= 0 then
            wb_en <= wen;
        else
            wb_en <= '0';
        end if;
        wb_idx          <= ins(11 downto 7);
        wb_val          <= res;
        next_pc         <= npc;

        instr_addr      <= pc;
        data_addr       <= addr;
        data_write      <= mwr;
        data_width      <= mw;
        data_write_data <= b;
    end process comb;

end rtl;
