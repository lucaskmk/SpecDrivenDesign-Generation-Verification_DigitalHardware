library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity execute_unit is
    port(
        instr          : in  std_logic_vector(31 downto 0);
        pc             : in  std_logic_vector(31 downto 0);
        valid          : in  std_logic;
        rs1_data       : in  std_logic_vector(31 downto 0);
        rs2_data       : in  std_logic_vector(31 downto 0);
        div_result     : in  std_logic_vector(31 downto 0);
        rd_addr        : out std_logic_vector(4 downto 0);
        result         : out std_logic_vector(31 downto 0);
        reg_write      : out std_logic;
        is_load        : out std_logic;
        mem_write      : out std_logic;
        mem_width      : out std_logic_vector(1 downto 0);
        mem_addr       : out std_logic_vector(31 downto 0);
        store_data     : out std_logic_vector(31 downto 0);
        div_request    : out std_logic;
        div_signed     : out std_logic;
        div_remainder  : out std_logic;
        div_dividend   : out std_logic_vector(31 downto 0);
        div_divisor    : out std_logic_vector(31 downto 0);
        redirect       : out std_logic;
        redirect_target: out std_logic_vector(31 downto 0)
    );
end entity execute_unit;

architecture rtl of execute_unit is
begin
    execute : process(all)
        variable opcode       : std_logic_vector(6 downto 0);
        variable funct3       : std_logic_vector(2 downto 0);
        variable funct7       : std_logic_vector(6 downto 0);
        variable imm_i        : std_logic_vector(31 downto 0);
        variable imm_s        : std_logic_vector(31 downto 0);
        variable imm_b_bits   : std_logic_vector(12 downto 0);
        variable imm_b        : std_logic_vector(31 downto 0);
        variable imm_u        : std_logic_vector(31 downto 0);
        variable imm_j_bits   : std_logic_vector(20 downto 0);
        variable imm_j        : std_logic_vector(31 downto 0);
        variable result_v     : std_logic_vector(31 downto 0);
        variable address_v    : std_logic_vector(31 downto 0);
        variable pc_plus_four : std_logic_vector(31 downto 0);
        variable target_v     : std_logic_vector(31 downto 0);
        variable shift_amount : natural range 0 to 31;
        variable bit_mask     : unsigned(31 downto 0);
        variable byte_value   : std_logic_vector(7 downto 0);
        variable count        : natural range 0 to 32;
        variable found        : boolean;
        variable product64    : signed(63 downto 0);
        variable product66    : signed(65 downto 0);
        variable product_u64  : unsigned(63 downto 0);
        variable branch_taken : boolean;
        variable write_enable : std_logic;
        variable load_enable  : std_logic;
        variable store_enable : std_logic;
        variable div_enable   : std_logic;
        variable div_signed_v : std_logic;
        variable div_rem_v    : std_logic;
        variable redirect_v   : std_logic;
        variable width_value  : std_logic_vector(1 downto 0);
    begin
        opcode := instr(6 downto 0);
        funct3 := instr(14 downto 12);
        funct7 := instr(31 downto 25);

        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));

        imm_b_bits(12) := instr(31);
        imm_b_bits(11) := instr(7);
        imm_b_bits(10 downto 5) := instr(30 downto 25);
        imm_b_bits(4 downto 1) := instr(11 downto 8);
        imm_b_bits(0) := '0';
        imm_b := std_logic_vector(resize(signed(imm_b_bits), 32));

        imm_u := instr(31 downto 12) & x"000";

        imm_j_bits(20) := instr(31);
        imm_j_bits(19 downto 12) := instr(19 downto 12);
        imm_j_bits(11) := instr(20);
        imm_j_bits(10 downto 1) := instr(30 downto 21);
        imm_j_bits(0) := '0';
        imm_j := std_logic_vector(resize(signed(imm_j_bits), 32));

        result_v := (others => '0');
        address_v := (others => '0');
        pc_plus_four := std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        target_v := pc_plus_four;
        branch_taken := false;
        write_enable := '0';
        load_enable := '0';
        store_enable := '0';
        div_enable := '0';
        div_signed_v := '0';
        div_rem_v := '0';
        redirect_v := '0';
        width_value := "10";

        if valid = '1' then
            case opcode is
                when "0110011" =>
                    case funct7 is
                        when "0000000" =>
                            case funct3 is
                                when "000" =>
                                    result_v := std_logic_vector(unsigned(rs1_data) + unsigned(rs2_data));
                                    write_enable := '1';
                                when "001" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), to_integer(unsigned(rs2_data(4 downto 0)))));
                                    write_enable := '1';
                                when "010" =>
                                    if signed(rs1_data) < signed(rs2_data) then
                                        result_v := x"00000001";
                                    end if;
                                    write_enable := '1';
                                when "011" =>
                                    if unsigned(rs1_data) < unsigned(rs2_data) then
                                        result_v := x"00000001";
                                    end if;
                                    write_enable := '1';
                                when "100" =>
                                    result_v := rs1_data xor rs2_data;
                                    write_enable := '1';
                                when "101" =>
                                    result_v := std_logic_vector(shift_right(unsigned(rs1_data), to_integer(unsigned(rs2_data(4 downto 0)))));
                                    write_enable := '1';
                                when "110" =>
                                    result_v := rs1_data or rs2_data;
                                    write_enable := '1';
                                when "111" =>
                                    result_v := rs1_data and rs2_data;
                                    write_enable := '1';
                                when others =>
                                    null;
                            end case;

                        when "0100000" =>
                            case funct3 is
                                when "000" =>
                                    result_v := std_logic_vector(unsigned(rs1_data) - unsigned(rs2_data));
                                    write_enable := '1';
                                when "100" =>
                                    result_v := not (rs1_data xor rs2_data);
                                    write_enable := '1';
                                when "101" =>
                                    result_v := std_logic_vector(shift_right(signed(rs1_data), to_integer(unsigned(rs2_data(4 downto 0)))));
                                    write_enable := '1';
                                when "110" =>
                                    result_v := rs1_data or not rs2_data;
                                    write_enable := '1';
                                when "111" =>
                                    result_v := rs1_data and not rs2_data;
                                    write_enable := '1';
                                when others =>
                                    null;
                            end case;

                        when "0000001" =>
                            case funct3 is
                                when "000" =>
                                    product_u64 := unsigned(rs1_data) * unsigned(rs2_data);
                                    result_v := std_logic_vector(product_u64(31 downto 0));
                                    write_enable := '1';
                                when "001" =>
                                    product64 := signed(rs1_data) * signed(rs2_data);
                                    result_v := std_logic_vector(product64(63 downto 32));
                                    write_enable := '1';
                                when "010" =>
                                    product66 := resize(signed(rs1_data), 33) * signed('0' & rs2_data);
                                    result_v := std_logic_vector(product66(63 downto 32));
                                    write_enable := '1';
                                when "011" =>
                                    product_u64 := unsigned(rs1_data) * unsigned(rs2_data);
                                    result_v := std_logic_vector(product_u64(63 downto 32));
                                    write_enable := '1';
                                when "100" =>
                                    result_v := div_result;
                                    write_enable := '1';
                                    div_enable := '1';
                                    div_signed_v := '1';
                                when "101" =>
                                    result_v := div_result;
                                    write_enable := '1';
                                    div_enable := '1';
                                when "110" =>
                                    result_v := div_result;
                                    write_enable := '1';
                                    div_enable := '1';
                                    div_signed_v := '1';
                                    div_rem_v := '1';
                                when "111" =>
                                    result_v := div_result;
                                    write_enable := '1';
                                    div_enable := '1';
                                    div_rem_v := '1';
                                when others =>
                                    null;
                            end case;

                        when "0010000" =>
                            case funct3 is
                                when "010" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 1) + unsigned(rs2_data));
                                    write_enable := '1';
                                when "100" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 2) + unsigned(rs2_data));
                                    write_enable := '1';
                                when "110" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 3) + unsigned(rs2_data));
                                    write_enable := '1';
                                when others =>
                                    null;
                            end case;

                        when "0000101" =>
                            case funct3 is
                                when "100" =>
                                    if signed(rs1_data) < signed(rs2_data) then
                                        result_v := rs1_data;
                                    else
                                        result_v := rs2_data;
                                    end if;
                                    write_enable := '1';
                                when "101" =>
                                    if unsigned(rs1_data) < unsigned(rs2_data) then
                                        result_v := rs1_data;
                                    else
                                        result_v := rs2_data;
                                    end if;
                                    write_enable := '1';
                                when "110" =>
                                    if signed(rs1_data) > signed(rs2_data) then
                                        result_v := rs1_data;
                                    else
                                        result_v := rs2_data;
                                    end if;
                                    write_enable := '1';
                                when "111" =>
                                    if unsigned(rs1_data) > unsigned(rs2_data) then
                                        result_v := rs1_data;
                                    else
                                        result_v := rs2_data;
                                    end if;
                                    write_enable := '1';
                                when others =>
                                    null;
                            end case;

                        when "0000100" =>
                            if funct3 = "100" and instr(24 downto 20) = "00000" then
                                result_v := x"0000" & rs1_data(15 downto 0);
                                write_enable := '1';
                            end if;

                        when "0110000" =>
                            shift_amount := to_integer(unsigned(rs2_data(4 downto 0)));
                            if funct3 = "001" then
                                result_v := std_logic_vector(rotate_left(unsigned(rs1_data), shift_amount));
                                write_enable := '1';
                            elsif funct3 = "101" then
                                result_v := std_logic_vector(rotate_right(unsigned(rs1_data), shift_amount));
                                write_enable := '1';
                            end if;

                        when "0000111" =>
                            if funct3 = "101" then
                                if rs2_data /= x"00000000" then
                                    result_v := rs1_data;
                                end if;
                                write_enable := '1';
                            elsif funct3 = "111" then
                                if rs2_data = x"00000000" then
                                    result_v := rs1_data;
                                end if;
                                write_enable := '1';
                            end if;

                        when "0100100" =>
                            if funct3 = "001" then
                                shift_amount := to_integer(unsigned(rs2_data(4 downto 0)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) and not bit_mask);
                                write_enable := '1';
                            elsif funct3 = "101" then
                                shift_amount := to_integer(unsigned(rs2_data(4 downto 0)));
                                result_v := (others => '0');
                                result_v(0) := rs1_data(shift_amount);
                                write_enable := '1';
                            end if;

                        when "0110100" =>
                            if funct3 = "001" then
                                shift_amount := to_integer(unsigned(rs2_data(4 downto 0)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) xor bit_mask);
                                write_enable := '1';
                            end if;

                        when "0010100" =>
                            if funct3 = "001" then
                                shift_amount := to_integer(unsigned(rs2_data(4 downto 0)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) or bit_mask);
                                write_enable := '1';
                            end if;

                        when others =>
                            null;
                    end case;

                when "0010011" =>
                    case funct3 is
                        when "000" =>
                            result_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            write_enable := '1';

                        when "001" =>
                            if funct7 = "0000000" then
                                result_v := std_logic_vector(shift_left(unsigned(rs1_data), to_integer(unsigned(instr(24 downto 20)))));
                                write_enable := '1';
                            elsif funct7 = "0110000" then
                                case instr(24 downto 20) is
                                    when "00000" =>
                                        count := 32;
                                        found := false;
                                        for i in 0 to 31 loop
                                            if not found and rs1_data(31 - i) = '1' then
                                                count := i;
                                                found := true;
                                            end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count, 32));
                                        write_enable := '1';
                                    when "00001" =>
                                        count := 32;
                                        found := false;
                                        for i in 0 to 31 loop
                                            if not found and rs1_data(i) = '1' then
                                                count := i;
                                                found := true;
                                            end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count, 32));
                                        write_enable := '1';
                                    when "00010" =>
                                        count := 0;
                                        for i in 0 to 31 loop
                                            if rs1_data(i) = '1' then
                                                count := count + 1;
                                            end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count, 32));
                                        write_enable := '1';
                                    when "00100" =>
                                        result_v := std_logic_vector(resize(signed(rs1_data(7 downto 0)), 32));
                                        write_enable := '1';
                                    when "00101" =>
                                        result_v := std_logic_vector(resize(signed(rs1_data(15 downto 0)), 32));
                                        write_enable := '1';
                                    when others =>
                                        null;
                                end case;
                            elsif funct7 = "0100100" then
                                shift_amount := to_integer(unsigned(instr(24 downto 20)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) and not bit_mask);
                                write_enable := '1';
                            elsif funct7 = "0110100" then
                                shift_amount := to_integer(unsigned(instr(24 downto 20)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) xor bit_mask);
                                write_enable := '1';
                            elsif funct7 = "0010100" then
                                shift_amount := to_integer(unsigned(instr(24 downto 20)));
                                bit_mask := shift_left(to_unsigned(1, 32), shift_amount);
                                result_v := std_logic_vector(unsigned(rs1_data) or bit_mask);
                                write_enable := '1';
                            end if;

                        when "010" =>
                            if signed(rs1_data) < signed(imm_i) then
                                result_v := x"00000001";
                            end if;
                            write_enable := '1';

                        when "011" =>
                            if unsigned(rs1_data) < unsigned(imm_i) then
                                result_v := x"00000001";
                            end if;
                            write_enable := '1';

                        when "100" =>
                            result_v := rs1_data xor imm_i;
                            write_enable := '1';

                        when "101" =>
                            if funct7 = "0000000" then
                                result_v := std_logic_vector(shift_right(unsigned(rs1_data), to_integer(unsigned(instr(24 downto 20)))));
                                write_enable := '1';
                            elsif funct7 = "0100000" then
                                result_v := std_logic_vector(shift_right(signed(rs1_data), to_integer(unsigned(instr(24 downto 20)))));
                                write_enable := '1';
                            elsif funct7 = "0110000" then
                                result_v := std_logic_vector(rotate_right(unsigned(rs1_data), to_integer(unsigned(instr(24 downto 20)))));
                                write_enable := '1';
                            elsif funct7 = "0010100" and instr(24 downto 20) = "00111" then
                                for i in 0 to 3 loop
                                    if rs1_data((i * 8) + 7 downto i * 8) /= x"00" then
                                        result_v((i * 8) + 7 downto i * 8) := x"FF";
                                    end if;
                                end loop;
                                write_enable := '1';
                            elsif funct7 = "0110100" and instr(24 downto 20) = "11000" then
                                result_v := rs1_data(7 downto 0) & rs1_data(15 downto 8) &
                                            rs1_data(23 downto 16) & rs1_data(31 downto 24);
                                write_enable := '1';
                            elsif funct7 = "0100100" then
                                result_v := (others => '0');
                                result_v(0) := rs1_data(to_integer(unsigned(instr(24 downto 20))));
                                write_enable := '1';
                            end if;

                        when "110" =>
                            result_v := rs1_data or imm_i;
                            write_enable := '1';

                        when "111" =>
                            result_v := rs1_data and imm_i;
                            write_enable := '1';

                        when others =>
                            null;
                    end case;

                when "0000011" =>
                    case funct3 is
                        when "000" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            result_v := address_v;
                            width_value := "00";
                            load_enable := '1';
                            write_enable := '1';
                        when "001" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            result_v := address_v;
                            width_value := "01";
                            load_enable := '1';
                            write_enable := '1';
                        when "010" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            result_v := address_v;
                            width_value := "10";
                            load_enable := '1';
                            write_enable := '1';
                        when "100" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            result_v := address_v;
                            width_value := "00";
                            load_enable := '1';
                            write_enable := '1';
                        when "101" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            result_v := address_v;
                            width_value := "01";
                            load_enable := '1';
                            write_enable := '1';
                        when others =>
                            null;
                    end case;

                when "0100011" =>
                    case funct3 is
                        when "000" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                            result_v := address_v;
                            width_value := "00";
                            store_enable := '1';
                        when "001" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                            result_v := address_v;
                            width_value := "01";
                            store_enable := '1';
                        when "010" =>
                            address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                            result_v := address_v;
                            width_value := "10";
                            store_enable := '1';
                        when others =>
                            null;
                    end case;

                when "1100011" =>
                    case funct3 is
                        when "000" => branch_taken := rs1_data = rs2_data;
                        when "001" => branch_taken := rs1_data /= rs2_data;
                        when "100" => branch_taken := signed(rs1_data) < signed(rs2_data);
                        when "101" => branch_taken := signed(rs1_data) >= signed(rs2_data);
                        when "110" => branch_taken := unsigned(rs1_data) < unsigned(rs2_data);
                        when "111" => branch_taken := unsigned(rs1_data) >= unsigned(rs2_data);
                        when others => null;
                    end case;
                    if branch_taken then
                        redirect_v := '1';
                        target_v := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                    end if;

                when "1101111" =>
                    result_v := pc_plus_four;
                    write_enable := '1';
                    redirect_v := '1';
                    target_v := std_logic_vector(unsigned(pc) + unsigned(imm_j));

                when "1100111" =>
                    if funct3 = "000" then
                        result_v := pc_plus_four;
                        write_enable := '1';
                        redirect_v := '1';
                        target_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        target_v(0) := '0';
                    end if;

                when "0110111" =>
                    result_v := imm_u;
                    write_enable := '1';

                when "0010111" =>
                    result_v := std_logic_vector(unsigned(pc) + unsigned(imm_u));
                    write_enable := '1';

                when others =>
                    null;
            end case;
        end if;

        rd_addr <= instr(11 downto 7);
        result <= result_v;
        reg_write <= write_enable;
        is_load <= load_enable;
        mem_write <= store_enable;
        mem_width <= width_value;
        mem_addr <= address_v;
        if store_enable = '1' then
            store_data <= rs2_data;
        else
            store_data <= (others => '0');
        end if;
        div_request <= div_enable;
        div_signed <= div_signed_v;
        div_remainder <= div_rem_v;
        if div_enable = '1' then
            div_dividend <= rs1_data;
            div_divisor <= rs2_data;
        else
            div_dividend <= (others => '0');
            div_divisor <= (others => '0');
        end if;
        redirect <= redirect_v;
        redirect_target <= target_v;
    end process;
end architecture rtl;
