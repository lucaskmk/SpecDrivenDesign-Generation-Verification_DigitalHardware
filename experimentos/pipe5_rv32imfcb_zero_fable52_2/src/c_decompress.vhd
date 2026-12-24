library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity c_decompress is
    port(
        instr_in : in std_logic_vector(31 downto 0);
        instr_out : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal : out std_logic
    );
end c_decompress;

architecture rtl of c_decompress is
begin

    expand : process(instr_in)
        variable ci      : std_logic_vector(15 downto 0);
        variable res     : std_logic_vector(31 downto 0);
        variable ill     : std_logic;
        variable rdp     : std_logic_vector(4 downto 0);  -- rd'/rs2' at ci(4:2)
        variable rs1p    : std_logic_vector(4 downto 0);  -- rs1'/rd' at ci(9:7)
        variable rd_full : std_logic_vector(4 downto 0);  -- ci(11:7)
        variable rs2_full: std_logic_vector(4 downto 0);  -- ci(6:2)
        variable imm6    : std_logic_vector(5 downto 0);
        variable imm12   : std_logic_vector(11 downto 0);
        variable sp_imm  : std_logic_vector(11 downto 0);
        variable lui_imm : std_logic_vector(19 downto 0);
        variable j_raw   : std_logic_vector(11 downto 0);
        variable j_imm   : std_logic_vector(20 downto 0);
        variable b_raw   : std_logic_vector(8 downto 0);
        variable b_imm   : std_logic_vector(12 downto 0);
    begin
        ci       := instr_in(15 downto 0);
        res      := x"0000" & ci;
        ill      := '0';
        rdp      := "01" & ci(4 downto 2);
        rs1p     := "01" & ci(9 downto 7);
        rd_full  := ci(11 downto 7);
        rs2_full := ci(6 downto 2);

        imm6     := ci(12) & ci(6 downto 2);
        imm12    := std_logic_vector(resize(signed(imm6), 12));
        lui_imm  := std_logic_vector(resize(signed(imm6), 20));
        sp_imm   := std_logic_vector(resize(signed(
                        std_logic_vector'(ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000")), 12));

        -- C.J / C.JAL offset: imm[11|4|9:8|10|6|7|3:1|5] = ci[12:2]
        j_raw    := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2) & ci(11)
                    & ci(5 downto 3) & '0';
        j_imm    := std_logic_vector(resize(signed(j_raw), 21));

        -- C.BEQZ / C.BNEZ offset: imm[8|4:3] = ci[12:10], imm[7:6|2:1|5] = ci[6:2]
        b_raw    := ci(12) & ci(6 downto 5) & ci(2) & ci(11 downto 10) & ci(4 downto 3) & '0';
        b_imm    := std_logic_vector(resize(signed(b_raw), 13));

        if ci(1 downto 0) = "11" then
            -- 32-bit instruction: pass through unchanged
            instr_out     <= instr_in;
            is_compressed <= '0';
            illegal       <= '0';
        else
            case ci(1 downto 0) is
                ---------------------------------------------------------
                -- Quadrant 0
                ---------------------------------------------------------
                when "00" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.ADDI4SPN
                            if ci(12 downto 5) = "00000000" then
                                ill := '1';
                            else
                                res := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00"
                                       & "00010" & "000" & rdp & "0010011";
                            end if;
                        when "010" =>
                            -- C.LW
                            res := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00"
                                   & rs1p & "010" & rdp & "0000011";
                        when "011" =>
                            -- C.FLW
                            res := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00"
                                   & rs1p & "010" & rdp & "0000111";
                        when "110" =>
                            -- C.SW
                            res := "00000" & ci(5) & ci(12) & rdp & rs1p & "010"
                                   & ci(11 downto 10) & ci(6) & "00" & "0100011";
                        when "111" =>
                            -- C.FSW
                            res := "00000" & ci(5) & ci(12) & rdp & rs1p & "010"
                                   & ci(11 downto 10) & ci(6) & "00" & "0100111";
                        when others =>
                            ill := '1';
                    end case;

                ---------------------------------------------------------
                -- Quadrant 1
                ---------------------------------------------------------
                when "01" =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.NOP / C.ADDI
                            res := imm12 & rd_full & "000" & rd_full & "0010011";
                        when "001" =>
                            -- C.JAL
                            res := j_imm(20) & j_imm(10 downto 1) & j_imm(11) & j_imm(19 downto 12)
                                   & "00001" & "1101111";
                        when "010" =>
                            -- C.LI
                            res := imm12 & "00000" & "000" & rd_full & "0010011";
                        when "011" =>
                            if imm6 = "000000" then
                                ill := '1';
                            elsif rd_full = "00010" then
                                -- C.ADDI16SP
                                res := sp_imm & "00010" & "000" & "00010" & "0010011";
                            else
                                -- C.LUI
                                res := lui_imm & rd_full & "0110111";
                            end if;
                        when "100" =>
                            case ci(11 downto 10) is
                                when "00" =>
                                    -- C.SRLI
                                    if ci(12) = '1' then
                                        ill := '1';
                                    else
                                        res := "0000000" & ci(6 downto 2) & rs1p & "101" & rs1p & "0010011";
                                    end if;
                                when "01" =>
                                    -- C.SRAI
                                    if ci(12) = '1' then
                                        ill := '1';
                                    else
                                        res := "0100000" & ci(6 downto 2) & rs1p & "101" & rs1p & "0010011";
                                    end if;
                                when "10" =>
                                    -- C.ANDI
                                    res := imm12 & rs1p & "111" & rs1p & "0010011";
                                when others =>
                                    if ci(12) = '1' then
                                        ill := '1';
                                    else
                                        case ci(6 downto 5) is
                                            when "00" =>
                                                res := "0100000" & rdp & rs1p & "000" & rs1p & "0110011";
                                            when "01" =>
                                                res := "0000000" & rdp & rs1p & "100" & rs1p & "0110011";
                                            when "10" =>
                                                res := "0000000" & rdp & rs1p & "110" & rs1p & "0110011";
                                            when others =>
                                                res := "0000000" & rdp & rs1p & "111" & rs1p & "0110011";
                                        end case;
                                    end if;
                            end case;
                        when "101" =>
                            -- C.J
                            res := j_imm(20) & j_imm(10 downto 1) & j_imm(11) & j_imm(19 downto 12)
                                   & "00000" & "1101111";
                        when "110" =>
                            -- C.BEQZ
                            res := b_imm(12) & b_imm(10 downto 5) & "00000" & rs1p & "000"
                                   & b_imm(4 downto 1) & b_imm(11) & "1100011";
                        when others =>
                            -- C.BNEZ
                            res := b_imm(12) & b_imm(10 downto 5) & "00000" & rs1p & "001"
                                   & b_imm(4 downto 1) & b_imm(11) & "1100011";
                    end case;

                ---------------------------------------------------------
                -- Quadrant 2
                ---------------------------------------------------------
                when others =>
                    case ci(15 downto 13) is
                        when "000" =>
                            -- C.SLLI
                            if ci(12) = '1' then
                                ill := '1';
                            else
                                res := "0000000" & ci(6 downto 2) & rd_full & "001" & rd_full & "0010011";
                            end if;
                        when "010" =>
                            -- C.LWSP
                            if rd_full = "00000" then
                                ill := '1';
                            else
                                res := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00"
                                       & "00010" & "010" & rd_full & "0000011";
                            end if;
                        when "011" =>
                            -- C.FLWSP
                            res := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00"
                                   & "00010" & "010" & rd_full & "0000111";
                        when "100" =>
                            if ci(12) = '0' then
                                if rs2_full = "00000" then
                                    -- C.JR
                                    if rd_full = "00000" then
                                        ill := '1';
                                    else
                                        res := x"000" & rd_full & "000" & "00000" & "1100111";
                                    end if;
                                else
                                    -- C.MV
                                    res := "0000000" & rs2_full & "00000" & "000" & rd_full & "0110011";
                                end if;
                            else
                                if rs2_full = "00000" then
                                    if rd_full = "00000" then
                                        -- C.EBREAK
                                        res := x"00100073";
                                    else
                                        -- C.JALR
                                        res := x"000" & rd_full & "000" & "00001" & "1100111";
                                    end if;
                                else
                                    -- C.ADD
                                    res := "0000000" & rs2_full & rd_full & "000" & rd_full & "0110011";
                                end if;
                            end if;
                        when "110" =>
                            -- C.SWSP
                            res := "0000" & ci(8 downto 7) & ci(12) & rs2_full & "00010" & "010"
                                   & ci(11 downto 9) & "00" & "0100011";
                        when "111" =>
                            -- C.FSWSP
                            res := "0000" & ci(8 downto 7) & ci(12) & rs2_full & "00010" & "010"
                                   & ci(11 downto 9) & "00" & "0100111";
                        when others =>
                            ill := '1';
                    end case;
            end case;

            if ill = '1' then
                instr_out <= x"0000" & ci;
            else
                instr_out <= res;
            end if;
            is_compressed <= '1';
            illegal       <= ill;
        end if;
    end process expand;

end rtl;
