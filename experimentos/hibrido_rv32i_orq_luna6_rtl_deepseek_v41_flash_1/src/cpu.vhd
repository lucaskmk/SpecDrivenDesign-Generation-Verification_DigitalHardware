library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- RV32I single-cycle CPU top level.
-- Integrates the register file and the combinational execution block.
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

    -- Program counter state (owned by the top level).
    signal pc_reg : std_logic_vector(31 downto 0);

    -- Register file read ports.
    signal rs1_addr : std_logic_vector(4 downto 0);
    signal rs2_addr : std_logic_vector(4 downto 0);
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);

    -- Register file write port.
    signal rd_addr  : std_logic_vector(4 downto 0);
    signal rd_data  : std_logic_vector(31 downto 0);
    signal rd_write : std_logic;

    -- Next PC selected by the execution block.
    signal next_pc : std_logic_vector(31 downto 0);

begin

    -- The current PC is always exposed as the instruction address.
    instr_addr <= pc_reg;

    -- Program counter: asynchronous active-high reset, one update per edge.
    process(clk, rst)
    begin
        if rst = '1' then
            pc_reg <= (others => '0');
        elsif rising_edge(clk) then
            pc_reg <= next_pc;
        end if;
    end process;

    -- 32 RV32I integer registers with two combinational read ports.
    u_register_file : entity work.register_file
        port map(
            clk      => clk,
            rst      => rst,
            rs1_addr => rs1_addr,
            rs2_addr => rs2_addr,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_addr  => rd_addr,
            rd_data  => rd_data,
            rd_write => rd_write
        );

    -- Combinational decode, ALU, branch/jump and load/store control.
    u_rv32i_execute : entity work.rv32i_execute
        port map(
            pc              => pc_reg,
            instr_data      => instr_data,
            rs1_data        => rs1_data,
            rs2_data        => rs2_data,
            data_read_data  => data_read_data,
            rs1_addr        => rs1_addr,
            rs2_addr        => rs2_addr,
            rd_addr         => rd_addr,
            rd_data         => rd_data,
            rd_write        => rd_write,
            next_pc         => next_pc,
            data_addr       => data_addr,
            data_write      => data_write,
            data_width      => data_width,
            data_write_data => data_write_data
        );

end rtl;
