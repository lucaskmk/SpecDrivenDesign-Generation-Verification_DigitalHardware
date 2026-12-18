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
    signal pc           : std_logic_vector(31 downto 0);
    signal pc_plus4     : std_logic_vector(31 downto 0);
    signal pc_next      : std_logic_vector(31 downto 0);

    signal opcode       : std_logic_vector(6 downto 0);
    signal rd_addr_sig  : std_logic_vector(4 downto 0);
    signal rs1_addr_sig : std_logic_vector(4 downto 0);
    signal rs2_addr_sig : std_logic_vector(4 downto 0);
    signal funct3_sig   : std_logic_vector(2 downto 0);
    signal funct7_sig   : std_logic_vector(6 downto 0);

    signal rs1_data     : std_logic_vector(31 downto 0);
    signal rs2_data     : std_logic_vector(31 downto 0);

    signal imm_i        : std_logic_vector(31 downto 0);
    signal imm_s        : std_logic_vector(31 downto 0);
    signal imm_b        : std_logic_vector(31 downto 0);
    signal imm_u        : std_logic_vector(31 downto 0);
    signal imm_j        : std_logic_vector(31 downto 0);

    signal alu_a        : std_logic_vector(31 downto 0);
    signal alu_b        : std_logic_vector(31 downto 0);
    signal alu_op       : std_logic_vector(3 downto 0);
    signal alu_result   : std_logic_vector(31 downto 0);
    signal alu_equal    : std_logic;
    signal alu_less_signed   : std_logic;
    signal alu_less_unsigned : std_logic;

    signal wb_data      : std_logic_vector(31 downto 0);
    signal reg_write    : std_logic;

    signal load_data    : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;

    signal is_load   : std_logic;
    signal is_store  : std_logic;
    signal is_branch : std_logic;
    signal is_jal    : std_logic;
    signal is_jalr   : std_logic;
    signal is_lui    : std_logic;
    signal is_auipc  : std_logic;
    signal is_op_reg : std_logic;
    signal is_op_imm : std_logic;

    signal data_width_sig : std_logic_vector(1 downto 0);
begin
    instr_addr <= pc;
    pc_plus4   <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));

    opcode       <= instr_data(6 downto 0);
    rd_addr_sig  <= instr_data(11 downto 7);
    funct3_sig   <= instr_data(14 downto 12);
    rs1_addr_sig <= instr_data(19 downto 15);
    rs2_addr_sig <= instr_data(24 downto 20);
    funct7_sig   <= instr_data(31 downto 25);

    -- Instruction decode: selects ALU operands/operation, register write,
    -- memory controls and data width. Only recognized encodings enable
    -- architectural effects; everything else is inert and advances PC+4.
    decode_p : process(all)
        variable valid : boolean;
    begin
        alu_a <= rs1_data;
        alu_b <= rs2_data;
        alu_op <= "0000";
        reg_write <= '0';
        is_load <= '0';
        is_store <= '0';
        is_branch <= '0';
        is_jal <= '0';
        is_jalr <= '0';
        is_lui <= '0';
        is_auipc <= '0';
        is_op_reg <= '0';
        is_op_imm <= '0';
        data_width_sig <= "10";
        valid := false;

        case opcode is
            when "0110011" => -- OP (R-type)
                alu_a <= rs1_data;
                alu_b <= rs2_data;
                case funct3_sig is
                    when "000" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0000"; -- ADD
                        elsif funct7_sig = "0100000" then
                            valid := true; alu_op <= "0001"; -- SUB
                        end if;
                    when "001" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0111"; -- SLL
                        end if;
                    when "010" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0101"; -- SLT
                        end if;
                    when "011" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0110"; -- SLTU
                        end if;
                    when "100" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0100"; -- XOR
                        end if;
                    when "101" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "1000"; -- SRL
                        elsif funct7_sig = "0100000" then
                            valid := true; alu_op <= "1001"; -- SRA
                        end if;
                    when "110" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0011"; -- OR
                        end if;
                    when "111" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0010"; -- AND
                        end if;
                    when others => null;
                end case;
                if valid then
                    is_op_reg <= '1';
                    if rd_addr_sig /= "00000" then
                        reg_write <= '1';
                    end if;
                end if;

            when "0010011" => -- OP-IMM
                alu_a <= rs1_data;
                alu_b <= imm_i;
                case funct3_sig is
                    when "000" =>
                        valid := true; alu_op <= "0000"; -- ADDI
                    when "001" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "0111"; -- SLLI
                        end if;
                    when "010" =>
                        valid := true; alu_op <= "0101"; -- SLTI
                    when "011" =>
                        valid := true; alu_op <= "0110"; -- SLTIU
                    when "100" =>
                        valid := true; alu_op <= "0100"; -- XORI
                    when "101" =>
                        if funct7_sig = "0000000" then
                            valid := true; alu_op <= "1000"; -- SRLI
                        elsif funct7_sig = "0100000" then
                            valid := true; alu_op <= "1001"; -- SRAI
                        end if;
                    when "110" =>
                        valid := true; alu_op <= "0011"; -- ORI
                    when "111" =>
                        valid := true; alu_op <= "0010"; -- ANDI
                    when others => null;
                end case;
                if valid then
                    is_op_imm <= '1';
                    if rd_addr_sig /= "00000" then
                        reg_write <= '1';
                    end if;
                end if;

            when "0000011" => -- loads
                alu_a <= rs1_data;
                alu_b <= imm_i;
                alu_op <= "0000"; -- address = rs1 + I
                case funct3_sig is
                    when "000" | "001" | "010" | "100" | "101" =>
                        valid := true;
                    when others => null;
                end case;
                if valid then
                    is_load <= '1';
                    if rd_addr_sig /= "00000" then
                        reg_write <= '1';
                    end if;
                end if;

            when "0100011" => -- stores
                alu_a <= rs1_data;
                alu_b <= imm_s;
                alu_op <= "0000"; -- address = rs1 + S
                case funct3_sig is
                    when "000" =>
                        valid := true; data_width_sig <= "00"; -- SB
                    when "001" =>
                        valid := true; data_width_sig <= "01"; -- SH
                    when "010" =>
                        valid := true; data_width_sig <= "10"; -- SW
                    when others => null;
                end case;
                if valid then
                    is_store <= '1';
                end if;

            when "1100011" => -- branches (all funct3 defined)
                alu_a <= rs1_data;
                alu_b <= rs2_data;
                alu_op <= "0000"; -- result unused; comparison flags used
                is_branch <= '1';

            when "1101111" => -- JAL
                alu_a <= pc;
                alu_b <= imm_j;
                alu_op <= "0000"; -- target = pc + J
                is_jal <= '1';
                if rd_addr_sig /= "00000" then
                    reg_write <= '1';
                end if;

            when "1100111" => -- JALR (funct3 must be 000)
                alu_a <= rs1_data;
                alu_b <= imm_i;
                alu_op <= "0000"; -- raw target = rs1 + I
                if funct3_sig = "000" then
                    is_jalr <= '1';
                    if rd_addr_sig /= "00000" then
                        reg_write <= '1';
                    end if;
                end if;

            when "0110111" => -- LUI
                is_lui <= '1';
                if rd_addr_sig /= "00000" then
                    reg_write <= '1';
                end if;

            when "0010111" => -- AUIPC
                alu_a <= pc;
                alu_b <= imm_u;
                alu_op <= "0000"; -- pc + U
                is_auipc <= '1';
                if rd_addr_sig /= "00000" then
                    reg_write <= '1';
                end if;

            when others =>
                null; -- unsupported: no write, no memory access
        end case;

        if rst = '1' then
            reg_write <= '0';
        end if;
    end process;

    -- Branch condition from ALU flags
    branch_p : process(all)
    begin
        branch_taken <= '0';
        if is_branch = '1' then
            case funct3_sig is
                when "000"  => branch_taken <= alu_equal;          -- BEQ
                when "001"  => branch_taken <= not alu_equal;      -- BNE
                when "100"  => branch_taken <= alu_less_signed;    -- BLT
                when "101"  => branch_taken <= not alu_less_signed;-- BGE
                when "110"  => branch_taken <= alu_less_unsigned;  -- BLTU
                when "111"  => branch_taken <= not alu_less_unsigned; -- BGEU
                when others => branch_taken <= '0';
            end case;
        end if;
    end process;

    -- Next PC: JAL/JALR over taken branch over PC+4
    pcnext_p : process(all)
    begin
        if is_jal = '1' then
            pc_next <= alu_result;                       -- pc + J
        elsif is_jalr = '1' then
            pc_next <= alu_result(31 downto 1) & '0';    -- (rs1 + I) & ~1
        elsif branch_taken = '1' then
            pc_next <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
        else
            pc_next <= pc_plus4;
        end if;
    end process;

    -- Load data lane selection and sign/zero extension
    load_p : process(all)
    begin
        load_data <= (others => '0');
        if is_load = '1' then
            case funct3_sig is
                when "010" => -- LW
                    load_data <= data_read_data;
                when "000" => -- LB
                    case alu_result(1 downto 0) is
                        when "00"   => load_data <= std_logic_vector(resize(signed(data_read_data(7 downto 0)), 32));
                        when "01"   => load_data <= std_logic_vector(resize(signed(data_read_data(15 downto 8)), 32));
                        when "10"   => load_data <= std_logic_vector(resize(signed(data_read_data(23 downto 16)), 32));
                        when others => load_data <= std_logic_vector(resize(signed(data_read_data(31 downto 24)), 32));
                    end case;
                when "100" => -- LBU
                    case alu_result(1 downto 0) is
                        when "00"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(7 downto 0)), 32));
                        when "01"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(15 downto 8)), 32));
                        when "10"   => load_data <= std_logic_vector(resize(unsigned(data_read_data(23 downto 16)), 32));
                        when others => load_data <= std_logic_vector(resize(unsigned(data_read_data(31 downto 24)), 32));
                    end case;
                when "001" => -- LH
                    if alu_result(1) = '0' then
                        load_data <= std_logic_vector(resize(signed(data_read_data(15 downto 0)), 32));
                    else
                        load_data <= std_logic_vector(resize(signed(data_read_data(31 downto 16)), 32));
                    end if;
                when "101" => -- LHU
                    if alu_result(1) = '0' then
                        load_data <= std_logic_vector(resize(unsigned(data_read_data(15 downto 0)), 32));
                    else
                        load_data <= std_logic_vector(resize(unsigned(data_read_data(31 downto 16)), 32));
                    end if;
                when others =>
                    load_data <= (others => '0');
            end case;
        end if;
    end process;

    -- Writeback source selection
    wb_p : process(all)
    begin
        wb_data <= (others => '0');
        if is_op_reg = '1' or is_op_imm = '1' then
            wb_data <= alu_result;
        elsif is_load = '1' then
            wb_data <= load_data;
        elsif is_jal = '1' or is_jalr = '1' then
            wb_data <= pc_plus4;
        elsif is_lui = '1' then
            wb_data <= imm_u;
        elsif is_auipc = '1' then
            wb_data <= alu_result;
        else
            wb_data <= (others => '0');
        end if;
    end process;

    -- Memory interface outputs (idle and stores suppressed during reset)
    data_write      <= '1' when (is_store = '1' and rst = '0') else '0';
    data_width      <= data_width_sig when (is_store = '1' and rst = '0') else "10";
    data_addr       <= alu_result when ((is_load = '1' or is_store = '1') and rst = '0') else (others => '0');
    data_write_data <= rs2_data when (is_store = '1' and rst = '0') else (others => '0');

    -- PC register: asynchronous reset to zero, single-cycle update
    pc_p : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= pc_next;
        end if;
    end process;

    -- Mandatory component instances
    u_register_file : entity work.register_file
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => rs1_addr_sig,
            rs2_addr => rs2_addr_sig,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_addr  => rd_addr_sig,
            rd_data  => wb_data,
            rd_write => reg_write
        );

    u_immediate_generator : entity work.immediate_generator
        port map (
            instr => instr_data,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_alu : entity work.alu
        port map (
            a             => alu_a,
            b             => alu_b,
            alu_op        => alu_op,
            result        => alu_result,
            equal         => alu_equal,
            less_signed   => alu_less_signed,
            less_unsigned => alu_less_unsigned
        );

end architecture rtl;
