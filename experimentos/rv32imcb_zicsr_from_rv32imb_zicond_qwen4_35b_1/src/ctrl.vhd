library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity ctrl is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        reg_write : out std_logic;
        wb_sel : out std_logic_vector(1 downto 0);
        alu_src : out std_logic;
        imm_sel : out std_logic_vector(2 downto 0);
        pc_src : out std_logic_vector(1 downto 0);
        branch_taken : out std_logic;
        mem_write : out std_logic;
        mem_width : out std_logic_vector(1 downto 0);
        load_sel : out std_logic_vector(2 downto 0);
        illegal : out std_logic;
        sys_op : out std_logic_vector(3 downto 0);
        csr_addr : out std_logic_vector(11 downto 0)
    );
end ctrl;

-- Pure combinational decoder of the canonical 32-bit instruction word.
-- Every output is a function of (instr, rs1_data, rs2_data) only; there is no
-- clock, no reset and no state.  All assignments inside the process target
-- variables (':='), and the twelve outputs are driven exactly once at the end
-- of the process, so no latch can be inferred and totality is guaranteed.
architecture rtl of ctrl is
    constant OP_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OP_FENCE  : std_logic_vector(6 downto 0) := "0001111";
    constant OP_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OP_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OP_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OP_OP     : std_logic_vector(6 downto 0) := "0110011";
    constant OP_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OP_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OP_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OP_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OP_SYSTEM : std_logic_vector(6 downto 0) := "1110011";
begin

    process(instr, rs1_data, rs2_data)
        variable opcode    : std_logic_vector(6 downto 0);
        variable funct3    : std_logic_vector(2 downto 0);
        variable funct7    : std_logic_vector(6 downto 0);
        variable rs2_field : std_logic_vector(4 downto 0);
        variable rs1_field : std_logic_vector(4 downto 0);
        variable rd_field  : std_logic_vector(4 downto 0);
        variable csr_f     : std_logic_vector(11 downto 0);
        variable csr_ro    : std_logic;
        variable legal     : std_logic;
        variable ill       : std_logic;
        variable sop       : std_logic_vector(3 downto 0);
        variable rw        : std_logic;
        variable wbs       : std_logic_vector(1 downto 0);
        variable asrc      : std_logic;
        variable isel      : std_logic_vector(2 downto 0);
        variable psrc      : std_logic_vector(1 downto 0);
        variable bt        : std_logic;
        variable mwr       : std_logic;
        variable mwd       : std_logic_vector(1 downto 0);
        variable lsel      : std_logic_vector(2 downto 0);
    begin
        ----------------------------------------------------------------
        -- Field extraction
        ----------------------------------------------------------------
        opcode    := instr(6 downto 0);
        funct3    := instr(14 downto 12);
        funct7    := instr(31 downto 25);
        rs2_field := instr(24 downto 20);
        rs1_field := instr(19 downto 15);
        rd_field  := instr(11 downto 7);
        csr_f     := instr(31 downto 20);
        csr_ro    := csr_f(11) and csr_f(10);

        ----------------------------------------------------------------
        -- Class defaults: the no-effect tuple (also the starting point
        -- of every legal class; legal classes only overlay their own
        -- columns).
        ----------------------------------------------------------------
        legal := '0';
        ill   := '0';
        sop   := "0000";
        rw    := '0';
        wbs   := "00";
        asrc  := '0';
        isel  := "000";
        psrc  := "00";
        bt    := '0';
        mwr   := '0';
        mwd   := "00";
        lsel  := "000";

        case opcode is

            ----------------------------------------------------------------
            -- opcode 0000011 : LOAD
            ----------------------------------------------------------------
            when OP_LOAD =>
                case funct3 is
                    when "000" =>              -- LB
                        legal := '1';
                        mwd   := "00";
                        lsel  := "000";
                    when "001" =>              -- LH
                        legal := '1';
                        mwd   := "01";
                        lsel  := "001";
                    when "010" =>              -- LW
                        legal := '1';
                        mwd   := "10";
                        lsel  := "010";
                    when "100" =>              -- LBU
                        legal := '1';
                        mwd   := "00";
                        lsel  := "011";
                    when "101" =>              -- LHU
                        legal := '1';
                        mwd   := "01";
                        lsel  := "100";
                    when others =>             -- 011, 110, 111 -> no-effect
                        legal := '0';
                end case;
                if legal = '1' then
                    rw   := '1';
                    wbs  := "10";
                    asrc := '1';
                    isel := "000";
                end if;

            ----------------------------------------------------------------
            -- opcode 0001111 : FENCE decoded as an architectural NOP.
            -- Only opcode and funct3 are inspected; pred/succ, rs1 and rd
            -- are don't-care (covers FENCE.TSO and every HINT variant).
            ----------------------------------------------------------------
            when OP_FENCE =>
                if funct3 = "000" then
                    legal := '1';
                    sop   := "1010";
                else
                    legal := '0';              -- includes FENCE.I (001)
                end if;

            ----------------------------------------------------------------
            -- opcode 0010011 : OP-IMM (21 legal rows)
            ----------------------------------------------------------------
            when OP_OPIMM =>
                case funct3 is
                    when "000" =>              -- ADDI
                        legal := '1';
                    when "001" =>
                        case funct7 is
                            when "0000000" =>  -- SLLI
                                legal := '1';
                            when "0010100" =>  -- BSETI
                                legal := '1';
                            when "0100100" =>  -- BCLRI
                                legal := '1';
                            when "0110000" =>  -- Zbb unary group
                                case rs2_field is
                                    when "00000" => legal := '1';  -- CLZ
                                    when "00001" => legal := '1';  -- CTZ
                                    when "00010" => legal := '1';  -- CPOP
                                    when "00100" => legal := '1';  -- SEXT.B
                                    when "00101" => legal := '1';  -- SEXT.H
                                    when others  => legal := '0';
                                end case;
                            when "0110100" =>  -- BINVI (legal for any idx)
                                legal := '1';
                            when others =>     -- no-effect
                                legal := '0';
                        end case;
                    when "010" =>              -- SLTI
                        legal := '1';
                    when "011" =>              -- SLTIU
                        legal := '1';
                    when "100" =>              -- XORI
                        legal := '1';
                    when "101" =>
                        case funct7 is
                            when "0000000" =>  -- SRLI
                                legal := '1';
                            when "0100000" =>  -- SRAI
                                legal := '1';
                            when "0100100" =>  -- BEXTI
                                legal := '1';
                            when "0110000" =>  -- RORI
                                legal := '1';
                            when "0010100" =>  -- ORC.B
                                if rs2_field = "00111" then
                                    legal := '1';
                                else
                                    legal := '0';
                                end if;
                            when "0110100" =>  -- REV8
                                if rs2_field = "11000" then
                                    legal := '1';
                                else
                                    legal := '0';
                                end if;
                            when others =>     -- no-effect
                                legal := '0';
                        end case;
                    when "110" =>              -- ORI
                        legal := '1';
                    when "111" =>              -- ANDI
                        legal := '1';
                    when others =>
                        legal := '0';
                end case;
                if legal = '1' then
                    rw   := '1';
                    wbs  := "00";
                    asrc := '1';
                    isel := "000";
                end if;

            ----------------------------------------------------------------
            -- opcode 0010111 : AUIPC
            ----------------------------------------------------------------
            when OP_AUIPC =>
                legal := '1';
                rw    := '1';
                wbs   := "00";
                asrc  := '1';
                isel  := "011";

            ----------------------------------------------------------------
            -- opcode 0100011 : STORE (width selected by funct3 alone)
            ----------------------------------------------------------------
            when OP_STORE =>
                case funct3 is
                    when "000" =>              -- SB
                        legal := '1';
                        mwd   := "00";
                    when "001" =>              -- SH
                        legal := '1';
                        mwd   := "01";
                    when "010" =>              -- SW
                        legal := '1';
                        mwd   := "10";
                    when others =>             -- 011..111 -> no-effect
                        legal := '0';
                end case;
                if legal = '1' then
                    mwr  := '1';
                    asrc := '1';
                    isel := "001";
                end if;

            ----------------------------------------------------------------
            -- opcode 0110011 : OP (37 legal rows)
            ----------------------------------------------------------------
            when OP_OP =>
                case funct7 is
                    when "0000000" =>          -- RV32I OP
                        case funct3 is
                            when "000" => legal := '1';  -- ADD
                            when "001" => legal := '1';  -- SLL
                            when "010" => legal := '1';  -- SLT
                            when "011" => legal := '1';  -- SLTU
                            when "100" => legal := '1';  -- XOR
                            when "101" => legal := '1';  -- SRL
                            when "110" => legal := '1';  -- OR
                            when "111" => legal := '1';  -- AND
                            when others => legal := '0';
                        end case;
                    when "0000001" =>          -- RV32M
                        case funct3 is
                            when "000" => legal := '1';  -- MUL
                            when "001" => legal := '1';  -- MULH
                            when "010" => legal := '1';  -- MULHSU
                            when "011" => legal := '1';  -- MULHU
                            when "100" => legal := '1';  -- DIV
                            when "101" => legal := '1';  -- DIVU
                            when "110" => legal := '1';  -- REM
                            when "111" => legal := '1';  -- REMU
                            when others => legal := '0';
                        end case;
                    when "0000100" =>          -- ZEXT.H (rs2 must be x0)
                        if funct3 = "100" and rs2_field = "00000" then
                            legal := '1';
                        else
                            legal := '0';
                        end if;
                    when "0000101" =>          -- MIN / MINU / MAX / MAXU
                        case funct3 is
                            when "100" => legal := '1';  -- MIN
                            when "101" => legal := '1';  -- MINU
                            when "110" => legal := '1';  -- MAX
                            when "111" => legal := '1';  -- MAXU
                            when others => legal := '0';
                        end case;
                    when "0000111" =>          -- Zicond
                        case funct3 is
                            when "101" => legal := '1';  -- CZERO.EQZ
                            when "111" => legal := '1';  -- CZERO.NEZ
                            when others => legal := '0';
                        end case;
                    when "0010000" =>          -- Zba SH1ADD/SH2ADD/SH3ADD
                        case funct3 is
                            when "010" => legal := '1';  -- SH1ADD
                            when "100" => legal := '1';  -- SH2ADD
                            when "110" => legal := '1';  -- SH3ADD
                            when others => legal := '0';
                        end case;
                    when "0010100" =>          -- BSET
                        if funct3 = "001" then
                            legal := '1';
                        else
                            legal := '0';
                        end if;
                    when "0100000" =>          -- SUB / XNOR / SRA / ORN / ANDN
                        case funct3 is
                            when "000" => legal := '1';  -- SUB
                            when "100" => legal := '1';  -- XNOR
                            when "101" => legal := '1';  -- SRA
                            when "110" => legal := '1';  -- ORN
                            when "111" => legal := '1';  -- ANDN
                            when others => legal := '0';
                        end case;
                    when "0100100" =>          -- BCLR / BEXT
                        case funct3 is
                            when "001" => legal := '1';  -- BCLR
                            when "101" => legal := '1';  -- BEXT
                            when others => legal := '0';
                        end case;
                    when "0110000" =>          -- ROL / ROR
                        case funct3 is
                            when "001" => legal := '1';  -- ROL
                            when "101" => legal := '1';  -- ROR
                            when others => legal := '0';
                        end case;
                    when "0110100" =>          -- BINV
                        if funct3 = "001" then
                            legal := '1';
                        else
                            legal := '0';
                        end if;
                    when others =>             -- no-effect
                        legal := '0';
                end case;
                if legal = '1' then
                    rw   := '1';
                    wbs  := "00";
                    asrc := '0';
                    isel := "000";
                end if;

            ----------------------------------------------------------------
            -- opcode 0110111 : LUI
            ----------------------------------------------------------------
            when OP_LUI =>
                legal := '1';
                rw    := '1';
                wbs   := "00";
                asrc  := '1';
                isel  := "011";

            ----------------------------------------------------------------
            -- opcode 1100011 : BRANCH (condition depends on the operand
            -- ports only; register-index fields never participate)
            ----------------------------------------------------------------
            when OP_BRANCH =>
                case funct3 is
                    when "000" | "001" | "010" | "011" | "100" | "101" =>
                        legal := '1';
                    when others =>             -- 110, 111 -> no-effect
                        legal := '0';
                end case;
                if legal = '1' then
                    isel := "010";
                    case funct3 is
                        when "000" =>          -- BEQ
                            if rs1_data = rs2_data then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                        when "001" =>          -- BNE
                            if rs1_data /= rs2_data then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                        when "010" =>          -- BLT (signed)
                            if signed(rs1_data) < signed(rs2_data) then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                        when "011" =>          -- BGE (signed)
                            if signed(rs1_data) >= signed(rs2_data) then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                        when "100" =>          -- BLTU (unsigned)
                            if unsigned(rs1_data) < unsigned(rs2_data) then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                        when others =>         -- BGEU (unsigned)
                            if unsigned(rs1_data) >= unsigned(rs2_data) then
                                bt := '1';
                            else
                                bt := '0';
                            end if;
                    end case;
                    if bt = '1' then
                        psrc := "01";
                    else
                        psrc := "00";
                    end if;
                end if;

            ----------------------------------------------------------------
            -- opcode 1100111 : JALR
            ----------------------------------------------------------------
            when OP_JALR =>
                legal := '1';
                rw    := '1';
                wbs   := "01";
                asrc  := '1';
                isel  := "000";
                psrc  := "11";

            ----------------------------------------------------------------
            -- opcode 1101111 : JAL
            ----------------------------------------------------------------
            when OP_JAL =>
                legal := '1';
                rw    := '1';
                wbs   := "01";
                asrc  := '0';
                isel  := "100";
                psrc  := "10";

            ----------------------------------------------------------------
            -- opcode 1110011 : SYSTEM (CSRR* + ECALL/EBREAK/MRET)
            ----------------------------------------------------------------
            when OP_SYSTEM =>
                case funct3 is
                    when "001" =>              -- CSRRW
                        legal := '1';
                        sop   := "0001";
                        if csr_ro = '1' then
                            ill := '1';        -- always an effective write
                        end if;
                    when "010" =>              -- CSRRS
                        legal := '1';
                        sop   := "0010";
                        if csr_ro = '1' and rs1_field /= "00000" then
                            ill := '1';
                        end if;
                    when "011" =>              -- CSRRC
                        legal := '1';
                        sop   := "0011";
                        if csr_ro = '1' and rs1_field /= "00000" then
                            ill := '1';
                        end if;
                    when "101" =>              -- CSRRWI
                        legal := '1';
                        sop   := "0100";
                        if csr_ro = '1' then
                            ill := '1';
                        end if;
                    when "110" =>              -- CSRRSI
                        legal := '1';
                        sop   := "0101";
                        if csr_ro = '1' and rs1_field /= "00000" then
                            ill := '1';
                        end if;
                    when "111" =>              -- CSRRCI
                        legal := '1';
                        sop   := "0110";
                        if csr_ro = '1' and rs1_field /= "00000" then
                            ill := '1';
                        end if;
                    when "100" =>              -- unassigned
                        legal := '0';
                    when others =>             -- funct3 = "000": SYSTEM
                        legal := '0';
                        if rs1_field = "00000" and rd_field = "00000" then
                            case csr_f is
                                when x"000" => -- ECALL
                                    legal := '1';
                                    sop   := "0111";
                                when x"001" => -- EBREAK
                                    legal := '1';
                                    sop   := "1000";
                                when x"302" => -- MRET
                                    legal := '1';
                                    sop   := "1001";
                                when others => -- no-effect
                                    legal := '0';
                            end case;
                        end if;
                    end case;
                if legal = '1' and ill = '0' then
                    case funct3 is
                        when "001" | "010" | "011" | "101" | "110" | "111" =>
                            -- CSR register/immediate forms: CSR read data
                            rw  := '1';
                            wbs := "11";
                        when others =>
                            -- ECALL / EBREAK / MRET: no register write
                            rw  := '0';
                            wbs := "00";
                    end case;
                    asrc := '0';
                    isel := "000";
                    psrc := "00";
                end if;

            ----------------------------------------------------------------
            -- Any other opcode: no-effect word
            ----------------------------------------------------------------
            when others =>
                legal := '0';
        end case;

        ----------------------------------------------------------------
        -- A word is a no-effect word iff its decode key is not legal or it
        -- performs an effective write into a CSR with csr[11:10] = "11".
        ----------------------------------------------------------------
        if legal = '0' then
            ill := '1';
        end if;

        ----------------------------------------------------------------
        -- Output assignment (single driver per output, total mapping)
        ----------------------------------------------------------------
        if ill = '1' then
            -- No-effect tuple
            illegal      <= '1';
            reg_write    <= '0';
            wb_sel       <= "00";
            alu_src      <= '0';
            imm_sel      <= "000";
            pc_src       <= "00";
            branch_taken <= '0';
            mem_write    <= '0';
            mem_width    <= "00";
            load_sel     <= "000";
            sys_op       <= "0000";
        else
            illegal      <= '0';
            reg_write    <= rw;
            wb_sel       <= wbs;
            alu_src      <= asrc;
            imm_sel      <= isel;
            pc_src       <= psrc;
            branch_taken <= bt;
            mem_write    <= mwr;
            mem_width    <= mwd;
            load_sel     <= lsel;
            sys_op       <= sop;
        end if;

        -- Unconditional pass-through of the CSR address field.
        csr_addr <= instr(31 downto 20);
    end process;

end rtl;
