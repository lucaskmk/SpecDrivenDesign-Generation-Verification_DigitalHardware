library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- ============================================================================
-- cpu_pkg: RVC (Zca + Zcf, RV32) expander.
-- PART 1 of N of src/cpu.vhd. The entity cpu and its architecture follow.
-- ============================================================================
package cpu_pkg is

    -- Expands a 16-bit compressed instruction into the equivalent 32-bit
    -- RV32IMF encoding. Reserved/illegal encodings return x"00000000", which
    -- decodes as an illegal instruction (mcause = 2).
    -- Note: C.JAL / C.JALR must link pc + 2; the caller uses is_compressed
    -- (instr_data(1 downto 0) /= "11") to select the link value.
    function rvc_expand (ci : std_logic_vector(15 downto 0)) return std_logic_vector;

end package cpu_pkg;

package body cpu_pkg is

    constant X0 : std_logic_vector(4 downto 0) := "00000";
    constant X1 : std_logic_vector(4 downto 0) := "00001";
    constant X2 : std_logic_vector(4 downto 0) := "00010";

    -- I-type: imm[11:0] | rs1 | funct3 | rd | opcode
    function i_type (imm : std_logic_vector(11 downto 0);
                     rs1 : std_logic_vector(4 downto 0);
                     f3  : std_logic_vector(2 downto 0);
                     rd  : std_logic_vector(4 downto 0);
                     opc : std_logic_vector(6 downto 0)) return std_logic_vector is
    begin
        return imm & rs1 & f3 & rd & opc;
    end function i_type;

    -- S-type: imm[11:5] | rs2 | rs1 | funct3 | imm[4:0] | opcode
    function s_type (imm : std_logic_vector(11 downto 0);
                     rs2 : std_logic_vector(4 downto 0);
                     rs1 : std_logic_vector(4 downto 0);
                     f3  : std_logic_vector(2 downto 0);
                     opc : std_logic_vector(6 downto 0)) return std_logic_vector is
    begin
        return imm(11 downto 5) & rs2 & rs1 & f3 & imm(4 downto 0) & opc;
    end function s_type;

    -- R-type: funct7 | rs2 | rs1 | funct3 | rd | opcode
    function r_type (f7  : std_logic_vector(6 downto 0);
                     rs2 : std_logic_vector(4 downto 0);
                     rs1 : std_logic_vector(4 downto 0);
                     f3  : std_logic_vector(2 downto 0);
                     rd  : std_logic_vector(4 downto 0);
                     opc : std_logic_vector(6 downto 0)) return std_logic_vector is
    begin
        return f7 & rs2 & rs1 & f3 & rd & opc;
    end function r_type;

    -- B-type from a 9-bit signed byte offset (bit 0 implicit zero)
    function b_type (off : std_logic_vector(8 downto 0);
                     rs2 : std_logic_vector(4 downto 0);
                     rs1 : std_logic_vector(4 downto 0);
                     f3  : std_logic_vector(2 downto 0)) return std_logic_vector is
        variable imm : std_logic_vector(12 downto 0);
    begin
        imm := std_logic_vector(resize(signed(off), 13));
        return imm(12) & imm(10 downto 5) & rs2 & rs1 & f3 & imm(4 downto 1) &
               imm(11) & "1100011";
    end function b_type;

    -- J-type (JAL) from a 12-bit signed byte offset (bit 0 implicit zero)
    function j_type (off : std_logic_vector(11 downto 0);
                     rd  : std_logic_vector(4 downto 0)) return std_logic_vector is
        variable imm : std_logic_vector(20 downto 0);
    begin
        imm := std_logic_vector(resize(signed(off), 21));
        return imm(20) & imm(10 downto 1) & imm(11) & imm(19 downto 12) &
               rd & "1101111";
    end function j_type;

    function rvc_expand (ci : std_logic_vector(15 downto 0)) return std_logic_vector is
        variable op    : std_logic_vector(1 downto 0);
        variable f3    : std_logic_vector(2 downto 0);
        variable rd    : std_logic_vector(4 downto 0);   -- ci[11:7]
        variable rs2f  : std_logic_vector(4 downto 0);   -- ci[6:2]
        variable rp    : std_logic_vector(4 downto 0);   -- "01" & ci[4:2]
        variable rs1p  : std_logic_vector(4 downto 0);   -- "01" & ci[9:7]
        variable uimm7 : std_logic_vector(6 downto 0);
        variable uimm8 : std_logic_vector(7 downto 0);
        variable imm12 : std_logic_vector(11 downto 0);
        variable imm32 : std_logic_vector(31 downto 0);
        variable off9  : std_logic_vector(8 downto 0);
        variable off12 : std_logic_vector(11 downto 0);
        variable res   : std_logic_vector(31 downto 0);
    begin
        op   := ci(1 downto 0);
        f3   := ci(15 downto 13);
        rd   := ci(11 downto 7);
        rs2f := ci(6 downto 2);
        rp   := "01" & ci(4 downto 2);
        rs1p := "01" & ci(9 downto 7);
        res  := (others => '0');

        case op is

            -- ================================================ Quadrant 0
            when "00" =>
                case f3 is
                    when "000" => -- C.ADDI4SPN
                        if ci(12 downto 5) /= x"00" then
                            imm12 := "00" & ci(10 downto 7) & ci(12 downto 11) &
                                     ci(5) & ci(6) & "00";
                            res := i_type(imm12, X2, "000", rp, "0010011");
                        end if;

                    when "010" => -- C.LW
                        uimm7 := ci(5) & ci(12 downto 10) & ci(6) & "00";
                        imm12 := "00000" & uimm7;
                        res := i_type(imm12, rs1p, "010", rp, "0000011");

                    when "011" => -- C.FLW (Zcf)
                        uimm7 := ci(5) & ci(12 downto 10) & ci(6) & "00";
                        imm12 := "00000" & uimm7;
                        res := i_type(imm12, rs1p, "010", rp, "0000111");

                    when "110" => -- C.SW (rs2' = rp)
                        uimm7 := ci(5) & ci(12 downto 10) & ci(6) & "00";
                        imm12 := "00000" & uimm7;
                        res := s_type(imm12, rp, rs1p, "010", "0100011");

                    when "111" => -- C.FSW (Zcf, rs2' = rp)
                        uimm7 := ci(5) & ci(12 downto 10) & ci(6) & "00";
                        imm12 := "00000" & uimm7;
                        res := s_type(imm12, rp, rs1p, "010", "0100111");

                    when others => null; -- reserved / D-extension (illegal here)
                end case;

            -- ================================================ Quadrant 1
            when "01" =>
                case f3 is
                    when "000" => -- C.NOP / C.ADDI (rd = x0 is a HINT -> NOP)
                        imm12 := std_logic_vector(resize(signed(ci(12) & rs2f), 12));
                        res := i_type(imm12, rd, "000", rd, "0010011");

                    when "001" => -- C.JAL (RV32), link is pc + 2 (handled by caller)
                        off12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) &
                                 ci(2) & ci(11) & ci(5 downto 3) & '0';
                        res := j_type(off12, X1);

                    when "010" => -- C.LI (rd = x0 is a HINT -> NOP)
                        imm12 := std_logic_vector(resize(signed(ci(12) & rs2f), 12));
                        res := i_type(imm12, X0, "000", rd, "0010011");

                    when "011" =>
                        if rd = X2 then -- C.ADDI16SP
                            if ci(12) = '1' or rs2f /= "00000" then
                                imm12 := std_logic_vector(resize(signed(
                                            ci(12) & ci(4 downto 3) & ci(5) &
                                            ci(2) & ci(6) & "0000"), 12));
                                res := i_type(imm12, X2, "000", X2, "0010011");
                            end if;
                        else -- C.LUI
                            if ci(12) = '1' or rs2f /= "00000" then
                                imm32 := std_logic_vector(resize(signed(
                                            ci(12) & rs2f & x"000"), 32));
                                res := imm32(31 downto 12) & rd & "0110111";
                            end if;
                        end if;

                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" => -- C.SRLI
                                if ci(12) = '0' then
                                    imm12 := "0000000" & rs2f;
                                    res := i_type(imm12, rs1p, "101", rs1p, "0010011");
                                end if;

                            when "01" => -- C.SRAI
                                if ci(12) = '0' then
                                    imm12 := "0100000" & rs2f;
                                    res := i_type(imm12, rs1p, "101", rs1p, "0010011");
                                end if;

                            when "10" => -- C.ANDI
                                imm12 := std_logic_vector(resize(signed(ci(12) & rs2f), 12));
                                res := i_type(imm12, rs1p, "111", rs1p, "0010011");

                            when others => -- register-register group (RV32: ci[12] = 0)
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" => -- C.SUB
                                            res := r_type("0100000", rp, rs1p, "000", rs1p, "0110011");
                                        when "01" => -- C.XOR
                                            res := r_type("0000000", rp, rs1p, "100", rs1p, "0110011");
                                        when "10" => -- C.OR
                                            res := r_type("0000000", rp, rs1p, "110", rs1p, "0110011");
                                        when "11" => -- C.AND
                                            res := r_type("0000000", rp, rs1p, "111", rs1p, "0110011");
                                        when others => null;
                                    end case;
                                end if;
                        end case;

                    when "101" => -- C.J (link x0)
                        off12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) &
                                 ci(2) & ci(11) & ci(5 downto 3) & '0';
                        res := j_type(off12, X0);

                    when "110" | "111" => -- C.BEQZ / C.BNEZ
                        off9 := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) &
                                ci(4 downto 3) & '0';
                        res := b_type(off9, X0, rs1p, "00" & f3(0));

                    when others => null;
                end case;

            -- ================================================ Quadrant 2
            when "10" =>
                case f3 is
                    when "000" => -- C.SLLI
                        if ci(12) = '0' then
                            imm12 := "0000000" & rs2f;
                            res := i_type(imm12, rd, "001", rd, "0010011");
                        end if;

                    when "010" => -- C.LWSP
                        if rd /= X0 then
                            uimm8 := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                            imm12 := "0000" & uimm8;
                            res := i_type(imm12, X2, "010", rd, "0000011");
                        end if;

                    when "011" => -- C.FLWSP (Zcf, f0 allowed)
                        uimm8 := ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
                        imm12 := "0000" & uimm8;
                        res := i_type(imm12, X2, "010", rd, "0000111");

                    when "100" =>
                        if ci(12) = '0' then
                            if rs2f = "00000" then -- C.JR
                                if rd /= X0 then
                                    res := i_type(x"000", rd, "000", X0, "1100111");
                                end if;
                            else -- C.MV (rd = x0 is a HINT -> NOP)
                                res := r_type("0000000", rs2f, X0, "000", rd, "0110011");
                            end if;
                        else
                            if rs2f = "00000" then
                                if rd = X0 then -- C.EBREAK
                                    res := x"00100073";
                                else -- C.JALR, link is pc + 2 (handled by caller)
                                    res := i_type(x"000", rd, "000", X1, "1100111");
                                end if;
                            else -- C.ADD (rd = x0 is a HINT -> NOP)
                                res := r_type("0000000", rs2f, rd, "000", rd, "0110011");
                            end if;
                        end if;

                    when "110" => -- C.SWSP
                        uimm8 := ci(8 downto 7) & ci(12 downto 9) & "00";
                        imm12 := "0000" & uimm8;
                        res := s_type(imm12, rs2f, X2, "010", "0100011");

                    when "111" => -- C.FSWSP (Zcf, f0 allowed)
                        uimm8 := ci(8 downto 7) & ci(12 downto 9) & "00";
                        imm12 := "0000" & uimm8;
                        res := s_type(imm12, rs2f, X2, "010", "0100111");

                    when others => null;
                end case;

            -- 32-bit encodings never reach the expander.
            when others => null;

        end case;

        return res;
    end function rvc_expand;

end package body cpu_pkg;
