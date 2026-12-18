library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu_branch_unit is
    port(
        instr : in std_logic_vector(31 downto 0);
        rs1_data : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        imm_i : in std_logic_vector(31 downto 0);
        alu_result : out std_logic_vector(31 downto 0);
        branch_taken : out std_logic
    );
end alu_branch_unit;

architecture rtl of alu_branch_unit is
    signal generated_imm_i : std_logic_vector(31 downto 0);
    signal unused_imm_s : std_logic_vector(31 downto 0);
    signal unused_imm_b : std_logic_vector(31 downto 0);
    signal unused_imm_u : std_logic_vector(31 downto 0);
    signal unused_imm_j : std_logic_vector(31 downto 0);
begin
    imm_gen : entity work.immediate_generator
        port map(
            instr => instr,
            imm_i => generated_imm_i,
            imm_s => unused_imm_s,
            imm_b => unused_imm_b,
            imm_u => unused_imm_u,
            imm_j => unused_imm_j
        );

    process(all)
        variable result_v : std_logic_vector(31 downto 0);
        variable branch_v : std_logic;
        variable shift_amount_v : natural range 0 to 31;
    begin
        result_v := (others => '0');
        branch_v := '0';
        shift_amount_v := 0;

        case instr(6 downto 0) is
            when "0110011" =>
                case instr(14 downto 12) is
                    when "000" =>
                        if instr(31 downto 25) = "0000000" then
                            result_v := std_logic_vector(
                                unsigned(rs1_data) + unsigned(rs2_data)
                            );
                        elsif instr(31 downto 25) = "0100000" then
                            result_v := std_logic_vector(
                                unsigned(rs1_data) - unsigned(rs2_data)
                            );
                        end if;

                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            shift_amount_v := to_integer(unsigned(rs2_data(4 downto 0)));
                            result_v := std_logic_vector(
                                shift_left(unsigned(rs1_data), shift_amount_v)
                            );
                        end if;

                    when "010" =>
                        if instr(31 downto 25) = "0000000" and
                           signed(rs1_data) < signed(rs2_data) then
                            result_v := x"00000001";
                        end if;

                    when "011" =>
                        if instr(31 downto 25) = "0000000" and
                           unsigned(rs1_data) < unsigned(rs2_data) then
                            result_v := x"00000001";
                        end if;

                    when "100" =>
                        if instr(31 downto 25) = "0000000" then
                            result_v := rs1_data xor rs2_data;
                        end if;

                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            shift_amount_v := to_integer(unsigned(rs2_data(4 downto 0)));
                            result_v := std_logic_vector(
                                shift_right(unsigned(rs1_data), shift_amount_v)
                            );
                        elsif instr(31 downto 25) = "0100000" then
                            shift_amount_v := to_integer(unsigned(rs2_data(4 downto 0)));
                            result_v := std_logic_vector(
                                shift_right(signed(rs1_data), shift_amount_v)
                            );
                        end if;

                    when "110" =>
                        if instr(31 downto 25) = "0000000" then
                            result_v := rs1_data or rs2_data;
                        end if;

                    when "111" =>
                        if instr(31 downto 25) = "0000000" then
                            result_v := rs1_data and rs2_data;
                        end if;

                    when others =>
                        null;
                end case;

            when "0010011" =>
                case instr(14 downto 12) is
                    when "000" =>
                        result_v := std_logic_vector(
                            unsigned(rs1_data) + unsigned(imm_i)
                        );

                    when "001" =>
                        if instr(31 downto 25) = "0000000" then
                            shift_amount_v := to_integer(unsigned(instr(24 downto 20)));
                            result_v := std_logic_vector(
                                shift_left(unsigned(rs1_data), shift_amount_v)
                            );
                        end if;

                    when "010" =>
                        if signed(rs1_data) < signed(imm_i) then
                            result_v := x"00000001";
                        end if;

                    when "011" =>
                        if unsigned(rs1_data) < unsigned(imm_i) then
                            result_v := x"00000001";
                        end if;

                    when "100" =>
                        result_v := rs1_data xor imm_i;

                    when "101" =>
                        if instr(31 downto 25) = "0000000" then
                            shift_amount_v := to_integer(unsigned(instr(24 downto 20)));
                            result_v := std_logic_vector(
                                shift_right(unsigned(rs1_data), shift_amount_v)
                            );
                        elsif instr(31 downto 25) = "0100000" then
                            shift_amount_v := to_integer(unsigned(instr(24 downto 20)));
                            result_v := std_logic_vector(
                                shift_right(signed(rs1_data), shift_amount_v)
                            );
                        end if;

                    when "110" =>
                        result_v := rs1_data or imm_i;

                    when "111" =>
                        result_v := rs1_data and imm_i;

                    when others =>
                        null;
                end case;

            when "1100011" =>
                case instr(14 downto 12) is
                    when "000" =>
                        if rs1_data = rs2_data then
                            branch_v := '1';
                        end if;

                    when "001" =>
                        if rs1_data /= rs2_data then
                            branch_v := '1';
                        end if;

                    when "100" =>
                        if signed(rs1_data) < signed(rs2_data) then
                            branch_v := '1';
                        end if;

                    when "101" =>
                        if signed(rs1_data) >= signed(rs2_data) then
                            branch_v := '1';
                        end if;

                    when "110" =>
                        if unsigned(rs1_data) < unsigned(rs2_data) then
                            branch_v := '1';
                        end if;

                    when "111" =>
                        if unsigned(rs1_data) >= unsigned(rs2_data) then
                            branch_v := '1';
                        end if;

                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        alu_result <= result_v;
        branch_taken <= branch_v;
    end process;
end rtl;
