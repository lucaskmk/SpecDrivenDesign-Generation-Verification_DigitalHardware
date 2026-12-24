library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decompressor is
    port(
        raw : in std_logic_vector(31 downto 0);
        instr_out : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal : out std_logic
    );
end decompressor;

architecture rtl of decompressor is

    subtype word_t is std_logic_vector(31 downto 0);
    subtype reg_t is std_logic_vector(4 downto 0);
    subtype f3_t is std_logic_vector(2 downto 0);
    subtype f7_t is std_logic_vector(6 downto 0);
    subtype opc_t is std_logic_vector(6 downto 0);

    constant OPC_OP_IMM  : opc_t := "0010011";
    constant OPC_OP      : opc_t := "0110011";
    constant OPC_LUI     : opc_t := "0110111";
    constant OPC_LOAD    : opc_t := "0000011";
    constant OPC_LOADFP  : opc_t := "0000111";
    constant OPC_STORE   : opc_t := "0100011";
    constant OPC_STOREFP : opc_t := "0100111";
    constant OPC_JAL     : opc_t := "1101111";
    constant OPC_JALR    : opc_t := "1100111";
    constant OPC_BRANCH  : opc_t := "1100011";

    constant X0 : reg_t := "00000";
    constant X1 : reg_t := "00001";
    constant X2 : reg_t := "00010";

    constant EBREAK_WORD : word_t := x"00100073";

    function enc_i(imm : std_logic_vector(11 downto 0); rs1 : reg_t;
                   f3 : f3_t; rd : reg_t; opc : opc_t) return word_t is
    begin
        return imm & rs1 & f3 & rd & opc;
    end function;

    function enc_r(f7 : f7_t; rs2 : reg_t; rs1 : reg_t;
                   f3 : f3_t; rd : reg_t) return word_t is
    begin
        return f7 & rs2 & rs1 & f3 & rd & OPC_OP;
    end function;

    function enc_s(imm : std_logic_vector(11 downto 0); rs2 : reg_t;
                   rs1 : reg_t; opc : opc_t) return word_t is
    begin
        return imm(11 downto 5) & rs2 & rs1 & "010" & imm(4 downto 0) & opc;
    end function;

    function enc_b(imm : std_logic_vector(12 downto 0); rs1 : reg_t;
                   f3 : f3_t) return word_t is
    begin
        return imm(12) & imm(10 downto 5) & X0 & rs1 & f3 &
               imm(4 downto 1) & imm(11) & OPC_BRANCH;
    end function;

    function enc_j(imm : std_logic_vector(20 downto 0); rd : reg_t) return word_t is
    begin
        return imm(20) & imm(10 downto 1) & imm(11) & imm(19 downto 12) &
               rd & OPC_JAL;
    end function;

begin

    expand : process(raw)
        variable ci : std_logic_vector(15 downto 0);
        variable res : word_t;
        variable bad : std_logic;
        variable rd, rs2 : reg_t;
        variable rdp_hi, rdp_lo : reg_t;
        variable imm6 : std_logic_vector(11 downto 0);
        variable u4spn : std_logic_vector(11 downto 0);
        variable uls : std_logic_vector(11 downto 0);
        variable i16sp : std_logic_vector(11 downto 0);
        variable ilui : std_logic_vector(19 downto 0);
        variable ij : std_logic_vector(20 downto 0);
        variable ib : std_logic_vector(12 downto 0);
        variable ulwsp : std_logic_vector(11 downto 0);
        variable uswsp : std_logic_vector(11 downto 0);
    begin
        ci := raw(15 downto 0);
        res := (others => '0');
        bad := '0';

        rd := ci(11 downto 7);
        rs2 := ci(6 downto 2);
        rdp_hi := "01" & ci(9 downto 7);   -- rs1' / rd' in quadrant 1
        rdp_lo := "01" & ci(4 downto 2);   -- rd' / rs2'

        -- Sign-extended immediates: qualify the concatenation as a
        -- std_logic_vector first, then convert to signed.
        imm6 := std_logic_vector(resize(signed(std_logic_vector'(
            ci(12) & ci(6 downto 2))), 12));
        u4spn := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
        uls := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        i16sp := std_logic_vector(resize(signed(std_logic_vector'(
            ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000")), 12));
        ilui := std_logic_vector(resize(signed(std_logic_vector'(
            ci(12) & ci(6 downto 2))), 20));
        ij := std_logic_vector(resize(signed(std_logic_vector'(
            ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) &
            ci(11) & ci(5 downto 3) & '0')), 21));
        ib := std_logic_vector(resize(signed(std_logic_vector'(
            ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) &
            ci(4 downto 3) & '0')), 13));
        ulwsp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        uswsp := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";

        case ci(1 downto 0) is

            -- Quadrant 0
            when "00" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.ADDI4SPN
                        if unsigned(u4spn) = 0 then
                            bad := '1';
                        else
                            res := enc_i(u4spn, X2, "000", rdp_lo, OPC_OP_IMM);
                        end if;
                    when "010" =>  -- C.LW
                        res := enc_i(uls, rdp_hi, "010", rdp_lo, OPC_LOAD);
                    when "011" =>  -- C.FLW
                        res := enc_i(uls, rdp_hi, "010", rdp_lo, OPC_LOADFP);
                    when "110" =>  -- C.SW
                        res := enc_s(uls, rdp_lo, rdp_hi, OPC_STORE);
                    when "111" =>  -- C.FSW
                        res := enc_s(uls, rdp_lo, rdp_hi, OPC_STOREFP);
                    when others =>
                        bad := '1';
                end case;

            -- Quadrant 1
            when "01" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.NOP / C.ADDI
                        res := enc_i(imm6, rd, "000", rd, OPC_OP_IMM);
                    when "001" =>  -- C.JAL
                        res := enc_j(ij, X1);
                    when "010" =>  -- C.LI
                        res := enc_i(imm6, X0, "000", rd, OPC_OP_IMM);
                    when "011" =>
                        if rd = X2 then  -- C.ADDI16SP
                            if unsigned(i16sp) = 0 then
                                bad := '1';
                            else
                                res := enc_i(i16sp, X2, "000", X2, OPC_OP_IMM);
                            end if;
                        else             -- C.LUI
                            if unsigned(ilui) = 0 then
                                bad := '1';
                            else
                                res := ilui & rd & OPC_LUI;
                            end if;
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>  -- C.SRLI
                                if ci(12) = '1' then
                                    bad := '1';
                                else
                                    res := enc_i("0000000" & rs2, rdp_hi, "101",
                                                 rdp_hi, OPC_OP_IMM);
                                end if;
                            when "01" =>  -- C.SRAI
                                if ci(12) = '1' then
                                    bad := '1';
                                else
                                    res := enc_i("0100000" & rs2, rdp_hi, "101",
                                                 rdp_hi, OPC_OP_IMM);
                                end if;
                            when "10" =>  -- C.ANDI
                                res := enc_i(imm6, rdp_hi, "111", rdp_hi, OPC_OP_IMM);
                            when others =>
                                if ci(12) = '1' then
                                    bad := '1';
                                else
                                    case ci(6 downto 5) is
                                        when "00" =>  -- C.SUB
                                            res := enc_r("0100000", rdp_lo, rdp_hi,
                                                         "000", rdp_hi);
                                        when "01" =>  -- C.XOR
                                            res := enc_r("0000000", rdp_lo, rdp_hi,
                                                         "100", rdp_hi);
                                        when "10" =>  -- C.OR
                                            res := enc_r("0000000", rdp_lo, rdp_hi,
                                                         "110", rdp_hi);
                                        when others =>  -- C.AND
                                            res := enc_r("0000000", rdp_lo, rdp_hi,
                                                         "111", rdp_hi);
                                    end case;
                                end if;
                        end case;
                    when "101" =>  -- C.J
                        res := enc_j(ij, X0);
                    when "110" =>  -- C.BEQZ
                        res := enc_b(ib, rdp_hi, "000");
                    when others =>  -- C.BNEZ
                        res := enc_b(ib, rdp_hi, "001");
                end case;

            -- Quadrant 2
            when "10" =>
                case ci(15 downto 13) is
                    when "000" =>  -- C.SLLI
                        if ci(12) = '1' then
                            bad := '1';
                        else
                            res := enc_i("0000000" & rs2, rd, "001", rd, OPC_OP_IMM);
                        end if;
                    when "010" =>  -- C.LWSP
                        if rd = X0 then
                            bad := '1';
                        else
                            res := enc_i(ulwsp, X2, "010", rd, OPC_LOAD);
                        end if;
                    when "011" =>  -- C.FLWSP
                        res := enc_i(ulwsp, X2, "010", rd, OPC_LOADFP);
                    when "100" =>
                        if rs2 /= X0 then
                            if ci(12) = '0' then  -- C.MV
                                res := enc_r("0000000", rs2, X0, "000", rd);
                            else                  -- C.ADD
                                res := enc_r("0000000", rs2, rd, "000", rd);
                            end if;
                        elsif rd /= X0 then
                            if ci(12) = '0' then  -- C.JR
                                res := enc_i(x"000", rd, "000", X0, OPC_JALR);
                            else                  -- C.JALR
                                res := enc_i(x"000", rd, "000", X1, OPC_JALR);
                            end if;
                        else
                            if ci(12) = '0' then
                                bad := '1';
                            else                  -- C.EBREAK
                                res := EBREAK_WORD;
                            end if;
                        end if;
                    when "110" =>  -- C.SWSP
                        res := enc_s(uswsp, rs2, X2, OPC_STORE);
                    when "111" =>  -- C.FSWSP
                        res := enc_s(uswsp, rs2, X2, OPC_STOREFP);
                    when others =>
                        bad := '1';
                end case;

            when others =>
                null;
        end case;

        if raw(1 downto 0) = "11" then
            instr_out <= raw;
            is_compressed <= '0';
            illegal <= '0';
        else
            instr_out <= res;
            is_compressed <= '1';
            illegal <= bad;
        end if;
    end process;

end rtl;
