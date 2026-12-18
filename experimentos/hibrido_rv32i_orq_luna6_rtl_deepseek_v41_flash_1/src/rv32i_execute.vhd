library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity rv32i_execute is
    port(
        pc              : in  std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        rs1_data        : in  std_logic_vector(31 downto 0);
        rs2_data        : in  std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0);
        rs1_addr        : out std_logic_vector(4 downto 0);
        rs2_addr        : out std_logic_vector(4 downto 0);
        rd_addr         : out std_logic_vector(4 downto 0);
        rd_data         : out std_logic_vector(31 downto 0);
        rd_write        : out std_logic;
        next_pc         : out std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0)
    );
end rv32i_execute;

architecture rtl of rv32i_execute is

    signal opcode   : std_logic_vector(6 downto 0);
    signal funct3   : std_logic_vector(2 downto 0);
    signal funct7   : std_logic_vector(6 downto 0);
    signal imm_i    : std_logic_vector(31 downto 0);
    signal imm_s    : std_logic_vector(31 downto 0);
    signal imm_b    : std_logic_vector(31 downto 0);
    signal imm_u    : std_logic_vector(31 downto 0);
    signal imm_j    : std_logic_vector(31 downto 0);
    signal pc_plus4 : std_logic_vector(31 downto 0);

begin

    -- Instruction field extraction
    opcode <= instr_data(6 downto 0);
    funct3 <= instr_data(14 downto 12);
    funct7 <= instr_data(31 downto 25);

    rs1_addr <= instr_data(19 downto 15);
    rs2_addr <= instr_data(24 downto 20);
    rd_addr  <= instr_data(11 downto 7);

    -- Immediate construction (signed immediates sign-extended to 32 bits)
    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));

    imm_s <= std_logic_vector(resize(signed(instr_data(31 downto 25) &
                                             instr_data(11 downto 7)), 32));

    imm_b <= std_logic_vector(resize(signed(instr_data(31) &
                                             instr_data(7) &
                                             instr_data(30 downto 25) &
                                             instr_data(11 downto 8) &
                                             '0'), 32));

    imm_u <= instr_data(31 downto 12) & x"000";

    imm_j <= std_logic_vector(resize(signed(instr_data(31) &
                                             instr_data(19 downto 12) &
                                             instr_data(20) &
                                             instr_data(30 downto 21) &
                                             '0'), 32));

    pc_plus4 <= std_logic_vector(unsigned(pc) + to_unsigned(4, 32));

    -- Combinational decode / execute
    process(all)
        variable v_rd    : std_logic_vector(31 downto 0);
        variable v_wr    : std_logic;
        variable v_npc   : std_logic_vector(31 downto 0);
        variable v_daddr : std_logic_vector(31 downto 0);
        variable v_dwr   : std_logic;
        variable v_dw    : std_logic_vector(1 downto 0);
        variable v_dwd   : std_logic_vector(31 downto 0);
        variable v_alu   : std_logic_vector(31 downto 0);
        variable v_taken : std_logic;
        variable v_shamt : std_logic_vector(4 downto 0);
        variable v_byte  : std_logic_vector(7 downto 0);
        variable v_half  : std_logic_vector(15 downto 0);
    begin
        -- Defaults: unsupported encodings produce no side effects
        v_rd    := (others => '0');
        v_wr    := '0';
        v_npc   := pc_plus4;
        v_daddr := (others => '0');
        v_dwr   := '0';
        v_dw    := "10";
        v_dwd   := (others => '0');
        v_alu   := (others => '0');
        v_taken := '0';
        v_shamt := instr_data(24 downto 20);
        v_byte  := (others => '0');
        v_half  := (others => '0');

        case opcode is

            -- LUI
            when "0110111" =>
                v_rd := imm_u;
                v_wr := '1';

            -- AUIPC
            when "0010111" =>
                v_rd := std_logic_vector(unsigned(pc) + unsigned(imm_u));
                v_wr := '1';

            -- JAL
            when "1101111" =>
                v_rd  := pc_plus4;
                v_wr  := '1';
                v_npc := std_logic_vector(unsigned(pc) + unsigned(imm_j));

            -- JALR
            when "1100111" =>
                if funct3 = "000" then
                    v_rd  := pc_plus4;
                    v_wr  := '1';
                    v_npc := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                    v_npc(0) := '0';
                end if;

            -- Conditional branches
            when "1100011" =>
                case funct3 is
                    when "000" =>  -- BEQ
                        if rs1_data = rs2_data then
                            v_taken := '1';
                        end if;
                    when "001" =>  -- BNE
                        if rs1_data /= rs2_data then
                            v_taken := '1';
                        end if;
                    when "100" =>  -- BLT
                        if signed(rs1_data) < signed(rs2_data) then
                            v_taken := '1';
                        end if;
                    when "101" =>  -- BGE
                        if signed(rs1_data) >= signed(rs2_data) then
                            v_taken := '1';
                        end if;
                    when "110" =>  -- BLTU
                        if unsigned(rs1_data) < unsigned(rs2_data) then
                            v_taken := '1';
                        end if;
                    when "111" =>  -- BGEU
                        if unsigned(rs1_data) >= unsigned(rs2_data) then
                            v_taken := '1';
                        end if;
                    when others =>
                        null;
                end case;
                if v_taken = '1' then
                    v_npc := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            -- Loads
            when "0000011" =>
                case funct3 is
                    when "000" =>  -- LB
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_dw    := "00";
                        case v_daddr(1 downto 0) is
                            when "00"   => v_byte := data_read_data(7 downto 0);
                            when "01"   => v_byte := data_read_data(15 downto 8);
                            when "10"   => v_byte := data_read_data(23 downto 16);
                            when others => v_byte := data_read_data(31 downto 24);
                        end case;
                        v_rd := std_logic_vector(resize(signed(v_byte), 32));
                        v_wr := '1';
                    when "001" =>  -- LH
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_dw    := "01";
                        if v_daddr(1) = '0' then
                            v_half := data_read_data(15 downto 0);
                        else
                            v_half := data_read_data(31 downto 16);
                        end if;
                        v_rd := std_logic_vector(resize(signed(v_half), 32));
                        v_wr := '1';
                    when "010" =>  -- LW
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_dw    := "10";
                        v_rd    := data_read_data;
                        v_wr    := '1';
                    when "100" =>  -- LBU
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_dw    := "00";
                        case v_daddr(1 downto 0) is
                            when "00"   => v_byte := data_read_data(7 downto 0);
                            when "01"   => v_byte := data_read_data(15 downto 8);
                            when "10"   => v_byte := data_read_data(23 downto 16);
                            when others => v_byte := data_read_data(31 downto 24);
                        end case;
                        v_rd := std_logic_vector(resize(unsigned(v_byte), 32));
                        v_wr := '1';
                    when "101" =>  -- LHU
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_dw    := "01";
                        if v_daddr(1) = '0' then
                            v_half := data_read_data(15 downto 0);
                        else
                            v_half := data_read_data(31 downto 16);
                        end if;
                        v_rd := std_logic_vector(resize(unsigned(v_half), 32));
                        v_wr := '1';
                    when others =>
                        null;
                end case;

            -- Stores
            when "0100011" =>
                case funct3 is
                    when "000" =>  -- SB
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                        v_dw    := "00";
                        v_dwr   := '1';
                        v_dwd   := rs2_data;
                    when "001" =>  -- SH
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                        v_dw    := "01";
                        v_dwr   := '1';
                        v_dwd   := rs2_data;
                    when "010" =>  -- SW
                        v_daddr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                        v_dw    := "10";
                        v_dwr   := '1';
                        v_dwd   := rs2_data;
                    when others =>
                        null;
                end case;

            -- Register-register integer operations
            when "0110011" =>
                case funct3 is
                    when "000" =>
                        if funct7 = "0000000" then        -- ADD
                            v_alu := std_logic_vector(unsigned(rs1_data) + unsigned(rs2_data));
                            v_wr  := '1';
                        elsif funct7 = "0100000" then     -- SUB
                            v_alu := std_logic_vector(unsigned(rs1_data) - unsigned(rs2_data));
                            v_wr  := '1';
                        end if;
                    when "001" =>
                        if funct7 = "0000000" then        -- SLL
                            v_alu := std_logic_vector(shift_left(unsigned(rs1_data),
                                                                 to_integer(unsigned(rs2_data(4 downto 0)))));
                            v_wr  := '1';
                        end if;
                    when "010" =>
                        if funct7 = "0000000" then        -- SLT
                            if signed(rs1_data) < signed(rs2_data) then
                                v_alu := x"00000001";
                            else
                                v_alu := x"00000000";
                            end if;
                            v_wr := '1';
                        end if;
                    when "011" =>
                        if funct7 = "0000000" then        -- SLTU
                            if unsigned(rs1_data) < unsigned(rs2_data) then
                                v_alu := x"00000001";
                            else
                                v_alu := x"00000000";
                            end if;
                            v_wr := '1';
                        end if;
                    when "100" =>
                        if funct7 = "0000000" then        -- XOR
                            v_alu := rs1_data xor rs2_data;
                            v_wr  := '1';
                        end if;
                    when "101" =>
                        if funct7 = "0000000" then        -- SRL
                            v_alu := std_logic_vector(shift_right(unsigned(rs1_data),
                                                                  to_integer(unsigned(rs2_data(4 downto 0)))));
                            v_wr  := '1';
                        elsif funct7 = "0100000" then     -- SRA
                            v_alu := std_logic_vector(shift_right(signed(rs1_data),
                                                                  to_integer(unsigned(rs2_data(4 downto 0)))));
                            v_wr  := '1';
                        end if;
                    when "110" =>
                        if funct7 = "0000000" then        -- OR
                            v_alu := rs1_data or rs2_data;
                            v_wr  := '1';
                        end if;
                    when "111" =>
                        if funct7 = "0000000" then        -- AND
                            v_alu := rs1_data and rs2_data;
                            v_wr  := '1';
                        end if;
                    when others =>
                        null;
                end case;
                if v_wr = '1' then
                    v_rd := v_alu;
                end if;

            -- Register-immediate integer operations
            when "0010011" =>
                case funct3 is
                    when "000" =>  -- ADDI
                        v_alu := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                        v_wr  := '1';
                    when "001" =>  -- SLLI
                        if funct7 = "0000000" then
                            v_alu := std_logic_vector(shift_left(unsigned(rs1_data),
                                                                 to_integer(unsigned(v_shamt))));
                            v_wr  := '1';
                        end if;
                    when "010" =>  -- SLTI
                        if signed(rs1_data) < signed(imm_i) then
                            v_alu := x"00000001";
                        else
                            v_alu := x"00000000";
                        end if;
                        v_wr := '1';
                    when "011" =>  -- SLTIU
                        if unsigned(rs1_data) < unsigned(imm_i) then
                            v_alu := x"00000001";
                        else
                            v_alu := x"00000000";
                        end if;
                        v_wr := '1';
                    when "100" =>  -- XORI
                        v_alu := rs1_data xor imm_i;
                        v_wr  := '1';
                    when "101" =>  -- SRLI / SRAI
                        if funct7 = "0000000" then
                            v_alu := std_logic_vector(shift_right(unsigned(rs1_data),
                                                                  to_integer(unsigned(v_shamt))));
                            v_wr  := '1';
                        elsif funct7 = "0100000" then
                            v_alu := std_logic_vector(shift_right(signed(rs1_data),
                                                                  to_integer(unsigned(v_shamt))));
                            v_wr  := '1';
                        end if;
                    when "110" =>  -- ORI
                        v_alu := rs1_data or imm_i;
                        v_wr  := '1';
                    when "111" =>  -- ANDI
                        v_alu := rs1_data and imm_i;
                        v_wr  := '1';
                    when others =>
                        null;
                end case;
                if v_wr = '1' then
                    v_rd := v_alu;
                end if;

            when others =>
                null;
        end case;

        rd_data         <= v_rd;
        rd_write        <= v_wr;
        next_pc         <= v_npc;
        data_addr       <= v_daddr;
        data_write      <= v_dwr;
        data_width      <= v_dw;
        data_write_data <= v_dwd;
    end process;

end rtl;
