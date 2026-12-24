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

    -- Architectural state
    signal pc   : std_logic_vector(31 downto 0);
    signal regs : reg_array_t;

    -- Instruction fields
    signal opcode : std_logic_vector(6 downto 0);
    signal funct3 : std_logic_vector(2 downto 0);
    signal rd_idx : std_logic_vector(4 downto 0);

    -- Immediates
    signal imm_i : std_logic_vector(31 downto 0);
    signal imm_s : std_logic_vector(31 downto 0);
    signal imm_b : std_logic_vector(31 downto 0);
    signal imm_u : std_logic_vector(31 downto 0);
    signal imm_j : std_logic_vector(31 downto 0);

    -- Register read values
    signal rs1_val : std_logic_vector(31 downto 0);
    signal rs2_val : std_logic_vector(31 downto 0);

    -- Results of the combinational datapath
    signal next_pc : std_logic_vector(31 downto 0);
    signal wr_data : std_logic_vector(31 downto 0);
    signal wr_en   : std_logic;

begin

    instr_addr <= pc;

    opcode <= instr_data(6 downto 0);
    funct3 <= instr_data(14 downto 12);
    rd_idx <= instr_data(11 downto 7);

    imm_i <= std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
    imm_s <= std_logic_vector(resize(signed(std_logic_vector'(instr_data(31 downto 25) & instr_data(11 downto 7))), 32));
    imm_b <= std_logic_vector(resize(signed(std_logic_vector'(instr_data(31) & instr_data(7) & instr_data(30 downto 25) & instr_data(11 downto 8) & '0')), 32));
    imm_u <= instr_data(31 downto 12) & x"000";
    imm_j <= std_logic_vector(resize(signed(std_logic_vector'(instr_data(31) & instr_data(19 downto 12) & instr_data(20) & instr_data(30 downto 21) & '0')), 32));

    -- Asynchronous register read; x0 is never written so it always reads zero
    rs1_val <= regs(to_integer(unsigned(instr_data(19 downto 15))));
    rs2_val <= regs(to_integer(unsigned(instr_data(24 downto 20))));

    data_write_data <= rs2_val;

    -- Combinational decode / execute
    datapath : process(all)
        variable pc_plus4  : unsigned(31 downto 0);
        variable op_b      : std_logic_vector(31 downto 0);
        variable shamt     : natural range 0 to 31;
        variable alu_res   : std_logic_vector(31 downto 0);
        variable is_sub    : boolean;
        variable taken     : boolean;
        variable load_addr : unsigned(31 downto 0);
        variable jalr_tgt  : unsigned(31 downto 0);
        variable byte_sel  : std_logic_vector(7 downto 0);
        variable half_sel  : std_logic_vector(15 downto 0);
    begin
        pc_plus4  := unsigned(pc) + 4;
        load_addr := unsigned(rs1_val) + unsigned(imm_i);

        -- Defaults
        next_pc    <= std_logic_vector(pc_plus4);
        wr_data    <= (others => '0');
        wr_en      <= '0';
        data_write <= '0';
        data_width <= "10";
        data_addr  <= std_logic_vector(load_addr);

        -- Shared ALU for OP and OP-IMM
        if opcode = "0110011" then
            op_b   := rs2_val;
            is_sub := instr_data(30) = '1';
        else
            op_b   := imm_i;
            is_sub := false;
        end if;
        shamt := to_integer(unsigned(op_b(4 downto 0)));

        alu_res := (others => '0');
        case funct3 is
            when "000" =>
                if is_sub then
                    alu_res := std_logic_vector(unsigned(rs1_val) - unsigned(op_b));
                else
                    alu_res := std_logic_vector(unsigned(rs1_val) + unsigned(op_b));
                end if;
            when "001" =>
                alu_res := std_logic_vector(shift_left(unsigned(rs1_val), shamt));
            when "010" =>
                if signed(rs1_val) < signed(op_b) then
                    alu_res(0) := '1';
                end if;
            when "011" =>
                if unsigned(rs1_val) < unsigned(op_b) then
                    alu_res(0) := '1';
                end if;
            when "100" =>
                alu_res := rs1_val xor op_b;
            when "101" =>
                if instr_data(30) = '1' then
                    alu_res := std_logic_vector(shift_right(signed(rs1_val), shamt));
                else
                    alu_res := std_logic_vector(shift_right(unsigned(rs1_val), shamt));
                end if;
            when "110" =>
                alu_res := rs1_val or op_b;
            when "111" =>
                alu_res := rs1_val and op_b;
            when others =>
                alu_res := (others => '0');
        end case;

        -- Branch condition
        taken := false;
        case funct3 is
            when "000"  => taken := rs1_val = rs2_val;
            when "001"  => taken := rs1_val /= rs2_val;
            when "100"  => taken := signed(rs1_val) < signed(rs2_val);
            when "101"  => taken := signed(rs1_val) >= signed(rs2_val);
            when "110"  => taken := unsigned(rs1_val) < unsigned(rs2_val);
            when "111"  => taken := unsigned(rs1_val) >= unsigned(rs2_val);
            when others => taken := false;
        end case;

        -- Load data selection (little-endian within the aligned word)
        case load_addr(1 downto 0) is
            when "00"   => byte_sel := data_read_data(7 downto 0);
            when "01"   => byte_sel := data_read_data(15 downto 8);
            when "10"   => byte_sel := data_read_data(23 downto 16);
            when others => byte_sel := data_read_data(31 downto 24);
        end case;
        if load_addr(1) = '1' then
            half_sel := data_read_data(31 downto 16);
        else
            half_sel := data_read_data(15 downto 0);
        end if;

        case opcode is
            when "0110111" =>  -- LUI
                wr_data <= imm_u;
                wr_en   <= '1';

            when "0010111" =>  -- AUIPC
                wr_data <= std_logic_vector(unsigned(pc) + unsigned(imm_u));
                wr_en   <= '1';

            when "1101111" =>  -- JAL
                wr_data <= std_logic_vector(pc_plus4);
                wr_en   <= '1';
                next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));

            when "1100111" =>  -- JALR
                wr_data  <= std_logic_vector(pc_plus4);
                wr_en    <= '1';
                jalr_tgt := load_addr;
                jalr_tgt(0) := '0';
                next_pc  <= std_logic_vector(jalr_tgt);

            when "1100011" =>  -- Branches
                if taken then
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            when "0000011" =>  -- Loads
                data_width <= funct3(1 downto 0);
                wr_en      <= '1';
                case funct3 is
                    when "000"  => wr_data <= std_logic_vector(resize(signed(byte_sel), 32));
                    when "001"  => wr_data <= std_logic_vector(resize(signed(half_sel), 32));
                    when "100"  => wr_data <= std_logic_vector(resize(unsigned(byte_sel), 32));
                    when "101"  => wr_data <= std_logic_vector(resize(unsigned(half_sel), 32));
                    when others => wr_data <= data_read_data;
                end case;

            when "0100011" =>  -- Stores
                data_addr  <= std_logic_vector(unsigned(rs1_val) + unsigned(imm_s));
                data_width <= funct3(1 downto 0);
                data_write <= '1';

            when "0010011" | "0110011" =>  -- OP-IMM / OP
                wr_data <= alu_res;
                wr_en   <= '1';

            when others =>
                null;
        end case;
    end process datapath;

    -- State update: asynchronous active-high reset
    state : process(clk, rst)
    begin
        if rst = '1' then
            pc   <= (others => '0');
            regs <= (others => (others => '0'));
        elsif rising_edge(clk) then
            pc <= next_pc;
            if wr_en = '1' and rd_idx /= "00000" then
                regs(to_integer(unsigned(rd_idx))) <= wr_data;
            end if;
        end if;
    end process state;

end rtl;
