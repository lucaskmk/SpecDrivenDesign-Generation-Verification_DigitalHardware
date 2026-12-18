-- ---------------------------------------------------------------------------
-- cpu : RV32IMB_Zicond single-cycle top level
--
-- Exposes exactly the contract bus and composes the seven generated blocks:
--   regfile, imm_gen, ctrl, alu_m, load_store, pc_logic, alu
--
-- The only logic implemented directly here is integration wiring:
--   * the program counter register (the sole state in cpu),
--   * the second-operand mux (rs2 vs. the selected immediate form),
--   * the write-back mux (with the normative M-extension override),
--   * the explicit pc_src adaptation between ctrl and pc_logic,
--   * the reset qualification of the public data_write.
-- No ROM, no RAM, no generics and no extra entity are created.
--
-- The entity declaration below reproduces the contract of specs/cpu.md
-- verbatim (same port names, same order, same directions, same types).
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
    -- A defined power-on value is required so that the fetch stream never
    -- propagates an undefined ('U') PC into pc_plus4 / next_pc / instr_addr
    -- when execution starts before a committed reset edge. The asynchronous
    -- active-high reset below still forces 0x00000000 without any clock.
    signal pc : std_logic_vector(31 downto 0) := (others => '0');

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

    -- Next-PC logic
    signal pc_plus4        : std_logic_vector(31 downto 0);
    signal next_pc         : std_logic_vector(31 downto 0);
    signal pc_logic_pc_src : std_logic_vector(1 downto 0);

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
    -- Explicit pc_src adaptation between ctrl and pc_logic.
    --   ctrl:      "00" = pc+4, "01" = taken branch, "10" = JAL,  "11" = JALR
    --   pc_logic:  "00" = pc+4, "01" = taken branch, "10" = JALR, "11" = JAL
    -- Normative bit-level rule (total, bijective), expressed as a single
    -- driver for the whole vector:
    --   pc_logic_pc_src(1) = ctrl_pc_src(1)
    --   pc_logic_pc_src(0) = ctrl_pc_src(0) xor ctrl_pc_src(1)
    -----------------------------------------------------------------------
    pc_logic_pc_src <= ctrl_pc_src(1) & (ctrl_pc_src(0) xor ctrl_pc_src(1));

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
    -- Write-back mux.
    --   Normative M override: opcode = 0110011 and funct7 = 0000001 commit
    --   the result of cpu's own direct alu_m child.
    --   Otherwise wb_sel selects alu.result ("00"), pc_plus4 ("01") or
    --   load_data ("10"); "11" is unreachable.
    -----------------------------------------------------------------------
    process (instr_data, wb_sel, alu_result, alu_m_result, pc_plus4, ls_load_data)
    begin
        if (instr_data(6 downto 0) = "0110011") and
           (instr_data(31 downto 25) = "0000001") then
            rd_data <= alu_m_result;
        else
            case wb_sel is
                when "01"   => rd_data <= pc_plus4;
                when "10"   => rd_data <= ls_load_data;
                when others => rd_data <= alu_result;  -- "00" and unreachable
            end case;
        end if;
    end process;

    -----------------------------------------------------------------------
    -- Public data bus.
    --   data_addr, data_width and data_write_data are forwarded from
    --   load_store unchanged (no gating, no masking, no re-encoding).
    --   data_write is the qualified control:
    --       load_store.data_write AND ctrl.mem_write AND (NOT rst)
    --   which keeps the bus quiet during reset and turns undecodable
    --   store-opcode words into no-ops.
    -----------------------------------------------------------------------
    data_addr       <= ls_data_addr;
    data_width      <= ls_data_width;
    data_write_data <= ls_data_write_data;
    data_write      <= ls_data_write and mem_write and (not rst);

    -----------------------------------------------------------------------
    -- Architectural register file
    -----------------------------------------------------------------------
    u_regfile : entity work.regfile
        port map (
            clk       => clk,
            rst       => rst,
            rs1_addr  => instr_data(19 downto 15),
            rs2_addr  => instr_data(24 downto 20),
            rd_addr   => instr_data(11 downto 7),
            rd_write  => reg_write,
            rd_data   => rd_data,
            rs1_data  => rs1_data,
            rs2_data  => rs2_data
        );

    -----------------------------------------------------------------------
    -- Immediate extractor (all five forms produced in parallel)
    -----------------------------------------------------------------------
    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr_data,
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
            instr         => instr_data,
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
            load_sel      => load_sel
        );

    -----------------------------------------------------------------------
    -- cpu's own direct multiply/divide child. It receives the same operand
    -- values as alu and its operation selector straight from the instruction
    -- word (funct3), never from a ctrl code.
    -----------------------------------------------------------------------
    u_alu_m : entity work.alu_m
        port map (
            a      => rs1_data,
            b      => alu_b,
            funct3 => instr_data(14 downto 12),
            result => alu_m_result
        );

    -----------------------------------------------------------------------
    -- Data-access unit, wired directly to the external data bus
    -----------------------------------------------------------------------
    u_load_store : entity work.load_store
        port map (
            rs1_data        => rs1_data,
            rs2_data        => rs2_data,
            imm_i           => imm_i,
            imm_s           => imm_s,
            opcode          => instr_data(6 downto 0),
            funct3          => instr_data(14 downto 12),
            data_read_data  => data_read_data,
            data_addr       => ls_data_addr,
            data_write      => ls_data_write,
            data_width      => ls_data_width,
            data_write_data => ls_data_write_data,
            load_data       => ls_load_data
        );

    -----------------------------------------------------------------------
    -- Next-PC selector
    -----------------------------------------------------------------------
    u_pc_logic : entity work.pc_logic
        port map (
            pc       => pc,
            imm_i    => imm_i,
            imm_b    => imm_b,
            imm_j    => imm_j,
            rs1_data => rs1_data,
            pc_src   => pc_logic_pc_src,
            pc_plus4 => pc_plus4,
            next_pc  => next_pc
        );

    -----------------------------------------------------------------------
    -- Main arithmetic/logic unit. opcode, funct3 and funct7 are derived
    -- directly from the instruction word, never from a ctrl code.
    -----------------------------------------------------------------------
    u_alu : entity work.alu
        port map (
            a      => rs1_data,
            b      => alu_b,
            pc     => pc,
            opcode => instr_data(6 downto 0),
            funct3 => instr_data(14 downto 12),
            funct7 => instr_data(31 downto 25),
            result => alu_result
        );

end architecture rtl;
