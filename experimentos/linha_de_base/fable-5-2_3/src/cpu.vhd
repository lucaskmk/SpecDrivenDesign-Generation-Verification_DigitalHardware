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

    constant OPC_LUI    : std_logic_vector(6 downto 0) := "0110111";
    constant OPC_AUIPC  : std_logic_vector(6 downto 0) := "0010111";
    constant OPC_JAL    : std_logic_vector(6 downto 0) := "1101111";
    constant OPC_JALR   : std_logic_vector(6 downto 0) := "1100111";
    constant OPC_BRANCH : std_logic_vector(6 downto 0) := "1100011";
    constant OPC_LOAD   : std_logic_vector(6 downto 0) := "0000011";
    constant OPC_STORE  : std_logic_vector(6 downto 0) := "0100011";
    constant OPC_OPIMM  : std_logic_vector(6 downto 0) := "0010011";
    constant OPC_OP     : std_logic_vector(6 downto 0) := "0110011";

    signal regs : reg_array_t := (others => (others => '0'));
    signal pc   : std_logic_vector(31 downto 0) := (others => '0');

    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd     : std_logic_vector(4 downto 0);
    signal rs1    : std_logic_vector(4 downto 0);
    signal rs2    : std_logic_vector(4 downto 0);

    signal imm_s_raw : std_logic_vector(11 downto 0);
    signal imm_b_raw : std_logic_vector(12 downto 0);
    signal imm_j_raw : std_logic_vector(20 downto 0);

    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    signal rs1_val : std_logic_vector(31 downto 0);
    signal rs2_val : std_logic_vector(31 downto 0);

    signal next_pc  : std_logic_vector(31 downto 0);
    signal rd_wdata : std_logic_vector(31 downto 0);
    signal rd_we    : std_logic;
begin

    instr_addr <= pc;

    -- Field extraction
    opcode <= instr_data(6 downto 0);
    rd     <= instr_data(11 downto 7);
    funct3 <= instr_data(14 downto 12);
    rs1    <= instr_data(19 downto 15);
    rs2    <= instr_data(24 downto 20);

    -- Immediate generation
    imm_s_raw <= instr_data(31 downto 25) & instr_data(11 downto 7);
    imm_b_raw <= instr_data(31) & instr_data(7) & instr_data(30 downto 25)
                 & instr_data(11 downto 8) & '0';
    imm_j_raw <= instr_data(31) & instr_data(19 downto 12) & instr_data(20)
                 & instr_data(30 downto 21) & '0';

    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(imm_s_raw), 32));
    imm_b <= std_logic_vector(resize(signed(imm_b_raw), 32));
    imm_u <= instr_data(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(imm_j_raw), 32));

    -- Register file asynchronous read (x0 is never written, stays zero)
    rs1_val <= regs(to_integer(unsigned(rs1)));
    rs2_val <= regs(to_integer(unsigned(rs2)));

    data_write_data <= rs2_val;

    -- Combinational datapath and control
    comb : process(all)
        variable v_pc      : unsigned(31 downto 0);
        variable v_pc4     : unsigned(31 downto 0);
        variable v_a       : unsigned(31 downto 0);
        variable v_b       : unsigned(31 downto 0);
        variable v_alu     : unsigned(31 downto 0);
        variable v_shamt   : natural range 0 to 31;
        variable v_taken   : boolean;
        variable v_addr    : unsigned(31 downto 0);
        variable v_byte    : std_logic_vector(7 downto 0);
        variable v_half    : std_logic_vector(15 downto 0);
        variable v_load    : std_logic_vector(31 downto 0);
    begin
        v_pc    := unsigned(pc);
        v_pc4   := v_pc + 4;
        v_a     := unsigned(rs1_val);
        v_b     := unsigned(rs2_val);
        v_alu   := (others => '0');
        v_taken := false;
        v_addr  := unsigned(rs1_val) + unsigned(imm_i);
        v_byte  := (others => '0');
        v_half  := (others => '0');
        v_load  := (others => '0');

        -- Defaults
        next_pc    <= std_logic_vector(v_pc4);
        rd_wdata   <= (others => '0');
        rd_we      <= '0';
        data_write <= '0';
        data_width <= "10";

        if opcode = OPC_STORE then
            v_addr := unsigned(rs1_val) + unsigned(imm_s);
        end if;
        data_addr <= std_logic_vector(v_addr);

        -- Second ALU operand
        if opcode = OPC_OPIMM then
            v_b := unsigned(imm_i);
        end if;
        v_shamt := to_integer(v_b(4 downto 0));

        -- ALU
        case funct3 is
            when "000" =>
                if opcode = OPC_OP and instr_data(30) = '1' then
                    v_alu := v_a - v_b;
                else
                    v_alu := v_a + v_b;
                end if;
            when "001" =>
                v_alu := shift_left(v_a, v_shamt);
            when "010" =>
                if signed(v_a) < signed(v_b) then
                    v_alu := to_unsigned(1, 32);
                end if;
            when "011" =>
                if v_a < v_b then
                    v_alu := to_unsigned(1, 32);
                end if;
            when "100" =>
                v_alu := v_a xor v_b;
            when "101" =>
                if instr_data(30) = '1' then
                    v_alu := unsigned(shift_right(signed(v_a), v_shamt));
                else
                    v_alu := shift_right(v_a, v_shamt);
                end if;
            when "110" =>
                v_alu := v_a or v_b;
            when others =>
                v_alu := v_a and v_b;
        end case;

        -- Branch condition
        case funct3 is
            when "000"  => v_taken := rs1_val = rs2_val;
            when "001"  => v_taken := rs1_val /= rs2_val;
            when "100"  => v_taken := signed(rs1_val) < signed(rs2_val);
            when "101"  => v_taken := signed(rs1_val) >= signed(rs2_val);
            when "110"  => v_taken := unsigned(rs1_val) < unsigned(rs2_val);
            when "111"  => v_taken := unsigned(rs1_val) >= unsigned(rs2_val);
            when others => v_taken := false;
        end case;

        -- Load data selection
        case v_addr(1 downto 0) is
            when "00"   => v_byte := data_read_data(7 downto 0);
            when "01"   => v_byte := data_read_data(15 downto 8);
            when "10"   => v_byte := data_read_data(23 downto 16);
            when others => v_byte := data_read_data(31 downto 24);
        end case;
        if v_addr(1) = '1' then
            v_half := data_read_data(31 downto 16);
        else
            v_half := data_read_data(15 downto 0);
        end if;
        case funct3 is
            when "000"  => v_load := std_logic_vector(resize(signed(v_byte), 32));
            when "001"  => v_load := std_logic_vector(resize(signed(v_half), 32));
            when "100"  => v_load := std_logic_vector(resize(unsigned(v_byte), 32));
            when "101"  => v_load := std_logic_vector(resize(unsigned(v_half), 32));
            when others => v_load := data_read_data;
        end case;

        -- Instruction decode
        case opcode is
            when OPC_LUI =>
                rd_wdata <= imm_u;
                rd_we    <= '1';
            when OPC_AUIPC =>
                rd_wdata <= std_logic_vector(v_pc + unsigned(imm_u));
                rd_we    <= '1';
            when OPC_JAL =>
                rd_wdata <= std_logic_vector(v_pc4);
                rd_we    <= '1';
                next_pc  <= std_logic_vector(v_pc + unsigned(imm_j));
            when OPC_JALR =>
                rd_wdata <= std_logic_vector(v_pc4);
                rd_we    <= '1';
                next_pc  <= std_logic_vector(unsigned(rs1_val) + unsigned(imm_i))
                            and x"FFFFFFFE";
            when OPC_BRANCH =>
                if v_taken then
                    next_pc <= std_logic_vector(v_pc + unsigned(imm_b));
                end if;
            when OPC_LOAD =>
                rd_wdata   <= v_load;
                rd_we      <= '1';
                data_width <= funct3(1 downto 0);
            when OPC_STORE =>
                data_write <= '1';
                data_width <= funct3(1 downto 0);
            when OPC_OPIMM | OPC_OP =>
                rd_wdata <= std_logic_vector(v_alu);
                rd_we    <= '1';
            when others =>
                null;
        end case;
    end process comb;

    -- State update: PC and register file, asynchronous active-high reset
    seq : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if rd_we = '1' and rd /= "00000" then
                regs(to_integer(unsigned(rd))) <= rd_wdata;
            end if;
        end if;
    end process seq;

end architecture rtl;
