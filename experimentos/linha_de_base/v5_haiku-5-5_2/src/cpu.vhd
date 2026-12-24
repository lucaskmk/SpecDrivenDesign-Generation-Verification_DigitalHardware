-- ============================================================================
-- cpu.vhd : RISC-V CPU core (PART 1 of N)
-- ----------------------------------------------------------------------------
-- Implemented in this part:
--   * RV32I base integer instructions (except ECALL/EBREAK/CSR/MRET, which
--     are decoded as NOP for now)
--   * FENCE / FENCE.TSO executed as NOP
--   * RV32M multiply family: MUL, MULH, MULHSU, MULHU
--
-- Not yet implemented in this part (planned for later parts):
--   * 5-stage pipeline with forwarding/hazards (currently single-cycle)
--   * DIV/DIVU/REM/REMU (iterative unit required)
--   * RV32C compressed decoder (IALIGN = 16)
--   * Zicsr, M-mode traps, mstatus/mtvec/mepc/mcause, counters
--   * RV32F register file and FPU
--   * RV32B and Zicond
--
-- Memory interface conventions used here:
--   * instr_data is read combinationally at instr_addr (= pc).
--   * Loads: data_addr = rs1 + imm; read data is taken combinationally from
--     data_read_data (word aligned at data_addr & 0xFFFFFFFC) and the byte or
--     halfword is selected with data_addr(1 downto 0).
--   * Stores: data_write_data places the store value in its byte lane
--     (value shifted left by 8 * data_addr(1 downto 0)); data_width is
--     "00" (byte), "01" (halfword) or "10" (word); data_addr is the byte address.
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

    type reg_file_t is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs     : reg_file_t := (others => (others => '0'));
    signal pc       : std_logic_vector(31 downto 0) := (others => '0');

    -- Combinational results produced by the 'comb' process
    signal next_pc  : std_logic_vector(31 downto 0) := (others => '0');
    signal rd_we    : std_logic := '0';
    signal rd_idx   : integer range 0 to 31 := 0;
    signal rd_val   : std_logic_vector(31 downto 0) := (others => '0');

begin

    instr_addr <= pc;

    -- --------------------------------------------------------------------
    -- Combinational datapath: decode, execute, memory access controls
    -- --------------------------------------------------------------------
    comb : process (all)
        variable ins      : std_logic_vector(31 downto 0);
        variable opc      : std_logic_vector(6 downto 0);
        variable f3       : std_logic_vector(2 downto 0);
        variable rd_i     : natural range 0 to 31;
        variable rs1_i    : natural range 0 to 31;
        variable rs2_i    : natural range 0 to 31;
        variable a        : std_logic_vector(31 downto 0);
        variable b        : std_logic_vector(31 downto 0);
        variable op2      : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable pc4      : std_logic_vector(31 downto 0);
        variable res      : std_logic_vector(31 downto 0);
        variable nxt      : std_logic_vector(31 downto 0);
        variable addr     : std_logic_vector(31 downto 0);
        variable sh_word  : std_logic_vector(31 downto 0);
        variable wd       : std_logic_vector(31 downto 0);
        variable off      : natural range 0 to 3;
        variable sh       : natural range 0 to 31;
        variable taken    : boolean;
        variable we       : std_logic;
        variable wr       : std_logic;
        variable wid      : std_logic_vector(1 downto 0);
        variable ss       : signed(63 downto 0);
        variable su       : signed(63 downto 0);
        variable uu       : unsigned(63 downto 0);
    begin
        -- Field extraction
        ins   := instr_data;
        opc   := ins(6 downto 0);
        f3    := ins(14 downto 12);
        rd_i  := to_integer(unsigned(ins(11 downto 7)));
        rs1_i := to_integer(unsigned(ins(19 downto 15)));
        rs2_i := to_integer(unsigned(ins(24 downto 20)));
        a     := regs(rs1_i);
        b     := regs(rs2_i);

        -- Immediates (sign-extended as per RV32I)
        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(ins(31 downto 25) & ins(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0'), 32));
        imm_u := ins(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0'), 32));

        -- Second ALU operand: rs2 for R-type and branches, immediate otherwise
        op2 := imm_i;
        if opc = "0110011" or opc = "1100011" then
            op2 := b;
        end if;

        -- Defaults (avoid latches)
        pc4   := std_logic_vector(unsigned(pc) + 4);
        res   := (others => '0');
        nxt   := pc4;
        we    := '0';
        wr    := '0';
        wid   := "10";
        wd    := b;
        taken := false;
        sh    := to_integer(unsigned(op2(4 downto 0)));

        -- Effective address: store uses S-type immediate, others I-type
        if opc = "0100011" then
            addr := std_logic_vector(unsigned(a) + unsigned(imm_s));
        else
            addr := std_logic_vector(unsigned(a) + unsigned(imm_i));
        end if;
        off := to_integer(unsigned(addr(1 downto 0)));

        -- Multiply operands (computed unconditionally; used only by MUL family)
        ss := signed(a) * signed(b);
        su := resize(signed(a) * signed('0' & b), 64);
        uu := unsigned(a) * unsigned(b);

        case opc is

            when "0110111" =>                       -- LUI
                we  := '1';
                res := imm_u;

            when "0010111" =>                       -- AUIPC
                we  := '1';
                res := std_logic_vector(unsigned(pc) + unsigned(imm_u));

            when "1101111" =>                       -- JAL
                we  := '1';
                res := pc4;
                nxt := std_logic_vector(unsigned(pc) + unsigned(imm_j));

            when "1100111" =>                       -- JALR
                we  := '1';
                res := pc4;
                nxt := std_logic_vector(unsigned(a) + unsigned(imm_i));
                nxt(0) := '0';

            when "1100011" =>                       -- BRANCH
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
                    nxt := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            when "0000011" =>                       -- LOAD
                sh_word := std_logic_vector(shift_right(unsigned(data_read_data), 8 * off));
                case f3 is
                    when "000" =>                   -- LB
                        we  := '1';
                        res := std_logic_vector(resize(signed(sh_word(7 downto 0)), 32));
                    when "001" =>                   -- LH
                        we  := '1';
                        res := std_logic_vector(resize(signed(sh_word(15 downto 0)), 32));
                    when "010" =>                   -- LW
                        we  := '1';
                        res := data_read_data;
                    when "100" =>                   -- LBU
                        we  := '1';
                        res := std_logic_vector(resize(unsigned(sh_word(7 downto 0)), 32));
                    when "101" =>                   -- LHU
                        we  := '1';
                        res := std_logic_vector(resize(unsigned(sh_word(15 downto 0)), 32));
                    when others =>
                        we  := '0';
                end case;

            when "0100011" =>                       -- STORE
                case f3 is
                    when "000" | "001" | "010" =>   -- SB, SH, SW
                        wr  := '1';
                        wid := f3(1 downto 0);
                    when others =>
                        wr  := '0';
                end case;
                wd := std_logic_vector(shift_left(unsigned(b), 8 * off));

            when "0010011" | "0110011" =>           -- OP-IMM / OP
                we := '1';
                if opc = "0110011" and ins(31 downto 25) = "0000001" then
                    -- RV32M: MUL family (DIV/REM not yet implemented)
                    if f3(2) = '0' then
                        case f3(1 downto 0) is
                            when "00"  => res := std_logic_vector(ss(31 downto 0));   -- MUL
                            when "01"  => res := std_logic_vector(ss(63 downto 32));  -- MULH
                            when "10"  => res := std_logic_vector(su(63 downto 32));  -- MULHSU
                            when others => res := std_logic_vector(uu(63 downto 32)); -- MULHU
                        end case;
                    else
                        we := '0';                  -- DIV/REM: pending iterative unit
                    end if;
                else
                    case f3 is
                        when "000" =>               -- ADD / SUB / ADDI
                            if opc = "0110011" and ins(30) = '1' then
                                res := std_logic_vector(unsigned(a) - unsigned(op2));
                            else
                                res := std_logic_vector(unsigned(a) + unsigned(op2));
                            end if;
                        when "001" =>               -- SLL / SLLI
                            res := std_logic_vector(shift_left(unsigned(a), sh));
                        when "010" =>               -- SLT / SLTI
                            if signed(a) < signed(op2) then
                                res := x"00000001";
                            else
                                res := x"00000000";
                            end if;
                        when "011" =>               -- SLTU / SLTIU
                            if unsigned(a) < unsigned(op2) then
                                res := x"00000001";
                            else
                                res := x"00000000";
                            end if;
                        when "100" =>               -- XOR / XORI
                            res := a xor op2;
                        when "101" =>               -- SRL / SRA / SRLI / SRAI
                            if ins(30) = '1' then
                                res := std_logic_vector(shift_right(signed(a), sh));
                            else
                                res := std_logic_vector(shift_right(unsigned(a), sh));
                            end if;
                        when "110" =>               -- OR / ORI
                            res := a or op2;
                        when others =>              -- AND / ANDI
                            res := a and op2;
                    end case;
                end if;

            when "0001111" =>                       -- FENCE / FENCE.TSO: NOP
                null;

            when others =>                          -- unsupported: NOP for now
                null;

        end case;

        -- x0 is hard-wired to zero
        if rd_i = 0 then
            we := '0';
        end if;

        next_pc         <= nxt;
        rd_we           <= we;
        rd_idx          <= rd_i;
        rd_val          <= res;
        data_write      <= wr;
        data_width      <= wid;
        data_addr       <= addr;
        data_write_data <= wd;
    end process comb;

    -- --------------------------------------------------------------------
    -- Sequential state: PC and register file (async reset, active high)
    -- --------------------------------------------------------------------
    seq : process (clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if rd_we = '1' then
                regs(rd_idx) <= rd_val;
            end if;
        end if;
    end process seq;

end architecture rtl;
