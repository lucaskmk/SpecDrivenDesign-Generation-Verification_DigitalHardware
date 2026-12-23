library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;

        imm_address : out std_logic_vector(31 downto 0);
        imm_read : out std_logic;
        imm_byteenable : out std_logic_vector(3 downto 0);
        imm_waitrequest : in std_logic;
        imm_readdata : in std_logic_vector(31 downto 0);
        imm_readdatavalid : in std_logic;
        imm_response : in std_logic_vector(1 downto 0);

        dmm_address : out std_logic_vector(31 downto 0);
        dmm_read : out std_logic;
        dmm_write : out std_logic;
        dmm_byteenable : out std_logic_vector(3 downto 0);
        dmm_writedata : out std_logic_vector(31 downto 0);
        dmm_waitrequest : in std_logic;
        dmm_readdata : in std_logic_vector(31 downto 0);
        dmm_readdatavalid : in std_logic;
        dmm_response : in std_logic_vector(1 downto 0)
    );
end cpu;

architecture rtl of cpu is
    type state_type is (
        FETCH_START,
        FETCH_ACCEPT,
        FETCH_DATA,
        EXECUTE_INSTRUCTION,
        LOAD_ACCEPT,
        LOAD_DATA,
        STORE_ACCEPT
    );

    signal state : state_type;
    signal pc : std_logic_vector(31 downto 0);
    signal instruction : std_logic_vector(31 downto 0);

    signal imm_address_reg : std_logic_vector(31 downto 0);
    signal imm_read_reg : std_logic;
    signal dmm_address_reg : std_logic_vector(31 downto 0);
    signal dmm_read_reg : std_logic;
    signal dmm_write_reg : std_logic;
    signal dmm_byteenable_reg : std_logic_vector(3 downto 0);
    signal dmm_writedata_reg : std_logic_vector(31 downto 0);

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal rf_write_enable : std_logic;
    signal rf_write_data : std_logic_vector(31 downto 0);

    signal alu_operand_a : std_logic_vector(31 downto 0);
    signal alu_operand_b : std_logic_vector(31 downto 0);
    signal alu_operation : std_logic_vector(3 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal alu_equal : std_logic;
    signal alu_less_signed : std_logic;
    signal alu_less_unsigned : std_logic;

    signal is_load : std_logic;
    signal is_store : std_logic;
    signal is_branch : std_logic;
    signal is_jal : std_logic;
    signal is_jalr : std_logic;
    signal legal_instruction : std_logic;
    signal branch_taken : std_logic;

    signal effective_address : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);
    signal pc_plus_four : std_logic_vector(31 downto 0);
    signal load_effective_address : std_logic_vector(31 downto 0);
    signal load_value : std_logic_vector(31 downto 0);
begin
    imm_address <= imm_address_reg;
    imm_read <= imm_read_reg;
    imm_byteenable <= "1111" when imm_read_reg = '1' else "0000";

    dmm_address <= dmm_address_reg;
    dmm_read <= dmm_read_reg;
    dmm_write <= dmm_write_reg;
    dmm_byteenable <= dmm_byteenable_reg;
    dmm_writedata <= dmm_writedata_reg;

    pc_plus_four <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
    effective_address <= alu_result;

    u_register_file : entity work.register_file
        port map (
            clk => clk,
            rst => rst,
            read_addr1 => instruction(19 downto 15),
            read_addr2 => instruction(24 downto 20),
            read_data1 => rs1_data,
            read_data2 => rs2_data,
            write_enable => rf_write_enable,
            write_addr => instruction(11 downto 7),
            write_data => rf_write_data
        );

    u_immediate_generator : entity work.immediate_generator
        port map (
            instr => instruction,
            imm_i => imm_i,
            imm_s => imm_s,
            imm_b => imm_b,
            imm_u => imm_u,
            imm_j => imm_j
        );

    u_rv32i_alu : entity work.rv32i_alu
        port map (
            operand_a => alu_operand_a,
            operand_b => alu_operand_b,
            operation => alu_operation,
            result => alu_result,
            equal => alu_equal,
            less_signed => alu_less_signed,
            less_unsigned => alu_less_unsigned
        );

    process(all)
        variable opcode : std_logic_vector(6 downto 0);
        variable funct3 : std_logic_vector(2 downto 0);
        variable funct7 : std_logic_vector(6 downto 0);
        variable valid : boolean;
    begin
        opcode := instruction(6 downto 0);
        funct3 := instruction(14 downto 12);
        funct7 := instruction(31 downto 25);

        alu_operand_a <= rs1_data;
        alu_operand_b <= rs2_data;
        alu_operation <= "0000";

        is_load <= '0';
        is_store <= '0';
        is_branch <= '0';
        is_jal <= '0';
        is_jalr <= '0';
        legal_instruction <= '0';
        valid := false;

        case opcode is
            when "0110011" =>
                case funct3 is
                    when "000" =>
                        if funct7 = "0000000" or funct7 = "0100000" then
                            valid := true;
                            if funct7 = "0100000" then
                                alu_operation <= "0001";
                            end if;
                        end if;
                    when "001" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "0101";
                        end if;
                    when "010" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "1000";
                        end if;
                    when "011" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "1001";
                        end if;
                    when "100" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "0100";
                        end if;
                    when "101" =>
                        if funct7 = "0000000" or funct7 = "0100000" then
                            valid := true;
                            if funct7 = "0100000" then
                                alu_operation <= "0111";
                            else
                                alu_operation <= "0110";
                            end if;
                        end if;
                    when "110" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "0011";
                        end if;
                    when "111" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operation <= "0010";
                        end if;
                    when others =>
                        null;
                end case;

            when "0010011" =>
                alu_operand_b <= imm_i;
                case funct3 is
                    when "000" =>
                        valid := true;
                    when "001" =>
                        if funct7 = "0000000" then
                            valid := true;
                            alu_operand_b <= x"000000" & "000" & instruction(24 downto 20);
                            alu_operation <= "0101";
                        end if;
                    when "010" =>
                        valid := true;
                        alu_operation <= "1000";
                    when "011" =>
                        valid := true;
                        alu_operation <= "1001";
                    when "100" =>
                        valid := true;
                        alu_operation <= "0100";
                    when "101" =>
                        if funct7 = "0000000" or funct7 = "0100000" then
                            valid := true;
                            alu_operand_b <= x"000000" & "000" & instruction(24 downto 20);
                            if funct7 = "0100000" then
                                alu_operation <= "0111";
                            else
                                alu_operation <= "0110";
                            end if;
                        end if;
                    when "110" =>
                        valid := true;
                        alu_operation <= "0011";
                    when "111" =>
                        valid := true;
                        alu_operation <= "0010";
                    when others =>
                        null;
                end case;

            when "0000011" =>
                case funct3 is
                    when "000" | "001" | "010" | "100" | "101" =>
                        valid := true;
                        is_load <= '1';
                    when others =>
                        null;
                end case;
                alu_operand_b <= imm_i;

            when "0100011" =>
                case funct3 is
                    when "000" | "001" | "010" =>
                        valid := true;
                        is_store <= '1';
                    when others =>
                        null;
                end case;
                alu_operand_b <= imm_s;

            when "0010111" =>
                valid := true;
                alu_operand_a <= pc;
                alu_operand_b <= imm_u;

            when "0110111" =>
                valid := true;

            when "1101111" =>
                valid := true;
                is_jal <= '1';

            when "1100111" =>
                if funct3 = "000" then
                    valid := true;
                    is_jalr <= '1';
                end if;
                alu_operand_b <= imm_i;

            when "1100011" =>
                case funct3 is
                    when "000" | "001" | "100" | "101" | "110" | "111" =>
                        valid := true;
                        is_branch <= '1';
                    when others =>
                        null;
                end case;
                alu_operation <= "0001";

            when others =>
                null;
        end case;

        if valid then
            legal_instruction <= '1';
        end if;
    end process;

    process(all)
        variable take_branch : std_logic;
    begin
        take_branch := '0';

        if is_branch = '1' then
            case instruction(14 downto 12) is
                when "000" => take_branch := alu_equal;
                when "001" => take_branch := not alu_equal;
                when "100" => take_branch := alu_less_signed;
                when "101" => take_branch := not alu_less_signed;
                when "110" => take_branch := alu_less_unsigned;
                when "111" => take_branch := not alu_less_unsigned;
                when others => take_branch := '0';
            end case;
        end if;

        branch_taken <= take_branch;
    end process;

    process(all)
        variable target : std_logic_vector(31 downto 0);
    begin
        target := pc_plus_four;

        if is_jal = '1' then
            target := std_logic_vector(unsigned(pc) + unsigned(imm_j));
        elsif is_jalr = '1' then
            target := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
            target(0) := '0';
        elsif branch_taken = '1' then
            target := std_logic_vector(unsigned(pc) + unsigned(imm_b));
        end if;

        next_pc <= target;
    end process;

    process(all)
        variable byte_value : std_logic_vector(7 downto 0);
        variable half_value : std_logic_vector(15 downto 0);
        variable lane : natural range 0 to 3;
    begin
        byte_value := (others => '0');
        half_value := (others => '0');
        lane := to_integer(unsigned(load_effective_address(1 downto 0)));

        case lane is
            when 0 => byte_value := dmm_readdata(7 downto 0);
            when 1 => byte_value := dmm_readdata(15 downto 8);
            when 2 => byte_value := dmm_readdata(23 downto 16);
            when others => byte_value := dmm_readdata(31 downto 24);
        end case;

        if load_effective_address(1) = '1' then
            half_value := dmm_readdata(31 downto 16);
        else
            half_value := dmm_readdata(15 downto 0);
        end if;

        load_value <= (others => '0');
        if is_load = '1' then
            case instruction(14 downto 12) is
                when "000" =>
                    load_value <= std_logic_vector(resize(signed(byte_value), 32));
                when "001" =>
                    load_value <= std_logic_vector(resize(signed(half_value), 32));
                when "010" =>
                    load_value <= dmm_readdata;
                when "100" =>
                    load_value <= std_logic_vector(resize(unsigned(byte_value), 32));
                when "101" =>
                    load_value <= std_logic_vector(resize(unsigned(half_value), 32));
                when others =>
                    load_value <= (others => '0');
            end case;
        end if;
    end process;

    process(all)
        variable result : std_logic_vector(31 downto 0);
    begin
        result := (others => '0');

        case instruction(6 downto 0) is
            when "0110111" =>
                result := imm_u;
            when "0010111" =>
                result := alu_result;
            when "1101111" | "1100111" =>
                result := pc_plus_four;
            when "0000011" =>
                result := load_value;
            when "0010011" | "0110011" =>
                result := alu_result;
            when others =>
                null;
        end case;

        rf_write_data <= result;
    end process;

    process(all)
    begin
        rf_write_enable <= '0';

        if rst = '0' then
            if state = EXECUTE_INSTRUCTION and legal_instruction = '1' and
               is_load = '0' and is_store = '0' and is_branch = '0' then
                rf_write_enable <= '1';
            elsif state = LOAD_DATA and dmm_readdatavalid = '1' and dmm_response = "00" then
                rf_write_enable <= '1';
            end if;
        end if;
    end process;

    process(clk, rst)
        variable byte_enable : std_logic_vector(3 downto 0);
        variable write_data : std_logic_vector(31 downto 0);
    begin
        if rst = '1' then
            state <= FETCH_START;
            pc <= (others => '0');
            instruction <= (others => '0');
            imm_address_reg <= (others => '0');
            imm_read_reg <= '0';
            dmm_address_reg <= (others => '0');
            dmm_read_reg <= '0';
            dmm_write_reg <= '0';
            dmm_byteenable_reg <= (others => '0');
            dmm_writedata_reg <= (others => '0');
            load_effective_address <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when FETCH_START =>
                    imm_address_reg <= pc;
                    imm_read_reg <= '1';
                    state <= FETCH_ACCEPT;

                when FETCH_ACCEPT =>
                    if imm_waitrequest = '0' then
                        imm_read_reg <= '0';
                        state <= FETCH_DATA;
                    end if;

                when FETCH_DATA =>
                    if imm_readdatavalid = '1' then
                        if imm_response = "00" then
                            instruction <= imm_readdata;
                        else
                            instruction <= (others => '0');
                        end if;
                        state <= EXECUTE_INSTRUCTION;
                    end if;

                when EXECUTE_INSTRUCTION =>
                    if is_load = '1' then
                        load_effective_address <= effective_address;
                        dmm_address_reg <= effective_address(31 downto 2) & "00";
                        dmm_writedata_reg <= (others => '0');
                        dmm_read_reg <= '1';
                        dmm_write_reg <= '0';
                        byte_enable := (others => '0');

                        case instruction(14 downto 12) is
                            when "000" | "100" =>
                                case effective_address(1 downto 0) is
                                    when "00" => byte_enable := "0001";
                                    when "01" => byte_enable := "0010";
                                    when "10" => byte_enable := "0100";
                                    when others => byte_enable := "1000";
                                end case;
                            when "001" | "101" =>
                                if effective_address(1) = '1' then
                                    byte_enable := "1100";
                                else
                                    byte_enable := "0011";
                                end if;
                            when others =>
                                byte_enable := "1111";
                        end case;

                        dmm_byteenable_reg <= byte_enable;
                        state <= LOAD_ACCEPT;

                    elsif is_store = '1' then
                        dmm_address_reg <= effective_address(31 downto 2) & "00";
                        dmm_read_reg <= '0';
                        dmm_write_reg <= '1';
                        byte_enable := (others => '0');
                        write_data := (others => '0');

                        case instruction(14 downto 12) is
                            when "000" =>
                                case effective_address(1 downto 0) is
                                    when "00" =>
                                        byte_enable := "0001";
                                        write_data(7 downto 0) := rs2_data(7 downto 0);
                                    when "01" =>
                                        byte_enable := "0010";
                                        write_data(15 downto 8) := rs2_data(7 downto 0);
                                    when "10" =>
                                        byte_enable := "0100";
                                        write_data(23 downto 16) := rs2_data(7 downto 0);
                                    when others =>
                                        byte_enable := "1000";
                                        write_data(31 downto 24) := rs2_data(7 downto 0);
                                end case;
                            when "001" =>
                                if effective_address(1) = '1' then
                                    byte_enable := "1100";
                                    write_data(31 downto 16) := rs2_data(15 downto 0);
                                else
                                    byte_enable := "0011";
                                    write_data(15 downto 0) := rs2_data(15 downto 0);
                                end if;
                            when others =>
                                byte_enable := "1111";
                                write_data := rs2_data;
                        end case;

                        dmm_byteenable_reg <= byte_enable;
                        dmm_writedata_reg <= write_data;
                        state <= STORE_ACCEPT;

                    else
                        pc <= next_pc;
                        state <= FETCH_START;
                    end if;

                when LOAD_ACCEPT =>
                    if dmm_waitrequest = '0' then
                        dmm_read_reg <= '0';
                        state <= LOAD_DATA;
                    end if;

                when LOAD_DATA =>
                    if dmm_readdatavalid = '1' then
                        pc <= pc_plus_four;
                        state <= FETCH_START;
                    end if;

                when STORE_ACCEPT =>
                    if dmm_waitrequest = '0' then
                        dmm_write_reg <= '0';
                        pc <= next_pc;
                        state <= FETCH_START;
                    end if;
            end case;
        end if;
    end process;
end rtl;
