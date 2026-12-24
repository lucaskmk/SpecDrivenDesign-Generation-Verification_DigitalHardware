library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decoder is
    port(
        instr : in std_logic_vector(31 downto 0);
        c_illegal : in std_logic;
        frm : in std_logic_vector(2 downto 0);
        fs_off : in std_logic;
        rs1 : out std_logic_vector(4 downto 0);
        rs2 : out std_logic_vector(4 downto 0);
        rs3 : out std_logic_vector(4 downto 0);
        rd : out std_logic_vector(4 downto 0);
        imm : out std_logic_vector(31 downto 0);
        rm : out std_logic_vector(2 downto 0);
        rs1_int_used : out std_logic;
        rs2_int_used : out std_logic;
        rs1_fp_used : out std_logic;
        rs2_fp_used : out std_logic;
        rs3_fp_used : out std_logic;
        reg_write : out std_logic;
        fp_write : out std_logic;
        mem_read : out std_logic;
        mem_write : out std_logic;
        src_a_pc : out std_logic;
        src_b_imm : out std_logic;
        is_branch : out std_logic;
        is_jal : out std_logic;
        is_jalr : out std_logic;
        use_div : out std_logic;
        use_fpu_addmul : out std_logic;
        use_fpu_divsqrt : out std_logic;
        use_fpu_convcmp : out std_logic;
        is_csr : out std_logic;
        is_ecall : out std_logic;
        is_ebreak : out std_logic;
        is_mret : out std_logic;
        is_system_serial : out std_logic;
        illegal : out std_logic
    );
end decoder;

architecture rtl of decoder is
begin

    -- Unconditional field extraction
    rs1 <= instr(19 downto 15);
    rs2 <= instr(24 downto 20);
    rs3 <= instr(31 downto 27);
    rd  <= instr(11 downto 7);

    -- Immediate generation, selected by opcode only
    imm_proc : process(instr)
        variable op : std_logic_vector(6 downto 0);
        variable s_raw : std_logic_vector(11 downto 0);
        variable b_raw : std_logic_vector(12 downto 0);
        variable j_raw : std_logic_vector(20 downto 0);
    begin
        op := instr(6 downto 0);
        s_raw := instr(31 downto 25) & instr(11 downto 7);
        b_raw := instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0';
        j_raw := instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0';
        case op is
            when "0100011" | "0100111" =>
                imm <= std_logic_vector(resize(signed(s_raw), 32));
            when "1100011" =>
                imm <= std_logic_vector(resize(signed(b_raw), 32));
            when "0110111" | "0010111" =>
                imm <= instr(31 downto 12) & x"000";
            when "1101111" =>
                imm <= std_logic_vector(resize(signed(j_raw), 32));
            when others =>
                imm <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        end case;
    end process;

    -- Classification and control flags
    dec_proc : process(instr, c_illegal, frm, fs_off)
        variable op : std_logic_vector(6 downto 0);
        variable f3 : std_logic_vector(2 downto 0);
        variable f7 : std_logic_vector(6 downto 0);
        variable r2 : std_logic_vector(4 downto 0);
        variable rm_v : std_logic_vector(2 downto 0);
        variable rd_nz : std_logic;
        variable legal : boolean;
        variable is_fp : boolean;
        variable rounded : boolean;
        variable v_1i, v_2i, v_1f, v_2f, v_3f : std_logic;
        variable v_rw, v_fw, v_mr, v_mw, v_apc, v_bim : std_logic;
        variable v_br, v_jal, v_jalr, v_div, v_am, v_ds, v_cc : std_logic;
        variable v_csr, v_ecall, v_ebreak, v_mret : std_logic;
        variable bad : boolean;
    begin
        op := instr(6 downto 0);
        f3 := instr(14 downto 12);
        f7 := instr(31 downto 25);
        r2 := instr(24 downto 20);

        if f3 = "111" then
            rm_v := frm;
        else
            rm_v := f3;
        end if;

        if instr(11 downto 7) /= "00000" then
            rd_nz := '1';
        else
            rd_nz := '0';
        end if;

        legal := false;
        is_fp := false;
        rounded := false;
        v_1i := '0'; v_2i := '0'; v_1f := '0'; v_2f := '0'; v_3f := '0';
        v_rw := '0'; v_fw := '0'; v_mr := '0'; v_mw := '0';
        v_apc := '0'; v_bim := '0';
        v_br := '0'; v_jal := '0'; v_jalr := '0';
        v_div := '0'; v_am := '0'; v_ds := '0'; v_cc := '0';
        v_csr := '0'; v_ecall := '0'; v_ebreak := '0'; v_mret := '0';

        case op is
            when "0110111" =>  -- LUI
                legal := true;
                v_rw := rd_nz; v_bim := '1';

            when "0010111" =>  -- AUIPC
                legal := true;
                v_rw := rd_nz; v_apc := '1'; v_bim := '1';

            when "1101111" =>  -- JAL
                legal := true;
                v_rw := rd_nz; v_apc := '1'; v_bim := '1'; v_jal := '1';

            when "1100111" =>  -- JALR
                if f3 = "000" then
                    legal := true;
                    v_1i := '1'; v_rw := rd_nz; v_bim := '1'; v_jalr := '1';
                end if;

            when "1100011" =>  -- BRANCH
                if f3 /= "010" and f3 /= "011" then
                    legal := true;
                    v_1i := '1'; v_2i := '1'; v_apc := '1'; v_bim := '1'; v_br := '1';
                end if;

            when "0000011" =>  -- LOAD
                if f3 = "000" or f3 = "001" or f3 = "010" or f3 = "100" or f3 = "101" then
                    legal := true;
                    v_1i := '1'; v_rw := rd_nz; v_mr := '1'; v_bim := '1';
                end if;

            when "0100011" =>  -- STORE
                if f3 = "000" or f3 = "001" or f3 = "010" then
                    legal := true;
                    v_1i := '1'; v_2i := '1'; v_mw := '1'; v_bim := '1';
                end if;

            when "0010011" =>  -- OP-IMM
                case f3 is
                    when "001" =>
                        case f7 is
                            when "0000000" | "0100100" | "0110100" | "0010100" =>
                                legal := true;
                            when "0110000" =>
                                if r2 = "00000" or r2 = "00001" or r2 = "00010"
                                   or r2 = "00100" or r2 = "00101" then
                                    legal := true;
                                end if;
                            when others =>
                                null;
                        end case;
                    when "101" =>
                        case f7 is
                            when "0000000" | "0100000" | "0110000" | "0100100" =>
                                legal := true;
                            when "0010100" =>
                                if r2 = "00111" then
                                    legal := true;
                                end if;
                            when "0110100" =>
                                if r2 = "11000" then
                                    legal := true;
                                end if;
                            when others =>
                                null;
                        end case;
                    when others =>
                        legal := true;
                end case;
                if legal then
                    v_1i := '1'; v_rw := rd_nz; v_bim := '1';
                end if;

            when "0110011" =>  -- OP
                case f7 is
                    when "0000000" =>
                        legal := true;
                    when "0100000" =>
                        if f3 = "000" or f3 = "101" or f3 = "100" or f3 = "110" or f3 = "111" then
                            legal := true;
                        end if;
                    when "0000001" =>
                        legal := true;
                        if f3(2) = '1' then
                            v_div := '1';
                        end if;
                    when "0010000" =>
                        if f3 = "010" or f3 = "100" or f3 = "110" then
                            legal := true;
                        end if;
                    when "0000101" =>
                        if f3(2) = '1' then
                            legal := true;
                        end if;
                    when "0000100" =>
                        if f3 = "100" and r2 = "00000" then
                            legal := true;
                        end if;
                    when "0110000" | "0100100" =>
                        if f3 = "001" or f3 = "101" then
                            legal := true;
                        end if;
                    when "0110100" | "0010100" =>
                        if f3 = "001" then
                            legal := true;
                        end if;
                    when "0000111" =>
                        if f3 = "101" or f3 = "111" then
                            legal := true;
                        end if;
                    when others =>
                        null;
                end case;
                if legal then
                    v_1i := '1'; v_2i := '1'; v_rw := rd_nz;
                end if;

            when "0001111" =>  -- FENCE: NOP
                legal := true;

            when "0000111" =>  -- FLW
                if f3 = "010" then
                    legal := true; is_fp := true;
                    v_1i := '1'; v_fw := '1'; v_mr := '1'; v_bim := '1';
                end if;

            when "0100111" =>  -- FSW
                if f3 = "010" then
                    legal := true; is_fp := true;
                    v_1i := '1'; v_2f := '1'; v_mw := '1'; v_bim := '1';
                end if;

            when "1000011" | "1000111" | "1001011" | "1001111" =>  -- FMA
                if instr(26 downto 25) = "00" then
                    legal := true; is_fp := true; rounded := true;
                    v_1f := '1'; v_2f := '1'; v_3f := '1'; v_fw := '1'; v_am := '1';
                end if;

            when "1010011" =>  -- OP-FP
                case f7 is
                    when "0000000" | "0000100" | "0001000" =>
                        legal := true; rounded := true;
                        v_1f := '1'; v_2f := '1'; v_fw := '1'; v_am := '1';
                    when "0001100" =>
                        legal := true; rounded := true;
                        v_1f := '1'; v_2f := '1'; v_fw := '1'; v_ds := '1';
                    when "0101100" =>
                        if r2 = "00000" then
                            legal := true; rounded := true;
                            v_1f := '1'; v_fw := '1'; v_ds := '1';
                        end if;
                    when "0010000" =>
                        if f3 = "000" or f3 = "001" or f3 = "010" then
                            legal := true;
                            v_1f := '1'; v_2f := '1'; v_fw := '1'; v_cc := '1';
                        end if;
                    when "0010100" =>
                        if f3 = "000" or f3 = "001" then
                            legal := true;
                            v_1f := '1'; v_2f := '1'; v_fw := '1'; v_cc := '1';
                        end if;
                    when "1010000" =>
                        if f3 = "000" or f3 = "001" or f3 = "010" then
                            legal := true;
                            v_1f := '1'; v_2f := '1'; v_rw := rd_nz; v_cc := '1';
                        end if;
                    when "1100000" =>
                        if r2 = "00000" or r2 = "00001" then
                            legal := true; rounded := true;
                            v_1f := '1'; v_rw := rd_nz; v_cc := '1';
                        end if;
                    when "1101000" =>
                        if r2 = "00000" or r2 = "00001" then
                            legal := true; rounded := true;
                            v_1i := '1'; v_fw := '1'; v_cc := '1';
                        end if;
                    when "1110000" =>
                        if r2 = "00000" and (f3 = "000" or f3 = "001") then
                            legal := true;
                            v_1f := '1'; v_rw := rd_nz; v_cc := '1';
                        end if;
                    when "1111000" =>
                        if r2 = "00000" and f3 = "000" then
                            legal := true;
                            v_1i := '1'; v_fw := '1'; v_cc := '1';
                        end if;
                    when others =>
                        null;
                end case;
                if legal then
                    is_fp := true;
                end if;

            when "1110011" =>  -- SYSTEM
                case f3 is
                    when "001" | "010" | "011" =>
                        legal := true;
                        v_1i := '1'; v_rw := rd_nz; v_csr := '1';
                    when "101" | "110" | "111" =>
                        legal := true;
                        v_rw := rd_nz; v_csr := '1';
                    when "000" =>
                        if instr = x"00000073" then
                            legal := true; v_ecall := '1';
                        elsif instr = x"00100073" then
                            legal := true; v_ebreak := '1';
                        elsif instr = x"30200073" then
                            legal := true; v_mret := '1';
                        end if;
                    when others =>
                        null;
                end case;

            when others =>
                null;
        end case;

        bad := (c_illegal = '1') or (not legal);
        if is_fp and fs_off = '1' then
            bad := true;
        end if;
        if rounded and (rm_v = "101" or rm_v = "110" or rm_v = "111") then
            bad := true;
        end if;

        if bad then
            v_1i := '0'; v_2i := '0'; v_1f := '0'; v_2f := '0'; v_3f := '0';
            v_rw := '0'; v_fw := '0'; v_mr := '0'; v_mw := '0';
            v_apc := '0'; v_bim := '0';
            v_br := '0'; v_jal := '0'; v_jalr := '0';
            v_div := '0'; v_am := '0'; v_ds := '0'; v_cc := '0';
            v_csr := '0'; v_ecall := '0'; v_ebreak := '0'; v_mret := '0';
            illegal <= '1';
        else
            illegal <= '0';
        end if;

        rm <= rm_v;
        rs1_int_used <= v_1i;
        rs2_int_used <= v_2i;
        rs1_fp_used <= v_1f;
        rs2_fp_used <= v_2f;
        rs3_fp_used <= v_3f;
        reg_write <= v_rw;
        fp_write <= v_fw;
        mem_read <= v_mr;
        mem_write <= v_mw;
        src_a_pc <= v_apc;
        src_b_imm <= v_bim;
        is_branch <= v_br;
        is_jal <= v_jal;
        is_jalr <= v_jalr;
        use_div <= v_div;
        use_fpu_addmul <= v_am;
        use_fpu_divsqrt <= v_ds;
        use_fpu_convcmp <= v_cc;
        is_csr <= v_csr;
        is_ecall <= v_ecall;
        is_ebreak <= v_ebreak;
        is_mret <= v_mret;
        is_system_serial <= v_csr or v_ecall or v_ebreak or v_mret;
    end process;

end rtl;
