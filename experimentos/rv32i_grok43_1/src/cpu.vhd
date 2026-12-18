library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0)
    );
end cpu;

architecture rtl of cpu is

    -- decoder signals
    signal opcode     : std_logic_vector(6 downto 0);
    signal funct3     : std_logic_vector(2 downto 0);
    signal funct7     : std_logic_vector(6 downto 0);
    signal rd         : std_logic_vector(4 downto 0);
    signal rs1        : std_logic_vector(4 downto 0);
    signal rs2        : std_logic_vector(4 downto 0);
    signal imm_type   : std_logic_vector(2 downto 0);
    signal alu_op     : std_logic_vector(3 downto 0);
    signal reg_write  : std_logic;
    signal mem_read   : std_logic;
    signal mem_write  : std_logic;
    signal mem_width  : std_logic_vector(1 downto 0);
    signal branch     : std_logic;
    signal jump       : std_logic;
    signal jalr       : std_logic;
    signal auipc      : std_logic;
    signal lui        : std_logic;
    signal alu_src    : std_logic;
    signal pc_src     : std_logic;

    -- regfile signals
    signal read_data1 : std_logic_vector(31 downto 0);
    signal read_data2 : std_logic_vector(31 downto 0);
    signal write_data : std_logic_vector(31 downto 0);

    -- alu signals
    signal alu_a      : std_logic_vector(31 downto 0);
    signal alu_b      : std_logic_vector(31 downto 0);
    signal alu_result : std_logic_vector(31 downto 0);
    signal alu_zero   : std_logic;
    signal alu_less   : std_logic;
    signal alu_lessu  : std_logic;

    -- immgen signals
    signal imm        : std_logic_vector(31 downto 0);

    -- PC
    signal pc         : std_logic_vector(31 downto 0);
    signal next_pc    : std_logic_vector(31 downto 0);
    signal pc_plus_4  : std_logic_vector(31 downto 0);

    -- load/store
    signal eff_addr   : std_logic_vector(31 downto 0);
    signal load_data  : std_logic_vector(31 downto 0);

begin

    u_decoder : entity work.decoder port map (
        instr      => instr_data,
        opcode     => opcode,
        funct3     => funct3,
        funct7     => funct7,
        rd         => rd,
        rs1        => rs1,
        rs2        => rs2,
        imm_type   => imm_type,
        alu_op     => alu_op,
        reg_write  => reg_write,
        mem_read   => mem_read,
        mem_write  => mem_write,
        mem_width  => mem_width,
        branch     => branch,
        jump       => jump,
        jalr       => jalr,
        auipc      => auipc,
        lui        => lui,
        alu_src    => alu_src,
        pc_src     => pc_src
    );

    u_regfile : entity work.regfile port map (
        clk        => clk,
        rst        => rst,
        rs1        => rs1,
        rs2        => rs2,
        rd         => rd,
        write_data => write_data,
        reg_write  => reg_write,
        read_data1 => read_data1,
        read_data2 => read_data2
    );

    u_alu : entity work.alu port map (
        a          => alu_a,
        b          => alu_b,
        alu_op     => alu_op,
        result     => alu_result,
        zero       => alu_zero,
        less       => alu_less,
        lessu      => alu_lessu
    );

    u_immgen : entity work.immgen port map (
        instr      => instr_data,
        imm_type   => imm_type,
        imm        => imm
    );

    -- PC register
    process(clk, rst)
    begin
        if rst = '1' then
            pc <= x"00000000";
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    instr_addr <= pc;
    pc_plus_4  <= std_logic_vector(unsigned(pc) + 4);

    -- next PC logic
    process(pc, pc_plus_4, imm, read_data1, jump, jalr, branch, pc_src, alu_zero, alu_less, alu_lessu, funct3)
        variable taken : std_logic;
    begin
        taken := '0';
        next_pc <= pc_plus_4;
        if branch = '1' then
            case funct3 is
                when "000" => taken := alu_zero;      -- beq
                when "001" => taken := not alu_zero;  -- bne
                when "100" => taken := alu_less;      -- blt
                when "101" => taken := not alu_less;  -- bge
                when "110" => taken := alu_lessu;     -- bltu
                when "111" => taken := not alu_lessu; -- bgeu
                when others => taken := '0';
            end case;
        end if;

        if jump = '1' or jalr = '1' then
            if jalr = '1' then
                next_pc <= (std_logic_vector(unsigned(read_data1) + unsigned(imm))) and x"FFFFFFFE";
            else
                next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm));
            end if;
        elsif (branch = '1' and taken = '1') or pc_src = '1' then
            next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm));
        end if;
    end process;

    -- ALU inputs
    alu_a <= pc when (auipc = '1' or lui = '1' or jump = '1') else read_data1;
    alu_b <= imm when (alu_src = '1' or auipc = '1' or lui = '1' or jump = '1' or jalr = '1') else read_data2;

    -- effective address for mem
    eff_addr <= std_logic_vector(unsigned(read_data1) + unsigned(imm));

    -- data bus
    data_addr       <= eff_addr;
    data_width      <= mem_width;
    data_write      <= mem_write;
    data_write_data <= read_data2;

    -- load data selection and sign/zero extension
    process(eff_addr, mem_width, data_read_data, funct3, mem_read)
        variable addr_off : std_logic_vector(1 downto 0);
        variable bdata    : std_logic_vector(7 downto 0);
        variable hdata    : std_logic_vector(15 downto 0);
    begin
        addr_off := eff_addr(1 downto 0);
        load_data <= x"00000000";
        if mem_read = '1' then
            case mem_width is
                when "00" => -- byte
                    case addr_off is
                        when "00" => bdata := data_read_data(7 downto 0);
                        when "01" => bdata := data_read_data(15 downto 8);
                        when "10" => bdata := data_read_data(23 downto 16);
                        when others => bdata := data_read_data(31 downto 24);
                    end case;
                    if funct3(2) = '0' then -- LB sign extend
                        load_data <= std_logic_vector(resize(signed(bdata), 32));
                    else -- LBU zero extend
                        load_data <= x"000000" & bdata;
                    end if;
                when "01" => -- half
                    if addr_off(1) = '0' then
                        hdata := data_read_data(15 downto 0);
                    else
                        hdata := data_read_data(31 downto 16);
                    end if;
                    if funct3(2) = '0' then -- LH sign extend
                        load_data <= std_logic_vector(resize(signed(hdata), 32));
                    else -- LHU zero extend
                        load_data <= x"0000" & hdata;
                    end if;
                when others => -- word
                    load_data <= data_read_data;
            end case;
        end if;
    end process;

    -- write_data to regfile
    write_data <= pc_plus_4 when (jump = '1' or jalr = '1') else
                  imm       when (lui = '1') else
                  load_data when (mem_read = '1') else
                  alu_result;

end rtl;
