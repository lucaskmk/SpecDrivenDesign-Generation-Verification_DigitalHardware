library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity c_decompressor is
    port(
        instr_in : in std_logic_vector(31 downto 0);
        instr_out : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal : out std_logic
    );
end c_decompressor;

architecture rtl of c_decompressor is
begin

    process(instr_in)
        variable ci      : std_logic_vector(15 downto 0);
        variable quad    : std_logic_vector(1 downto 0);
        variable f3      : std_logic_vector(2 downto 0);
        variable rdp     : std_logic_vector(4 downto 0);
        variable rsp     : std_logic_vector(4 downto 0);
        variable r5      : std_logic_vector(4 downto 0);
        variable rs2f    : std_logic_vector(4 downto 0);
        variable imm6    : std_logic_vector(5 downto 0);
        variable imm12   : std_logic_vector(11 downto 0);
        variable imm20   : std_logic_vector(19 downto 0);
        variable sp10    : std_logic_vector(9 downto 0);
        variable sp12    : std_logic_vector(11 downto 0);
        variable jhi     : std_logic_vector(11 downto 0);
        variable jmid    : std_logic_vector(7 downto 0);
        variable bhi     : std_logic_vector(6 downto 0);
        variable blo     : std_logic_vector(4 downto 0);
        variable s1      : std_logic_vector(0 downto 0);
        variable res     : std_logic_vector(31 downto 0);
        variable ill     : std_logic;
    begin
        ci   := instr_in(15 downto 0);
        quad := ci(1 downto 0);
        f3   := ci(15 downto 13);
        rdp  := "01" & ci(4 downto 2);
        rsp  := "01" & ci(9 downto 7);
        r5   := ci(11 downto 7);
        rs2f := ci(6 downto 2);
        imm6 := ci(12) & ci(6 downto 2);
        imm12 := std_logic_vector(resize(signed(imm6), 12));
        imm20 := std_logic_vector(resize(signed(imm6), 20));
        sp10 := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        sp12 := std_logic_vector(resize(signed(sp10), 12));
        -- JAL upper field: imm[20|10:1|11]
        jhi  := ci(12) & ci(8) & ci(10 downto 9) & ci(6) & ci(7) & ci(2)
                & ci(11) & ci(5 downto 3) & ci(12);
        s1(0) := ci(12);
        jmid := std_logic_vector(resize(signed(s1), 8));
        -- Branch fields: imm[12|10:5] and imm[4:1|11]
        bhi  := std_logic_vector(resize(signed(s1), 4)) & ci(6 downto 5) & ci(2);
        blo  := ci(11 downto 10) & ci(4 downto 3) & ci(12);

        res := x"0000" & ci;
        ill := '1';

        case quad is
            ---------------------------------------------------------------
            -- Quadrant 0
            ---------------------------------------------------------------
            when "00" =>
                case f3 is
                    when "000" =>
                        -- C.ADDI4SPN
                        if ci(12 downto 5) /= "00000000" then
                            res := "00" & ci(10 downto 7) & ci(12 downto 11) & ci(5) & ci(6) & "00"
                                   & "00010" & "000" & rdp & "0010011";
                            ill := '0';
                        end if;
                    when "010" =>
                        -- C.LW
                        res := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00"
                               & rsp & "010" & rdp & "0000011";
                        ill := '0';
                    when "011" =>
                        -- C.FLW
                        res := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00"
                               & rsp & "010" & rdp & "0000111";
                        ill := '0';
                    when "110" =>
                        -- C.SW
                        res := "00000" & ci(5) & ci(12) & rdp & rsp & "010"
                               & ci(11 downto 10) & ci(6) & "00" & "0100011";
                        ill := '0';
                    when "111" =>
                        -- C.FSW
                        res := "00000" & ci(5) & ci(12) & rdp & rsp & "010"
                               & ci(11 downto 10) & ci(6) & "00" & "0100111";
                        ill := '0';
                    when others =>
                        null;
                end case;

            ---------------------------------------------------------------
            -- Quadrant 1
            ---------------------------------------------------------------
            when "01" =>
                case f3 is
                    when "000" =>
                        -- C.NOP / C.ADDI
                        res := imm12 & r5 & "000" & r5 & "0010011";
                        ill := '0';
                    when "001" =>
                        -- C.JAL
                        res := jhi & jmid & "00001" & "1101111";
                        ill := '0';
                    when "010" =>
                        -- C.LI
                        res := imm12 & "00000" & "000" & r5 & "0010011";
                        ill := '0';
                    when "011" =>
                        if imm6 /= "000000" then
                            if r5 = "00010" then
                                -- C.ADDI16SP
                                res := sp12 & "00010" & "000" & "00010" & "0010011";
                            else
                                -- C.LUI
                                res := imm20 & r5 & "0110111";
                            end if;
                            ill := '0';
                        end if;
                    when "100" =>
                        case ci(11 downto 10) is
                            when "00" =>
                                -- C.SRLI
                                if ci(12) = '0' then
                                    res := "0000000" & ci(6 downto 2) & rsp & "101" & rsp & "0010011";
                                    ill := '0';
                                end if;
                            when "01" =>
                                -- C.SRAI
                                if ci(12) = '0' then
                                    res := "0100000" & ci(6 downto 2) & rsp & "101" & rsp & "0010011";
                                    ill := '0';
                                end if;
                            when "10" =>
                                -- C.ANDI
                                res := imm12 & rsp & "111" & rsp & "0010011";
                                ill := '0';
                            when others =>
                                if ci(12) = '0' then
                                    case ci(6 downto 5) is
                                        when "00" =>
                                            -- C.SUB
                                            res := "0100000" & rdp & rsp & "000" & rsp & "0110011";
                                        when "01" =>
                                            -- C.XOR
                                            res := "0000000" & rdp & rsp & "100" & rsp & "0110011";
                                        when "10" =>
                                            -- C.OR
                                            res := "0000000" & rdp & rsp & "110" & rsp & "0110011";
                                        when others =>
                                            -- C.AND
                                            res := "0000000" & rdp & rsp & "111" & rsp & "0110011";
                                    end case;
                                    ill := '0';
                                end if;
                        end case;
                    when "101" =>
                        -- C.J
                        res := jhi & jmid & "00000" & "1101111";
                        ill := '0';
                    when "110" =>
                        -- C.BEQZ
                        res := bhi & "00000" & rsp & "000" & blo & "1100011";
                        ill := '0';
                    when others =>
                        -- C.BNEZ
                        res := bhi & "00000" & rsp & "001" & blo & "1100011";
                        ill := '0';
                end case;

            ---------------------------------------------------------------
            -- Quadrant 2
            ---------------------------------------------------------------
            when "10" =>
                case f3 is
                    when "000" =>
                        -- C.SLLI
                        if ci(12) = '0' then
                            res := "0000000" & ci(6 downto 2) & r5 & "001" & r5 & "0010011";
                            ill := '0';
                        end if;
                    when "010" =>
                        -- C.LWSP
                        if r5 /= "00000" then
                            res := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00"
                                   & "00010" & "010" & r5 & "0000011";
                            ill := '0';
                        end if;
                    when "011" =>
                        -- C.FLWSP
                        res := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00"
                               & "00010" & "010" & r5 & "0000111";
                        ill := '0';
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2f = "00000" then
                                -- C.JR
                                if r5 /= "00000" then
                                    res := x"000" & r5 & "000" & "00000" & "1100111";
                                    ill := '0';
                                end if;
                            else
                                -- C.MV
                                res := "0000000" & rs2f & "00000" & "000" & r5 & "0110011";
                                ill := '0';
                            end if;
                        else
                            if rs2f = "00000" then
                                if r5 = "00000" then
                                    -- C.EBREAK
                                    res := x"00100073";
                                else
                                    -- C.JALR
                                    res := x"000" & r5 & "000" & "00001" & "1100111";
                                end if;
                            else
                                -- C.ADD
                                res := "0000000" & rs2f & r5 & "000" & r5 & "0110011";
                            end if;
                            ill := '0';
                        end if;
                    when "110" =>
                        -- C.SWSP
                        res := "0000" & ci(8 downto 7) & ci(12) & rs2f & "00010" & "010"
                               & ci(11 downto 9) & "00" & "0100011";
                        ill := '0';
                    when "111" =>
                        -- C.FSWSP
                        res := "0000" & ci(8 downto 7) & ci(12) & rs2f & "00010" & "010"
                               & ci(11 downto 9) & "00" & "0100111";
                        ill := '0';
                    when others =>
                        null;
                end case;

            ---------------------------------------------------------------
            -- Quadrant 3: 32-bit instruction, pass-through
            ---------------------------------------------------------------
            when others =>
                res := instr_in;
                ill := '0';
        end case;

        if quad = "11" then
            instr_out     <= instr_in;
            is_compressed <= '0';
            illegal       <= '0';
        else
            if ill = '1' then
                instr_out <= x"0000" & ci;
            else
                instr_out <= res;
            end if;
            is_compressed <= '1';
            illegal       <= ill;
        end if;
    end process;

end rtl;
