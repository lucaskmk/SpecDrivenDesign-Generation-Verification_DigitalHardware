library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity execute_unit is
    port(
        instr           : in  std_logic_vector(31 downto 0);
        pc              : in  std_logic_vector(31 downto 0);
        compressed      : in  std_logic;
        valid           : in  std_logic;
        rs1_data        : in  std_logic_vector(31 downto 0);
        rs2_data        : in  std_logic_vector(31 downto 0);
        div_result      : in  std_logic_vector(31 downto 0);
        rd_addr         : out std_logic_vector(4 downto 0);
        result          : out std_logic_vector(31 downto 0);
        reg_write       : out std_logic;
        is_load         : out std_logic;
        mem_write       : out std_logic;
        mem_width       : out std_logic_vector(1 downto 0);
        mem_addr        : out std_logic_vector(31 downto 0);
        store_data      : out std_logic_vector(31 downto 0);
        div_request     : out std_logic;
        div_signed      : out std_logic;
        div_remainder   : out std_logic;
        div_dividend    : out std_logic_vector(31 downto 0);
        div_divisor     : out std_logic_vector(31 downto 0);
        redirect        : out std_logic;
        redirect_target : out std_logic_vector(31 downto 0);
        illegal         : out std_logic;
        misaligned      : out std_logic;
        fault_addr      : out std_logic_vector(31 downto 0)
    );
end entity execute_unit;

architecture rtl of execute_unit is
begin
    process(all)
        variable opcode_v     : std_logic_vector(6 downto 0);
        variable funct3_v     : std_logic_vector(2 downto 0);
        variable funct7_v     : std_logic_vector(6 downto 0);
        variable rd_v         : std_logic_vector(4 downto 0);
        variable rs2_v        : std_logic_vector(4 downto 0);
        variable imm_i_v      : std_logic_vector(31 downto 0);
        variable imm_s_v      : std_logic_vector(31 downto 0);
        variable imm_b_v      : std_logic_vector(31 downto 0);
        variable imm_j_v      : std_logic_vector(31 downto 0);
        variable imm_u_v      : std_logic_vector(31 downto 0);
        variable seq_v        : std_logic_vector(31 downto 0);
        variable addr_v       : std_logic_vector(31 downto 0);
        variable result_v     : std_logic_vector(31 downto 0);
        variable target_v     : std_logic_vector(31 downto 0);
        variable mask_v       : std_logic_vector(31 downto 0);
        variable count_v      : integer range 0 to 32;
        variable index_v      : integer range 0 to 31;
        variable shamt_v      : natural range 0 to 31;
        variable p_ss_v       : signed(63 downto 0);
        variable p_su_v       : signed(65 downto 0);
        variable p_uu_v       : unsigned(63 downto 0);
        variable reg_write_v  : std_logic;
        variable is_load_v    : std_logic;
        variable mem_write_v  : std_logic;
        variable mem_width_v  : std_logic_vector(1 downto 0);
        variable mem_addr_v   : std_logic_vector(31 downto 0);
        variable store_data_v : std_logic_vector(31 downto 0);
        variable div_req_v    : std_logic;
        variable div_signed_v : std_logic;
        variable div_rem_v    : std_logic;
        variable div_a_v      : std_logic_vector(31 downto 0);
        variable div_b_v      : std_logic_vector(31 downto 0);
        variable redirect_v   : std_logic;
        variable illegal_v    : std_logic;
        variable misalign_v   : std_logic;
        variable fault_v      : std_logic_vector(31 downto 0);
        variable decoded_v    : boolean;
        variable owned_v      : boolean;
        variable hint_v       : boolean;
        variable branch_v     : boolean;
    begin
        opcode_v := instr(6 downto 0);
        funct3_v := instr(14 downto 12);
        funct7_v := instr(31 downto 25);
        rd_v := instr(11 downto 7);
        rs2_v := instr(24 downto 20);

        imm_i_v := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s_v := std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));
        imm_b_v := std_logic_vector(resize(signed(
            instr(31) & instr(7) & instr(30 downto 25) &
            instr(11 downto 8) & '0'), 32));
        imm_j_v := std_logic_vector(resize(signed(
            instr(31) & instr(19 downto 12) & instr(20) &
            instr(30 downto 21) & '0'), 32));
        imm_u_v := instr(31 downto 12) & x"000";

        if compressed = '1' then
            seq_v := std_logic_vector(unsigned(pc) + 2);
        else
            seq_v := std_logic_vector(unsigned(pc) + 4);
        end if;

        rd_addr <= rd_v;
        result_v := (others => '0');
        target_v := seq_v;
        reg_write_v := '0';
        is_load_v := '0';
        mem_write_v := '0';
        mem_width_v := "10";
        mem_addr_v := (others => '0');
        store_data_v := (others => '0');
        div_req_v := '0';
        div_signed_v := '0';
        div_rem_v := '0';
        div_a_v := (others => '0');
        div_b_v := (others => '0');
        redirect_v := '0';
        illegal_v := '0';
        misalign_v := '0';
        fault_v := (others => '0');
        decoded_v := false;
        owned_v := false;
        hint_v := false;
        branch_v := false;
        count_v := 0;
        index_v := 0;
        shamt_v := 0;
        mask_v := (others => '0');
        addr_v := (others => '0');
        p_ss_v := (others => '0');
        p_su_v := (others => '0');
        p_uu_v := (others => '0');

        if valid = '1' then
            case opcode_v is
                when "0110011" => -- OP
                    decoded_v := true;
                    case funct7_v is
                        when "0000000" =>
                            case funct3_v is
                                when "000" =>
                                    result_v := std_logic_vector(unsigned(rs1_data) + unsigned(rs2_data));
                                when "001" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data),
                                        to_integer(unsigned(rs2_data(4 downto 0)))));
                                when "010" =>
                                    if signed(rs1_data) < signed(rs2_data) then result_v(0) := '1'; end if;
                                when "011" =>
                                    if unsigned(rs1_data) < unsigned(rs2_data) then result_v(0) := '1'; end if;
                                when "100" => result_v := rs1_data xor rs2_data;
                                when "101" =>
                                    result_v := std_logic_vector(shift_right(unsigned(rs1_data),
                                        to_integer(unsigned(rs2_data(4 downto 0)))));
                                when "110" => result_v := rs1_data or rs2_data;
                                when "111" => result_v := rs1_data and rs2_data;
                                when others => illegal_v := '1';
                            end case;
                            if illegal_v = '0' then
                                reg_write_v := '1';
                                hint_v := (rd_v = "00000");
                            end if;

                        when "0100000" =>
                            case funct3_v is
                                when "000" => result_v := std_logic_vector(unsigned(rs1_data) - unsigned(rs2_data));
                                when "101" =>
                                    result_v := std_logic_vector(shift_right(signed(rs1_data),
                                        to_integer(unsigned(rs2_data(4 downto 0)))));
                                when "100" => result_v := rs1_data xnor rs2_data;
                                when "110" => result_v := rs1_data or not rs2_data;
                                when "111" => result_v := rs1_data and not rs2_data;
                                when others => illegal_v := '1';
                            end case;
                            if illegal_v = '0' then
                                reg_write_v := '1';
                                if funct3_v = "000" or funct3_v = "101" then
                                    hint_v := (rd_v = "00000");
                                end if;
                            end if;

                        when "0000001" =>
                            case funct3_v is
                                when "000" =>
                                    p_uu_v := unsigned(rs1_data) * unsigned(rs2_data);
                                    result_v := std_logic_vector(p_uu_v(31 downto 0));
                                    reg_write_v := '1';
                                when "001" =>
                                    p_ss_v := signed(rs1_data) * signed(rs2_data);
                                    result_v := std_logic_vector(p_ss_v(63 downto 32));
                                    reg_write_v := '1';
                                when "010" =>
                                    p_su_v := signed(rs1_data(31) & rs1_data) * signed('0' & rs2_data);
                                    result_v := std_logic_vector(p_su_v(63 downto 32));
                                    reg_write_v := '1';
                                when "011" =>
                                    p_uu_v := unsigned(rs1_data) * unsigned(rs2_data);
                                    result_v := std_logic_vector(p_uu_v(63 downto 32));
                                    reg_write_v := '1';
                                when "100" | "101" | "110" | "111" =>
                                    result_v := div_result;
                                    reg_write_v := '1';
                                    div_req_v := '1';
                                    div_a_v := rs1_data;
                                    div_b_v := rs2_data;
                                    if funct3_v = "100" or funct3_v = "110" then
                                        div_signed_v := '1';
                                    end if;
                                    if funct3_v = "110" or funct3_v = "111" then
                                        div_rem_v := '1';
                                    end if;
                                when others => illegal_v := '1';
                            end case;

                        when "0010000" =>
                            case funct3_v is
                                when "010" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 1) + unsigned(rs2_data));
                                    reg_write_v := '1';
                                when "100" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 2) + unsigned(rs2_data));
                                    reg_write_v := '1';
                                when "110" =>
                                    result_v := std_logic_vector(shift_left(unsigned(rs1_data), 3) + unsigned(rs2_data));
                                    reg_write_v := '1';
                                when others => illegal_v := '1';
                            end case;

                        when "0000101" =>
                            case funct3_v is
                                when "100" =>
                                    if signed(rs1_data) < signed(rs2_data) then result_v := rs1_data; else result_v := rs2_data; end if;
                                    reg_write_v := '1';
                                when "101" =>
                                    if unsigned(rs1_data) < unsigned(rs2_data) then result_v := rs1_data; else result_v := rs2_data; end if;
                                    reg_write_v := '1';
                                when "110" =>
                                    if signed(rs1_data) > signed(rs2_data) then result_v := rs1_data; else result_v := rs2_data; end if;
                                    reg_write_v := '1';
                                when "111" =>
                                    if unsigned(rs1_data) > unsigned(rs2_data) then result_v := rs1_data; else result_v := rs2_data; end if;
                                    reg_write_v := '1';
                                when others => illegal_v := '1';
                            end case;

                        when "0000100" =>
                            if funct3_v = "100" and rs2_v = "00000" then
                                result_v := x"0000" & rs1_data(15 downto 0);
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0110000" =>
                            if funct3_v = "001" then
                                result_v := std_logic_vector(rotate_left(unsigned(rs1_data),
                                    to_integer(unsigned(rs2_data(4 downto 0)))));
                                reg_write_v := '1';
                            elsif funct3_v = "101" then
                                result_v := std_logic_vector(rotate_right(unsigned(rs1_data),
                                    to_integer(unsigned(rs2_data(4 downto 0)))));
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0000111" =>
                            if funct3_v = "101" then
                                if rs2_data /= x"00000000" then result_v := rs1_data; end if;
                                reg_write_v := '1';
                            elsif funct3_v = "111" then
                                if rs2_data = x"00000000" then result_v := rs1_data; end if;
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0000011" =>
                            index_v := to_integer(unsigned(rs2_data(4 downto 0)));
                            if funct3_v = "001" then
                                mask_v := (others => '0');
                                mask_v(index_v) := '1';
                                result_v := rs1_data and not mask_v;
                                reg_write_v := '1';
                            elsif funct3_v = "101" then
                                result_v(0) := rs1_data(index_v);
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0100100" =>
                            if funct3_v = "001" then
                                index_v := to_integer(unsigned(rs2_data(4 downto 0)));
                                mask_v := (others => '0');
                                mask_v(index_v) := '1';
                                result_v := rs1_data and not mask_v;
                                reg_write_v := '1';
                            elsif funct3_v = "101" then
                                index_v := to_integer(unsigned(rs2_data(4 downto 0)));
                                result_v(0) := rs1_data(index_v);
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0110100" =>
                            if funct3_v = "001" then
                                index_v := to_integer(unsigned(rs2_data(4 downto 0)));
                                mask_v := (others => '0');
                                mask_v(index_v) := '1';
                                result_v := rs1_data xor mask_v;
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "0010100" =>
                            if funct3_v = "001" then
                                index_v := to_integer(unsigned(rs2_data(4 downto 0)));
                                mask_v := (others => '0');
                                mask_v(index_v) := '1';
                                result_v := rs1_data or mask_v;
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when others => illegal_v := '1';
                    end case;

                    if illegal_v = '0' and rd_v = "00000" and
                       funct7_v /= "0000001" and funct7_v /= "0010000" and
                       funct7_v /= "0000101" and funct7_v /= "0000100" and
                       funct7_v /= "0110000" and funct7_v /= "0000111" and
                       funct7_v /= "0000011" and funct7_v /= "0100100" and
                       funct7_v /= "0110100" and funct7_v /= "0010100" then
                        hint_v := true;
                    end if;

                when "0010011" => -- OP-IMM
                    decoded_v := true;
                    case funct3_v is
                        when "000" =>
                            result_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i_v));
                            reg_write_v := '1';
                            -- C.LI expands to ADDI rd, x0, imm. A zero immediate
                            -- is a HINT only for C.ADDI, whose rs1 equals rd.
                            hint_v := (compressed = '1' and
                                (rd_v = "00000" or
                                 (imm_i_v = x"00000000" and
                                  instr(19 downto 15) = rd_v)));

                        when "010" =>
                            if signed(rs1_data) < signed(imm_i_v) then result_v(0) := '1'; end if;
                            reg_write_v := '1';
                            hint_v := (rd_v = "00000");
                        when "011" =>
                            if unsigned(rs1_data) < unsigned(imm_i_v) then result_v(0) := '1'; end if;
                            reg_write_v := '1';
                            hint_v := (rd_v = "00000");
                        when "100" =>
                            result_v := rs1_data xor imm_i_v;
                            reg_write_v := '1';
                            hint_v := (rd_v = "00000");
                        when "110" =>
                            result_v := rs1_data or imm_i_v;
                            reg_write_v := '1';
                            hint_v := (rd_v = "00000");
                        when "111" =>
                            result_v := rs1_data and imm_i_v;
                            reg_write_v := '1';
                            hint_v := (rd_v = "00000");

                        when "001" =>
                            if funct7_v = "0000000" then
                                shamt_v := to_integer(unsigned(instr(24 downto 20)));
                                result_v := std_logic_vector(shift_left(unsigned(rs1_data), shamt_v));
                                reg_write_v := '1';
                                hint_v := (rd_v = "00000") or
                                    (compressed = '1' and shamt_v = 0);
                            elsif funct7_v = "0110000" then
                                case instr(24 downto 20) is
                                    when "00000" =>
                                        count_v := 32;
                                        for i in 0 to 31 loop
                                            if rs1_data(31 - i) = '1' then count_v := i; exit; end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count_v, 32));
                                        reg_write_v := '1';
                                    when "00001" =>
                                        count_v := 32;
                                        for i in 0 to 31 loop
                                            if rs1_data(i) = '1' then count_v := i; exit; end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count_v, 32));
                                        reg_write_v := '1';
                                    when "00010" =>
                                        count_v := 0;
                                        for i in 0 to 31 loop
                                            if rs1_data(i) = '1' then count_v := count_v + 1; end if;
                                        end loop;
                                        result_v := std_logic_vector(to_unsigned(count_v, 32));
                                        reg_write_v := '1';
                                    when "00100" =>
                                        result_v := std_logic_vector(resize(signed(rs1_data(7 downto 0)), 32));
                                        reg_write_v := '1';
                                    when "00101" =>
                                        result_v := std_logic_vector(resize(signed(rs1_data(15 downto 0)), 32));
                                        reg_write_v := '1';
                                    when others => illegal_v := '1';
                                end case;
                            elsif funct7_v = "0100100" or funct7_v = "0110100" or
                                  funct7_v = "0010100" then
                                index_v := to_integer(unsigned(instr(24 downto 20)));
                                mask_v := (others => '0');
                                mask_v(index_v) := '1';
                                if funct7_v = "0100100" then
                                    result_v := rs1_data and not mask_v;
                                elsif funct7_v = "0110100" then
                                    result_v := rs1_data xor mask_v;
                                else
                                    result_v := rs1_data or mask_v;
                                end if;
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;

                        when "101" =>
                            shamt_v := to_integer(unsigned(instr(24 downto 20)));
                            if funct7_v = "0000000" then
                                result_v := std_logic_vector(shift_right(unsigned(rs1_data), shamt_v));
                                reg_write_v := '1';
                                hint_v := (rd_v = "00000") or
                                    (compressed = '1' and shamt_v = 0);
                            elsif funct7_v = "0100000" then
                                result_v := std_logic_vector(shift_right(signed(rs1_data), shamt_v));
                                reg_write_v := '1';
                                hint_v := (rd_v = "00000") or
                                    (compressed = '1' and shamt_v = 0);
                            elsif funct7_v = "0100100" then
                                index_v := to_integer(unsigned(instr(24 downto 20)));
                                result_v(0) := rs1_data(index_v);
                                reg_write_v := '1';
                            elsif funct7_v = "0110000" then
                                result_v := std_logic_vector(rotate_right(unsigned(rs1_data), shamt_v));
                                reg_write_v := '1';
                                hint_v := (rd_v = "00000");
                            elsif funct7_v = "0010100" and instr(24 downto 20) = "00111" then
                                for i in 0 to 3 loop
                                    if rs1_data(i * 8 + 7 downto i * 8) /= x"00" then
                                        result_v(i * 8 + 7 downto i * 8) := x"FF";
                                    end if;
                                end loop;
                                reg_write_v := '1';
                            elsif funct7_v = "0110100" and instr(24 downto 20) = "11000" then
                                result_v := rs1_data(7 downto 0) & rs1_data(15 downto 8) &
                                            rs1_data(23 downto 16) & rs1_data(31 downto 24);
                                reg_write_v := '1';
                            else
                                illegal_v := '1';
                            end if;
                        when others => illegal_v := '1';
                    end case;

                when "0000011" => -- Loads
                    decoded_v := true;
                    case funct3_v is
                        when "000" | "100" => mem_width_v := "00";
                        when "001" | "101" => mem_width_v := "01";
                        when "010" => mem_width_v := "10";
                        when others => illegal_v := '1';
                    end case;
                    if illegal_v = '0' then
                        addr_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i_v));
                        result_v := addr_v;
                        mem_addr_v := addr_v;
                        is_load_v := '1';
                        reg_write_v := '1';
                        if (funct3_v = "001" or funct3_v = "101") and addr_v(0) = '1' then
                            misalign_v := '1';
                        elsif funct3_v = "010" and addr_v(1 downto 0) /= "00" then
                            misalign_v := '1';
                        end if;
                    end if;

                when "0100011" => -- Stores
                    decoded_v := true;
                    case funct3_v is
                        when "000" => mem_width_v := "00";
                        when "001" => mem_width_v := "01";
                        when "010" => mem_width_v := "10";
                        when others => illegal_v := '1';
                    end case;
                    if illegal_v = '0' then
                        addr_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s_v));
                        result_v := addr_v;
                        mem_addr_v := addr_v;
                        store_data_v := rs2_data;
                        mem_write_v := '1';
                        if funct3_v = "001" and addr_v(0) = '1' then
                            misalign_v := '1';
                        elsif funct3_v = "010" and addr_v(1 downto 0) /= "00" then
                            misalign_v := '1';
                        end if;
                    end if;

                when "1101111" => -- JAL
                    decoded_v := true;
                    result_v := seq_v;
                    reg_write_v := '1';
                    redirect_v := '1';
                    target_v := std_logic_vector(unsigned(pc) + unsigned(imm_j_v));

                when "1100111" => -- JALR
                    decoded_v := true;
                    if funct3_v = "000" then
                        addr_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i_v));
                        addr_v(0) := '0';
                        result_v := seq_v;
                        reg_write_v := '1';
                        redirect_v := '1';
                        target_v := addr_v;
                    else
                        illegal_v := '1';
                    end if;

                when "1100011" => -- Branches
                    decoded_v := true;
                    case funct3_v is
                        when "000" => branch_v := (rs1_data = rs2_data);
                        when "001" => branch_v := (rs1_data /= rs2_data);
                        when "100" => branch_v := (signed(rs1_data) < signed(rs2_data));
                        when "101" => branch_v := (signed(rs1_data) >= signed(rs2_data));
                        when "110" => branch_v := (unsigned(rs1_data) < unsigned(rs2_data));
                        when "111" => branch_v := (unsigned(rs1_data) >= unsigned(rs2_data));
                        when others => illegal_v := '1';
                    end case;
                    if illegal_v = '0' and branch_v then
                        redirect_v := '1';
                        target_v := std_logic_vector(unsigned(pc) + unsigned(imm_b_v));
                    end if;

                when "0110111" => -- LUI
                    decoded_v := true;
                    result_v := imm_u_v;
                    reg_write_v := '1';
                    hint_v := (rd_v = "00000");

                when "0010111" => -- AUIPC
                    decoded_v := true;
                    result_v := std_logic_vector(unsigned(pc) + unsigned(imm_u_v));
                    reg_write_v := '1';
                    hint_v := (rd_v = "00000");

                when "0001111" => -- FENCE
                    decoded_v := true;
                    if funct3_v /= "000" then illegal_v := '1'; end if;

                when "0000111" | "0100111" |
                     "1000011" | "1000111" | "1001011" | "1001111" |
                     "1010011" | "1110011" =>
                    owned_v := true;

                when others =>
                    illegal_v := '1';
            end case;

            if not decoded_v and not owned_v then
                illegal_v := '1';
            end if;

            if illegal_v = '1' then
                fault_v := instr;
                reg_write_v := '0';
                is_load_v := '0';
                mem_write_v := '0';
                mem_addr_v := (others => '0');
                store_data_v := (others => '0');
                div_req_v := '0';
                div_signed_v := '0';
                div_rem_v := '0';
                div_a_v := (others => '0');
                div_b_v := (others => '0');
                redirect_v := '0';
                result_v := (others => '0');
                target_v := seq_v;
            elsif misalign_v = '1' then
                fault_v := addr_v;
                reg_write_v := '0';
                is_load_v := '0';
                mem_write_v := '0';
                mem_addr_v := (others => '0');
                store_data_v := (others => '0');
                div_req_v := '0';
                div_signed_v := '0';
                div_rem_v := '0';
                div_a_v := (others => '0');
                div_b_v := (others => '0');
                redirect_v := '0';
                result_v := (others => '0');
                target_v := seq_v;
            elsif hint_v then
                result_v := (others => '0');
                reg_write_v := '0';
                is_load_v := '0';
                mem_write_v := '0';
                mem_addr_v := (others => '0');
                store_data_v := (others => '0');
                div_req_v := '0';
                div_signed_v := '0';
                div_rem_v := '0';
                div_a_v := (others => '0');
                div_b_v := (others => '0');
                redirect_v := '0';
                target_v := seq_v;
            end if;
        end if;

        result <= result_v;
        reg_write <= reg_write_v;
        is_load <= is_load_v;
        mem_write <= mem_write_v;
        mem_width <= mem_width_v;
        mem_addr <= mem_addr_v;
        store_data <= store_data_v;
        div_request <= div_req_v;
        div_signed <= div_signed_v;
        div_remainder <= div_rem_v;
        div_dividend <= div_a_v;
        div_divisor <= div_b_v;
        redirect <= redirect_v;
        redirect_target <= target_v;
        illegal <= illegal_v;
        misaligned <= misalign_v;
        fault_addr <= fault_v;
    end process;
end architecture rtl;
