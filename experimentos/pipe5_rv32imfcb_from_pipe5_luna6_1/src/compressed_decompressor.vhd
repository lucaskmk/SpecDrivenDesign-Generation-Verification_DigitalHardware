library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity compressed_decompressor is
    port(
        instr_data      : in  std_logic_vector(31 downto 0);
        instr_canonical : out std_logic_vector(31 downto 0);
        instr_raw       : out std_logic_vector(31 downto 0);
        is_compressed   : out std_logic;
        illegal         : out std_logic
    );
end entity compressed_decompressor;

architecture rtl of compressed_decompressor is
    function enc_i(
        imm : std_logic_vector(11 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0);
        op  : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm & rs1 & f3 & rd & op;
    end function;

    function enc_r(
        f7  : std_logic_vector(6 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0);
        op  : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return f7 & rs2 & rs1 & f3 & rd & op;
    end function;

    function enc_s(
        imm : std_logic_vector(11 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        op  : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm(11 downto 5) & rs2 & rs1 & f3 & imm(4 downto 0) & op;
    end function;

    function enc_b(
        imm : std_logic_vector(12 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0)
    ) return std_logic_vector is
    begin
        return imm(12) & imm(10 downto 5) & rs2 & rs1 & f3 &
               imm(4 downto 1) & imm(11) & "1100011";
    end function;

    function enc_j(
        imm : std_logic_vector(20 downto 0);
        rd  : std_logic_vector(4 downto 0)
    ) return std_logic_vector is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) &
               imm(19 downto 12) & rd & "1101111";
    end function;
begin
    process(all)
        variable ci        : std_logic_vector(15 downto 0);
        variable canon     : std_logic_vector(31 downto 0);
        variable raw       : std_logic_vector(31 downto 0);
        variable imm12     : std_logic_vector(11 downto 0);
        variable imm13     : std_logic_vector(12 downto 0);
        variable imm21     : std_logic_vector(20 downto 0);
        variable small6    : std_logic_vector(5 downto 0);
        variable small9    : std_logic_vector(8 downto 0);
        variable small10   : std_logic_vector(9 downto 0);
        variable j12       : std_logic_vector(11 downto 0);
        variable lui20     : std_logic_vector(19 downto 0);
        variable rd        : std_logic_vector(4 downto 0);
        variable rs1       : std_logic_vector(4 downto 0);
        variable rs2       : std_logic_vector(4 downto 0);
        variable rd_prime  : std_logic_vector(4 downto 0);
        variable rs1_prime : std_logic_vector(4 downto 0);
        variable rs2_prime : std_logic_vector(4 downto 0);
        variable bad       : std_logic;
    begin
        canon := x"00000013";
        raw := instr_data;
        bad := '0';

        if instr_data(1 downto 0) = "11" then
            canon := instr_data;
            raw := instr_data;
            is_compressed <= '0';
        else
            ci := instr_data(15 downto 0);
            raw := x"0000" & ci;
            is_compressed <= '1';

            rd := ci(11 downto 7);
            rs1 := ci(11 downto 7);
            rs2 := ci(6 downto 2);
            rd_prime := "01" & ci(4 downto 2);
            rs1_prime := "01" & ci(9 downto 7);
            rs2_prime := "01" & ci(4 downto 2);
            imm12 := (others => '0');
            imm13 := (others => '0');
            imm21 := (others => '0');
            small6 := (others => '0');
            small9 := (others => '0');
            small10 := (others => '0');
            j12 := (others => '0');
            lui20 := (others => '0');

            case ci(1 downto 0) is
                when "00" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            imm12(9 downto 6) := ci(10 downto 7);
                            imm12(5 downto 4) := ci(12 downto 11);
                            imm12(3) := ci(5);
                            imm12(2) := ci(6);
                            if imm12(9 downto 2) = "00000000" then
                                bad := '1';
                            else
                                canon := enc_i(imm12, "00010", "000", rd_prime, "0010011");
                            end if;
                        when "010" | "011" =>
                            imm12(6) := ci(5);
                            imm12(5 downto 3) := ci(12 downto 10);
                            imm12(2) := ci(6);
                            if ci(15 downto 13) = "010" then
                                canon := enc_i(imm12, rs1_prime, "010", rd_prime, "0000011");
                            else
                                canon := enc_i(imm12, rs1_prime, "010", rd_prime, "0000111");
                            end if;
                        when "110" | "111" =>
                            imm12(6) := ci(5);
                            imm12(5 downto 3) := ci(12 downto 10);
                            imm12(2) := ci(6);
                            if ci(15 downto 13) = "110" then
                                canon := enc_s(imm12, rs2_prime, rs1_prime, "010", "0100011");
                            else
                                canon := enc_s(imm12, rs2_prime, rs1_prime, "010", "0100111");
                            end if;
                        when others =>
                            bad := '1';
                    end case;

                when "01" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            small6 := ci(12) & ci(6 downto 2);
                            imm12 := std_logic_vector(resize(signed(small6), 12));
                            canon := enc_i(imm12, rd, "000", rd, "0010011");
                        when "001" | "101" =>
                            j12(11) := ci(12);
                            j12(10) := ci(8);
                            j12(9 downto 8) := ci(10 downto 9);
                            j12(7) := ci(6);
                            j12(6) := ci(7);
                            j12(5) := ci(2);
                            j12(4) := ci(11);
                            j12(3 downto 1) := ci(5 downto 3);
                            imm21 := std_logic_vector(resize(signed(j12), 21));
                            if ci(15 downto 13) = "001" then
                                canon := enc_j(imm21, "00001");
                            else
                                canon := enc_j(imm21, "00000");
                            end if;
                        when "010" =>
                            small6 := ci(12) & ci(6 downto 2);
                            imm12 := std_logic_vector(resize(signed(small6), 12));
                            canon := enc_i(imm12, "00000", "000", rd, "0010011");
                        when "011" =>
                            if ci(11 downto 7) = "00010" then
                                small10 := (others => '0');
                                small10(9) := ci(12);
                                small10(8 downto 7) := ci(4 downto 3);
                                small10(6) := ci(5);
                                small10(5) := ci(2);
                                small10(4) := ci(6);
                                imm12 := std_logic_vector(resize(signed(small10), 12));
                                if small10 = "0000000000" then
                                    bad := '1';
                                else
                                    canon := enc_i(imm12, "00010", "000", "00010", "0010011");
                                end if;
                            else
                                small6 := ci(12) & ci(6 downto 2);
                                if ci(11 downto 7) /= "00000" and small6 = "000000" then
                                    bad := '1';
                                else
                                    lui20 := std_logic_vector(resize(signed(small6), 20));
                                    canon := lui20 & rd & "0110111";
                                end if;
                            end if;
                        when "100" =>
                            rs1 := "01" & ci(9 downto 7);
                            case ci(11 downto 10) is
                                when "00" =>
                                    if ci(12) = '1' then
                                        bad := '1';
                                    else
                                        imm12 := (others => '0');
                                        imm12(4 downto 0) := ci(6 downto 2);
                                        canon := enc_i(imm12, rs1, "101", rs1, "0010011");
                                    end if;
                                when "01" =>
                                    if ci(12) = '1' then
                                        bad := '1';
                                    else
                                        imm12 := (others => '0');
                                        imm12(11 downto 5) := "0100000";
                                        imm12(4 downto 0) := ci(6 downto 2);
                                        canon := enc_i(imm12, rs1, "101", rs1, "0010011");
                                    end if;
                                when "10" =>
                                    small6 := ci(12) & ci(6 downto 2);
                                    imm12 := std_logic_vector(resize(signed(small6), 12));
                                    canon := enc_i(imm12, rs1, "111", rs1, "0010011");
                                when others =>
                                    if ci(12) = '1' then
                                        bad := '1';
                                    else
                                        rs2 := "01" & ci(4 downto 2);
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                canon := enc_r("0100000", rs2, rs1, "000", rs1, "0110011");
                                            when "01" =>
                                                canon := enc_r("0000000", rs2, rs1, "100", rs1, "0110011");
                                            when "10" =>
                                                canon := enc_r("0000000", rs2, rs1, "110", rs1, "0110011");
                                            when others =>
                                                canon := enc_r("0000000", rs2, rs1, "111", rs1, "0110011");
                                        end case;
                                    end if;
                            end case;
                        when "110" | "111" =>
                            small9(8) := ci(12);
                            small9(7 downto 6) := ci(6 downto 5);
                            small9(5) := ci(2);
                            small9(4 downto 3) := ci(11 downto 10);
                            small9(2 downto 1) := ci(4 downto 3);
                            imm13 := std_logic_vector(resize(signed(small9), 13));
                            rs1 := "01" & ci(9 downto 7);
                            if ci(15 downto 13) = "110" then
                                canon := enc_b(imm13, "00000", rs1, "000");
                            else
                                canon := enc_b(imm13, "00000", rs1, "001");
                            end if;
                        when others =>
                            bad := '1';
                    end case;

                when "10" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            if ci(12) = '1' then
                                bad := '1';
                            else
                                imm12 := (others => '0');
                                imm12(4 downto 0) := ci(6 downto 2);
                                canon := enc_i(imm12, rd, "001", rd, "0010011");
                            end if;
                        when "010" | "011" =>
                            imm12(7 downto 6) := ci(3 downto 2);
                            imm12(5) := ci(12);
                            imm12(4 downto 2) := ci(6 downto 4);
                            if ci(15 downto 13) = "010" then
                                if rd = "00000" then
                                    bad := '1';
                                else
                                    canon := enc_i(imm12, "00010", "010", rd, "0000011");
                                end if;
                            else
                                canon := enc_i(imm12, "00010", "010", rd, "0000111");
                            end if;
                        when "100" =>
                            if ci(12) = '0' then
                                if ci(6 downto 2) = "00000" then
                                    if rd = "00000" then
                                        bad := '1';
                                    else
                                        canon := enc_i("000000000000", rd, "000", "00000", "1100111");
                                    end if;
                                else
                                    canon := enc_r("0000000", rs2, "00000", "000", rd, "0110011");
                                end if;
                            else
                                if rd = "00000" and ci(6 downto 2) = "00000" then
                                    canon := x"00100073";
                                elsif ci(6 downto 2) = "00000" then
                                    canon := enc_i("000000000000", rd, "000", "00001", "1100111");
                                else
                                    canon := enc_r("0000000", rs2, rd, "000", rd, "0110011");
                                end if;
                            end if;
                        when "110" | "111" =>
                            imm12(7 downto 6) := ci(8 downto 7);
                            imm12(5 downto 2) := ci(12 downto 9);
                            if ci(15 downto 13) = "110" then
                                canon := enc_s(imm12, rs2, "00010", "010", "0100011");
                            else
                                canon := enc_s(imm12, rs2, "00010", "010", "0100111");
                            end if;
                        when others =>
                            bad := '1';
                    end case;

                when others =>
                    bad := '1';
            end case;

            if bad = '1' then
                canon := x"00000013";
            end if;
        end if;

        instr_canonical <= canon;
        instr_raw <= raw;
        illegal <= bad;
    end process;
end architecture rtl;
