library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32c_decompressor is
    port(
        instr_in : in std_logic_vector(31 downto 0);
        instr_out : out std_logic_vector(31 downto 0);
        raw_instr : out std_logic_vector(31 downto 0);
        is_compressed : out std_logic;
        illegal_c : out std_logic
    );
end rv32c_decompressor;

architecture rtl of rv32c_decompressor is
    constant OPC_LOAD    : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_LOAD_FP : std_logic_vector(6 downto 0) := "0000111";
    constant OPC_OP_IMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_STORE   : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_STOREFP : std_logic_vector(6 downto 0) := "0100111";
    constant OPC_OP      : std_logic_vector(6 downto 0) := "0110011";
    constant OPC_LUI     : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_BRANCH  : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_JALR    : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_JAL     : std_logic_vector(6 downto 0) := "1101111";

    constant X0 : std_logic_vector(4 downto 0) := "00000";
    constant X1 : std_logic_vector(4 downto 0) := "00001";
    constant X2 : std_logic_vector(4 downto 0) := "00010";
begin

    process(instr_in)
        variable ci       : std_logic_vector(15 downto 0);
        variable quadrant : std_logic_vector(1 downto 0);
        variable funct3   : std_logic_vector(2 downto 0);
        variable sel_alu  : std_logic_vector(1 downto 0);
        variable sel_op   : std_logic_vector(1 downto 0);
        variable rd       : std_logic_vector(4 downto 0);  -- ci[11:7], also rs1
        variable rs2      : std_logic_vector(4 downto 0);  -- ci[6:2], also shamt
        variable ra_c     : std_logic_vector(4 downto 0);  -- 01 & ci[9:7]
        variable rb_c     : std_logic_vector(4 downto 0);  -- 01 & ci[4:2]
        variable imm6     : std_logic_vector(5 downto 0);
        variable imm12    : std_logic_vector(11 downto 0);
        variable imm20    : std_logic_vector(19 downto 0);
        variable sp_raw   : std_logic_vector(9 downto 0);
        variable sp_imm   : std_logic_vector(11 downto 0);
        variable lw_imm   : std_logic_vector(11 downto 0);
        variable lwsp_imm : std_logic_vector(11 downto 0);
        variable swsp_imm : std_logic_vector(11 downto 0);
        variable j_raw    : std_logic_vector(11 downto 0);
        variable joff     : std_logic_vector(20 downto 0);
        variable b_raw    : std_logic_vector(8 downto 0);
        variable boff     : std_logic_vector(12 downto 0);
        variable expanded : std_logic_vector(31 downto 0);
        variable bad      : std_logic;
    begin
        ci       := instr_in(15 downto 0);
        quadrant := ci(1 downto 0);
        funct3   := ci(15 downto 13);
        sel_alu  := ci(11 downto 10);
        sel_op   := ci(6 downto 5);
        rd       := ci(11 downto 7);
        rs2      := ci(6 downto 2);
        ra_c     := "01" & ci(9 downto 7);
        rb_c     := "01" & ci(4 downto 2);

        -- Signed immediates
        imm6   := ci(12) & ci(6 downto 2);
        imm12  := std_logic_vector(resize(signed(imm6), 12));
        imm20  := std_logic_vector(resize(signed(imm6), 20));
        sp_raw := ci(12) & ci(4 downto 3) & ci(5) & ci(2) & ci(6) & "0000";
        sp_imm := std_logic_vector(resize(signed(sp_raw), 12));

        j_raw := ci(12) & ci(8) & ci(10) & ci(9) & ci(6) & ci(7)
                 & ci(2) & ci(11) & ci(5) & ci(4) & ci(3) & '0';
        joff  := std_logic_vector(resize(signed(j_raw), 21));

        b_raw := ci(12) & ci(6) & ci(5) & ci(2) & ci(11) & ci(10)
                 & ci(4) & ci(3) & '0';
        boff  := std_logic_vector(resize(signed(b_raw), 13));

        -- Zero-extended load/store offsets
        lw_imm   := "00000" & ci(5) & ci(12 downto 10) & ci(6) & "00";
        lwsp_imm := "0000" & ci(3 downto 2) & ci(12) & ci(6 downto 4) & "00";
        swsp_imm := "0000" & ci(8 downto 7) & ci(12 downto 9) & "00";

        expanded := (others => '0');
        bad      := '0';

        case quadrant is
            when "00" =>
                case funct3 is
                    when "000" =>  -- C.ADDI4SPN
                        if ci(12 downto 5) = "00000000" then
                            bad := '1';
                        else
                            expanded := "00" & ci(10 downto 7) & ci(12 downto 11)
                                        & ci(5) & ci(6) & "00"
                                        & X2 & "000" & rb_c & OPC_OP_IMM;
                        end if;
                    when "010" =>  -- C.LW
                        expanded := lw_imm & ra_c & "010" & rb_c & OPC_LOAD;
                    when "011" =>  -- C.FLW
                        expanded := lw_imm & ra_c & "010" & rb_c & OPC_LOAD_FP;
                    when "110" =>  -- C.SW
                        expanded := lw_imm(11 downto 5) & rb_c & ra_c & "010"
                                    & lw_imm(4 downto 0) & OPC_STORE;
                    when "111" =>  -- C.FSW
                        expanded := lw_imm(11 downto 5) & rb_c & ra_c & "010"
                                    & lw_imm(4 downto 0) & OPC_STOREFP;
                    when others =>  -- C.FLD, C.FSD, reserved
                        bad := '1';
                end case;

            when "01" =>
                case funct3 is
                    when "000" =>  -- C.NOP / C.ADDI
                        expanded := imm12 & rd & "000" & rd & OPC_OP_IMM;
                    when "001" =>  -- C.JAL
                        expanded := joff(20) & joff(10 downto 1) & joff(11)
                                    & joff(19 downto 12) & X1 & OPC_JAL;
                    when "010" =>  -- C.LI
                        expanded := imm12 & X0 & "000" & rd & OPC_OP_IMM;
                    when "011" =>  -- C.ADDI16SP / C.LUI
                        if imm6 = "000000" then
                            bad := '1';
                        elsif rd = X2 then
                            expanded := sp_imm & X2 & "000" & X2 & OPC_OP_IMM;
                        else
                            expanded := imm20 & rd & OPC_LUI;
                        end if;
                    when "100" =>
                        case sel_alu is
                            when "00" =>  -- C.SRLI
                                bad := ci(12);
                                expanded := "0000000" & rs2 & ra_c & "101"
                                            & ra_c & OPC_OP_IMM;
                            when "01" =>  -- C.SRAI
                                bad := ci(12);
                                expanded := "0100000" & rs2 & ra_c & "101"
                                            & ra_c & OPC_OP_IMM;
                            when "10" =>  -- C.ANDI
                                expanded := imm12 & ra_c & "111" & ra_c & OPC_OP_IMM;
                            when others =>
                                bad := ci(12);  -- RV64 / reserved when set
                                case sel_op is
                                    when "00" =>  -- C.SUB
                                        expanded := "0100000" & rb_c & ra_c & "000"
                                                    & ra_c & OPC_OP;
                                    when "01" =>  -- C.XOR
                                        expanded := "0000000" & rb_c & ra_c & "100"
                                                    & ra_c & OPC_OP;
                                    when "10" =>  -- C.OR
                                        expanded := "0000000" & rb_c & ra_c & "110"
                                                    & ra_c & OPC_OP;
                                    when others =>  -- C.AND
                                        expanded := "0000000" & rb_c & ra_c & "111"
                                                    & ra_c & OPC_OP;
                                end case;
                        end case;
                    when "101" =>  -- C.J
                        expanded := joff(20) & joff(10 downto 1) & joff(11)
                                    & joff(19 downto 12) & X0 & OPC_JAL;
                    when "110" =>  -- C.BEQZ
                        expanded := boff(12) & boff(10 downto 5) & X0 & ra_c & "000"
                                    & boff(4 downto 1) & boff(11) & OPC_BRANCH;
                    when others =>  -- C.BNEZ
                        expanded := boff(12) & boff(10 downto 5) & X0 & ra_c & "001"
                                    & boff(4 downto 1) & boff(11) & OPC_BRANCH;
                end case;

            when "10" =>
                case funct3 is
                    when "000" =>  -- C.SLLI
                        bad := ci(12);
                        expanded := "0000000" & rs2 & rd & "001" & rd & OPC_OP_IMM;
                    when "010" =>  -- C.LWSP
                        if rd = X0 then
                            bad := '1';
                        else
                            expanded := lwsp_imm & X2 & "010" & rd & OPC_LOAD;
                        end if;
                    when "011" =>  -- C.FLWSP (f0 is a legal destination)
                        expanded := lwsp_imm & X2 & "010" & rd & OPC_LOAD_FP;
                    when "100" =>
                        if ci(12) = '0' then
                            if rs2 /= X0 then  -- C.MV
                                expanded := "0000000" & rs2 & X0 & "000" & rd & OPC_OP;
                            elsif rd /= X0 then  -- C.JR
                                expanded := x"000" & rd & "000" & X0 & OPC_JALR;
                            else
                                bad := '1';
                            end if;
                        else
                            if rs2 /= X0 then  -- C.ADD
                                expanded := "0000000" & rs2 & rd & "000" & rd & OPC_OP;
                            elsif rd /= X0 then  -- C.JALR
                                expanded := x"000" & rd & "000" & X1 & OPC_JALR;
                            else  -- C.EBREAK
                                expanded := x"00100073";
                            end if;
                        end if;
                    when "110" =>  -- C.SWSP
                        expanded := swsp_imm(11 downto 5) & rs2 & X2 & "010"
                                    & swsp_imm(4 downto 0) & OPC_STORE;
                    when "111" =>  -- C.FSWSP
                        expanded := swsp_imm(11 downto 5) & rs2 & X2 & "010"
                                    & swsp_imm(4 downto 0) & OPC_STOREFP;
                    when others =>  -- C.FLDSP, C.FSDSP
                        bad := '1';
                end case;

            when others =>  -- 32-bit instruction
                expanded := instr_in;
        end case;

        if bad = '1' then
            expanded := (others => '0');
        end if;

        instr_out <= expanded;
        illegal_c <= bad;

        if quadrant = "11" then
            is_compressed <= '0';
            raw_instr     <= instr_in;
        else
            is_compressed <= '1';
            raw_instr     <= x"0000" & ci;
        end if;
    end process;

end rtl;
