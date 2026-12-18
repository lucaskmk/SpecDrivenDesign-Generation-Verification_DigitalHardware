library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity compressed_decoder is
    port(
        instr_in      : in  std_logic_vector(31 downto 0);
        instr_out     : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal       : out std_logic
    );
end entity compressed_decoder;

architecture rtl of compressed_decoder is

    function encode_i(
        imm : std_logic_vector(11 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0);
        op  : std_logic_vector(6 downto 0)
    ) return std_logic_vector is
    begin
        return imm & rs1 & f3 & rd & op;
    end function;

    function encode_r(
        f7  : std_logic_vector(6 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0);
        rd  : std_logic_vector(4 downto 0)
    ) return std_logic_vector is
    begin
        return f7 & rs2 & rs1 & f3 & rd & "0110011";
    end function;

    function encode_s(
        imm : std_logic_vector(11 downto 0);
        rs2 : std_logic_vector(4 downto 0);
        rs1 : std_logic_vector(4 downto 0)
    ) return std_logic_vector is
    begin
        return imm(11 downto 5) & rs2 & rs1 & "010" &
               imm(4 downto 0) & "0100011";
    end function;

    function encode_b(
        imm : std_logic_vector(12 downto 0);
        rs1 : std_logic_vector(4 downto 0);
        f3  : std_logic_vector(2 downto 0)
    ) return std_logic_vector is
    begin
        return imm(12) & imm(10 downto 5) & "00000" & rs1 & f3 &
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
        constant nop : std_logic_vector(31 downto 0) := x"00000013";
        constant x0  : std_logic_vector(4 downto 0) := "00000";
        constant x1  : std_logic_vector(4 downto 0) := "00001";
        constant x2  : std_logic_vector(4 downto 0) := "00010";

        variable ci       : std_logic_vector(15 downto 0);
        variable rd       : std_logic_vector(4 downto 0);
        variable rs2      : std_logic_vector(4 downto 0);
        variable rdp      : std_logic_vector(4 downto 0);
        variable rs1p     : std_logic_vector(4 downto 0);
        variable rs2p     : std_logic_vector(4 downto 0);
        variable ci_imm   : std_logic_vector(5 downto 0);
        variable imm_i    : std_logic_vector(11 downto 0);
        variable imm_j12  : std_logic_vector(11 downto 0);
        variable imm_j    : std_logic_vector(20 downto 0);
        variable imm_b9   : std_logic_vector(8 downto 0);
        variable imm_b    : std_logic_vector(12 downto 0);
        variable imm_sp10 : std_logic_vector(9 downto 0);
        variable imm_u20  : std_logic_vector(19 downto 0);
        variable expanded : std_logic_vector(31 downto 0);
        variable bad      : std_logic;
    begin
        ci := instr_in(15 downto 0);
        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        rs2p := "01" & ci(4 downto 2);
        ci_imm := ci(12) & ci(6 downto 2);

        imm_i := (others => '0');
        imm_j12 := (others => '0');
        imm_j := (others => '0');
        imm_b9 := (others => '0');
        imm_b := (others => '0');
        imm_sp10 := (others => '0');
        imm_u20 := (others => '0');
        expanded := nop;
        bad := '0';

        if ci(1 downto 0) = "11" then
            instr_out <= instr_in;
            is_compressed <= '0';
            illegal <= '0';
        else
            case ci(1 downto 0) is
                when "00" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.ADDI4SPN
                            imm_i(9 downto 6) := ci(10 downto 7);
                            imm_i(5 downto 4) := ci(12 downto 11);
                            imm_i(3) := ci(5);
                            imm_i(2) := ci(6);
                            if imm_i = x"000" then
                                bad := '1';
                            else
                                expanded := encode_i(imm_i, x2, "000", rdp, "0010011");
                            end if;

                        when "010" =>
                            -- C.LW
                            imm_i(6) := ci(5);
                            imm_i(5 downto 3) := ci(12 downto 10);
                            imm_i(2) := ci(6);
                            expanded := encode_i(imm_i, rs1p, "010", rdp, "0000011");

                        when "110" =>
                            -- C.SW
                            imm_i(6) := ci(5);
                            imm_i(5 downto 3) := ci(12 downto 10);
                            imm_i(2) := ci(6);
                            expanded := encode_s(imm_i, rs2p, rs1p);

                        when others =>
                            bad := '1';
                    end case;

                when "01" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.ADDI and its HINT encodings
                            if rd /= x0 and ci_imm /= "000000" then
                                imm_i := std_logic_vector(resize(signed(ci_imm), 12));
                                expanded := encode_i(imm_i, rd, "000", rd, "0010011");
                            end if;

                        when "001" | "101" =>
                            -- C.JAL and C.J
                            imm_j12(11) := ci(12);
                            imm_j12(10) := ci(8);
                            imm_j12(9 downto 8) := ci(10 downto 9);
                            imm_j12(7) := ci(6);
                            imm_j12(6) := ci(7);
                            imm_j12(5) := ci(2);
                            imm_j12(4) := ci(11);
                            imm_j12(3 downto 1) := ci(5 downto 3);
                            imm_j := std_logic_vector(resize(signed(imm_j12), 21));
                            if ci(15 downto 13) = "001" then
                                expanded := encode_j(imm_j, x1);
                            else
                                expanded := encode_j(imm_j, x0);
                            end if;

                        when "010" =>
                            -- C.LI
                            if rd /= x0 then
                                imm_i := std_logic_vector(resize(signed(ci_imm), 12));
                                expanded := encode_i(imm_i, x0, "000", rd, "0010011");
                            end if;

                        when "011" =>
                            if rd = x2 then
                                -- C.ADDI16SP
                                imm_sp10(9) := ci(12);
                                imm_sp10(8 downto 7) := ci(4 downto 3);
                                imm_sp10(6) := ci(5);
                                imm_sp10(5) := ci(2);
                                imm_sp10(4) := ci(6);
                                if imm_sp10 = "0000000000" then
                                    bad := '1';
                                else
                                    imm_i := std_logic_vector(resize(signed(imm_sp10), 12));
                                    expanded := encode_i(imm_i, x2, "000", x2, "0010011");
                                end if;
                            else
                                -- C.LUI
                                if ci_imm = "000000" then
                                    bad := '1';
                                elsif rd /= x0 then
                                    imm_u20 := std_logic_vector(resize(signed(ci_imm), 20));
                                    expanded := imm_u20 & rd & "0110111";
                                end if;
                            end if;

                        when "100" =>
                            case ci(11 downto 10) is
                                when "00" =>
                                    -- C.SRLI
                                    if ci(12) = '1' then
                                        bad := '1';
                                    elsif ci(6 downto 2) /= "00000" then
                                        imm_i(4 downto 0) := ci(6 downto 2);
                                        expanded := encode_i(imm_i, rs1p, "101", rs1p, "0010011");
                                    end if;

                                when "01" =>
                                    -- C.SRAI
                                    if ci(12) = '1' then
                                        bad := '1';
                                    elsif ci(6 downto 2) /= "00000" then
                                        imm_i(11 downto 5) := "0100000";
                                        imm_i(4 downto 0) := ci(6 downto 2);
                                        expanded := encode_i(imm_i, rs1p, "101", rs1p, "0010011");
                                    end if;

                                when "10" =>
                                    -- C.ANDI
                                    imm_i := std_logic_vector(resize(signed(ci_imm), 12));
                                    expanded := encode_i(imm_i, rs1p, "111", rs1p, "0010011");

                                when "11" =>
                                    if ci(12) = '1' then
                                        bad := '1';
                                    else
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                expanded := encode_r("0100000", rs2p, rs1p, "000", rs1p);
                                            when "01" =>
                                                expanded := encode_r("0000000", rs2p, rs1p, "100", rs1p);
                                            when "10" =>
                                                expanded := encode_r("0000000", rs2p, rs1p, "110", rs1p);
                                            when others =>
                                                expanded := encode_r("0000000", rs2p, rs1p, "111", rs1p);
                                        end case;
                                    end if;

                                when others =>
                                    bad := '1';
                            end case;

                        when "110" | "111" =>
                            -- C.BEQZ and C.BNEZ
                            imm_b9(8) := ci(12);
                            imm_b9(7 downto 6) := ci(6 downto 5);
                            imm_b9(5) := ci(2);
                            imm_b9(4 downto 3) := ci(11 downto 10);
                            imm_b9(2 downto 1) := ci(4 downto 3);
                            imm_b := std_logic_vector(resize(signed(imm_b9), 13));
                            if ci(15 downto 13) = "110" then
                                expanded := encode_b(imm_b, rs1p, "000");
                            else
                                expanded := encode_b(imm_b, rs1p, "001");
                            end if;

                        when others =>
                            bad := '1';
                    end case;

                when "10" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.SLLI
                            if ci(12) = '1' then
                                bad := '1';
                            elsif rd /= x0 and ci(6 downto 2) /= "00000" then
                                imm_i(4 downto 0) := ci(6 downto 2);
                                expanded := encode_i(imm_i, rd, "001", rd, "0010011");
                            end if;

                        when "010" =>
                            -- C.LWSP
                            if rd = x0 then
                                bad := '1';
                            else
                                imm_i(7 downto 6) := ci(3 downto 2);
                                imm_i(5) := ci(12);
                                imm_i(4 downto 2) := ci(6 downto 4);
                                expanded := encode_i(imm_i, x2, "010", rd, "0000011");
                            end if;

                        when "100" =>
                            if ci(12) = '0' then
                                if rs2 = x0 then
                                    if rd = x0 then
                                        bad := '1';
                                    else
                                        -- C.JR
                                        expanded := encode_i(imm_i, rd, "000", x0, "1100111");
                                    end if;
                                elsif rd /= x0 then
                                    -- C.MV
                                    expanded := encode_r("0000000", rs2, x0, "000", rd);
                                end if;
                            else
                                if rs2 = x0 then
                                    if rd = x0 then
                                        -- C.EBREAK
                                        expanded := x"00100073";
                                    else
                                        -- C.JALR
                                        expanded := encode_i(imm_i, rd, "000", x1, "1100111");
                                    end if;
                                elsif rd /= x0 then
                                    -- C.ADD
                                    expanded := encode_r("0000000", rs2, rd, "000", rd);
                                end if;
                            end if;

                        when "110" =>
                            -- C.SWSP
                            imm_i(7 downto 6) := ci(8 downto 7);
                            imm_i(5 downto 2) := ci(12 downto 9);
                            expanded := encode_s(imm_i, rs2, x2);

                        when others =>
                            bad := '1';
                    end case;

                when others =>
                    bad := '1';
            end case;

            is_compressed <= '1';
            illegal <= bad;
            if bad = '1' then
                instr_out <= nop;
            else
                instr_out <= expanded;
            end if;
        end if;
    end process;

end architecture rtl;
