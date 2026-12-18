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
    signal pc : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);

    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal rd_we : std_logic;
    signal rd_addr : std_logic_vector(4 downto 0);
    signal rd_data : std_logic_vector(31 downto 0);

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    signal alu_result : std_logic_vector(31 downto 0);
    signal branch_taken : std_logic;

    signal data_addr_int : std_logic_vector(31 downto 0);
    signal data_write_int : std_logic;
    signal data_width_int : std_logic_vector(1 downto 0);
    signal data_write_data_int : std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;
    data_addr <= data_addr_int;
    data_write <= data_write_int;
    data_width <= data_width_int;
    data_write_data <= data_write_data_int;

    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);
    rd_addr <= instr_data(11 downto 7);

    u_register_file : entity work.register_file
        port map (
            clk => clk,
            rst => rst,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_we => rd_we,
            rd_addr => rd_addr,
            rd_data => rd_data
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

    u_alu_branch_unit : entity work.alu_branch_unit
        port map (
            instr => instr_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            imm_i => imm_i,
            alu_result => alu_result,
            branch_taken => branch_taken
        );

    process(all)
        variable opcode_v : std_logic_vector(6 downto 0);
        variable funct3_v : std_logic_vector(2 downto 0);
        variable funct7_v : std_logic_vector(6 downto 0);
        variable effective_addr_v : std_logic_vector(31 downto 0);
        variable target_v : std_logic_vector(31 downto 0);
        variable load_byte_v : std_logic_vector(7 downto 0);
        variable load_half_v : std_logic_vector(15 downto 0);
        variable legal_v : boolean;
        variable writeback_v : std_logic_vector(31 downto 0);
    begin
        opcode_v := instr_data(6 downto 0);
        funct3_v := instr_data(14 downto 12);
        funct7_v := instr_data(31 downto 25);

        rd_we <= '0';
        writeback_v := (others => '0');

        data_addr_int <= (others => '0');
        data_write_int <= '0';
        data_width_int <= "10";
        data_write_data_int <= (others => '0');

        next_pc <= std_logic_vector(
            unsigned(pc) + to_unsigned(4, 32)
        );

        effective_addr_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));

        if rst = '1' then
            next_pc <= (others => '0');
        else
            case opcode_v is
                when "0110111" => -- LUI
                    rd_we <= '1';
                    writeback_v := imm_u;

                when "0010111" => -- AUIPC
                    rd_we <= '1';
                    writeback_v := std_logic_vector(unsigned(pc) + unsigned(imm_u));

                when "1101111" => -- JAL
                    rd_we <= '1';
                    writeback_v := std_logic_vector(
                        unsigned(pc) + to_unsigned(4, 32)
                    );
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));

                when "1100111" => -- JALR
                    if funct3_v = "000" then
                        rd_we <= '1';
                        writeback_v := std_logic_vector(
                            unsigned(pc) + to_unsigned(4, 32)
                        );
                        target_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        target_v(0) := '0';
                        next_pc <= target_v;
                    end if;

                when "1100011" => -- Conditional branches
                    if branch_taken = '1' then
                        next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                    end if;

                when "0000011" => -- Loads
                    legal_v := true;
                    case funct3_v is
                        when "000" => -- LB
                            data_width_int <= "00";
                        when "001" => -- LH
                            data_width_int <= "01";
                        when "010" => -- LW
                            data_width_int <= "10";
                        when "100" => -- LBU
                            data_width_int <= "00";
                        when "101" => -- LHU
                            data_width_int <= "01";
                        when others =>
                            legal_v := false;
                    end case;

                    if legal_v then
                        data_addr_int <= effective_addr_v;
                        rd_we <= '1';
                        case funct3_v is
                            when "000" | "100" =>
                                case effective_addr_v(1 downto 0) is
                                    when "00" => load_byte_v := data_read_data(7 downto 0);
                                    when "01" => load_byte_v := data_read_data(15 downto 8);
                                    when "10" => load_byte_v := data_read_data(23 downto 16);
                                    when others => load_byte_v := data_read_data(31 downto 24);
                                end case;
                                if funct3_v = "000" then
                                    writeback_v := std_logic_vector(resize(signed(load_byte_v), 32));
                                else
                                    writeback_v := std_logic_vector(resize(unsigned(load_byte_v), 32));
                                end if;

                            when "001" | "101" =>
                                if effective_addr_v(1) = '0' then
                                    load_half_v := data_read_data(15 downto 0);
                                else
                                    load_half_v := data_read_data(31 downto 16);
                                end if;
                                if funct3_v = "001" then
                                    writeback_v := std_logic_vector(resize(signed(load_half_v), 32));
                                else
                                    writeback_v := std_logic_vector(resize(unsigned(load_half_v), 32));
                                end if;

                            when "010" =>
                                writeback_v := data_read_data;

                            when others =>
                                writeback_v := (others => '0');
                        end case;
                    end if;

                when "0100011" => -- Stores
                    case funct3_v is
                        when "000" => -- SB
                            data_write_int <= '1';
                            data_width_int <= "00";
                        when "001" => -- SH
                            data_write_int <= '1';
                            data_width_int <= "01";
                        when "010" => -- SW
                            data_write_int <= '1';
                            data_width_int <= "10";
                        when others =>
                            null;
                    end case;
                    if funct3_v = "000" or funct3_v = "001" or funct3_v = "010" then
                        data_addr_int <= std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                        data_write_data_int <= rs2_data;
                    end if;

                when "0010011" => -- OP-IMM
                    legal_v := true;
                    case funct3_v is
                        when "000" | "010" | "011" | "100" | "110" | "111" =>
                            null;
                        when "001" | "101" =>
                            if funct7_v /= "0000000" and
                               not (funct3_v = "101" and funct7_v = "0100000") then
                                legal_v := false;
                            end if;
                        when others =>
                            legal_v := false;
                    end case;
                    if legal_v then
                        rd_we <= '1';
                        writeback_v := alu_result;
                    end if;

                when "0110011" => -- OP
                    legal_v := false;
                    case funct3_v is
                        when "000" =>
                            legal_v := (funct7_v = "0000000" or funct7_v = "0100000");
                        when "001" | "010" | "011" | "100" | "110" | "111" =>
                            legal_v := (funct7_v = "0000000");
                        when "101" =>
                            legal_v := (funct7_v = "0000000" or funct7_v = "0100000");
                        when others =>
                            legal_v := false;
                    end case;
                    if legal_v then
                        rd_we <= '1';
                        writeback_v := alu_result;
                    end if;

                when others =>
                    null;
            end case;

            if opcode_v = "1100011" and branch_taken = '1' then
                next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
            end if;
        end if;

        if rst = '1' then
            rd_we <= '0';
            writeback_v := (others => '0');
            data_addr_int <= (others => '0');
            data_write_int <= '0';
            data_width_int <= "10";
            data_write_data_int <= (others => '0');
        end if;

        rd_data <= writeback_v;
    end process;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;
end rtl;
