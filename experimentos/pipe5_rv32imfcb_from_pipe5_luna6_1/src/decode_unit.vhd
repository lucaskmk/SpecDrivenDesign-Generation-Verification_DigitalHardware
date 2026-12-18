library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity decode_unit is
    port(
        instr       : in  std_logic_vector(31 downto 0);
        valid       : in  std_logic;
        rs1_addr    : out std_logic_vector(4 downto 0);
        rs2_addr    : out std_logic_vector(4 downto 0);
        rs3_addr    : out std_logic_vector(4 downto 0);
        rd_addr     : out std_logic_vector(4 downto 0);
        imm_i       : out std_logic_vector(31 downto 0);
        imm_s       : out std_logic_vector(31 downto 0);
        uses_x_rs1  : out std_logic;
        uses_x_rs2  : out std_logic;
        uses_f_rs1  : out std_logic;
        uses_f_rs2  : out std_logic;
        uses_f_rs3  : out std_logic;
        writes_fp   : out std_logic;
        is_load     : out std_logic;
        is_fp_load  : out std_logic;
        is_csr      : out std_logic;
        is_fp       : out std_logic;
        recognized  : out std_logic
    );
end decode_unit;

architecture rtl of decode_unit is
begin
    process(all)
        variable op          : std_logic_vector(6 downto 0);
        variable f3          : std_logic_vector(2 downto 0);
        variable f7          : std_logic_vector(6 downto 0);
        variable rs1_field   : std_logic_vector(4 downto 0);
        variable rs2_field   : std_logic_vector(4 downto 0);
        variable csr_addr    : std_logic_vector(11 downto 0);
        variable rec         : std_logic;
        variable x1_use      : std_logic;
        variable x2_use      : std_logic;
        variable f1_use      : std_logic;
        variable f2_use      : std_logic;
        variable f3_use      : std_logic;
        variable fp_write    : std_logic;
        variable load_int    : std_logic;
        variable load_fp     : std_logic;
        variable csr_access  : std_logic;
        variable fp_class    : std_logic;
        variable csr_known   : boolean;
        variable csr_ro      : boolean;
        variable csr_wr_req  : boolean;
    begin
        rs1_addr   <= (others => '0');
        rs2_addr   <= (others => '0');
        rs3_addr   <= (others => '0');
        rd_addr    <= (others => '0');
        imm_i      <= (others => '0');
        imm_s      <= (others => '0');
        uses_x_rs1 <= '0';
        uses_x_rs2 <= '0';
        uses_f_rs1 <= '0';
        uses_f_rs2 <= '0';
        uses_f_rs3 <= '0';
        writes_fp  <= '0';
        is_load    <= '0';
        is_fp_load <= '0';
        is_csr     <= '0';
        is_fp      <= '0';
        recognized <= '0';

        op         := instr(6 downto 0);
        f3         := instr(14 downto 12);
        f7         := instr(31 downto 25);
        rs1_field  := instr(19 downto 15);
        rs2_field  := instr(24 downto 20);
        csr_addr   := instr(31 downto 20);

        rec        := '0';
        x1_use     := '0';
        x2_use     := '0';
        f1_use     := '0';
        f2_use     := '0';
        f3_use     := '0';
        fp_write   := '0';
        load_int   := '0';
        load_fp    := '0';
        csr_access := '0';
        fp_class   := '0';

        if valid = '1' then
            rs1_addr <= instr(19 downto 15);
            rs2_addr <= instr(24 downto 20);
            rs3_addr <= instr(31 downto 27);
            rd_addr  <= instr(11 downto 7);
            imm_i    <= std_logic_vector(resize(signed(instr(31 downto 20)), 32));
            imm_s    <= std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));

            case op is
                when "0110111" | "0010111" | "1101111" =>
                    rec := '1';

                when "1100111" =>
                    if f3 = "000" then
                        rec    := '1';
                        x1_use := '1';
                    end if;

                when "1100011" =>
                    if f3 = "000" or f3 = "001" or
                       f3 = "100" or f3 = "101" or
                       f3 = "110" or f3 = "111" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    end if;

                when "0000011" =>
                    if f3 = "000" or f3 = "001" or f3 = "010" or
                       f3 = "100" or f3 = "101" then
                        rec      := '1';
                        x1_use   := '1';
                        load_int := '1';
                    end if;

                when "0100011" =>
                    if f3 = "000" or f3 = "001" or f3 = "010" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    end if;

                when "0010011" =>
                    case f3 is
                        when "000" | "010" | "011" | "100" | "110" | "111" =>
                            rec    := '1';
                            x1_use := '1';

                        when "001" =>
                            if f7 = "0000000" then
                                rec    := '1';
                                x1_use := '1';
                            elsif f7 = "0110000" and
                                  (rs2_field = "00000" or rs2_field = "00001" or
                                   rs2_field = "00010" or rs2_field = "00100" or
                                   rs2_field = "00101") then
                                rec    := '1';
                                x1_use := '1';
                            elsif f7 = "0100100" or
                                  f7 = "0110100" or
                                  f7 = "0010100" then
                                rec    := '1';
                                x1_use := '1';
                            end if;

                        when "101" =>
                            if f7 = "0000000" or f7 = "0100000" or
                               f7 = "0110000" or f7 = "0100100" then
                                rec    := '1';
                                x1_use := '1';
                            elsif f7 = "0010100" and rs2_field = "00111" then
                                rec    := '1';
                                x1_use := '1';
                            elsif f7 = "0110100" and rs2_field = "11000" then
                                rec    := '1';
                                x1_use := '1';
                            end if;

                        when others =>
                            null;
                    end case;

                when "0110011" =>
                    if f7 = "0000000" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0100000" and
                          (f3 = "000" or f3 = "100" or f3 = "101" or
                           f3 = "110" or f3 = "111") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0000001" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0010000" and
                          (f3 = "010" or f3 = "100" or f3 = "110") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0000101" and
                          (f3 = "100" or f3 = "101" or
                           f3 = "110" or f3 = "111") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0000100" and f3 = "100" and rs2_field = "00000" then
                        rec    := '1';
                        x1_use := '1';
                    elsif f7 = "0110000" and (f3 = "001" or f3 = "101") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0100100" and (f3 = "001" or f3 = "101") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0110100" and f3 = "001" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0010100" and f3 = "001" then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    elsif f7 = "0000111" and (f3 = "101" or f3 = "111") then
                        rec    := '1';
                        x1_use := '1';
                        x2_use := '1';
                    end if;

                when "0001111" =>
                    if f3 = "000" then
                        rec := '1';
                    end if;

                when "0000111" =>
                    if f3 = "010" then
                        rec     := '1';
                        x1_use  := '1';
                        fp_write := '1';
                        load_fp := '1';
                        fp_class := '1';
                    end if;

                when "0100111" =>
                    if f3 = "010" then
                        rec      := '1';
                        x1_use   := '1';
                        f2_use   := '1';
                        fp_class := '1';
                    end if;

                when "1000011" | "1000111" | "1001011" | "1001111" =>
                    if instr(26 downto 25) = "00" and
                       (f3 = "000" or f3 = "001" or f3 = "010" or
                        f3 = "011" or f3 = "100" or f3 = "111") then
                        rec      := '1';
                        f1_use   := '1';
                        f2_use   := '1';
                        f3_use   := '1';
                        fp_write := '1';
                        fp_class := '1';
                    end if;

                when "1010011" =>
                    case f7 is
                        when "0000000" | "0000100" | "0001000" | "0001100" =>
                            if f3 = "000" or f3 = "001" or f3 = "010" or
                               f3 = "011" or f3 = "100" or f3 = "111" then
                                rec      := '1';
                                f1_use   := '1';
                                f2_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when "0101100" =>
                            if rs2_field = "00000" and
                               (f3 = "000" or f3 = "001" or f3 = "010" or
                                f3 = "011" or f3 = "100" or f3 = "111") then
                                rec      := '1';
                                f1_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when "0010000" =>
                            if f3 = "000" or f3 = "001" or f3 = "010" then
                                rec      := '1';
                                f1_use   := '1';
                                f2_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when "0010100" =>
                            if f3 = "000" or f3 = "001" then
                                rec      := '1';
                                f1_use   := '1';
                                f2_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when "1010000" =>
                            if f3 = "000" or f3 = "001" or f3 = "010" then
                                rec      := '1';
                                f1_use   := '1';
                                f2_use   := '1';
                                fp_class := '1';
                            end if;

                        when "1100000" =>
                            if (rs2_field = "00000" or rs2_field = "00001") and
                               (f3 = "000" or f3 = "001" or f3 = "010" or
                                f3 = "011" or f3 = "100" or f3 = "111") then
                                rec      := '1';
                                f1_use   := '1';
                                fp_class := '1';
                            end if;

                        when "1101000" =>
                            if (rs2_field = "00000" or rs2_field = "00001") and
                               (f3 = "000" or f3 = "001" or f3 = "010" or
                                f3 = "011" or f3 = "100" or f3 = "111") then
                                rec      := '1';
                                x1_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when "1110000" =>
                            if rs2_field = "00000" and (f3 = "000" or f3 = "001") then
                                rec      := '1';
                                f1_use   := '1';
                                fp_class := '1';
                            end if;

                        when "1111000" =>
                            if rs2_field = "00000" and f3 = "000" then
                                rec      := '1';
                                x1_use   := '1';
                                fp_write := '1';
                                fp_class := '1';
                            end if;

                        when others =>
                            null;
                    end case;

                when "1110011" =>
                    if f3 = "000" then
                        if instr = x"00000073" or
                           instr = x"00100073" or
                           instr = x"30200073" then
                            rec := '1';
                        end if;
                    elsif f3 = "001" or f3 = "010" or f3 = "011" or
                          f3 = "101" or f3 = "110" or f3 = "111" then
                        csr_known := false;
                        csr_ro := false;
                        csr_wr_req := false;

                        case csr_addr is
                            when x"001" | x"002" | x"003" |
                                 x"300" | x"301" | x"305" |
                                 x"340" | x"341" | x"342" | x"343" |
                                 x"B00" | x"B02" | x"B80" | x"B82" |
                                 x"C00" | x"C02" | x"C80" | x"C82" |
                                 x"F14" =>
                                csr_known := true;
                            when others =>
                                null;
                        end case;

                        if csr_addr = x"C00" or csr_addr = x"C02" or
                           csr_addr = x"C80" or csr_addr = x"C82" or
                           csr_addr = x"F14" then
                            csr_ro := true;
                        end if;

                        if f3 = "001" or f3 = "101" then
                            csr_wr_req := true;
                        elsif (f3 = "010" or f3 = "011") and rs1_field /= "00000" then
                            csr_wr_req := true;
                        elsif (f3 = "110" or f3 = "111") and rs1_field /= "00000" then
                            csr_wr_req := true;
                        end if;

                        if csr_known and not (csr_ro and csr_wr_req) then
                            rec        := '1';
                            csr_access := '1';
                            if f3 = "001" or f3 = "010" or f3 = "011" then
                                x1_use := '1';
                            end if;
                        end if;
                    end if;

                when others =>
                    null;
            end case;

            uses_x_rs1 <= x1_use;
            uses_x_rs2 <= x2_use;
            uses_f_rs1 <= f1_use;
            uses_f_rs2 <= f2_use;
            uses_f_rs3 <= f3_use;
            writes_fp  <= fp_write;
            is_load    <= load_int;
            is_fp_load <= load_fp;
            is_csr     <= csr_access;
            is_fp      <= fp_class;
            recognized <= rec;
        end if;
    end process;
end architecture rtl;
