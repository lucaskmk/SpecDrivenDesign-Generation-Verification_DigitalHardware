library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32_execute is
    port(
        rst : in std_logic;
        pc : in std_logic_vector(31 downto 0);
        instr : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0);
        next_pc : out std_logic_vector(31 downto 0);
        rd_write : out std_logic;
        rd_data : out std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0)
    );
end rv32_execute;

architecture rtl of rv32_execute is
begin
    process(all)
        variable imm_i : std_logic_vector(31 downto 0);
        variable imm_s : std_logic_vector(31 downto 0);
        variable imm_b : std_logic_vector(31 downto 0);
        variable imm_u : std_logic_vector(31 downto 0);
        variable imm_j : std_logic_vector(31 downto 0);
        variable s_bits : std_logic_vector(11 downto 0);
        variable b_bits : std_logic_vector(12 downto 0);
        variable j_bits : std_logic_vector(20 downto 0);
        variable effective_addr : std_logic_vector(31 downto 0);
        variable target : std_logic_vector(31 downto 0);
        variable result : std_logic_vector(31 downto 0);
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
        variable valid_result : boolean;
        variable branch_taken : boolean;
        variable shamt : natural range 0 to 31;
    begin
        s_bits := instr(31 downto 25) & instr(11 downto 7);
        b_bits := instr(31) & instr(7) & instr(30 downto 25) &
                  instr(11 downto 8) & '0';
        j_bits := instr(31) & instr(19 downto 12) & instr(20) &
                  instr(30 downto 21) & '0';

        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(s_bits), 32));
        imm_b := std_logic_vector(resize(signed(b_bits), 32));
        imm_u := instr(31 downto 12) & x"000";
        imm_j := std_logic_vector(resize(signed(j_bits), 32));

        next_pc <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        rd_write <= '0';
        rd_data <= (others => '0');
        data_addr <= (others => '0');
        data_write <= '0';
        data_width <= "10";
        data_write_data <= rs2_data;

        effective_addr := (others => '0');
        target := (others => '0');
        result := (others => '0');
        selected_byte := (others => '0');
        selected_half := (others => '0');
        valid_result := false;
        branch_taken := false;
        shamt := 0;

        if rst = '0' then
            case instr(6 downto 0) is
                when "0110111" =>
                    result := imm_u;
                    valid_result := true;

                when "0010111" =>
                    result := std_logic_vector(unsigned(pc) + unsigned(imm_u));
                    valid_result := true;

                when "1101111" =>
                    result := std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));
                    valid_result := true;

                when "1100111" =>
                    if instr(14 downto 12) = "000" then
                        result := std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
                        target := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        target(0) := '0';
                        next_pc <= target;
                        valid_result := true;
                    end if;

                when "1100011" =>
                    case instr(14 downto 12) is
                        when "000" =>
                            branch_taken := rs1_data = rs2_data;
                        when "001" =>
                            branch_taken := rs1_data /= rs2_data;
                        when "100" =>
                            branch_taken := signed(rs1_data) < signed(rs2_data);
                        when "101" =>
                            branch_taken := signed(rs1_data) >= signed(rs2_data);
                        when "110" =>
                            branch_taken := unsigned(rs1_data) < unsigned(rs2_data);
                        when "111" =>
                            branch_taken := unsigned(rs1_data) >= unsigned(rs2_data);
                        when others =>
                            null;
                    end case;
                    if branch_taken then
                        next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                    end if;

                when "0000011" =>
                    effective_addr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                    case effective_addr(1 downto 0) is
                        when "00" => selected_byte := data_read_data(7 downto 0);
                        when "01" => selected_byte := data_read_data(15 downto 8);
                        when "10" => selected_byte := data_read_data(23 downto 16);
                        when others => selected_byte := data_read_data(31 downto 24);
                    end case;
                    if effective_addr(1) = '0' then
                        selected_half := data_read_data(15 downto 0);
                    else
                        selected_half := data_read_data(31 downto 16);
                    end if;

                    case instr(14 downto 12) is
                        when "000" =>
                            data_addr <= effective_addr;
                            data_width <= "00";
                            result := std_logic_vector(resize(signed(selected_byte), 32));
                            valid_result := true;
                        when "001" =>
                            data_addr <= effective_addr;
                            data_width <= "01";
                            result := std_logic_vector(resize(signed(selected_half), 32));
                            valid_result := true;
                        when "010" =>
                            data_addr <= effective_addr;
                            data_width <= "10";
                            result := data_read_data;
                            valid_result := true;
                        when "100" =>
                            data_addr <= effective_addr;
                            data_width <= "00";
                            result := std_logic_vector(resize(unsigned(selected_byte), 32));
                            valid_result := true;
                        when "101" =>
                            data_addr <= effective_addr;
                            data_width <= "01";
                            result := std_logic_vector(resize(unsigned(selected_half), 32));
                            valid_result := true;
                        when others =>
                            null;
                    end case;

                when "0100011" =>
                    effective_addr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                    case instr(14 downto 12) is
                        when "000" =>
                            data_addr <= effective_addr;
                            data_width <= "00";
                            data_write <= '1';
                        when "001" =>
                            data_addr <= effective_addr;
                            data_width <= "01";
                            data_write <= '1';
                        when "010" =>
                            data_addr <= effective_addr;
                            data_width <= "10";
                            data_write <= '1';
                        when others =>
                            null;
                    end case;

                when "0010011" =>
                    case instr(14 downto 12) is
                        when "000" =>
                            result := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                            valid_result := true;
                        when "010" =>
                            if signed(rs1_data) < signed(imm_i) then
                                result(0) := '1';
                            end if;
                            valid_result := true;
                        when "011" =>
                            if unsigned(rs1_data) < unsigned(imm_i) then
                                result(0) := '1';
                            end if;
                            valid_result := true;
                        when "100" =>
                            result := rs1_data xor imm_i;
                            valid_result := true;
                        when "110" =>
                            result := rs1_data or imm_i;
                            valid_result := true;
                        when "111" =>
                            result := rs1_data and imm_i;
                            valid_result := true;
                        when "001" =>
                            if instr(31 downto 25) = "0000000" then
                                shamt := to_integer(unsigned(instr(24 downto 20)));
                                result := std_logic_vector(shift_left(unsigned(rs1_data), shamt));
                                valid_result := true;
                            end if;
                        when "101" =>
                            shamt := to_integer(unsigned(instr(24 downto 20)));
                            if instr(31 downto 25) = "0000000" then
                                result := std_logic_vector(shift_right(unsigned(rs1_data), shamt));
                                valid_result := true;
                            elsif instr(31 downto 25) = "0100000" then
                                result := std_logic_vector(shift_right(signed(rs1_data), shamt));
                                valid_result := true;
                            end if;
                        when others =>
                            null;
                    end case;

                when "0110011" =>
                    shamt := to_integer(unsigned(rs2_data(4 downto 0)));
                    case instr(14 downto 12) is
                        when "000" =>
                            if instr(31 downto 25) = "0000000" then
                                result := std_logic_vector(unsigned(rs1_data) + unsigned(rs2_data));
                                valid_result := true;
                            elsif instr(31 downto 25) = "0100000" then
                                result := std_logic_vector(unsigned(rs1_data) - unsigned(rs2_data));
                                valid_result := true;
                            end if;
                        when "001" =>
                            if instr(31 downto 25) = "0000000" then
                                result := std_logic_vector(shift_left(unsigned(rs1_data), shamt));
                                valid_result := true;
                            end if;
                        when "010" =>
                            if instr(31 downto 25) = "0000000" then
                                if signed(rs1_data) < signed(rs2_data) then
                                    result(0) := '1';
                                end if;
                                valid_result := true;
                            end if;
                        when "011" =>
                            if instr(31 downto 25) = "0000000" then
                                if unsigned(rs1_data) < unsigned(rs2_data) then
                                    result(0) := '1';
                                end if;
                                valid_result := true;
                            end if;
                        when "100" =>
                            if instr(31 downto 25) = "0000000" then
                                result := rs1_data xor rs2_data;
                                valid_result := true;
                            end if;
                        when "101" =>
                            if instr(31 downto 25) = "0000000" then
                                result := std_logic_vector(shift_right(unsigned(rs1_data), shamt));
                                valid_result := true;
                            elsif instr(31 downto 25) = "0100000" then
                                result := std_logic_vector(shift_right(signed(rs1_data), shamt));
                                valid_result := true;
                            end if;
                        when "110" =>
                            if instr(31 downto 25) = "0000000" then
                                result := rs1_data or rs2_data;
                                valid_result := true;
                            end if;
                        when "111" =>
                            if instr(31 downto 25) = "0000000" then
                                result := rs1_data and rs2_data;
                                valid_result := true;
                            end if;
                        when others =>
                            null;
                    end case;

                when others =>
                    null;
            end case;

            if valid_result then
                rd_data <= result;
                if instr(11 downto 7) /= "00000" then
                    rd_write <= '1';
                end if;
            end if;
        end if;
    end process;
end rtl;
