-- ---------------------------------------------------------------------------
-- cpu : RV32IMCB_Zicond_Zicsr single-cycle top level
--
-- Exposes exactly the contract bus and composes the ten generated blocks:
--   regfile, imm_gen, c_expand, ctrl, alu, alu_m, load_store, trap_ctrl,
--   csr_file, pc_logic
--
-- The only logic implemented directly here is integration wiring:
--   * the program counter register (the sole state in cpu),
--   * the second-operand mux (rs2 vs. the selected immediate form),
--   * the write-back mux (with the normative M-extension override),
--   * the CSR read-address selection (mtvec / mepc / decoded csr_addr),
--   * the CSR sys_op encoding mapping and effectiveness gate,
--   * the zimm extraction for the CSR immediate forms,
--   * the OR of the two illegal-instruction flags,
--   * the trap/reset qualification of data_write and of the register write.
-- No ROM, no RAM, no generics and no extra entity are created.
-- ---------------------------------------------------------------------------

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

    -- Program counter (the only state in cpu).
    signal pc : std_logic_vector(31 downto 0) := (others => '0');

    -- Canonical 32-bit instruction word produced by c_expand
    signal instr32   : std_logic_vector(31 downto 0);
    signal is_compr  : std_logic;
    signal c_illegal : std_logic;

    -- Register file read ports
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);

    -- Immediate forms produced in parallel by imm_gen
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Decoder control signals (private contracts between ctrl and cpu)
    signal reg_write    : std_logic;
    signal wb_sel       : std_logic_vector(1 downto 0);
    signal alu_src      : std_logic;
    signal imm_sel      : std_logic_vector(2 downto 0);
    signal ctrl_pc_src  : std_logic_vector(1 downto 0);
    signal branch_taken : std_logic;
    signal mem_write    : std_logic;
    signal mem_width    : std_logic_vector(1 downto 0);
    signal load_sel     : std_logic_vector(2 downto 0);
    signal ctrl_illegal : std_logic;
    signal sys_op       : std_logic_vector(3 downto 0);
    signal csr_addr     : std_logic_vector(11 downto 0);

    -- Qualified register write enable (suppressed on a synchronous trap)
    signal reg_wr_en : std_logic;

    -- Second ALU operand (rs2 or the selected immediate)
    signal alu_b : std_logic_vector(31 downto 0);

    -- Arithmetic results
    signal alu_result   : std_logic_vector(31 downto 0);
    signal alu_m_result : std_logic_vector(31 downto 0);

    -- Load/store unit signals
    signal ls_data_addr       : std_logic_vector(31 downto 0);
    signal ls_data_write      : std_logic;
    signal ls_data_width      : std_logic_vector(1 downto 0);
    signal ls_data_write_data : std_logic_vector(31 downto 0);
    signal ls_load_data       : std_logic_vector(31 downto 0);

    -- Trap aggregation
    signal illegal_or : std_logic;
    signal trap       : std_logic;
    signal trap_cause : std_logic_vector(31 downto 0);
    signal trap_mtval : std_logic_vector(31 downto 0);

    -- CSR block
    signal csr_rdata    : std_logic_vector(31 downto 0);
    signal csr_addr_sel : std_logic_vector(11 downto 0);
    signal csr_sys_op   : std_logic_vector(3 downto 0);
    signal mret         : std_logic;
    signal instret_inc  : std_logic;

    -- System-op booleans derived from the decoder's private sys_op code
    signal ecall_req  : std_logic;
    signal ebreak_req : std_logic;

    -- Next-PC logic
    signal pc_seq  : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);

    -- Write-back value presented to the register file
    signal rd_data : std_logic_vector(31 downto 0);

begin

    -----------------------------------------------------------------------
    -- Program counter register: asynchronous active-high reset, synchronous
    -- load of next_pc. instr_addr always presents the current PC.
    -----------------------------------------------------------------------
    process (clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    instr_addr <= pc;

    -----------------------------------------------------------------------
    -- Instruction decompressor / length classifier. Only the raw fetch word
    -- reaches it (and trap_ctrl, which uses it as mtval for an illegal
    -- instruction). Every other consumer receives the canonical instr32.
    -----------------------------------------------------------------------
    u_c_expand : entity work.c_expand
        port map (
            instr_fetch => instr_data,
            instr32     => instr32,
            is_compr    => is_compr,
            illegal     => c_illegal
        );

    -----------------------------------------------------------------------
    -- Immediate extractor (all five forms produced in parallel)
    -----------------------------------------------------------------------
    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr32,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    -----------------------------------------------------------------------
    -- Instruction decoder (non-arithmetic control signals)
    -----------------------------------------------------------------------
    u_ctrl : entity work.ctrl
        port map (
            instr         => instr32,
            rs1_data      => rs1_data,
            rs2_data      => rs2_data,
            reg_write     => reg_write,
            wb_sel        => wb_sel,
            alu_src       => alu_src,
            imm_sel       => imm_sel,
            pc_src        => ctrl_pc_src,
            branch_taken  => branch_taken,
            mem_write     => mem_write,
            mem_width     => mem_width,
            load_sel      => load_sel,
            illegal       => ctrl_illegal,
            sys_op        => sys_op,
            csr_addr      => csr_addr
        );

    -----------------------------------------------------------------------
    -- Register write enable: a synchronous trap commits no architectural
    -- register.
    -----------------------------------------------------------------------
    process (trap, reg_write)
    begin
        if trap = '1' then
            reg_wr_en <= '0';
        else
            reg_wr_en <= reg_write;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- Architectural register file.
    -----------------------------------------------------------------------
    u_regfile : entity work.regfile
        port map (
            clk       => clk,
            rst       => rst,
            rs1_addr  => instr32(19 downto 15),
            rs2_addr  => instr32(24 downto 20),
            rd_addr   => instr32(11 downto 7),
            rd_write  => reg_wr_en,
            rd_data   => rd_data,
            rs1_data  => rs1_data,
            rs2_data  => rs2_data
        );

    -----------------------------------------------------------------------
    -- Second-operand mux.
    --   alu_src = '0' -> rs2_data
    --   alu_src = '1' -> the imm_gen output named by imm_sel
    --                    ("000"->I, "001"->S, "010"->B, "011"->U, "100"->J)
    -----------------------------------------------------------------------
    process (alu_src, rs2_data, imm_sel, imm_i, imm_s, imm_b, imm_u, imm_j)
    begin
        if alu_src = '0' then
            alu_b <= rs2_data;
        else
            case imm_sel is
                when "001"  => alu_b <= imm_s;
                when "010"  => alu_b <= imm_b;
                when "011"  => alu_b <= imm_u;
                when "100"  => alu_b <= imm_j;
                when others => alu_b <= imm_i;  -- "000" and unreachable codes
            end case;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- cpu's own direct multiply/divide child. It receives the same operand
    -- values as alu and its operation selector straight from the canonical
    -- instruction word (funct3), never from a ctrl code.
    -----------------------------------------------------------------------
    u_alu_m : entity work.alu_m
        port map (
            a      => rs1_data,
            b      => alu_b,
            funct3 => instr32(14 downto 12),
            result => alu_m_result
        );

    -----------------------------------------------------------------------
    -- Main arithmetic/logic unit. opcode, funct3 and funct7 are derived
    -- directly from the canonical instruction word, never from a ctrl code.
    -----------------------------------------------------------------------
    u_alu : entity work.alu
        port map (
            a      => rs1_data,
            b      => alu_b,
            pc     => pc,
            opcode => instr32(6 downto 0),
            funct3 => instr32(14 downto 12),
            funct7 => instr32(31 downto 25),
            result => alu_result
        );

    -----------------------------------------------------------------------
    -- Data-access unit, wired directly to the external data bus. opcode and
    -- funct3 come straight from the canonical instruction word.
    -----------------------------------------------------------------------
    u_load_store : entity work.load_store
        port map (
            rs1_data        => rs1_data,
            rs2_data        => rs2_data,
            imm_i           => imm_i,
            imm_s           => imm_s,
            opcode          => instr32(6 downto 0),
            funct3          => instr32(14 downto 12),
            data_read_data  => data_read_data,
            data_addr       => ls_data_addr,
            data_write      => ls_data_write,
            data_width      => ls_data_width,
            data_write_data => ls_data_write_data,
            load_data       => ls_load_data
        );

    -----------------------------------------------------------------------
    -- System-op booleans.
    --   sys_op "0111" = ECALL, "1000" = EBREAK, "1001" = MRET
    -----------------------------------------------------------------------
    ecall_req  <= '1' when sys_op = "0111" else '0';
    ebreak_req <= '1' when sys_op = "1000" else '0';
    mret       <= '1' when (trap = '0' and sys_op = "1001") else '0';

    -----------------------------------------------------------------------
    -- minstret increments only when no synchronous trap is taken.
    -----------------------------------------------------------------------
    instret_inc <= not trap;

    -----------------------------------------------------------------------
    -- Trap aggregation. illegal is the OR of the two illegal-instruction
    -- sources; ecall/ebreak are the derived booleans above.
    -----------------------------------------------------------------------
    illegal_or <= c_illegal or ctrl_illegal;

    u_trap_ctrl : entity work.trap_ctrl
        port map (
            illegal     => illegal_or,
            ecall       => ecall_req,
            ebreak      => ebreak_req,
            opcode      => instr32(6 downto 0),
            funct3      => instr32(14 downto 12),
            pc          => pc,
            instr_fetch => instr_data,
            data_addr   => ls_data_addr,
            trap        => trap,
            cause       => trap_cause,
            mtval       => trap_mtval
        );

    -----------------------------------------------------------------------
    -- CSR read-address selection (single combinational read port serves the
    -- three mutually exclusive needs, in this priority order):
    --   trap = '1'          -> 0x305 (mtvec)  for pc_logic.trap_vec
    --   MRET                -> 0x341 (mepc)   for pc_logic.mepc
    --   otherwise           -> ctrl.csr_addr  for the write-back mux
    -----------------------------------------------------------------------
    process (trap, mret, csr_addr)
    begin
        if trap = '1' then
            csr_addr_sel <= x"305";
        elsif mret = '1' then
            csr_addr_sel <= x"341";
        else
            csr_addr_sel <= csr_addr;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- CSR write encoding mapping and effectiveness gate.
    -- ctrl.sys_op uses the decoder's private codes; csr_file.sys_op uses its
    -- own. The register forms are additionally gated on the rs1/zimm field
    -- being non-zero (csr_file never omits CSRRS/CSRRC on operand value).
    -- The whole mapping is forced to "0000" when a trap is taken.
    -----------------------------------------------------------------------
    process (trap, sys_op, instr32)
    begin
        if trap = '1' then
            csr_sys_op <= "0000";
        else
            case sys_op is
                when "0001" =>                        -- CSRRW
                    csr_sys_op <= "1001";
                when "0010" =>                        -- CSRRS
                    if instr32(19 downto 15) = "00000" then
                        csr_sys_op <= "0000";
                    else
                        csr_sys_op <= "1010";
                    end if;
                when "0011" =>                        -- CSRRC
                    if instr32(19 downto 15) = "00000" then
                        csr_sys_op <= "0000";
                    else
                        csr_sys_op <= "1011";
                    end if;
                when "0100" =>                        -- CSRRWI
                    csr_sys_op <= "1101";
                when "0101" =>                        -- CSRRSI
                    if instr32(19 downto 15) = "00000" then
                        csr_sys_op <= "0000";
                    else
                        csr_sys_op <= "1110";
                    end if;
                when "0110" =>                        -- CSRRCI
                    if instr32(19 downto 15) = "00000" then
                        csr_sys_op <= "0000";
                    else
                        csr_sys_op <= "1111";
                    end if;
                when others =>                        -- none / ECALL / EBREAK
                    csr_sys_op <= "0000";             -- / MRET / FENCE
            end case;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- Machine-mode CSR bank. zimm is taken from the rs1/zimm field of the
    -- canonical word (never from imm_gen.imm_i, which would be the CSR
    -- address sign-extended).
    -----------------------------------------------------------------------
    u_csr_file : entity work.csr_file
        port map (
            clk         => clk,
            rst         => rst,
            csr_addr    => csr_addr_sel,
            csr_rdata   => csr_rdata,
            sys_op      => csr_sys_op,
            rs1_data    => rs1_data,
            zimm        => instr32(19 downto 15),
            trap_en     => trap,
            trap_pc     => pc,
            trap_cause  => trap_cause,
            trap_val    => trap_mtval,
            mret        => mret,
            instret_inc => instret_inc
        );

    -----------------------------------------------------------------------
    -- Next-PC selector. ctrl.pc_src is wired directly (no adaptation):
    -- "00" sequential, "01" taken branch, "10" JAL, "11" JALR.
    -----------------------------------------------------------------------
    u_pc_logic : entity work.pc_logic
        port map (
            pc        => pc,
            imm_i     => imm_i,
            imm_b     => imm_b,
            imm_j     => imm_j,
            rs1_data  => rs1_data,
            pc_src    => ctrl_pc_src,
            is_compr  => is_compr,
            trap      => trap,
            trap_vec  => csr_rdata,
            mepc      => csr_rdata,
            mret      => mret,
            pc_seq    => pc_seq,
            next_pc   => next_pc
        );

    -----------------------------------------------------------------------
    -- Write-back mux.
    --   Normative M override: opcode = 0110011 and funct7 = 0000001 commit
    --   the result of cpu's own direct alu_m child.
    --   Otherwise wb_sel selects alu.result ("00"), pc_seq ("01", the link
    --   value pc+2 / pc+4), load_data ("10") or csr_rdata ("11").
    -----------------------------------------------------------------------
    process (instr32, wb_sel, alu_result, alu_m_result, pc_seq,
             ls_load_data, csr_rdata)
    begin
        if (instr32(6 downto 0) = "0110011") and
           (instr32(31 downto 25) = "0000001") then
            rd_data <= alu_m_result;
        else
            case wb_sel is
                when "01"   => rd_data <= pc_seq;
                when "10"   => rd_data <= ls_load_data;
                when "11"   => rd_data <= csr_rdata;
                when others => rd_data <= alu_result;  -- "00"
            end case;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- Public data bus.
    --   data_addr, data_width and data_write_data are forwarded from
    --   load_store unchanged (no gating, no masking, no re-encoding).
    --   data_write is the qualified control:
    --       load_store.data_write AND ctrl.mem_write AND (NOT rst) AND (NOT trap)
    --   implemented with explicit precedence so that reset and every
    --   synchronous-trap cycle drive a definite '0' on the public port,
    --   independent of the values seen at the load/store and decoder outputs.
    -----------------------------------------------------------------------
    data_addr       <= ls_data_addr;
    data_width      <= ls_data_width;
    data_write_data <= ls_data_write_data;

    process (rst, trap, ls_data_write, mem_write)
    begin
        if (rst = '1') or (trap = '1') then
            data_write <= '0';
        else
            data_write <= ls_data_write and mem_write;
        end if;
    end process;

end architecture rtl;
