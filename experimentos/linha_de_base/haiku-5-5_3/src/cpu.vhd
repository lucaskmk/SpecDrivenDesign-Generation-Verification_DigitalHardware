library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- RV32I single-cycle CPU (monocycle).
-- Instruction fetch is combinational from instr_data; results are committed
-- on the rising edge of clk. rst is asynchronous and active high: it clears
-- the PC and all registers.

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

    type reg_file_t is array (0 to 31) of std_logic_vector(31 downto 0);

    signal regs    : reg_file_t := (others => (others => '0'));
    signal pc      : std_logic_vector(31 downto 0) := (others => '0');
    signal pc_next : std_logic_vector(31 downto 0) := (others => '0');
    signal rd_we   : std_logic := '0';
    signal rd_idx  : std_logic_vector(4 downto 0) := (others => '0');
    signal rd_val  : std_logic_vector(31 downto 0) := (others => '0');

begin

    -- The instruction address is always the current PC.
    instr_addr <= pc;

    -- Program counter: asynchronous reset to zero, update on rising edge.
    pc_reg : process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= pc_next;
        end if;
    end process;

    -- Register file: asynchronous reset to zero, write on rising edge.
    reg_write : process(clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if rd_we = '1' then
                regs(to_integer(unsigned(rd_idx))) <= rd_val;
            end if;
        end if;
    end process;

    -- Combinational datapath: decode, execute, memory interface, next PC.
    comb : process(instr_data, pc, regs, data_read_data, rst)
        variable instr    : std_logic_vector(31 downto 0);
        variable opcode   : std_logic_vector(6 downto 0);
        variable funct3   : std_logic_vector(2 downto 0);
        variable alt      : std_logic;
        variable rs1_idx  : std_logic_vector(4 downto 0);
        variable rs2_idx  : std_logic_vector(4 downto 0);
        variable rs1_v    : std_logic_vector(31 downto 0);
        variable rs2_v    : std_logic_vector(31 downto 0);
        variable b_op     : std_logic_vector(31 downto 0);
        variable imm_i    : std_logic_vector(31 downto 0);
        variable imm_s    : std_logic_vector(31 downto 0);
        variable imm_b    : std_logic_vector(31 downto 0);
        variable imm_u    : std_logic_vector(31 downto 0);
        variable imm_j    : std_logic_vector(31 downto 0);
        variable pc_plus4 : std_logic_vector(31 downto 0);
        variable npc      : std_logic_vector(31 downto 0);
        variable tmp      : std_logic_vector(31 downto 0);
        variable wr_en    : std_logic;
        variable wr_val   : std_logic_vector(31 downto 0);
        variable d_addr   : std_logic_vector(31 downto 0);
        variable d_write  : std_logic;
        variable d_width  : std_logic_vector(1 downto 0);
        variable taken    : boolean;
        variable shamt    : integer range 0 to 31;
        variable off      : std_logic_vector(1 downto 0);
        variable byte_v   : std_logic_vector(7 downto 0);
        variable half_v   : std_logic_vector(15 downto 0);
    begin
        -- Field extraction
        instr   := instr_data;
        opcode  := instr(6 downto 0);
        funct3  := instr(14 downto 12);
        alt     := instr(30);
        rs1_idx := instr(19 downto 15);
        rs2_idx := instr(24 downto 20);

        -- Register reads (x0 always reads as zero)
        if unsigned(rs1_idx) = 0 then
            rs1_v := (others => '0');
        else
            rs1_v := regs(to_integer(unsigned(rs1_idx)));
        end if;

        if unsigned(rs2_idx) = 0 then
            rs2_v := (others => '0');
        else
            rs2_v := regs(to_integer(unsigned(rs2_idx)));
        end if;

        -- Immediate generation
        imm_i := std_logic_vector(resize(signed(instr(31 downto 20)), 32));
        imm_s := std_logic_vector(resize(signed(instr(31 downto 25) & instr(11 downto 7)), 32));
        imm_b := std_logic_vector(resize(signed(instr(31) & instr(7) & instr(30 downto 25) & instr(11 downto 8) & '0'), 32));
        imm_u := instr(31 downto 12) & "000000000000";
        imm_j := std_logic_vector(resize(signed(instr(31) & instr(19 downto 12) & instr(20) & instr(30 downto 21) & '0'), 32));

        pc_plus4 := std_logic_vector(unsigned(pc) + 4);

        -- Defaults (no latches)
        npc     := pc_plus4;
        tmp     := (others => '0');
        wr_en   := '0';
        wr_val  := (others => '0');
        d_addr  := (others => '0');
        d_write := '0';
        d_width := "10";
        taken   := false;
        shamt   := 0;
        off     := "00";
        byte_v  := (others => '0');
        half_v  := (others => '0');
        b_op    := rs2_v;

        case opcode is

            -- LUI
            when "0110111" =>
                wr_en  := '1';
                wr_val := imm_u;

            -- AUIPC
            when "0010111" =>
                wr_en  := '1';
                wr_val := std_logic_vector(unsigned(pc) + unsigned(imm_u));

            -- JAL
            when "1101111" =>
                wr_en  := '1';
                wr_val := pc_plus4;
                npc    := std_logic_vector(unsigned(pc) + unsigned(imm_j));

            -- JALR
            when "1100111" =>
                wr_en  := '1';
                wr_val := pc_plus4;
                tmp    := std_logic_vector(unsigned(rs1_v) + unsigned(imm_i));
                npc    := tmp(31 downto 1) & '0';

            -- Branches
            when "1100011" =>
                case funct3 is
                    when "000" => taken := (rs1_v = rs2_v);
                    when "001" => taken := (rs1_v /= rs2_v);
                    when "100" => taken := (signed(rs1_v) < signed(rs2_v));
                    when "101" => taken := (signed(rs1_v) >= signed(rs2_v));
                    when "110" => taken := (unsigned(rs1_v) < unsigned(rs2_v));
                    when "111" => taken := (unsigned(rs1_v) >= unsigned(rs2_v));
                    when others => taken := false;
                end case;
                if taken then
                    npc := std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            -- Loads
            when "0000011" =>
                d_addr  := std_logic_vector(unsigned(rs1_v) + unsigned(imm_i));
                d_width := funct3(1 downto 0);
                off     := d_addr(1 downto 0);

                case off is
                    when "00"   => byte_v := data_read_data(7 downto 0);
                    when "01"   => byte_v := data_read_data(15 downto 8);
                    when "10"   => byte_v := data_read_data(23 downto 16);
                    when others => byte_v := data_read_data(31 downto 24);
                end case;

                if off(1) = '0' then
                    half_v := data_read_data(15 downto 0);
                else
                    half_v := data_read_data(31 downto 16);
                end if;

                wr_en := '1';
                case funct3 is
                    when "000" => wr_val := std_logic_vector(resize(signed(byte_v), 32));   -- LB
                    when "001" => wr_val := std_logic_vector(resize(signed(half_v), 32));   -- LH
                    when "010" => wr_val := data_read_data;                                 -- LW
                    when "100" => wr_val := std_logic_vector(resize(unsigned(byte_v), 32)); -- LBU
                    when "101" => wr_val := std_logic_vector(resize(unsigned(half_v), 32)); -- LHU
                    when others => wr_val := (others => '0');
                end case;

            -- Stores
            when "0100011" =>
                d_addr  := std_logic_vector(unsigned(rs1_v) + unsigned(imm_s));
                d_write := '1';
                d_width := funct3(1 downto 0);

            -- OP-IMM and OP (integer ALU)
            when "0010011" | "0110011" =>
                wr_en := '1';
                if opcode = "0110011" then
                    b_op  := rs2_v;
                    shamt := to_integer(unsigned(rs2_v(4 downto 0)));
                else
                    b_op  := imm_i;
                    shamt := to_integer(unsigned(instr(24 downto 20)));
                end if;

                case funct3 is
                    when "000" =>
                        -- ADD / SUB (SUB only for register form)
                        if opcode = "0110011" and alt = '1' then
                            wr_val := std_logic_vector(unsigned(rs1_v) - unsigned(b_op));
                        else
                            wr_val := std_logic_vector(unsigned(rs1_v) + unsigned(b_op));
                        end if;

                    when "001" =>
                        -- SLL / SLLI
                        wr_val := std_logic_vector(shift_left(unsigned(rs1_v), shamt));

                    when "010" =>
                        -- SLT / SLTI
                        if signed(rs1_v) < signed(b_op) then
                            wr_val := (0 => '1', others => '0');
                        else
                            wr_val := (others => '0');
                        end if;

                    when "011" =>
                        -- SLTU / SLTIU
                        if unsigned(rs1_v) < unsigned(b_op) then
                            wr_val := (0 => '1', others => '0');
                        else
                            wr_val := (others => '0');
                        end if;

                    when "100" =>
                        -- XOR / XORI
                        wr_val := rs1_v xor b_op;

                    when "101" =>
                        -- SRL / SRLI (alt = 0) and SRA / SRAI (alt = 1)
                        if alt = '1' then
                            wr_val := std_logic_vector(shift_right(signed(rs1_v), shamt));
                        else
                            wr_val := std_logic_vector(shift_right(unsigned(rs1_v), shamt));
                        end if;

                    when "110" =>
                        -- OR / ORI
                        wr_val := rs1_v or b_op;

                    when "111" =>
                        -- AND / ANDI
                        wr_val := rs1_v and b_op;

                    when others =>
                        wr_val := (others => '0');
                end case;

            -- Unsupported or unused opcodes are treated as NOP.
            when others =>
                null;

        end case;

        -- Reset forces no memory write and no register write.
        if rst = '1' then
            wr_en   := '0';
            d_write := '0';
        end if;

        -- x0 is never written.
        if unsigned(instr(11 downto 7)) = 0 then
            wr_en := '0';
        end if;

        -- Drive outputs
        rd_we           <= wr_en;
        rd_idx          <= instr(11 downto 7);
        rd_val          <= wr_val;
        pc_next         <= npc;
        data_addr       <= d_addr;
        data_write      <= d_write;
        data_width      <= d_width;
        data_write_data <= rs2_v;

    end process;

end rtl;
