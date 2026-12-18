library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rvc_decompressor is
    port(
        instr_raw     : in  std_logic_vector(31 downto 0);
        instr_32      : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal_c     : out std_logic
    );
end rvc_decompressor;

architecture rtl of rvc_decompressor is
begin
    process(all)
        variable ci        : std_logic_vector(15 downto 0);
        variable op        : std_logic_vector(1 downto 0);
        variable funct3    : std_logic_vector(2 downto 0);
        variable r1        : std_logic_vector(4 downto 0);
        variable r2        : std_logic_vector(4 downto 0);
        variable rd_p      : std_logic_vector(4 downto 0);
        variable rs1_p     : std_logic_vector(4 downto 0);
        variable rs2_p     : std_logic_vector(4 downto 0);
        variable imm6      : std_logic_vector(5 downto 0);
        variable sext_imm6 : std_logic_vector(11 downto 0);
        variable nzuimm    : std_logic_vector(11 downto 0);
        variable uimm_ls   : std_logic_vector(11 downto 0);
        variable uimm_lwsp : std_logic_vector(11 downto 0);
        variable uimm_swsp : std_logic_vector(11 downto 0);
        variable imm_sp_10 : std_logic_vector(9 downto 0);
        variable imm_sp_12 : std_logic_vector(11 downto 0);
        variable imm_lui   : std_logic_vector(19 downto 0);
        variable imm_cj_12 : std_logic_vector(11 downto 0);
        variable imm_j_21  : std_logic_vector(20 downto 0);
        variable imm_cb_9  : std_logic_vector(8 downto 0);
        variable imm_b_13  : std_logic_vector(12 downto 0);
    begin
        ci     := instr_raw(15 downto 0);
        op     := ci(1 downto 0);
        funct3 := ci(15 downto 13);

        r1    := ci(11 downto 7);
        r2    := ci(6 downto 2);
        rd_p  := "01" & ci(4 downto 2);
        rs1_p := "01" & ci(9 downto 7);
        rs2_p := "01" & ci(4 downto 2);

        imm6      := ci(12) & ci(6 downto 2);
        sext_imm6 := std_logic_vector(resize(signed(imm6), 12));

        nzuimm    := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00";
        uimm_ls   := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        uimm_lwsp := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        uimm_swsp := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";

        imm_sp_10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        imm_sp_12 := std_logic_vector(resize(signed(imm_sp_10), 12));
        imm_lui   := std_logic_vector(resize(signed(imm6), 20));

        imm_cj_12 := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11) & ci(5 downto 3) & '0';
        imm_j_21  := std_logic_vector(resize(signed(imm_cj_12), 21));

        imm_cb_9  := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        imm_b_13  := std_logic_vector(resize(signed(imm_cb_9), 13));

        -- Default outputs
        instr_32      <= (others => '0');
        is_compressed <= '0';
        illegal_c     <= '0';

        if op = "11" then
            -- Standard 32-bit instruction pass-through
            is_compressed <= '0';
            illegal_c     <= '0';
            instr_32      <= instr_raw;
        else
            -- 16-bit compressed instruction
            is_compressed <= '1';

            case op is
                when "00" =>
                    -- Quadrant 0
                    case funct3 is
                        when "000" =>
                            -- C.ADDI4SPN
                            if ci(12 downto 5) = "00000000" then
                                illegal_c <= '1';
                                instr_32  <= x"00000000";
                            else
                                instr_32 <= nzuimm & "00010" & "000" & rd_p & "0010011";
                            end if;

                        when "010" =>
                            -- C.LW
                            instr_32 <= uimm_ls & rs1_p & "010" & rd_p & "0000011";

                        when "011" =>
                            -- C.FLW (Zcf)
                            instr_32 <= uimm_ls & rs1_p & "010" & rd_p & "0000111";

                        when "110" =>
                            -- C.SW
                            instr_32 <= uimm_ls(11 downto 5) & rs2_p & rs1_p & "010" & uimm_ls(4 downto 0) & "0100011";

                        when "111" =>
                            -- C.FSW (Zcf)
                            instr_32 <= uimm_ls(11 downto 5) & rs2_p & rs1_p & "010" & uimm_ls(4 downto 0) & "0100111";

                        when others =>
                            -- Reserved / RV32D-only (001, 100, 101)
                            illegal_c <= '1';
                            instr_32  <= x"00000000";
                    end case;

                when "01" =>
                    -- Quadrant 1
                    case funct3 is
                        when "000" =>
                            -- C.NOP / C.ADDI (includes HINTs)
                            instr_32 <= sext_imm6 & r1 & "000" & r1 & "0010011";

                        when "001" =>
                            -- C.JAL (RV32)
                            instr_32 <= imm_j_21(20) & imm_j_21(10 downto 1) & imm_j_21(11) & imm_j_21(19 downto 12) & "00001" & "1101111";

                        when "010" =>
                            -- C.LI (includes HINT rd=x0)
                            instr_32 <= sext_imm6 & "00000" & "000" & r1 & "0010011";

                        when "011" =>
                            -- C.ADDI16SP / C.LUI
                            if imm6 = "000000" then
                                illegal_c <= '1';
                                instr_32  <= x"00000000";
                            elsif r1 = "00010" then
                                -- C.ADDI16SP
                                instr_32 <= imm_sp_12 & "00010" & "000" & "00010" & "0010011";
                            else
                                -- C.LUI (includes HINT rd=x0 with nzimm /= 0)
                                instr_32 <= imm_lui & r1 & "0110111";
                            end if;

                        when "100" =>
                            -- Arithmetic / logical / shift-imm on prime registers (rs1_p = "01" & ci(9 downto 7))
                            case ci(11 downto 10) is
                                when "00" =>
                                    -- C.SRLI (includes HINT shamt=0)
                                    if ci(12) = '1' then
                                        illegal_c <= '1';
                                        instr_32  <= x"00000000";
                                    else
                                        instr_32 <= "0000000" & ci(6 downto 2) & rs1_p & "101" & rs1_p & "0010011";
                                    end if;

                                when "01" =>
                                    -- C.SRAI (includes HINT shamt=0)
                                    if ci(12) = '1' then
                                        illegal_c <= '1';
                                        instr_32  <= x"00000000";
                                    else
                                        instr_32 <= "0100000" & ci(6 downto 2) & rs1_p & "101" & rs1_p & "0010011";
                                    end if;

                                when "10" =>
                                    -- C.ANDI
                                    instr_32 <= sext_imm6 & rs1_p & "111" & rs1_p & "0010011";

                                when "11" =>
                                    if ci(12) = '1' then
                                        -- RV64-only C.SUBW / C.ADDW / reserved
                                        illegal_c <= '1';
                                        instr_32  <= x"00000000";
                                    else
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                -- C.SUB
                                                instr_32 <= "0100000" & rs2_p & rs1_p & "000" & rs1_p & "0110011";
                                            when "01" =>
                                                -- C.XOR
                                                instr_32 <= "0000000" & rs2_p & rs1_p & "100" & rs1_p & "0110011";
                                            when "10" =>
                                                -- C.OR
                                                instr_32 <= "0000000" & rs2_p & rs1_p & "110" & rs1_p & "0110011";
                                            when others =>
                                                -- C.AND
                                                instr_32 <= "0000000" & rs2_p & rs1_p & "111" & rs1_p & "0110011";
                                        end case;
                                    end if;

                                when others =>
                                    illegal_c <= '1';
                                    instr_32  <= x"00000000";
                            end case;

                        when "101" =>
                            -- C.J
                            instr_32 <= imm_j_21(20) & imm_j_21(10 downto 1) & imm_j_21(11) & imm_j_21(19 downto 12) & "00000" & "1101111";

                        when "110" =>
                            -- C.BEQZ
                            instr_32 <= imm_b_13(12) & imm_b_13(10 downto 5) & "00000" & rs1_p & "000" & imm_b_13(4 downto 1) & imm_b_13(11) & "1100011";

                        when "111" =>
                            -- C.BNEZ
                            instr_32 <= imm_b_13(12) & imm_b_13(10 downto 5) & "00000" & rs1_p & "001" & imm_b_13(4 downto 1) & imm_b_13(11) & "1100011";

                        when others =>
                            illegal_c <= '1';
                            instr_32  <= x"00000000";
                    end case;

                when "10" =>
                    -- Quadrant 2
                    case funct3 is
                        when "000" =>
                            -- C.SLLI (includes HINTs r1=0 / shamt=0)
                            if ci(12) = '1' then
                                illegal_c <= '1';
                                instr_32  <= x"00000000";
                            else
                                instr_32 <= "0000000" & r2 & r1 & "001" & r1 & "0010011";
                            end if;

                        when "010" =>
                            -- C.LWSP
                            if r1 = "00000" then
                                illegal_c <= '1';
                                instr_32  <= x"00000000";
                            else
                                instr_32 <= uimm_lwsp & "00010" & "010" & r1 & "0000011";
                            end if;

                        when "011" =>
                            -- C.FLWSP (Zcf, f0 is legal)
                            instr_32 <= uimm_lwsp & "00010" & "010" & r1 & "0000111";

                        when "100" =>
                            if ci(12) = '0' then
                                if r2 = "00000" then
                                    if r1 = "00000" then
                                        -- Reserved (0x8002)
                                        illegal_c <= '1';
                                        instr_32  <= x"00000000";
                                    else
                                        -- C.JR
                                        instr_32 <= x"000" & r1 & "000" & "00000" & "1100111";
                                    end if;
                                else
                                    -- C.MV (includes HINT r1=0)
                                    instr_32 <= "0000000" & r2 & "00000" & "000" & r1 & "0110011";
                                end if;
                            else
                                if r2 = "00000" then
                                    if r1 = "00000" then
                                        -- C.EBREAK
                                        instr_32 <= x"00100073";
                                    else
                                        -- C.JALR
                                        instr_32 <= x"000" & r1 & "000" & "00001" & "1100111";
                                    end if;
                                else
                                    -- C.ADD (includes HINT r1=0)
                                    instr_32 <= "0000000" & r2 & r1 & "000" & r1 & "0110011";
                                end if;
                            end if;

                        when "110" =>
                            -- C.SWSP
                            instr_32 <= uimm_swsp(11 downto 5) & r2 & "00010" & "010" & uimm_swsp(4 downto 0) & "0100011";

                        when "111" =>
                            -- C.FSWSP (Zcf)
                            instr_32 <= uimm_swsp(11 downto 5) & r2 & "00010" & "010" & uimm_swsp(4 downto 0) & "0100111";

                        when others =>
                            -- Reserved / RV32D-only (001, 101)
                            illegal_c <= '1';
                            instr_32  <= x"00000000";
                    end case;

                when others =>
                    illegal_c <= '1';
                    instr_32  <= x"00000000";
            end case;
        end if;
    end process;
end rtl;
