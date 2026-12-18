library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Single-cycle RV32I core, top level.
-- Pure structural composition of imm_gen, regfile, alu, ctrl, pc_logic and
-- load_align.  No memory, no generics, no additional state.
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

architecture structural of cpu is

    -- Immediate extractor outputs
    signal imm_i  : std_logic_vector(31 downto 0);
    signal imm_s  : std_logic_vector(31 downto 0);
    signal imm_b  : std_logic_vector(31 downto 0);
    signal imm_u  : std_logic_vector(31 downto 0);
    signal imm_j  : std_logic_vector(31 downto 0);
    signal shamt  : std_logic_vector(4 downto 0);

    -- Register file
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal rd_data  : std_logic_vector(31 downto 0);

    -- Program counter
    signal pc : std_logic_vector(31 downto 0);

    -- ALU
    signal alu_op_a   : std_logic_vector(31 downto 0);
    signal alu_op_b   : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal cmp_lt_s   : std_logic;
    signal cmp_lt_u   : std_logic;

    -- Decoder outputs
    signal ctrl_alu_sel   : std_logic_vector(3 downto 0);
    signal ctrl_reg_write : std_logic;
    signal ctrl_wb_sel    : std_logic_vector(1 downto 0);
    signal ctrl_branch    : std_logic;
    signal ctrl_jal       : std_logic;
    signal ctrl_jalr      : std_logic;
    signal ctrl_dw        : std_logic;
    signal ctrl_dwidth    : std_logic_vector(1 downto 0);
    signal ctrl_load_sel  : std_logic_vector(2 downto 0);

    -- Translated selectors
    signal alu_sel   : std_logic_vector(3 downto 0);
    signal load_sel  : std_logic_vector(2 downto 0);

    -- Load/store alignment
    signal load_data  : std_logic_vector(31 downto 0);
    signal write_data : std_logic_vector(31 downto 0);

    -- Parent glue
    signal pc_plus4   : std_logic_vector(31 downto 0);
    signal eff_addr   : std_logic_vector(31 downto 0);
    signal ctrl_cmp_s : std_logic;

    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);

    constant OPC_AUIPC : std_logic_vector(6 downto 0) := "0010111";

begin

    opcode <= instr_data(6 downto 0);
    funct3 <= instr_data(14 downto 12);

    ----------------------------------------------------------------
    -- Immediate extraction
    ----------------------------------------------------------------
    u_imm_gen : entity work.imm_gen
        port map (
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j,
            shamt => shamt
        );

    ----------------------------------------------------------------
    -- Register file
    ----------------------------------------------------------------
    u_regfile : entity work.regfile
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rd_addr  => instr_data(11 downto 7),
            rd_write => ctrl_reg_write,
            rd_data  => rd_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    ----------------------------------------------------------------
    -- ALU operand muxes
    --
    -- AUIPC is the only instruction whose first operand is the current
    -- pc: op_a = pc, op_b = imm_u, so the ALU sum is (pc + U) mod 2^32.
    -- Every other opcode keeps rs1 as the first operand.
    ----------------------------------------------------------------
    process (rs1_data, rs2_data, imm_i, imm_s, imm_u, pc, opcode)
    begin
        -- op_a default: rs1; AUIPC uses the current pc
        if opcode = OPC_AUIPC then
            alu_op_a <= pc;
        else
            alu_op_a <= rs1_data;
        end if;

        -- op_b default: rs2; immediates for the immediate/memory/U paths
        case opcode is
            when "0010011" => alu_op_b <= imm_i;   -- OP-IMM
            when "0000011" => alu_op_b <= imm_i;   -- loads
            when "0100011" => alu_op_b <= imm_s;   -- stores
            when "0110111" => alu_op_b <= imm_u;   -- LUI
            when OPC_AUIPC => alu_op_b <= imm_u;   -- AUIPC
            when others   => alu_op_b <= rs2_data; -- OP, branches, JAL, JALR
        end case;
    end process;

    ----------------------------------------------------------------
    -- ctrl.alu_sel -> alu.alu_sel translation (total)
    --
    -- AUIPC (opcode 0010111) is pinned to the ADD code.  With
    -- op_a = pc and op_b = imm_u the ADD code produces exactly
    -- (pc + U) mod 2^32, which is the only architecturally correct
    -- AUIPC result.  Pinning it here makes the PC-relative sum
    -- independent of the selector value presented for the U-type
    -- opcode, so AUIPC can never degenerate into a plain U pass-through
    -- (rd = U) nor into rs1 + U.  All other opcodes keep the exact
    -- one-to-one translation of the contract table.
    ----------------------------------------------------------------
    process (ctrl_alu_sel, opcode)
    begin
        if opcode = OPC_AUIPC then
            alu_sel <= "0000";                         -- ADD: pc + imm_u
        else
            case ctrl_alu_sel is
                when "0000" => alu_sel <= "0000";       -- ADD
                when "0001" => alu_sel <= "0010";       -- SLL
                when "0010" => alu_sel <= "0101";       -- SLT
                when "0011" => alu_sel <= "0110";       -- SLTU
                when "0100" => alu_sel <= "0111";       -- XOR
                when "0101" => alu_sel <= "0011";       -- SRL
                when "0110" => alu_sel <= "1000";       -- OR
                when "0111" => alu_sel <= "1001";       -- AND
                when "1000" => alu_sel <= "0001";       -- SUB
                when "1001" => alu_sel <= "0100";       -- SRA
                when "1010" => alu_sel <= "1010";       -- PASS_B (LUI)
                when others => alu_sel <= "0000";       -- reserved -> ADD
            end case;
        end if;
    end process;

    ----------------------------------------------------------------
    -- BEQ/BNE comparison source mux (equality presented on cmp_lt_s)
    ----------------------------------------------------------------
    process (opcode, funct3, cmp_lt_s, rs1_data, rs2_data)
    begin
        if opcode = "1100011" and (funct3 = "000" or funct3 = "001") then
            if rs1_data = rs2_data then
                ctrl_cmp_s <= '1';
            else
                ctrl_cmp_s <= '0';
            end if;
        else
            ctrl_cmp_s <= cmp_lt_s;
        end if;
    end process;

    ----------------------------------------------------------------
    -- ALU
    ----------------------------------------------------------------
    u_alu : entity work.alu
        port map (
            op_a      => alu_op_a,
            op_b      => alu_op_b,
            alu_sel   => alu_sel,
            result    => alu_result,
            cmp_lt_s  => cmp_lt_s,
            cmp_lt_u  => cmp_lt_u
        );

    ----------------------------------------------------------------
    -- Main decoder
    ----------------------------------------------------------------
    u_ctrl : entity work.ctrl
        port map (
            instr        => instr_data,
            cmp_lt_s     => ctrl_cmp_s,
            cmp_lt_u     => cmp_lt_u,
            alu_sel      => ctrl_alu_sel,
            reg_write    => ctrl_reg_write,
            wb_sel       => ctrl_wb_sel,
            branch_taken => ctrl_branch,
            jal          => ctrl_jal,
            jalr         => ctrl_jalr,
            data_write   => ctrl_dw,
            data_width   => ctrl_dwidth,
            load_sel     => ctrl_load_sel
        );

    ----------------------------------------------------------------
    -- Program counter / next-address selection
    ----------------------------------------------------------------
    u_pc_logic : entity work.pc_logic
        port map (
            clk          => clk,
            rst          => rst,
            pc           => pc,
            imm_j        => imm_j,
            imm_i        => imm_i,
            imm_b        => imm_b,
            rs1_data     => rs1_data,
            branch_taken => ctrl_branch,
            jal          => ctrl_jal,
            jalr         => ctrl_jalr
        );

    ----------------------------------------------------------------
    -- Load/store alignment
    ----------------------------------------------------------------
    -- ctrl.load_sel -> load_align.load_sel translation (total)
    process (ctrl_load_sel)
    begin
        case ctrl_load_sel is
            when "000"  => load_sel <= "000";  -- LB  (sign)
            when "001"  => load_sel <= "100";  -- LBU (zero)
            when "010"  => load_sel <= "001";  -- LH  (sign)
            when "011"  => load_sel <= "101";  -- LHU (zero)
            when "100"  => load_sel <= "010";  -- LW  (word)
            when others => load_sel <= "111";  -- reserved / idle
        end case;
    end process;

    u_load_align : entity work.load_align
        port map (
            data_read_data => data_read_data,
            data_addr      => eff_addr,
            load_sel       => load_sel,
            load_data      => load_data,
            store_data     => rs2_data,
            write_data     => write_data
        );

    ----------------------------------------------------------------
    -- Parent glue: pc + 4 and effective address
    ----------------------------------------------------------------
    pc_plus4 <= std_logic_vector(unsigned(pc) + 4);

    process (rs1_data, imm_i, imm_s, opcode)
    begin
        if opcode = "0000011" then
            eff_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
        elsif opcode = "0100011" then
            eff_addr <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
        else
            eff_addr <= rs1_data;
        end if;
    end process;

    ----------------------------------------------------------------
    -- Write-back mux
    ----------------------------------------------------------------
    process (alu_result, pc_plus4, load_data, ctrl_wb_sel)
    begin
        case ctrl_wb_sel is
            when "00"   => rd_data <= alu_result;
            when "01"   => rd_data <= pc_plus4;
            when "10"   => rd_data <= load_data;
            when others => rd_data <= alu_result;
        end case;
    end process;

    ----------------------------------------------------------------
    -- Public bus, with the reset gate on the data bus
    ----------------------------------------------------------------
    instr_addr <= pc;
    data_addr  <= eff_addr;

    process (rst, ctrl_dw, ctrl_dwidth, write_data)
    begin
        if rst = '1' then
            data_write      <= '0';
            data_width      <= "00";
            data_write_data <= write_data;
        else
            data_write      <= ctrl_dw;
            data_width      <= ctrl_dwidth;
            data_write_data <= write_data;
        end if;
    end process;

end structural;
