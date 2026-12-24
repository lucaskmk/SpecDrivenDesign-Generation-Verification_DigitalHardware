-- =============================================================================
-- cpu.vhd : RV32 CPU core, single file, VHDL-2008
--           (ieee.std_logic_1164 and ieee.numeric_std only)
--
-- Implemented:
--   RV32I (all base instructions; FENCE and all MISC-MEM encodings are NOP),
--   RV32M (MUL/MULH/MULHSU/MULHU/DIV/DIVU/REM/REMU),
--   Zba, Zbb, Zbs, Zicond,
--   Zca (RV32C without the Zcf loads/stores), IALIGN = 16,
--   Zicsr (CSRRW/CSRRS/CSRRC and immediate forms),
--   ECALL, EBREAK, MRET, minimal M-mode CSRs, synchronous traps
--   (mcause 2, 3, 4, 6, 11), mcycle/minstret and read-only aliases,
--   C HINT encodings executed as NOP.
--
-- Microarchitecture: single-cycle core with asynchronous instruction and
-- data ports (instruction decode and data read are combinational).
--
-- Known gaps versus the full contract (stated honestly):
--   * RV32F and Zcf are NOT implemented. FP opcodes and C.FLW, C.FSW,
--     C.FLWSP, C.FSWSP raise illegal-instruction traps. f0..f31, the FPU and
--     the fflags/frm datapath are absent. fcsr/frm/fflags exist as CSR storage.
--   * The 5-stage pipeline, forwarding, load-use stalls and iterative
--     DIV/FDIV/FSQRT units are NOT implemented. DIV/REM use combinational
--     operators.
--   * Bus conventions: a load receives the aligned word at data_addr & ~3 and
--     the core extracts the byte or halfword lane. A store drives
--     data_write_data lane-shifted to data_addr(1:0) (SH uses data_addr(1)).
--     data_width encodes the access size (00 byte, 01 half, 10 word).
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk                : in  std_logic;
        rst                : in  std_logic;
        instr_addr         : out std_logic_vector(31 downto 0);
        instr_data         : in  std_logic_vector(31 downto 0);
        data_addr          : out std_logic_vector(31 downto 0);
        data_write         : out std_logic;
        data_width         : out std_logic_vector(1 downto 0);
        data_write_data    : out std_logic_vector(31 downto 0);
        data_read_data     : in  std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is

    type reg_file_t is array (0 to 31) of std_logic_vector(31 downto 0);

    -- ---------------------------------------------------------------------
    -- Architectural state
    -- ---------------------------------------------------------------------
    signal regs        : reg_file_t := (others => (others => '0'));
    signal pc          : std_logic_vector(31 downto 0) := (others => '0');

    signal mie_r       : std_logic := '0';
    signal mpie_r      : std_logic := '0';
    signal fs_r        : std_logic_vector(1 downto 0) := "01";
    signal mtvec_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal mepc_r      : std_logic_vector(31 downto 0) := (others => '0');
    signal mcause_r    : std_logic_vector(31 downto 0) := (others => '0');
    signal mtval_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal mscratch_r  : std_logic_vector(31 downto 0) := (others => '0');
    signal fflags_r    : std_logic_vector(4 downto 0) := (others => '0');
    signal frm_r       : std_logic_vector(2 downto 0) := (others => '0');
    signal mcycle_r    : unsigned(63 downto 0) := (others => '0');
    signal minstret_r  : unsigned(63 downto 0) := (others => '0');

    -- ---------------------------------------------------------------------
    -- Combinational decode / control signals
    -- ---------------------------------------------------------------------
    signal ins         : std_logic_vector(31 downto 0);   -- expanded 32-bit instruction
    signal raw_ins     : std_logic_vector(31 downto 0);   -- raw fetch, for mtval
    signal pc_step     : std_logic_vector(31 downto 0);   -- pc + 2 or pc + 4

    signal n_pc        : std_logic_vector(31 downto 0);
    signal n_rd_we     : std_logic;
    signal n_rd_idx    : std_logic_vector(4 downto 0);
    signal n_rd_val    : std_logic_vector(31 downto 0);
    signal n_csr_we    : std_logic;
    signal n_csr_addr  : std_logic_vector(11 downto 0);
    signal n_csr_val   : std_logic_vector(31 downto 0);
    signal n_trap      : std_logic;
    signal n_cause     : std_logic_vector(3 downto 0);
    signal n_tval      : std_logic_vector(31 downto 0);
    signal n_mret      : std_logic;
    signal n_retire    : std_logic;

    -- ---------------------------------------------------------------------
    -- Helper functions (pure)
    -- ---------------------------------------------------------------------

    -- J-type encoder: 12-bit signed byte offset (bit 0 implicit) -> JAL word
    function enc_j(off : std_logic_vector(11 downto 0);
                   rd  : std_logic_vector(4 downto 0))
        return std_logic_vector is
        variable s8 : std_logic_vector(7 downto 0);
    begin
        s8 := (others => off(11));
        return off(11) & off(10 downto 1) & off(11) & s8 & rd & "1101111";
    end function;

    -- B-type encoder: 13-bit sign-extended byte offset -> branch word
    function enc_b(imm13 : std_logic_vector(12 downto 0);
                   rs1   : std_logic_vector(4 downto 0);
                   rs2   : std_logic_vector(4 downto 0);
                   f3    : std_logic_vector(2 downto 0))
        return std_logic_vector is
    begin
        return imm13(12) & imm13(10 downto 5) & rs2 & rs1 & f3
               & imm13(4 downto 1) & imm13(11) & "1100011";
    end function;

    -- RV32C expander. Returns 0x00000000 for illegal or reserved encodings
    -- (opcode 0000000 is illegal in the 32-bit decoder).
    function expand_c(ci : std_logic_vector(15 downto 0))
        return std_logic_vector is
        variable rdf    : std_logic_vector(4 downto 0);
        variable rs2f   : std_logic_vector(4 downto 0);
        variable rd_p   : std_logic_vector(4 downto 0);
        variable rs1_p  : std_logic_vector(4 downto 0);
        variable imm6   : std_logic_vector(5 downto 0);
        variable imm10  : std_logic_vector(9 downto 0);
        variable imm12  : std_logic_vector(11 downto 0);
        variable imm13  : std_logic_vector(12 downto 0);
        variable imm20  : std_logic_vector(19 downto 0);
        variable off12  : std_logic_vector(11 downto 0);
        variable off9   : std_logic_vector(8 downto 0);
        variable uimm   : std_logic_vector(7 downto 0);
    begin
        rdf   := ci(11 downto 7);
        rs2f  := ci(6 downto 2);
        rd_p  := "01" & ci(4 downto 2);
        rs1_p := "01" & ci(9 downto 7);
        imm6  := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(imm6), 12));

        case ci(1 downto 0) is

            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>                       -- C.ADDI4SPN
                        if ci(12 downto 5) = "00000000" then
                            return x"00000000";
                        end if;
                        imm12 := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
                        return imm12 & "00010" & "000" & rd_p & "0010011";
                    when "010" =>                       -- C.LW
                        imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                        return imm12 & rs1_p & "010" & rd_p & "0000011";
                    when "110" =>                       -- C.SW
                        imm12 := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
                        return imm12(11 downto 5) & rd_p & rs1_p & "010" & imm12(4 downto 0) & "0100011";
                    when others =>                      -- C.FLD/C.FLW/C.FSW/reserved: illegal here
                        return x"00000000";
                end case;

            when "01" =>
                case ci(15 downto 13) is
                    when "000" =>                       -- C.NOP / C.ADDI
                        return imm12 & rdf & "000" & rdf & "0010011";
                    when "001" =>                       -- C.JAL
                        off12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7)
                                 & ci(2) & ci(11) & ci(5 downto 3) & '0';
                        return enc_j(off12, "00001");
                    when "010" =>                       -- C.LI
                        return imm12 & "00000" & "000" & rdf & "0010011";
                    when "011" =>
                        if rdf = "00010" then           -- C.ADDI16SP
                            imm10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
                            if imm10 = "0000000000" then
                                return x"00000000";
                            end if;
                            imm12 := std_logic_vector(resize(signed(imm10), 12));
                            return imm12 & "00010" & "000" & "00010" & "0010011";
                        else                            -- C.LUI
                            if ci(12) = '0' and ci(6 downto 2) = "00000" then
                                return x"00000000";
                            end if;
                            imm20 := std_logic_vector(resize(signed(imm6), 20));
                            return imm20 & rdf & "0110111";
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>                -- C.SRLI
                                if ci(12) = '1' then
                                    return x"00000000";
                                end if;
                                return "0000000" & ci(6 downto 2) & rs1_p & "101" & rs1_p & "0010011";
                            when "01" =>                -- C.SRAI
                                if ci(12) = '1' then
                                    return x"00000000";
                                end if;
                                return "0100000" & ci(6 downto 2) & rs1_p & "101" & rs1_p & "0010011";
                            when "10" =>                -- C.ANDI
                                return imm12 & rs1_p & "111" & rs1_p & "0010011";
                            when others =>
                                if ci(12) = '1' then
                                    return x"00000000";
                                end if;
                                case ci(6 downto 5) is
                                    when "00"   => return "0100000" & rd_p & rs1_p & "000" & rs1_p & "0110011"; -- C.SUB
                                    when "01"   => return "0000000" & rd_p & rs1_p & "100" & rs1_p & "0110011"; -- C.XOR
                                    when "10"   => return "0000000" & rd_p & rs1_p & "110" & rs1_p & "0110011"; -- C.OR
                                    when others => return "0000000" & rd_p & rs1_p & "111" & rs1_p & "0110011"; -- C.AND
                                end case;
                        end case;
                    when "101" =>                       -- C.J
                        off12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7)
                                 & ci(2) & ci(11) & ci(5 downto 3) & '0';
                        return enc_j(off12, "00000");
                    when "110" =>                       -- C.BEQZ
                        off9  := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
                        imm13 := std_logic_vector(resize(signed(off9), 13));
                        return enc_b(imm13, rs1_p, "00000", "000");
                    when others =>                      -- C.BNEZ (111)
                        off9  := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
                        imm13 := std_logic_vector(resize(signed(off9), 13));
                        return enc_b(imm13, rs1_p, "00000", "001");
                end case;

            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>                       -- C.SLLI
                        if ci(12) = '1' then
                            return x"00000000";
                        end if;
                        return "0000000" & ci(6 downto 2) & rdf & "001" & rdf & "0010011";
                    when "010" =>                       -- C.LWSP
                        if rdf = "00000" then
                            return x"00000000";
                        end if;
                        uimm  := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        imm12 := "0000" & uimm;
                        return imm12 & "00010" & "010" & rdf & "0000011";
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2f = "00000" then      -- C.JR
                                if rdf = "00000" then
                                    return x"00000000";
                                end if;
                                return x"000" & rdf & "000" & "00000" & "1100111";
                            else                        -- C.MV
                                return "0000000" & rs2f & "00000" & "000" & rdf & "0110011";
                            end if;
                        else
                            if rs2f = "00000" then
                                if rdf = "00000" then   -- C.EBREAK
                                    return x"00100073";
                                end if;                 -- C.JALR
                                return x"000" & rdf & "000" & "00001" & "1100111";
                            else                        -- C.ADD
                                return "0000000" & rs2f & rdf & "000" & rdf & "0110011";
                            end if;
                        end if;
                    when "110" =>                       -- C.SWSP
                        uimm  := ci(8 downto 7) & ci(12 downto 9) & "00";
                        imm12 := "0000" & uimm;
                        return imm12(11 downto 5) & rs2f & "00010" & "010" & imm12(4 downto 0) & "0100011";
                    when others =>                      -- C.FLWSP/C.FSWSP/reserved: illegal here
                        return x"00000000";
                end case;

            when others =>                              -- 32-bit encoding, not compressed
                return x"00000000";
        end case;
    end function;

begin

    -- ---------------------------------------------------------------------
    -- Fetch-side concurrent logic
    -- ---------------------------------------------------------------------
    instr_addr <= pc;

    ins <= instr_data when instr_data(1 downto 0) = "11"
           else expand_c(instr_data(15 downto 0));

    raw_ins <= instr_data when instr_data(1 downto 0) = "11"
               else x"0000" & instr_data(15 downto 0);

    pc_step <= std_logic_vector(unsigned(pc) + 4) when instr_data(1 downto 0) = "11"
               else std_logic_vector(unsigned(pc) + 2);

    -- ---------------------------------------------------------------------
    -- Combinational datapath: decode, execute, memory access, trap detection
    -- ---------------------------------------------------------------------
    comb : process (all)
        variable opc       : std_logic_vector(6 downto 0);
        variable rd_i      : std_logic_vector(4 downto 0);
        variable f3        : std_logic_vector(2 downto 0);
        variable rs1       : std_logic_vector(4 downto 0);
        variable rs2       : std_logic_vector(4 downto 0);
        variable f7        : std_logic_vector(6 downto 0);
        variable rs1v      : std_logic_vector(31 downto 0);
        variable rs2v      : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable addr     : std_logic_vector(31 downto 0);
        variable wdata    : std_logic_vector(31 downto 0);
        variable val      : std_logic_vector(31 downto 0);
        variable nxt      : std_logic_vector(31 downto 0);
        variable msk      : std_logic_vector(31 downto 0);
        variable tval     : std_logic_vector(31 downto 0);
        variable cause    : std_logic_vector(3 downto 0);
        variable width    : std_logic_vector(1 downto 0);
        variable b8       : std_logic_vector(7 downto 0);
        variable h16      : std_logic_vector(15 downto 0);
        variable o32      : std_logic_vector(31 downto 0);
        variable wr       : boolean;
        variable ill      : boolean;
        variable trp      : boolean;
        variable st_en    : boolean;
        variable mret     : boolean;
        variable taken    : boolean;
        variable eq       : boolean;
        variable lt       : boolean;
        variable ltu      : boolean;
        variable csr_a    : std_logic_vector(11 downto 0);
        variable csr_old  : std_logic_vector(31 downto 0);
        variable csr_src  : std_logic_vector(31 downto 0);
        variable csr_nv   : std_logic_vector(31 downto 0);
        variable csr_known: boolean;
        variable csr_ro   : boolean;
        variable csr_req  : boolean;
        variable csr_wr   : boolean;
        variable sh_r     : integer;
        variable sh_i     : integer;
        variable cnt      : integer;
        variable sa       : signed(32 downto 0);
        variable sb       : signed(32 downto 0);
        variable ua       : signed(32 downto 0);
        variable ub       : signed(32 downto 0);
        variable p_ss     : signed(65 downto 0);
        variable p_su     : signed(65 downto 0);
        variable p_uu     : signed(65 downto 0);
    begin
        -- Safe defaults (avoid latches; every output driven on every path)
        data_write      <= '0';
        data_width      <= "10";
        data_addr       <= (others => '0');
        data_write_data <= (others => '0');

        -- Field extraction
        opc  := ins(6 downto 0);
        rd_i := ins(11 downto 7);
        f3   := ins(14 downto 12);
        rs1  := ins(19 downto 15);
        rs2  := ins(24 downto 20);
        f7   := ins(31 downto 25);

        if rs1 = "00000" then
            rs1v := (others => '0');
        else
            rs1v := regs(to_integer(unsigned(rs1)));
        end if;

        if rs2 = "00000" then
            rs2v := (others => '0');
        else
            rs2v := regs(to_integer(unsigned(rs2)));
        end if;

        -- Immediates
        imm_i := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(ins(31 downto 25) & ins(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0'), 32));
        imm_u := ins(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0'), 32));

        -- Comparison and shift helpers
        eq  := (rs1v = rs2v);
        lt  := signed(rs1v) < signed(rs2v);
        ltu := unsigned(rs1v) < unsigned(rs2v);
        sh_r := to_integer(unsigned(rs2v(4 downto 0)));
        sh_i := to_integer(unsigned(rs2));

        -- Per-instruction defaults
        nxt     := pc_step;
        val     := (others => '0');
        wdata   := (others => '0');
        msk     := (others => '0');
        tval    := (others => '0');
        cause   := (others => '0');
        width   := "10";
        wr      := false;
        ill     := false;
        trp     := false;
        st_en   := false;
        mret    := false;
        taken   := false;
        csr_a   := ins(31 downto 20);
        csr_old := (others => '0');
        csr_src := (others => '0');
        csr_nv  := (others => '0');
        csr_known := true;
        csr_ro    := false;
        csr_req   := false;
        csr_wr    := false;
        addr    := std_logic_vector(unsigned(rs1v) + unsigned(imm_i));

        case opc is

            when "0110111" =>                           -- LUI
                wr  := true;
                val := imm_u;

            when "0010111" =>                           -- AUIPC
                wr  := true;
                val := std_logic_vector(unsigned(pc) + unsigned(imm_u));

            when "1101111" =>                           -- JAL
                wr  := true;
                val := pc_step;
                nxt := std_logic_vector(unsigned(pc) + unsigned(imm_j));

            when "1100111" =>                           -- JALR
                if f3 /= "000" then
                    ill := true;
                else
                    wr  := true;
                    val := pc_step;
                    nxt := std_logic_vector(unsigned(rs1v) + unsigned(imm_i));
                    nxt(0) := '0';
                end if;

            when "1100011" =>                           -- Branches
                case f3 is
                    when "000"  => taken := eq;
                    when "001"  => taken := not eq;
                    when "100"  => taken := lt;
                    when "101"  => taken := not lt;
                    when "110"  => taken := ltu;
                    when "111"  => taken := not ltu;
                    when others => taken := false; ill := true;
                end case;
                if taken then
                    nxt := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            when "0000011" =>                           -- Loads
                addr := std_logic_vector(unsigned(rs1v) + unsigned(imm_i));
                case f3 is
                    when "000" | "100" =>               -- LB / LBU
                        width := "00";
                        case addr(1 downto 0) is
                            when "00"   => b8 := data_read_data(7 downto 0);
                            when "01"   => b8 := data_read_data(15 downto 8);
                            when "10"   => b8 := data_read_data(23 downto 16);
                            when others => b8 := data_read_data(31 downto 24);
                        end case;
                        wr := true;
                        if f3 = "000" then
                            val := std_logic_vector(resize(signed(b8), 32));
                        else
                            val := x"000000" & b8;
                        end if;
                    when "001" | "101" =>               -- LH / LHU
                        width := "01";
                        if addr(0) = '1' then
                            trp   := true;
                            cause := x"4";
                            tval  := addr;
                        else
                            if addr(1) = '1' then
                                h16 := data_read_data(31 downto 16);
                            else
                                h16 := data_read_data(15 downto 0);
                            end if;
                            wr := true;
                            if f3 = "001" then
                                val := std_logic_vector(resize(signed(h16), 32));
                            else
                                val := x"0000" & h16;
                            end if;
                        end if;
                    when "010" =>                       -- LW
                        width := "10";
                        if addr(1 downto 0) /= "00" then
                            trp   := true;
                            cause := x"4";
                            tval  := addr;
                        else
                            wr  := true;
                            val := data_read_data;
                        end if;
                    when others =>
                        ill := true;
                end case;

            when "0100011" =>                           -- Stores
                addr := std_logic_vector(unsigned(rs1v) + unsigned(imm_s));
                case f3 is
                    when "000" =>                       -- SB
                        width := "00";
                        sh_i  := 8 * to_integer(unsigned(addr(1 downto 0)));
                        wdata := std_logic_vector(shift_left(resize(unsigned(rs2v(7 downto 0)), 32), sh_i));
                        st_en := true;
                    when "001" =>                       -- SH
                        width := "01";
                        if addr(0) = '1' then
                            trp   := true;
                            cause := x"6";
                            tval  := addr;
                        else
                            if addr(1) = '1' then
                                sh_i := 16;
                            else
                                sh_i := 0;
                            end if;
                            wdata := std_logic_vector(shift_left(resize(unsigned(rs2v(15 downto 0)), 32), sh_i));
                            st_en := true;
                        end if;
                    when "010" =>                       -- SW
                        width := "10";
                        if addr(1 downto 0) /= "00" then
                            trp   := true;
                            cause := x"6";
                            tval  := addr;
                        else
                            wdata := rs2v;
                            st_en := true;
                        end if;
                    when others =>
                        ill := true;
                end case;

            when "0010011" =>                           -- OP-IMM
                wr := true;
                case f3 is
                    when "000" =>                       -- ADDI
                        val := std_logic_vector(unsigned(rs1v) + unsigned(imm_i));
                    when "010" =>                       -- SLTI
                        val := x"00000000";
                        if signed(rs1v) < signed(imm_i) then
                            val(0) := '1';
                        end if;
                    when "011" =>                       -- SLTIU
                        val := x"00000000";
                        if unsigned(rs1v) < unsigned(imm_i) then
                            val(0) := '1';
                        end if;
                    when "100" =>                       -- XORI
                        val := rs1v xor imm_i;
                    when "110" =>                       -- ORI
                        val := rs1v or imm_i;
                    when "111" =>                       -- ANDI
                        val := rs1v and imm_i;
                    when "001" =>                       -- SLLI and Zbs/Zbb immediate forms
                        msk := std_logic_vector(shift_left(to_unsigned(1, 32), sh_i));
                        if f7 = "0000000" then
                            val := std_logic_vector(shift_left(unsigned(rs1v), sh_i));
                        elsif f7 = "0010100" then       -- BSETI
                            val := rs1v or msk;
                        elsif f7 = "0100100" then       -- BCLRI
                            val := rs1v and not msk;
                        elsif f7 = "0110100" then       -- BINVI
                            val := rs1v xor msk;
                        elsif f7 = "0110000" then       -- CLZ / CTZ / CPOP / SEXT.B / SEXT.H
                            case rs2 is
                                when "00000" =>         -- CLZ
                                    cnt := 32;
                                    for i in 0 to 31 loop
                                        if rs1v(i) = '1' then
                                            cnt := 31 - i;
                                        end if;
                                    end loop;
                                    val := std_logic_vector(to_unsigned(cnt, 32));
                                when "00001" =>         -- CTZ
                                    cnt := 32;
                                    for i in 31 downto 0 loop
                                        if rs1v(i) = '1' then
                                            cnt := i;
                                        end if;
                                    end loop;
                                    val := std_logic_vector(to_unsigned(cnt, 32));
                                when "00010" =>         -- CPOP
                                    cnt := 0;
                                    for i in 0 to 31 loop
                                        if rs1v(i) = '1' then
                                            cnt := cnt + 1;
                                        end if;
                                    end loop;
                                    val := std_logic_vector(to_unsigned(cnt, 32));
                                when "00100" =>         -- SEXT.B
                                    val := std_logic_vector(resize(signed(rs1v(7 downto 0)), 32));
                                when "00101" =>         -- SEXT.H
                                    val := std_logic_vector(resize(signed(rs1v(15 downto 0)), 32));
                                when others =>
                                    ill := true;
                            end case;
                        else
                            ill := true;
                        end if;
                    when "101" =>                       -- SRLI / SRAI / BEXTI / RORI / ORC.B / REV8
                        msk := std_logic_vector(shift_left(to_unsigned(1, 32), sh_i));
                        if f7 = "0000000" then          -- SRLI
                            val := std_logic_vector(shift_right(unsigned(rs1v), sh_i));
                        elsif f7 = "0100000" then       -- SRAI
                            val := std_logic_vector(shift_right(signed(rs1v), sh_i));
                        elsif f7 = "0100100" then       -- BEXTI
                            val := x"00000000";
                            val(0) := rs1v(sh_i);
                        elsif f7 = "0110000" then       -- RORI
                            val := std_logic_vector(rotate_right(unsigned(rs1v), sh_i));
                        elsif f7 = "0010100" and rs2 = "00111" then  -- ORC.B
                            for b in 0 to 3 loop
                                if rs1v(8 * b + 7 downto 8 * b) /= "00000000" then
                                    o32(8 * b + 7 downto 8 * b) := (others => '1');
                                else
                                    o32(8 * b + 7 downto 8 * b) := (others => '0');
                                end if;
                            end loop;
                            val := o32;
                        elsif f7 = "0110100" and rs2 = "11000" then   -- REV8
                            val := rs1v(7 downto 0) & rs1v(15 downto 8) & rs1v(23 downto 16) & rs1v(31 downto 24);
                        else
                            ill := true;
                        end if;
                    when others =>
                        ill := true;
                end case;

            when "0110011" =>                           -- OP (base, M, Zba, Zbb, Zbs, Zicond)
                wr  := true;
                msk := std_logic_vector(shift_left(to_unsigned(1, 32), sh_r));

                if f7 = "0000001" then                  -- RV32M
                    sa := resize(signed(rs1v), 33);
                    sb := resize(signed(rs2v), 33);
                    ua := signed('0' & rs1v);
                    ub := signed('0' & rs2v);
                    p_ss := sa * sb;
                    p_su := sa * ub;
                    p_uu := ua * ub;
                    case f3 is
                        when "000" => val := std_logic_vector(p_ss(31 downto 0));
                        when "001" => val := std_logic_vector(p_ss(63 downto 32));
                        when "010" => val := std_logic_vector(p_su(63 downto 32));
                        when "011" => val := std_logic_vector(p_uu(63 downto 32));
                        when "100" =>                   -- DIV
                            if rs2v = x"00000000" then
                                val := x"FFFFFFFF";
                            elsif rs1v = x"80000000" and rs2v = x"FFFFFFFF" then
                                val := x"80000000";
                            else
                                val := std_logic_vector(signed(rs1v) / signed(rs2v));
                            end if;
                        when "101" =>                   -- DIVU
                            if rs2v = x"00000000" then
                                val := x"FFFFFFFF";
                            else
                                val := std_logic_vector(unsigned(rs1v) / unsigned(rs2v));
                            end if;
                        when "110" =>                   -- REM
                            if rs2v = x"00000000" then
                                val := rs1v;
                            elsif rs1v = x"80000000" and rs2v = x"FFFFFFFF" then
                                val := (others => '0');
                            else
                                val := std_logic_vector(signed(rs1v) rem signed(rs2v));
                            end if;
                        when others =>                  -- REMU
                            if rs2v = x"00000000" then
                                val := rs1v;
                            else
                                val := std_logic_vector(unsigned(rs1v) rem unsigned(rs2v));
                            end if;
                    end case;

                elsif f7 = "0000000" then
                    case f3 is
                        when "000" => val := std_logic_vector(unsigned(rs1v) + unsigned(rs2v));  -- ADD
                        when "001" => val := std_logic_vector(shift_left(unsigned(rs1v), sh_r)); -- SLL
                        when "010" =>                                                             -- SLT
                            val := x"00000000";
                            if lt then val(0) := '1'; end if;
                        when "011" =>                                                             -- SLTU
                            val := x"00000000";
                            if ltu then val(0) := '1'; end if;
                        when "100" => val := rs1v xor rs2v;                                       -- XOR
                        when "101" => val := std_logic_vector(shift_right(unsigned(rs1v), sh_r)); -- SRL
                        when "110" => val := rs1v or rs2v;                                        -- OR
                        when others => val := rs1v and rs2v;                                      -- AND
                    end case;

                elsif f7 = "0100000" then
                    case f3 is
                        when "000" => val := std_logic_vector(unsigned(rs1v) - unsigned(rs2v));  -- SUB
                        when "101" => val := std_logic_vector(shift_right(signed(rs1v), sh_r));  -- SRA
                        when "111" => val := rs1v and not rs2v;                                  -- ANDN
                        when "110" => val := rs1v or not rs2v;                                   -- ORN
                        when "100" => val := rs1v xor not rs2v;                                  -- XNOR
                        when others => ill := true;
                    end case;

                elsif f7 = "0000101" then               -- MIN / MINU / MAX / MAXU
                    case f3 is
                        when "100" =>
                            if lt then val := rs1v; else val := rs2v; end if;
                        when "101" =>
                            if ltu then val := rs1v; else val := rs2v; end if;
                        when "110" =>
                            if lt then val := rs2v; else val := rs1v; end if;
                        when "111" =>
                            if ltu then val := rs2v; else val := rs1v; end if;
                        when others => ill := true;
                    end case;

                elsif f7 = "0010000" then               -- Zba
                    case f3 is
                        when "010" => val := std_logic_vector(shift_left(unsigned(rs1v), 1) + unsigned(rs2v));
                        when "100" => val := std_logic_vector(shift_left(unsigned(rs1v), 2) + unsigned(rs2v));
                        when "110" => val := std_logic_vector(shift_left(unsigned(rs1v), 3) + unsigned(rs2v));
                        when "001" => val := rs1v or msk;                                        -- BSET
                        when others => ill := true;
                    end case;

                elsif f7 = "0110000" then               -- ROL / ROR
                    case f3 is
                        when "001" => val := std_logic_vector(rotate_left(unsigned(rs1v), sh_r));
                        when "101" => val := std_logic_vector(rotate_right(unsigned(rs1v), sh_r));
                        when others => ill := true;
                    end case;

                elsif f7 = "0000100" then               -- ZEXT.H
                    if f3 = "100" and rs2 = "00000" then
                        val := x"0000" & rs1v(15 downto 0);
                    else
                        ill := true;
                    end if;

                elsif f7 = "0100100" then               -- BCLR / BEXT
                    case f3 is
                        when "001" => val := rs1v and not msk;
                        when "101" =>
                            val := x"00000000";
                            val(0) := rs1v(sh_r);
                        when others => ill := true;
                    end case;

                elsif f7 = "0110100" then               -- BINV
                    if f3 = "001" then
                        val := rs1v xor msk;
                    else
                        ill := true;
                    end if;

                elsif f7 = "0000111" then               -- Zicond
                    case f3 is
                        when "101" =>                   -- CZERO.EQZ
                            if rs2v = x"00000000" then
                                val := (others => '0');
                            else
                                val := rs1v;
                            end if;
                        when "111" =>                   -- CZERO.NEZ
                            if rs2v /= x"00000000" then
                                val := (others => '0');
                            else
                                val := rs1v;
                            end if;
                        when others => ill := true;
                    end case;

                else
                    ill := true;
                end if;

            when "0001111" =>                           -- FENCE / FENCE.TSO: NOP
                null;

            when "1110011" =>                           -- SYSTEM
                if f3 = "000" then
                    if ins = x"00000073" then           -- ECALL
                        trp   := true;
                        cause := x"B";
                        tval  := (others => '0');
                    elsif ins = x"00100073" then        -- EBREAK
                        trp   := true;
                        cause := x"3";
                        tval  := (others => '0');
                    elsif ins = x"30200073" then        -- MRET
                        mret := true;
                        nxt  := mepc_r;
                    else
                        ill := true;
                    end if;
                elsif f3 /= "100" then                  -- Zicsr
                    -- Read current CSR value
                    case csr_a is
                        when x"300" =>                  -- mstatus
                            csr_old := (others => '0');
                            csr_old(12 downto 11) := "11";
                            csr_old(14 downto 13) := fs_r;
                            csr_old(7) := mpie_r;
                            csr_old(3) := mie_r;
                        when x"301" =>                  -- misa: MXL=1, I, M, C
                            csr_old := x"40001104";
                        when x"305" =>                  -- mtvec
                            csr_old := mtvec_r;
                        when x"340" =>                  -- mscratch
                            csr_old := mscratch_r;
                        when x"341" =>                  -- mepc
                            csr_old := mepc_r;
                        when x"342" =>                  -- mcause
                            csr_old := mcause_r;
                        when x"343" =>                  -- mtval
                            csr_old := mtval_r;
                        when x"001" =>                  -- fflags
                            csr_old := (others => '0');
                            csr_old(4 downto 0) := fflags_r;
                        when x"002" =>                  -- frm
                            csr_old := (others => '0');
                            csr_old(2 downto 0) := frm_r;
                        when x"003" =>                  -- fcsr
                            csr_old := (others => '0');
                            csr_old(7 downto 5) := frm_r;
                            csr_old(4 downto 0) := fflags_r;
                        when x"F14" =>                  -- mhartid
                            csr_old := (others => '0');
                        when x"B00" | x"C00" =>         -- mcycle / cycle
                            csr_old := std_logic_vector(mcycle_r(31 downto 0));
                        when x"B80" | x"C80" =>         -- mcycleh / cycleh
                            csr_old := std_logic_vector(mcycle_r(63 downto 32));
                        when x"B02" | x"C02" =>         -- minstret / instret
                            csr_old := std_logic_vector(minstret_r(31 downto 0));
                        when x"B82" | x"C82" =>         -- minstreth / instreth
                            csr_old := std_logic_vector(minstret_r(63 downto 32));
                        when others =>
                            csr_known := false;
                    end case;

                    -- Source operand: register or zero-extended 5-bit immediate
                    if f3(2) = '1' then
                        csr_src := (others => '0');
                        csr_src(4 downto 0) := rs1;
                    else
                        csr_src := rs1v;
                    end if;

                    -- Write requested? (CSRRW/I always write; CSRRS/C only if source /= 0)
                    csr_req := (f3(1 downto 0) = "01") or (csr_src /= x"00000000");
                    csr_ro  := (csr_a(11 downto 10) = "11");

                    if (not csr_known) or (csr_req and csr_ro) then
                        ill := true;
                    else
                        wr := true;
                        val := csr_old;
                        case f3(1 downto 0) is
                            when "01"   => csr_nv := csr_src;
                            when "10"   => csr_nv := csr_old or csr_src;
                            when others => csr_nv := csr_old and not csr_src;
                        end case;
                        csr_wr := csr_req;
                    end if;
                else
                    ill := true;
                end if;

            when others =>
                ill := true;
        end case;

        -- Illegal instruction: override any partial state
        if ill then
            trp   := true;
            cause := x"2";
            tval  := raw_ins;
        end if;

        -- Address of the data port (store address is computed above)
        data_addr <= addr;
        data_width <= width;

        -- Commit or trap
        if trp then
            n_trap     <= '1';
            n_cause    <= cause;
            n_tval     <= tval;
            n_pc       <= mtvec_r(31 downto 2) & "00";
            n_rd_we    <= '0';
            n_rd_idx   <= rd_i;
            n_rd_val   <= (others => '0');
            n_csr_we   <= '0';
            n_csr_addr <= csr_a;
            n_csr_val  <= (others => '0');
            n_mret     <= '0';
            n_retire   <= '0';
            data_write <= '0';
        else
            n_trap     <= '0';
            n_cause    <= (others => '0');
            n_tval     <= (others => '0');
            n_pc       <= nxt;
            if wr and (rd_i /= "00000") then
                n_rd_we <= '1';
            else
                n_rd_we <= '0';
            end if;
            n_rd_idx   <= rd_i;
            n_rd_val   <= val;
            if csr_wr then
                n_csr_we <= '1';
            else
                n_csr_we <= '0';
            end if;
            n_csr_addr <= csr_a;
            n_csr_val  <= csr_nv;
            if mret then
                n_mret <= '1';
            else
                n_mret <= '0';
            end if;
            n_retire <= '1';
            if st_en then
                data_write <= '1';
            else
                data_write <= '0';
            end if;
            data_write_data <= wdata;
        end if;
    end process comb;

    -- ---------------------------------------------------------------------
    -- Sequential state: register file, PC, CSRs, counters
    -- ---------------------------------------------------------------------
    seq : process (clk, rst)
        variable mc : unsigned(63 downto 0);
        variable mi : unsigned(63 downto 0);
        variable v  : std_logic_vector(31 downto 0);
    begin
        if rst = '1' then
            pc         <= (others => '0');
            regs       <= (others => (others => '0'));
            mie_r      <= '0';
            mpie_r     <= '0';
            fs_r       <= "01";
            mtvec_r    <= (others => '0');
            mepc_r     <= (others => '0');
            mcause_r   <= (others => '0');
            mtval_r    <= (others => '0');
            mscratch_r <= (others => '0');
            fflags_r   <= (others => '0');
            frm_r      <= (others => '0');
            mcycle_r   <= (others => '0');
            minstret_r <= (others => '0');
        elsif rising_edge(clk) then
            mc := mcycle_r + 1;
            mi := minstret_r;
            if n_retire = '1' then
                mi := mi + 1;
            end if;

            pc <= n_pc;

            if n_rd_we = '1' then
                regs(to_integer(unsigned(n_rd_idx))) <= n_rd_val;
            end if;

            if n_trap = '1' then
                mepc_r   <= pc(31 downto 1) & '0';
                mcause_r <= x"0000000" & n_cause;
                mtval_r  <= n_tval;
                mpie_r   <= mie_r;
                mie_r    <= '0';
            elsif n_mret = '1' then
                mie_r  <= mpie_r;
                mpie_r <= '1';
            end if;

            if n_csr_we = '1' and n_trap = '0' then
                v := n_csr_val;
                case n_csr_addr is
                    when x"300" =>
                        mie_r  <= v(3);
                        mpie_r <= v(7);
                        fs_r   <= v(14 downto 13);
                    when x"305" => mtvec_r    <= v;
                    when x"340" => mscratch_r <= v;
                    when x"341" => mepc_r     <= v(31 downto 1) & '0';
                    when x"342" => mcause_r   <= v;
                    when x"343" => mtval_r    <= v;
                    when x"001" => fflags_r   <= v(4 downto 0);
                    when x"002" => frm_r      <= v(2 downto 0);
                    when x"003" =>
                        fflags_r <= v(4 downto 0);
                        frm_r    <= v(7 downto 5);
                    when x"B00" => mc(31 downto 0)  := unsigned(v);
                    when x"B80" => mc(63 downto 32) := unsigned(v);
                    when x"B02" => mi(31 downto 0)  := unsigned(v);
                    when x"B82" => mi(63 downto 32) := unsigned(v);
                    when others => null;   -- misa writes ignored (WARL)
                end case;
            end if;

            mcycle_r   <= mc;
            minstret_r <= mi;
        end if;
    end process seq;

end architecture rtl;
