library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk : in std_logic;
        rst : in std_logic;
        instr_addr : out std_logic_vector(31 downto 0);
        instr_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is

    type reg_array_t is array (0 to 31) of std_logic_vector(31 downto 0);

    constant ZERO32 : std_logic_vector(31 downto 0) := (others => '0');
    constant ONE32  : std_logic_vector(31 downto 0) := x"00000001";

    -- Architectural state
    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : std_logic_vector(31 downto 0) := (others => '0');

    -- Combinational results consumed by the sequential process
    signal next_pc : std_logic_vector(31 downto 0);
    signal rd_we   : std_logic;
    signal rd_idx  : std_logic_vector(4 downto 0);
    signal rd_data : std_logic_vector(31 downto 0);

begin

    -- Combinational datapath: decode, execute, memory interface
    comb : process(all)
        variable opcode    : std_logic_vector(6 downto 0);
        variable funct3    : std_logic_vector(2 downto 0);
        variable funct7    : std_logic_vector(6 downto 0);
        variable rd_f      : std_logic_vector(4 downto 0);
        variable rs1_i     : std_logic_vector(4 downto 0);
        variable rs2_i     : std_logic_vector(4 downto 0);
        variable v1        : std_logic_vector(31 downto 0);
        variable v2        : std_logic_vector(31 downto 0);
        variable raw_s     : std_logic_vector(11 downto 0);
        variable raw_b     : std_logic_vector(12 downto 0);
        variable raw_j     : std_logic_vector(20 downto 0);
        variable imm_i     : std_logic_vector(31 downto 0);
        variable imm_s     : std_logic_vector(31 downto 0);
        variable imm_b     : std_logic_vector(31 downto 0);
        variable imm_u     : std_logic_vector(31 downto 0);
        variable imm_j     : std_logic_vector(31 downto 0);
        variable pc_plus4  : std_logic_vector(31 downto 0);
        variable operand_b : std_logic_vector(31 downto 0);
        variable sh        : natural range 0 to 31;
        variable alu       : std_logic_vector(31 downto 0);
        variable taken     : boolean;
        variable npc       : std_logic_vector(31 downto 0);
        variable we        : std_logic;
        variable rdv       : std_logic_vector(31 downto 0);
        variable addr      : std_logic_vector(31 downto 0);
        variable off       : natural range 0 to 3;
        variable byte_v    : std_logic_vector(7 downto 0);
        variable half_v    : std_logic_vector(15 downto 0);
        variable wr        : std_logic;
        variable wd        : std_logic_vector(1 downto 0);
    begin
        -- Field extraction
        opcode := instr_data(6 downto 0);
        rd_f   := instr_data(11 downto 7);
        funct3 := instr_data(14 downto 12);
        rs1_i  := instr_data(19 downto 15);
        rs2_i  := instr_data(24 downto 20);
        funct7 := instr_data(31 downto 25);

        -- Register reads (x0 and reset read as zero)
        if rst = '1' or rs1_i = "00000" then
            v1 := ZERO32;
        else
            v1 := regs(to_integer(unsigned(rs1_i)));
        end if;

        if rst = '1' or rs2_i = "00000" then
            v2 := ZERO32;
        else
            v2 := regs(to_integer(unsigned(rs2_i)));
        end if;

        -- Immediates
        imm_i := std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));

        raw_s := instr_data(31 downto 25) & instr_data(11 downto 7);
        imm_s := std_logic_vector(resize(signed(raw_s), 32));

        raw_b := instr_data(31) & instr_data(7) & instr_data(30 downto 25)
                 & instr_data(11 downto 8) & '0';
        imm_b := std_logic_vector(resize(signed(raw_b), 32));

        imm_u := instr_data(31 downto 12) & x"000";

        raw_j := instr_data(31) & instr_data(19 downto 12) & instr_data(20)
                 & instr_data(30 downto 21) & '0';
        imm_j := std_logic_vector(resize(signed(raw_j), 32));

        pc_plus4 := std_logic_vector(unsigned(pc) + 4);

        -- Defaults (avoid latches and unintended behaviour)
        alu      := ZERO32;
        rdv      := ZERO32;
        npc      := pc_plus4;
        we       := '0';
        taken    := false;
        addr     := std_logic_vector(unsigned(v1) + unsigned(imm_i));
        off      := 0;
        byte_v   := (others => '0');
        half_v   := (others => '0');
        wr       := '0';
        wd       := "10";
        sh       := 0;

        if opcode = "0110011" then
            operand_b := v2;
            sh := to_integer(unsigned(v2(4 downto 0)));
        else
            operand_b := imm_i;
            sh := to_integer(unsigned(instr_data(24 downto 20)));
        end if;

        case opcode is

            when "0110111" =>  -- LUI
                rdv := imm_u;
                we  := '1';

            when "0010111" =>  -- AUIPC
                rdv := std_logic_vector(unsigned(pc) + unsigned(imm_u));
                we  := '1';

            when "1101111" =>  -- JAL
                rdv := pc_plus4;
                we  := '1';
                npc := std_logic_vector(unsigned(pc) + unsigned(imm_j));

            when "1100111" =>  -- JALR
                rdv := pc_plus4;
                we  := '1';
                npc := std_logic_vector(unsigned(v1) + unsigned(imm_i)) and x"FFFFFFFE";

            when "1100011" =>  -- BRANCH
                case funct3 is
                    when "000" => taken := (v1 = v2);
                    when "001" => taken := (v1 /= v2);
                    when "100" => taken := (signed(v1) < signed(v2));
                    when "101" => taken := (signed(v1) >= signed(v2));
                    when "110" => taken := (unsigned(v1) < unsigned(v2));
                    when "111" => taken := (unsigned(v1) >= unsigned(v2));
                    when others => taken := false;
                end case;
                if taken then
                    npc := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            when "0000011" =>  -- LOAD
                we   := '1';
                addr := std_logic_vector(unsigned(v1) + unsigned(imm_i));
                off  := to_integer(unsigned(addr(1 downto 0)));

                case off is
                    when 0      => byte_v := data_read_data(7 downto 0);
                    when 1      => byte_v := data_read_data(15 downto 8);
                    when 2      => byte_v := data_read_data(23 downto 16);
                    when others => byte_v := data_read_data(31 downto 24);
                end case;

                if addr(1) = '0' then
                    half_v := data_read_data(15 downto 0);
                else
                    half_v := data_read_data(31 downto 16);
                end if;

                case funct3 is
                    when "000" =>  -- LB
                        wd  := "00";
                        rdv := std_logic_vector(resize(signed(byte_v), 32));
                    when "001" =>  -- LH
                        wd  := "01";
                        rdv := std_logic_vector(resize(signed(half_v), 32));
                    when "100" =>  -- LBU
                        wd  := "00";
                        rdv := std_logic_vector(resize(unsigned(byte_v), 32));
                    when "101" =>  -- LHU
                        wd  := "01";
                        rdv := std_logic_vector(resize(unsigned(half_v), 32));
                    when others => -- LW
                        wd  := "10";
                        rdv := data_read_data;
                end case;

            when "0100011" =>  -- STORE
                wr   := '1';
                addr := std_logic_vector(unsigned(v1) + unsigned(imm_s));
                case funct3 is
                    when "000"  => wd := "00";  -- SB
                    when "001"  => wd := "01";  -- SH
                    when others => wd := "10";  -- SW
                end case;

            when "0010011" | "0110011" =>  -- OP-IMM / OP
                we := '1';
                case funct3 is
                    when "000" =>  -- ADDI / ADD / SUB
                        if opcode = "0110011" and funct7(5) = '1' then
                            alu := std_logic_vector(unsigned(v1) - unsigned(operand_b));
                        else
                            alu := std_logic_vector(unsigned(v1) + unsigned(operand_b));
                        end if;
                    when "001" =>  -- SLL / SLLI
                        alu := std_logic_vector(shift_left(unsigned(v1), sh));
                    when "010" =>  -- SLT / SLTI
                        if signed(v1) < signed(operand_b) then
                            alu := ONE32;
                        else
                            alu := ZERO32;
                        end if;
                    when "011" =>  -- SLTU / SLTIU
                        if unsigned(v1) < unsigned(operand_b) then
                            alu := ONE32;
                        else
                            alu := ZERO32;
                        end if;
                    when "100" =>  -- XOR / XORI
                        alu := v1 xor operand_b;
                    when "101" =>  -- SRL / SRA / SRLI / SRAI
                        if funct7(5) = '1' then
                            alu := std_logic_vector(shift_right(signed(v1), sh));
                        else
                            alu := std_logic_vector(shift_right(unsigned(v1), sh));
                        end if;
                    when "110" =>  -- OR / ORI
                        alu := v1 or operand_b;
                    when others => -- AND / ANDI
                        alu := v1 and operand_b;
                end case;
                rdv := alu;

            when others =>
                null;

        end case;

        -- Drive outputs (gated by reset where required)
        if rst = '1' then
            instr_addr <= ZERO32;
            data_write <= '0';
        else
            instr_addr <= pc;
            data_write <= wr;
        end if;

        data_addr       <= addr;
        data_width      <= wd;
        data_write_data <= v2;

        next_pc <= npc;
        rd_we   <= we;
        rd_idx  <= rd_f;
        rd_data <= rdv;

    end process comb;

    -- Sequential state: PC and register file, asynchronous reset
    seq : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if rd_we = '1' and rd_idx /= "00000" then
                regs(to_integer(unsigned(rd_idx))) <= rd_data;
            end if;
        end if;
    end process seq;

end rtl;
