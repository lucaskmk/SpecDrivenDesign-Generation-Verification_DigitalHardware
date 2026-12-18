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
    signal pc : std_logic_vector(31 downto 0);
    signal next_pc : std_logic_vector(31 downto 0);
    signal rs1_data : std_logic_vector(31 downto 0);
    signal rs2_data : std_logic_vector(31 downto 0);
    signal rd_write : std_logic;
    signal rd_data : std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    u_register_file : entity work.register_file
        port map (
            clk => clk,
            rst => rst,
            rs1_addr => instr_data(19 downto 15),
            rs2_addr => instr_data(24 downto 20),
            rd_addr => instr_data(11 downto 7),
            rd_write => rd_write,
            rd_data => rd_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data
        );

    u_rv32_execute : entity work.rv32_execute
        port map (
            rst => rst,
            pc => pc,
            instr => instr_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            data_read_data => data_read_data,
            next_pc => next_pc,
            rd_write => rd_write,
            rd_data => rd_data,
            data_addr => data_addr,
            data_write => data_write,
            data_width => data_width,
            data_write_data => data_write_data
        );
end rtl;
