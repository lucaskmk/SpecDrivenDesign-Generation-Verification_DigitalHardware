library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity instruction_decoder is
    port(
        valid         : in  std_logic;
        instr         : in  std_logic_vector(31 downto 0);
        rs1_index     : out std_logic_vector(4 downto 0);
        rs2_index     : out std_logic_vector(4 downto 0);
        rd_index      : out std_logic_vector(4 downto 0);
        uses_rs1      : out std_logic;
        uses_rs2      : out std_logic;
        immediate     : out std_logic_vector(31 downto 0);
        reg_write     : out std_logic;
        mem_read      : out std_logic;
        mem_write     : out std_logic;
        mem_width     : out std_logic_vector(1 downto 0);
        load_unsigned : out std_logic;
        is_div        : out std_logic
    );
end entity instruction_decoder;

architecture rtl of instruction_decoder is
begin
    rs1_index <= instr(19 downto 15);
    rs2_index <= instr(24 downto 20);
    rd_index  <= instr(11 downto 7);

    decode : process(all)
        variable opcode    : std_logic_vector(6 downto 0);
        variable funct3    : std_logic_vector(2 downto 0);
        variable funct7    : std_logic_vector(6 downto 0);
        variable rs2_field : std_logic_vector(4 downto 0);
        variable supported : boolean;
        variable unary_op  : boolean;
        variable imm_s     : std_logic_vector(11 downto 0);
        variable imm_b     : std_logic_vector(12 downto 0);
        variable imm_j     : std_logic_vector(20 downto 0);
    begin
        opcode    := instr(6 downto 0);
        funct3    := instr(14 downto 12);
        funct7    := instr(31 downto 25);
        rs2_field := instr(24 downto 20);
        imm_s := instr(31 downto 25) & instr(11 downto 7);
        imm_b := instr(31) & instr(7) & instr(30 downto 25) &
                 instr(11 downto 8) & '0';
        imm_j := instr(31) & instr(19 downto 12) & instr(20) &
                 instr(30 downto 21) & '0';

        uses_rs1      <= '0';
        uses_rs2      <= '0';
        immediate     <= (others => '0');
        reg_write     <= '0';
        mem_read      <= '0';
        mem_write     <= '0';
        mem_width     <= "00";
        load_unsigned <= '0';
        is_div        <= '0';

        supported := false;
        unary_op  := false;

        if valid = '1' then
            case opcode is
                when "0110111" | "0010111" =>
                    reg_write <= '1';
                    immediate <= instr(31 downto 12) & x"000";

                when "1101111" =>
                    reg_write <= '1';
                    immediate <= std_logic_vector(resize(signed(imm_j), 32));

                when "1100111" =>
                    if funct3 = "000" then
                        uses_rs1  <= '1';
                        reg_write <= '1';
                        immediate <= std_logic_vector(
                            resize(signed(instr(31 downto 20)), 32));
                    end if;

                when "1100011" =>
                    case funct3 is
                        when "000" | "001" | "100" | "101" | "110" | "111" =>
                            uses_rs1  <= '1';
                            uses_rs2  <= '1';
                            immediate <= std_logic_vector(resize(signed(imm_b), 32));
                        when others =>
                            null;
                    end case;

                when "0000011" =>
                    case funct3 is
                        when "000" | "001" | "010" | "100" | "101" =>
                            uses_rs1  <= '1';
                            reg_write <= '1';
                            mem_read  <= '1';
                            immediate <= std_logic_vector(
                                resize(signed(instr(31 downto 20)), 32));
                            case funct3 is
                                when "001" | "101" =>
                                    mem_width <= "01";
                                when "010" =>
                                    mem_width <= "10";
                                when others =>
                                    mem_width <= "00";
                            end case;
                            if funct3 = "100" or funct3 = "101" then
                                load_unsigned <= '1';
                            end if;
                        when others =>
                            null;
                    end case;

                when "0100011" =>
                    case funct3 is
                        when "000" | "001" | "010" =>
                            uses_rs1  <= '1';
                            uses_rs2  <= '1';
                            mem_write <= '1';
                            immediate <= std_logic_vector(resize(signed(imm_s), 32));
                            case funct3 is
                                when "001" =>
                                    mem_width <= "01";
                                when "010" =>
                                    mem_width <= "10";
                                when others =>
                                    mem_width <= "00";
                            end case;
                        when others =>
                            null;
                    end case;

                when "0110011" =>
                    case funct7 is
                        when "0000000" | "0000001" =>
                            supported := true;

                        when "0100000" =>
                            case funct3 is
                                when "000" | "100" | "101" | "110" | "111" =>
                                    supported := true;
                                when others =>
                                    null;
                            end case;

                        when "0010000" =>
                            if funct3 = "010" or funct3 = "100" or
                               funct3 = "110" then
                                supported := true;
                            end if;

                        when "0000101" =>
                            if funct3 = "100" or funct3 = "101" or
                               funct3 = "110" or funct3 = "111" then
                                supported := true;
                            end if;

                        when "0000100" =>
                            if funct3 = "100" and rs2_field = "00000" then
                                supported := true;
                                unary_op := true;
                            end if;

                        when "0110000" | "0100100" =>
                            if funct3 = "001" or funct3 = "101" then
                                supported := true;
                            end if;

                        when "0110100" | "0010100" =>
                            if funct3 = "001" then
                                supported := true;
                            end if;

                        when "0000111" =>
                            if funct3 = "101" or funct3 = "111" then
                                supported := true;
                            end if;

                        when others =>
                            null;
                    end case;

                    if supported then
                        uses_rs1  <= '1';
                        reg_write <= '1';
                        if not unary_op then
                            uses_rs2 <= '1';
                        end if;
                        if funct7 = "0000001" and funct3(2) = '1' then
                            is_div <= '1';
                        end if;
                    end if;

                when "0010011" =>
                    case funct3 is
                        when "000" | "010" | "011" | "100" | "110" | "111" =>
                            supported := true;

                        when "001" =>
                            case funct7 is
                                when "0000000" | "0100100" | "0110100" | "0010100" =>
                                    supported := true;
                                when "0110000" =>
                                    case rs2_field is
                                        when "00000" | "00001" | "00010" |
                                             "00100" | "00101" =>
                                            supported := true;
                                        when others =>
                                            null;
                                    end case;
                                when others =>
                                    null;
                            end case;

                        when "101" =>
                            case funct7 is
                                when "0000000" | "0100000" | "0110000" | "0100100" =>
                                    supported := true;
                                when "0010100" =>
                                    if rs2_field = "00111" then
                                        supported := true;
                                    end if;
                                when "0110100" =>
                                    if rs2_field = "11000" then
                                        supported := true;
                                    end if;
                                when others =>
                                    null;
                            end case;

                        when others =>
                            null;
                    end case;

                    if supported then
                        uses_rs1  <= '1';
                        reg_write <= '1';
                        immediate <= std_logic_vector(
                            resize(signed(instr(31 downto 20)), 32));
                    end if;

                when others =>
                    null;
            end case;
        end if;
    end process decode;
end architecture rtl;
