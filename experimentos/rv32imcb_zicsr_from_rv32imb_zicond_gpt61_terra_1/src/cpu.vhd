library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0)
    );
end entity cpu;

architecture rtl of cpu is
    signal pc              : std_logic_vector(31 downto 0);
    signal next_pc         : std_logic_vector(31 downto 0);
    signal instruction     : std_logic_vector(31 downto 0);
    signal compressed      : std_logic;
    signal compressed_bad  : std_logic;

    signal rs1_data        : std_logic_vector(31 downto 0);
    signal rs2_data        : std_logic_vector(31 downto 0);
    signal alu_result      : std_logic_vector(31 downto 0);
    signal register_write  : std_logic;
    signal register_result : std_logic_vector(31 downto 0);

    signal csr_read_data   : std_logic_vector(31 downto 0);
    signal csr_exists      : std_logic;
    signal csr_read_only   : std_logic;
    signal csr_write       : std_logic;
    signal csr_write_data  : std_logic_vector(31 downto 0);
    signal trap_enter      : std_logic;
    signal trap_cause      : std_logic_vector(31 downto 0);
    signal trap_value      : std_logic_vector(31 downto 0);
    signal mret            : std_logic;
    signal retire          : std_logic;
    signal mtvec_value     : std_logic_vector(31 downto 0);
    signal mepc_value      : std_logic_vector(31 downto 0);
begin
    u_register_file : entity work.register_file
        port map (
            clk          => clk,
            rst          => rst,
            rs1_index    => instruction(19 downto 15),
            rs2_index    => instruction(24 downto 20),
            rd_index     => instruction(11 downto 7),
            write_enable => register_write,
            write_data   => register_result,
            rs1_data     => rs1_data,
            rs2_data     => rs2_data
        );

    u_integer_alu : entity work.integer_alu
        port map (
            instr    => instruction,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            result   => alu_result
        );

    u_compressed_decoder : entity work.compressed_decoder
        port map (
            instr_in      => instr_data,
            instr_out     => instruction,
            is_compressed => compressed,
            illegal       => compressed_bad
        );

    u_csr_unit : entity work.csr_unit
        port map (
            clk              => clk,
            rst              => rst,
            csr_addr         => instruction(31 downto 20),
            csr_read_data    => csr_read_data,
            csr_exists       => csr_exists,
            csr_read_only    => csr_read_only,
            csr_write_enable => csr_write,
            csr_write_data   => csr_write_data,
            trap_enter       => trap_enter,
            trap_pc          => pc,
            trap_cause       => trap_cause,
            trap_value       => trap_value,
            mret             => mret,
            retire           => retire,
            mtvec_value      => mtvec_value,
            mepc_value       => mepc_value
        );

    instr_addr <= pc;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    process(all)
        variable imm_i          : std_logic_vector(31 downto 0);
        variable imm_s          : std_logic_vector(31 downto 0);
        variable imm_b          : std_logic_vector(31 downto 0);
        variable imm_u          : std_logic_vector(31 downto 0);
        variable imm_j          : std_logic_vector(31 downto 0);
        variable raw_s          : std_logic_vector(11 downto 0);
        variable raw_b          : std_logic_vector(12 downto 0);
        variable raw_j          : std_logic_vector(20 downto 0);
        variable sequential_pc  : std_logic_vector(31 downto 0);
        variable next_pc_v      : std_logic_vector(31 downto 0);
        variable target         : std_logic_vector(31 downto 0);
        variable address_v      : std_logic_vector(31 downto 0);
        variable selected_b     : std_logic_vector(7 downto 0);
        variable selected_h     : std_logic_vector(15 downto 0);
        variable result_v       : std_logic_vector(31 downto 0);
        variable csr_operand    : std_logic_vector(31 downto 0);
        variable csr_new        : std_logic_vector(31 downto 0);
        variable cause_v        : std_logic_vector(31 downto 0);
        variable value_v        : std_logic_vector(31 downto 0);
        variable width_v        : std_logic_vector(1 downto 0);
        variable offset_v       : natural range 0 to 3;
        variable funct3_v       : natural range 0 to 7;
        variable funct7_v       : natural range 0 to 127;
        variable selector_v     : natural range 0 to 31;
        variable legal          : boolean;
        variable taken          : boolean;
        variable reg_write_v    : boolean;
        variable store_v        : boolean;
        variable csr_write_v    : boolean;
        variable trap_v         : boolean;
        variable mret_v         : boolean;
    begin
        imm_i := std_logic_vector(resize(signed(instruction(31 downto 20)), 32));
        raw_s := instruction(31 downto 25) & instruction(11 downto 7);
        raw_b := instruction(31) & instruction(7) &
                 instruction(30 downto 25) & instruction(11 downto 8) & '0';
        raw_j := instruction(31) & instruction(19 downto 12) &
                 instruction(20) & instruction(30 downto 21) & '0';
        imm_s := std_logic_vector(resize(signed(raw_s), 32));
        imm_b := std_logic_vector(resize(signed(raw_b), 32));
        imm_j := std_logic_vector(resize(signed(raw_j), 32));
        imm_u := instruction(31 downto 12) & x"000";

        if compressed = '1' then
            sequential_pc := std_logic_vector(unsigned(pc) + to_unsigned(2, 32));
        else
            sequential_pc := std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        end if;

        next_pc_v   := sequential_pc;
        target      := (others => '0');
        address_v   := (others => '0');
        selected_b  := (others => '0');
        selected_h  := (others => '0');
        result_v    := (others => '0');
        csr_operand := (others => '0');
        csr_new     := (others => '0');
        cause_v     := (others => '0');
        value_v     := (others => '0');
        width_v     := "10";
        offset_v    := 0;
        funct3_v    := to_integer(unsigned(instruction(14 downto 12)));
        funct7_v    := to_integer(unsigned(instruction(31 downto 25)));
        selector_v  := to_integer(unsigned(instruction(24 downto 20)));
        legal       := true;
        taken       := false;
        reg_write_v := false;
        store_v     := false;
        csr_write_v := false;
        trap_v      := false;
        mret_v      := false;

        if compressed_bad = '1' then
            legal := false;
        else
            case instruction(6 downto 0) is
                when "0110011" =>
                    case funct7_v is
                        when 0 | 1 =>
                            null;
                        when 32 =>
                            if funct3_v /= 0 and funct3_v /= 4 and
                               funct3_v /= 5 and funct3_v /= 6 and
                               funct3_v /= 7 then
                                legal := false;
                            end if;
                        when 16 =>
                            if funct3_v /= 2 and funct3_v /= 4 and
                               funct3_v /= 6 then
                                legal := false;
                            end if;
                        when 5 =>
                            if funct3_v < 4 then
                                legal := false;
                            end if;
                        when 4 =>
                            if funct3_v /= 4 or selector_v /= 0 then
                                legal := false;
                            end if;
                        when 48 | 36 =>
                            if funct3_v /= 1 and funct3_v /= 5 then
                                legal := false;
                            end if;
                        when 52 | 20 =>
                            if funct3_v /= 1 then
                                legal := false;
                            end if;
                        when 7 =>
                            if funct3_v /= 5 and funct3_v /= 7 then
                                legal := false;
                            end if;
                        when others =>
                            legal := false;
                    end case;
                    reg_write_v := true;
                    result_v := alu_result;

                when "0010011" =>
                    case funct3_v is
                        when 0 | 2 | 3 | 4 | 6 | 7 =>
                            null;
                        when 1 =>
                            case funct7_v is
                                when 0 | 36 | 52 | 20 =>
                                    null;
                                when 48 =>
                                    if selector_v /= 0 and selector_v /= 1 and
                                       selector_v /= 2 and selector_v /= 4 and
                                       selector_v /= 5 then
                                        legal := false;
                                    end if;
                                when others =>
                                    legal := false;
                            end case;
                        when 5 =>
                            case funct7_v is
                                when 0 | 32 | 48 | 36 =>
                                    null;
                                when 20 =>
                                    if selector_v /= 7 then
                                        legal := false;
                                    end if;
                                when 52 =>
                                    if selector_v /= 24 then
                                        legal := false;
                                    end if;
                                when others =>
                                    legal := false;
                            end case;
                        when others =>
                            legal := false;
                    end case;
                    reg_write_v := true;
                    result_v := alu_result;

                when "0110111" =>
                    reg_write_v := true;
                    result_v := imm_u;

                when "0010111" =>
                    reg_write_v := true;
                    result_v := std_logic_vector(unsigned(pc) + unsigned(imm_u));

                when "1101111" =>
                    reg_write_v := true;
                    result_v := sequential_pc;
                    next_pc_v := std_logic_vector(unsigned(pc) + unsigned(imm_j));

                when "1100111" =>
                    if funct3_v = 0 then
                        reg_write_v := true;
                        result_v := sequential_pc;
                        target := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        target(0) := '0';
                        next_pc_v := target;
                    else
                        legal := false;
                    end if;

                when "1100011" =>
                    case funct3_v is
                        when 0 => taken := rs1_data = rs2_data;
                        when 1 => taken := rs1_data /= rs2_data;
                        when 4 => taken := signed(rs1_data) < signed(rs2_data);
                        when 5 => taken := signed(rs1_data) >= signed(rs2_data);
                        when 6 => taken := unsigned(rs1_data) < unsigned(rs2_data);
                        when 7 => taken := unsigned(rs1_data) >= unsigned(rs2_data);
                        when others => legal := false;
                    end case;
                    if taken then
                        next_pc_v := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                    end if;

                when "0000011" =>
                    address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                    offset_v := to_integer(unsigned(address_v(1 downto 0)));
                    selected_b := data_read_data(offset_v * 8 + 7 downto offset_v * 8);
                    if address_v(1) = '0' then
                        selected_h := data_read_data(15 downto 0);
                    else
                        selected_h := data_read_data(31 downto 16);
                    end if;

                    case funct3_v is
                        when 0 =>
                            width_v := "00";
                            reg_write_v := true;
                            result_v := std_logic_vector(resize(signed(selected_b), 32));
                        when 1 =>
                            width_v := "01";
                            reg_write_v := true;
                            result_v := std_logic_vector(resize(signed(selected_h), 32));
                            if address_v(0) = '1' then
                                trap_v := true;
                            end if;
                        when 2 =>
                            width_v := "10";
                            reg_write_v := true;
                            result_v := data_read_data;
                            if address_v(1 downto 0) /= "00" then
                                trap_v := true;
                            end if;
                        when 4 =>
                            width_v := "00";
                            reg_write_v := true;
                            result_v := std_logic_vector(resize(unsigned(selected_b), 32));
                        when 5 =>
                            width_v := "01";
                            reg_write_v := true;
                            result_v := std_logic_vector(resize(unsigned(selected_h), 32));
                            if address_v(0) = '1' then
                                trap_v := true;
                            end if;
                        when others =>
                            legal := false;
                    end case;
                    if trap_v then
                        cause_v := x"00000004";
                        value_v := address_v;
                    end if;

                when "0100011" =>
                    address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                    case funct3_v is
                        when 0 =>
                            width_v := "00";
                            store_v := true;
                        when 1 =>
                            width_v := "01";
                            store_v := true;
                            if address_v(0) = '1' then
                                trap_v := true;
                            end if;
                        when 2 =>
                            width_v := "10";
                            store_v := true;
                            if address_v(1 downto 0) /= "00" then
                                trap_v := true;
                            end if;
                        when others =>
                            legal := false;
                    end case;
                    if trap_v then
                        cause_v := x"00000006";
                        value_v := address_v;
                    end if;

                when "0001111" =>
                    if funct3_v /= 0 then
                        legal := false;
                    end if;

                when "1110011" =>
                    if funct3_v = 0 then
                        case instruction is
                            when x"00000073" =>
                                trap_v := true;
                                cause_v := x"0000000B";
                                value_v := (others => '0');
                            when x"00100073" =>
                                trap_v := true;
                                cause_v := x"00000003";
                                value_v := pc;
                            when x"30200073" =>
                                mret_v := true;
                                next_pc_v := mepc_value;
                            when others =>
                                legal := false;
                        end case;
                    elsif funct3_v = 1 or funct3_v = 2 or funct3_v = 3 or
                          funct3_v = 5 or funct3_v = 6 or funct3_v = 7 then
                        if funct3_v >= 5 then
                            csr_operand := std_logic_vector(
                                resize(unsigned(instruction(19 downto 15)), 32));
                        else
                            csr_operand := rs1_data;
                        end if;

                        case funct3_v is
                            when 1 | 5 =>
                                csr_write_v := true;
                                csr_new := csr_operand;
                            when 2 | 6 =>
                                csr_write_v := instruction(19 downto 15) /= "00000";
                                csr_new := csr_read_data or csr_operand;
                            when 3 | 7 =>
                                csr_write_v := instruction(19 downto 15) /= "00000";
                                csr_new := csr_read_data and not csr_operand;
                            when others =>
                                null;
                        end case;

                        if csr_exists = '0' or
                           (csr_write_v and csr_read_only = '1') then
                            legal := false;
                        else
                            reg_write_v := true;
                            result_v := csr_read_data;
                        end if;
                    else
                        legal := false;
                    end if;

                when others =>
                    legal := false;
            end case;
        end if;

        if not legal then
            trap_v := true;
            cause_v := x"00000002";
            if compressed = '1' then
                value_v := std_logic_vector(resize(unsigned(instr_data(15 downto 0)), 32));
            else
                value_v := instr_data;
            end if;
        end if;

        if trap_v then
            next_pc_v := mtvec_value(31 downto 2) & "00";
            reg_write_v := false;
            store_v := false;
            csr_write_v := false;
            mret_v := false;
        end if;

        next_pc <= next_pc_v;
        register_result <= result_v;
        data_addr <= address_v;
        data_width <= width_v;
        data_write_data <= rs2_data;
        csr_write_data <= csr_new;
        trap_cause <= cause_v;
        trap_value <= value_v;

        register_write <= '0';
        data_write <= '0';
        csr_write <= '0';
        trap_enter <= '0';
        mret <= '0';
        retire <= '0';

        if rst = '0' then
            if reg_write_v then
                register_write <= '1';
            end if;
            if store_v then
                data_write <= '1';
            end if;
            if csr_write_v then
                csr_write <= '1';
            end if;
            if trap_v then
                trap_enter <= '1';
            else
                retire <= '1';
                if mret_v then
                    mret <= '1';
                end if;
            end if;
        end if;
    end process;
end architecture rtl;
