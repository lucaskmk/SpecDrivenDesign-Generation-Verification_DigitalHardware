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

    signal regs     : reg_array_t := (others => (others => '0'));
    signal pc_r     : std_logic_vector(31 downto 0) := (others => '0');
    signal pc_next  : std_logic_vector(31 downto 0) := (others => '0');
    signal reg_we   : std_logic := '0';
    signal rd_idx   : integer range 0 to 31 := 0;
    signal rd_data  : std_logic_vector(31 downto 0) := (others => '0');

    -- Integer ALU for OP and OP-IMM
    function alu_op (
        a   : std_logic_vector(31 downto 0);
        b   : std_logic_vector(31 downto 0);
        f3  : std_logic_vector(2 downto 0);
        alt : boolean
    ) return std_logic_vector is
        variable sh : natural range 0 to 31;
    begin
        sh := to_integer(unsigned(b(4 downto 0)));
        case f3 is
            when "000" =>
                if alt then
                    return std_logic_vector(unsigned(a) - unsigned(b));
                end if;
                return std_logic_vector(unsigned(a) + unsigned(b));
            when "001" =>
                return std_logic_vector(shift_left(unsigned(a), sh));
            when "010" =>
                if signed(a) < signed(b) then
                    return x"00000001";
                else
                    return x"00000000";
                end if;
            when "011" =>
                if unsigned(a) < unsigned(b) then
                    return x"00000001";
                else
                    return x"00000000";
                end if;
            when "100" =>
                return a xor b;
            when "101" =>
                if alt then
                    return std_logic_vector(shift_right(signed(a), sh));
                else
                    return std_logic_vector(shift_right(unsigned(a), sh));
                end if;
            when "110" =>
                return a or b;
            when others =>
                return a and b;
        end case;
    end function;

begin

    instr_addr <= pc_r;

    -- Program counter: asynchronous reset to 0
    pc_reg : process (clk, rst)
    begin
        if rst = '1' then
            pc_r <= (others => '0');
        elsif rising_edge(clk) then
            pc_r <= pc_next;
        end if;
    end process;

    -- Register file: x0 is never written, so it always reads as zero
    regfile : process (clk, rst)
    begin
        if rst = '1' then
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            if reg_we = '1' and rd_idx /= 0 then
                regs(rd_idx) <= rd_data;
            end if;
        end if;
    end process;

    -- Combinational decode, execute, memory access and next-PC logic
    core : process (all)
        variable ins     : std_logic_vector(31 downto 0);
        variable opc     : std_logic_vector(6 downto 0);
        variable f3      : std_logic_vector(2 downto 0);
        variable rd      : integer range 0 to 31;
        variable rs1     : integer range 0 to 31;
        variable rs2     : integer range 0 to 31;
        variable a       : std_logic_vector(31 downto 0);
        variable b       : std_logic_vector(31 downto 0);
        variable bsel    : std_logic_vector(31 downto 0);
        variable i_imm   : std_logic_vector(31 downto 0);
        variable s_imm   : std_logic_vector(31 downto 0);
        variable b_imm   : std_logic_vector(31 downto 0);
        variable u_imm   : std_logic_vector(31 downto 0);
        variable j_imm   : std_logic_vector(31 downto 0);
        variable addr    : std_logic_vector(31 downto 0);
        variable dwdata  : std_logic_vector(31 downto 0);
        variable wb_val  : std_logic_vector(31 downto 0);
        variable t32     : std_logic_vector(31 downto 0);
        variable pcu     : unsigned(31 downto 0);
        variable nxt     : unsigned(31 downto 0);
        variable wb_en   : boolean;
        variable taken   : boolean;
        variable alt     : boolean;
        variable dwr     : std_logic;
        variable dw      : std_logic_vector(1 downto 0);
        variable off     : natural range 0 to 3;
    begin
        ins   := instr_data;
        opc   := ins(6 downto 0);
        f3    := ins(14 downto 12);
        rd    := to_integer(unsigned(ins(11 downto 7)));
        rs1   := to_integer(unsigned(ins(19 downto 15)));
        rs2   := to_integer(unsigned(ins(24 downto 20)));
        a     := regs(rs1);
        b     := regs(rs2);
        pcu   := unsigned(pc_r);

        i_imm := std_logic_vector(resize(signed(ins(31 downto 20)), 32));
        s_imm := std_logic_vector(resize(signed(ins(31 downto 25) & ins(11 downto 7)), 32));
        b_imm := std_logic_vector(resize(signed(ins(31) & ins(7) & ins(30 downto 25) & ins(11 downto 8) & '0'), 32));
        u_imm := ins(31 downto 12) & x"000";
        j_imm := std_logic_vector(resize(signed(ins(31) & ins(19 downto 12) & ins(20) & ins(30 downto 21) & '0'), 32));

        -- Alternate operation (SUB / SRA / SRAI) selected by instr[30]
        alt := (ins(30) = '1') and ((opc = "0110011") or (f3 = "101"));

        -- Defaults (avoid latches)
        nxt     := pcu + 4;
        wb_en   := false;
        wb_val  := (others => '0');
        addr    := std_logic_vector(unsigned(a) + unsigned(i_imm));
        dwdata  := b;
        dwr     := '0';
        dw      := "10";
        off     := 0;
        taken   := false;

        if opc = "0110011" then
            bsel := b;
        else
            bsel := i_imm;
        end if;

        case opc is

            when "0110111" =>                       -- LUI
                wb_en  := true;
                wb_val := u_imm;

            when "0010111" =>                       -- AUIPC
                wb_en  := true;
                wb_val := std_logic_vector(pcu + unsigned(u_imm));

            when "1101111" =>                       -- JAL
                wb_en  := true;
                wb_val := std_logic_vector(pcu + 4);
                nxt    := pcu + unsigned(j_imm);

            when "1100111" =>                       -- JALR
                wb_en  := true;
                wb_val := std_logic_vector(pcu + 4);
                nxt    := unsigned(a) + unsigned(i_imm);
                nxt(0) := '0';

            when "1100011" =>                       -- BRANCH
                case f3 is
                    when "000"  => taken := (a = b);
                    when "001"  => taken := (a /= b);
                    when "100"  => taken := (signed(a) < signed(b));
                    when "101"  => taken := (signed(a) >= signed(b));
                    when "110"  => taken := (unsigned(a) < unsigned(b));
                    when "111"  => taken := (unsigned(a) >= unsigned(b));
                    when others => taken := false;
                end case;
                if taken then
                    nxt := pcu + unsigned(b_imm);
                end if;

            when "0000011" =>                       -- LOAD
                wb_en := true;
                dw    := f3(1 downto 0);
                off   := to_integer(unsigned(addr(1 downto 0)));
                t32   := std_logic_vector(shift_right(unsigned(data_read_data), 8 * off));
                case f3 is
                    when "000" =>                   -- LB
                        wb_val := std_logic_vector(resize(signed(t32(7 downto 0)), 32));
                    when "001" =>                   -- LH
                        wb_val := std_logic_vector(resize(signed(t32(15 downto 0)), 32));
                    when "010" =>                   -- LW
                        wb_val := data_read_data;
                    when "100" =>                   -- LBU
                        wb_val := std_logic_vector(resize(unsigned(t32(7 downto 0)), 32));
                    when "101" =>                   -- LHU
                        wb_val := std_logic_vector(resize(unsigned(t32(15 downto 0)), 32));
                    when others =>
                        wb_val := (others => '0');
                end case;

            when "0100011" =>                       -- STORE
                dwr    := '1';
                addr   := std_logic_vector(unsigned(a) + unsigned(s_imm));
                dw     := f3(1 downto 0);
                off    := to_integer(unsigned(addr(1 downto 0)));
                dwdata := std_logic_vector(shift_left(unsigned(b), 8 * off));

            when "0010011" | "0110011" =>           -- OP-IMM / OP (RV32I)
                wb_en  := true;
                wb_val := alu_op(a, bsel, f3, alt);

            when "0001111" =>                       -- FENCE: NOP
                null;

            when others =>                          -- unsupported: treated as NOP for now
                null;

        end case;

        pc_next         <= std_logic_vector(nxt);
        reg_we          <= '1' when wb_en else '0';
        rd_idx          <= rd;
        rd_data         <= wb_val;
        data_addr       <= addr;
        data_write      <= dwr;
        data_width      <= dw;
        data_write_data <= dwdata;
    end process;

end architecture rtl;
