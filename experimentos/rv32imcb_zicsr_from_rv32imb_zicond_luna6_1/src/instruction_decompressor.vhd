library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity instruction_decompressor is
    port(
        instr_data    : in  std_logic_vector(31 downto 0);
        instr         : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal       : out std_logic
    );
end instruction_decompressor;

architecture rtl of instruction_decompressor is
    function encode_i(
        imm    : std_logic_vector(11 downto 0);
        rs1    : std_logic_vector(4 downto 0);
        funct3 : std_logic_vector(2 downto 0);
        rd     : std_logic_vector(4 downto 0);
        opcode : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm & rs1 & funct3 & rd & opcode;
    end function;

    function encode_s(
        imm    : std_logic_vector(11 downto 0);
        rs2    : std_logic_vector(4 downto 0);
        rs1    : std_logic_vector(4 downto 0);
        funct3 : std_logic_vector(2 downto 0);
        opcode : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm(11 downto 5) & rs2 & rs1 & funct3 &
               imm(4 downto 0) & opcode;
    end function;

    function encode_b(
        imm    : std_logic_vector(12 downto 0);
        rs2    : std_logic_vector(4 downto 0);
        rs1    : std_logic_vector(4 downto 0);
        funct3 : std_logic_vector(2 downto 0);
        opcode : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm(12) & imm(10 downto 5) & rs2 & rs1 & funct3 &
               imm(4 downto 1) & imm(11) & opcode;
    end function;

    function encode_j(
        imm    : std_logic_vector(20 downto 0);
        rd     : std_logic_vector(4 downto 0);
        opcode : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) &
               imm(19 downto 12) & rd & opcode;
    end function;
begin
    process(all)
        variable ci          : std_logic_vector(15 downto 0);
        variable result_instr: std_logic_vector(31 downto 0);
        variable result_illegal : std_logic;
        variable rd          : std_logic_vector(4 downto 0);
        variable rs1         : std_logic_vector(4 downto 0);
        variable rs2         : std_logic_vector(4 downto 0);
        variable imm12       : std_logic_vector(11 downto 0);
        variable imm13       : std_logic_vector(12 downto 0);
        variable imm21       : std_logic_vector(20 downto 0);
        variable offset10    : std_logic_vector(9 downto 0);
        variable offset8     : std_logic_vector(7 downto 0);
        variable offset7     : std_logic_vector(6 downto 0);
        variable imm6        : std_logic_vector(5 downto 0);
        variable prime_reg   : std_logic_vector(4 downto 0);
    begin
        result_instr   := x"00000013";
        result_illegal := '0';

        if instr_data(1 downto 0) = "11" then
            is_compressed <= '0';
            result_instr := instr_data;
        else
            is_compressed <= '1';
            ci := instr_data(15 downto 0);

            case ci(1 downto 0) is
                when "00" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            offset10 := (others => '0');
                            offset10(9 downto 6) := ci(10 downto 7);
                            offset10(5 downto 4) := ci(12 downto 11);
                            offset10(3) := ci(5);
                            offset10(2) := ci(6);

                            if offset10 = "0000000000" then
                                result_illegal := '1';
                            else
                                imm12 := "00" & offset10;
                                rd := std_logic_vector(
                                    to_unsigned(8 + to_integer(unsigned(ci(4 downto 2))), 5));
                                result_instr := encode_i(
                                    imm12, "00010", "000", rd, "0010011");
                            end if;

                        when "010" =>
                            offset7 := (others => '0');
                            offset7(6) := ci(5);
                            offset7(5 downto 3) := ci(12 downto 10);
                            offset7(2) := ci(6);
                            imm12 := "00000" & offset7;
                            rd := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(4 downto 2))), 5));
                            rs1 := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(9 downto 7))), 5));
                            result_instr := encode_i(
                                imm12, rs1, "010", rd, "0000011");

                        when "110" =>
                            offset7 := (others => '0');
                            offset7(6) := ci(5);
                            offset7(5 downto 3) := ci(12 downto 10);
                            offset7(2) := ci(6);
                            imm12 := "00000" & offset7;
                            rs2 := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(4 downto 2))), 5));
                            rs1 := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(9 downto 7))), 5));
                            result_instr := encode_s(
                                imm12, rs2, rs1, "010", "0100011");

                        when others =>
                            result_illegal := '1';
                    end case;

                when "01" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            rd := ci(11 downto 7);
                            imm6 := ci(12) & ci(6 downto 2);
                            if rd = "00000" or imm6 = "000000" then
                                result_instr := x"00000013";
                            else
                                imm12 := std_logic_vector(resize(signed(imm6), 12));
                                result_instr := encode_i(
                                    imm12, rd, "000", rd, "0010011");
                            end if;

                        when "001" | "101" =>
                            imm21 := (others => '0');
                            imm21(11) := ci(12);
                            imm21(4) := ci(11);
                            imm21(9 downto 8) := ci(10 downto 9);
                            imm21(10) := ci(8);
                            imm21(6) := ci(7);
                            imm21(7) := ci(6);
                            imm21(3 downto 1) := ci(5 downto 3);
                            imm21(5) := ci(2);
                            imm21 := std_logic_vector(
                                resize(signed(imm21(11 downto 0)), 21));

                            if ci(15 downto 13) = "001" then
                                result_instr := encode_j(
                                    imm21, "00001", "1101111");
                            else
                                result_instr := encode_j(
                                    imm21, "00000", "1101111");
                            end if;

                        when "010" =>
                            rd := ci(11 downto 7);
                            imm6 := ci(12) & ci(6 downto 2);
                            if rd = "00000" then
                                result_instr := x"00000013";
                            else
                                imm12 := std_logic_vector(resize(signed(imm6), 12));
                                result_instr := encode_i(
                                    imm12, "00000", "000", rd, "0010011");
                            end if;

                        when "011" =>
                            rd := ci(11 downto 7);
                            if rd = "00010" then
                                offset10 := (others => '0');
                                offset10(9) := ci(12);
                                offset10(8 downto 7) := ci(4 downto 3);
                                offset10(6) := ci(5);
                                offset10(5) := ci(2);
                                offset10(4) := ci(6);

                                if offset10 = "0000000000" then
                                    result_illegal := '1';
                                else
                                    imm12 := std_logic_vector(
                                        resize(signed(offset10), 12));
                                    result_instr := encode_i(
                                        imm12, "00010", "000", "00010", "0010011");
                                end if;
                            elsif rd = "00000" then
                                result_instr := x"00000013";
                            else
                                imm6 := ci(12) & ci(6 downto 2);
                                if imm6 = "000000" then
                                    result_illegal := '1';
                                else
                                    result_instr :=
                                        std_logic_vector(resize(signed(imm6), 20)) &
                                        rd & "0110111";
                                end if;
                            end if;

                        when "100" =>
                            rd := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(9 downto 7))), 5));

                            if ci(11 downto 10) = "00" then
                                if ci(12) = '1' then
                                    result_illegal := '1';
                                elsif ci(6 downto 2) = "00000" then
                                    result_instr := x"00000013";
                                else
                                    imm12 := "0000000" & ci(6 downto 2);
                                    result_instr := encode_i(
                                        imm12, rd, "101", rd, "0010011");
                                end if;

                            elsif ci(11 downto 10) = "01" then
                                if ci(12) = '1' then
                                    result_illegal := '1';
                                elsif ci(6 downto 2) = "00000" then
                                    result_instr := x"00000013";
                                else
                                    imm12 := "0100000" & ci(6 downto 2);
                                    result_instr := encode_i(
                                        imm12, rd, "101", rd, "0010011");
                                end if;

                            elsif ci(11 downto 10) = "10" then
                                imm6 := ci(12) & ci(6 downto 2);
                                imm12 := std_logic_vector(resize(signed(imm6), 12));
                                result_instr := encode_i(
                                    imm12, rd, "111", rd, "0010011");

                            elsif ci(12 downto 10) = "011" then
                                rs2 := std_logic_vector(
                                    to_unsigned(8 + to_integer(unsigned(ci(4 downto 2))), 5));
                                case ci(6 downto 5) is
                                    when "00" =>
                                        result_instr := "0100000" & rs2 & rd &
                                            "000" & rd & "0110011";
                                    when "01" =>
                                        result_instr := "0000000" & rs2 & rd &
                                            "100" & rd & "0110011";
                                    when "10" =>
                                        result_instr := "0000000" & rs2 & rd &
                                            "110" & rd & "0110011";
                                    when others =>
                                        result_instr := "0000000" & rs2 & rd &
                                            "111" & rd & "0110011";
                                end case;
                            else
                                result_illegal := '1';
                            end if;

                        when "110" | "111" =>
                            imm13 := (others => '0');
                            imm13(8) := ci(12);
                            imm13(4 downto 3) := ci(11 downto 10);
                            imm13(7 downto 6) := ci(6 downto 5);
                            imm13(2 downto 1) := ci(4 downto 3);
                            imm13(5) := ci(2);
                            imm13 := std_logic_vector(
                                resize(signed(imm13(8 downto 0)), 13));
                            rs1 := std_logic_vector(
                                to_unsigned(8 + to_integer(unsigned(ci(9 downto 7))), 5));

                            if ci(15 downto 13) = "110" then
                                result_instr := encode_b(
                                    imm13, "00000", rs1, "000", "1100011");
                            else
                                result_instr := encode_b(
                                    imm13, "00000", rs1, "001", "1100011");
                            end if;

                        when others =>
                            result_illegal := '1';
                    end case;

                when "10" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            rd := ci(11 downto 7);
                            if ci(12) = '1' then
                                result_illegal := '1';
                            elsif rd = "00000" or ci(6 downto 2) = "00000" then
                                result_instr := x"00000013";
                            else
                                imm12 := "0000000" & ci(6 downto 2);
                                result_instr := encode_i(
                                    imm12, rd, "001", rd, "0010011");
                            end if;

                        when "010" =>
                            rd := ci(11 downto 7);
                            if rd = "00000" then
                                result_illegal := '1';
                            else
                                offset8 := (others => '0');
                                offset8(7 downto 6) := ci(3 downto 2);
                                offset8(5) := ci(12);
                                offset8(4 downto 2) := ci(6 downto 4);
                                imm12 := "0000" & offset8;
                                result_instr := encode_i(
                                    imm12, "00010", "010", rd, "0000011");
                            end if;

                        when "100" =>
                            rd := ci(11 downto 7);
                            rs2 := ci(6 downto 2);

                            if ci(12) = '0' then
                                if rs2 = "00000" then
                                    if rd = "00000" then
                                        result_illegal := '1';
                                    else
                                        result_instr := encode_i(
                                            "000000000000", rd, "000",
                                            "00000", "1100111");
                                    end if;
                                elsif rd = "00000" then
                                    result_instr := x"00000013";
                                else
                                    result_instr := "0000000" & rs2 & "00000" &
                                        "000" & rd & "0110011";
                                end if;
                            else
                                if rd = "00000" and rs2 = "00000" then
                                    result_instr := x"00100073";
                                elsif rs2 = "00000" then
                                    result_instr := encode_i(
                                        "000000000000", rd, "000",
                                        "00001", "1100111");
                                elsif rd = "00000" then
                                    result_instr := x"00000013";
                                else
                                    result_instr := "0000000" & rs2 & rd &
                                        "000" & rd & "0110011";
                                end if;
                            end if;

                        when "110" =>
                            offset8 := (others => '0');
                            offset8(7 downto 6) := ci(8 downto 7);
                            offset8(5 downto 2) := ci(12 downto 9);
                            imm12 := "0000" & offset8;
                            result_instr := encode_s(
                                imm12, ci(6 downto 2), "00010",
                                "010", "0100011");

                        when others =>
                            result_illegal := '1';
                    end case;

                when others =>
                    result_illegal := '1';
            end case;
        end if;

        instr   <= result_instr;
        illegal <= result_illegal;
    end process;
end architecture rtl;
