library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity compressed_decoder is
    port(
        instr_data     : in  std_logic_vector(31 downto 0);
        expanded_instr : out std_logic_vector(31 downto 0);
        is_compressed  : out std_logic;
        illegal        : out std_logic
    );
end entity compressed_decoder;

architecture rtl of compressed_decoder is
    constant nop_instr : std_logic_vector(31 downto 0) := x"00000013";
    constant x0        : std_logic_vector(4 downto 0) := "00000";
    constant x1        : std_logic_vector(4 downto 0) := "00001";
    constant x2        : std_logic_vector(4 downto 0) := "00010";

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

    function encode_r(
        funct7 : std_logic_vector(6 downto 0);
        rs2    : std_logic_vector(4 downto 0);
        rs1    : std_logic_vector(4 downto 0);
        funct3 : std_logic_vector(2 downto 0);
        rd     : std_logic_vector(4 downto 0);
        opcode : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return funct7 & rs2 & rs1 & funct3 & rd & opcode;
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
        funct3 : std_logic_vector(2 downto 0)
    ) return std_logic_vector is
    begin
        return imm(12) & imm(10 downto 5) & rs2 & rs1 & funct3 &
               imm(4 downto 1) & imm(11) & "1100011";
    end function;

    function encode_j(
        imm : std_logic_vector(20 downto 0);
        rd  : std_logic_vector(4 downto 0)
    ) return std_logic_vector is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) &
               imm(19 downto 12) & rd & "1101111";
    end function;
begin
    process(all)
        variable ci       : std_logic_vector(15 downto 0);
        variable rd       : std_logic_vector(4 downto 0);
        variable rs2      : std_logic_vector(4 downto 0);
        variable prime1   : std_logic_vector(4 downto 0);
        variable prime2   : std_logic_vector(4 downto 0);
        variable imm6     : std_logic_vector(5 downto 0);
        variable imm9     : std_logic_vector(8 downto 0);
        variable imm10    : std_logic_vector(9 downto 0);
        variable imm12    : std_logic_vector(11 downto 0);
        variable jump12   : std_logic_vector(11 downto 0);
        variable branch13 : std_logic_vector(12 downto 0);
        variable jump21   : std_logic_vector(20 downto 0);
        variable upper20  : std_logic_vector(19 downto 0);
        variable decoded  : std_logic_vector(31 downto 0);
        variable legal    : boolean;
    begin
        ci       := instr_data(15 downto 0);
        rd       := ci(11 downto 7);
        rs2      := ci(6 downto 2);
        prime1   := "01" & ci(9 downto 7);
        prime2   := "01" & ci(4 downto 2);
        imm6     := ci(12) & ci(6 downto 2);
        imm9     := (others => '0');
        imm10    := (others => '0');
        imm12    := (others => '0');
        jump12   := (others => '0');
        branch13 := (others => '0');
        jump21   := (others => '0');
        upper20  := (others => '0');
        decoded  := nop_instr;
        legal    := false;

        expanded_instr <= nop_instr;
        is_compressed  <= '1';
        illegal        <= '1';

        if ci(1 downto 0) = "11" then
            expanded_instr <= instr_data;
            is_compressed  <= '0';
            illegal        <= '0';
        else
            case ci(1 downto 0) is
                when "00" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            imm12(9 downto 6) := ci(10 downto 7);
                            imm12(5 downto 4) := ci(12 downto 11);
                            imm12(3) := ci(5);
                            imm12(2) := ci(6);
                            if imm12 /= x"000" then
                                decoded := encode_i(
                                    imm12, x2, "000", prime2, "0010011"
                                );
                                legal := true;
                            end if;

                        when "010" | "011" | "110" | "111" =>
                            imm12(6) := ci(5);
                            imm12(5 downto 3) := ci(12 downto 10);
                            imm12(2) := ci(6);
                            case ci(15 downto 13) is
                                when "010" =>
                                    decoded := encode_i(
                                        imm12, prime1, "010", prime2, "0000011"
                                    );
                                when "011" =>
                                    decoded := encode_i(
                                        imm12, prime1, "010", prime2, "0000111"
                                    );
                                when "110" =>
                                    decoded := encode_s(
                                        imm12, prime2, prime1, "010", "0100011"
                                    );
                                when others =>
                                    decoded := encode_s(
                                        imm12, prime2, prime1, "010", "0100111"
                                    );
                            end case;
                            legal := true;

                        when others =>
                            null;
                    end case;

                when "01" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            legal := true;
                            if rd /= x0 and imm6 /= "000000" then
                                imm12 := std_logic_vector(resize(signed(imm6), 12));
                                decoded := encode_i(
                                    imm12, rd, "000", rd, "0010011"
                                );
                            end if;

                        when "001" | "101" =>
                            jump12(11) := ci(12);
                            jump12(10) := ci(8);
                            jump12(9 downto 8) := ci(10 downto 9);
                            jump12(7) := ci(6);
                            jump12(6) := ci(7);
                            jump12(5) := ci(2);
                            jump12(4) := ci(11);
                            jump12(3 downto 1) := ci(5 downto 3);
                            jump21 := std_logic_vector(resize(signed(jump12), 21));
                            if ci(15 downto 13) = "001" then
                                decoded := encode_j(jump21, x1);
                            else
                                decoded := encode_j(jump21, x0);
                            end if;
                            legal := true;

                        when "010" =>
                            legal := true;
                            if rd /= x0 then
                                imm12 := std_logic_vector(resize(signed(imm6), 12));
                                decoded := encode_i(
                                    imm12, x0, "000", rd, "0010011"
                                );
                            end if;

                        when "011" =>
                            if rd = x2 then
                                imm10(9) := ci(12);
                                imm10(8 downto 7) := ci(4 downto 3);
                                imm10(6) := ci(5);
                                imm10(5) := ci(2);
                                imm10(4) := ci(6);
                                if imm10 /= "0000000000" then
                                    imm12 := std_logic_vector(
                                        resize(signed(imm10), 12)
                                    );
                                    decoded := encode_i(
                                        imm12, x2, "000", x2, "0010011"
                                    );
                                    legal := true;
                                end if;
                            elsif imm6 /= "000000" then
                                legal := true;
                                if rd /= x0 then
                                    upper20 := std_logic_vector(
                                        resize(signed(imm6), 20)
                                    );
                                    decoded := upper20 & rd & "0110111";
                                end if;
                            end if;

                        when "100" =>
                            case ci(11 downto 10) is
                                when "00" | "01" =>
                                    if ci(12) = '0' then
                                        legal := true;
                                        if ci(6 downto 2) /= "00000" then
                                            imm12(4 downto 0) := ci(6 downto 2);
                                            if ci(11 downto 10) = "01" then
                                                imm12(11 downto 5) := "0100000";
                                            end if;
                                            decoded := encode_i(
                                                imm12, prime1, "101",
                                                prime1, "0010011"
                                            );
                                        end if;
                                    end if;

                                when "10" =>
                                    imm12 := std_logic_vector(
                                        resize(signed(imm6), 12)
                                    );
                                    decoded := encode_i(
                                        imm12, prime1, "111", prime1, "0010011"
                                    );
                                    legal := true;

                                when "11" =>
                                    if ci(12) = '0' then
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                decoded := encode_r(
                                                    "0100000", prime2, prime1,
                                                    "000", prime1, "0110011"
                                                );
                                            when "01" =>
                                                decoded := encode_r(
                                                    "0000000", prime2, prime1,
                                                    "100", prime1, "0110011"
                                                );
                                            when "10" =>
                                                decoded := encode_r(
                                                    "0000000", prime2, prime1,
                                                    "110", prime1, "0110011"
                                                );
                                            when others =>
                                                decoded := encode_r(
                                                    "0000000", prime2, prime1,
                                                    "111", prime1, "0110011"
                                                );
                                        end case;
                                        legal := true;
                                    end if;

                                when others =>
                                    null;
                            end case;

                        when "110" | "111" =>
                            imm9(8) := ci(12);
                            imm9(7 downto 6) := ci(6 downto 5);
                            imm9(5) := ci(2);
                            imm9(4 downto 3) := ci(11 downto 10);
                            imm9(2 downto 1) := ci(4 downto 3);
                            branch13 := std_logic_vector(resize(signed(imm9), 13));
                            if ci(15 downto 13) = "110" then
                                decoded := encode_b(branch13, x0, prime1, "000");
                            else
                                decoded := encode_b(branch13, x0, prime1, "001");
                            end if;
                            legal := true;

                        when others =>
                            null;
                    end case;

                when "10" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            if ci(12) = '0' then
                                legal := true;
                                if rd /= x0 and ci(6 downto 2) /= "00000" then
                                    imm12(4 downto 0) := ci(6 downto 2);
                                    decoded := encode_i(
                                        imm12, rd, "001", rd, "0010011"
                                    );
                                end if;
                            end if;

                        when "010" | "011" =>
                            imm12(7 downto 6) := ci(3 downto 2);
                            imm12(5) := ci(12);
                            imm12(4 downto 2) := ci(6 downto 4);
                            if ci(15 downto 13) = "011" then
                                decoded := encode_i(
                                    imm12, x2, "010", rd, "0000111"
                                );
                                legal := true;
                            elsif rd /= x0 then
                                decoded := encode_i(
                                    imm12, x2, "010", rd, "0000011"
                                );
                                legal := true;
                            end if;

                        when "100" =>
                            if rs2 = x0 then
                                if ci(12) = '0' then
                                    if rd /= x0 then
                                        decoded := encode_i(
                                            imm12, rd, "000", x0, "1100111"
                                        );
                                        legal := true;
                                    end if;
                                elsif rd = x0 then
                                    decoded := x"00100073";
                                    legal := true;
                                else
                                    decoded := encode_i(
                                        imm12, rd, "000", x1, "1100111"
                                    );
                                    legal := true;
                                end if;
                            else
                                legal := true;
                                if rd /= x0 then
                                    if ci(12) = '0' then
                                        decoded := encode_r(
                                            "0000000", rs2, x0, "000",
                                            rd, "0110011"
                                        );
                                    else
                                        decoded := encode_r(
                                            "0000000", rs2, rd, "000",
                                            rd, "0110011"
                                        );
                                    end if;
                                end if;
                            end if;

                        when "110" | "111" =>
                            imm12(7 downto 6) := ci(8 downto 7);
                            imm12(5 downto 2) := ci(12 downto 9);
                            if ci(15 downto 13) = "110" then
                                decoded := encode_s(
                                    imm12, rs2, x2, "010", "0100011"
                                );
                            else
                                decoded := encode_s(
                                    imm12, rs2, x2, "010", "0100111"
                                );
                            end if;
                            legal := true;

                        when others =>
                            null;
                    end case;

                when others =>
                    null;
            end case;

            if legal then
                expanded_instr <= decoded;
                illegal <= '0';
            end if;
        end if;
    end process;
end architecture rtl;
