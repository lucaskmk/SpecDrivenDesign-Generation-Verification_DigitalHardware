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

architecture structural of cpu is
    signal pc                    : std_logic_vector(31 downto 0);
    signal exec_next_pc          : std_logic_vector(31 downto 0);

    signal canonical_instr       : std_logic_vector(31 downto 0);
    signal is_compressed         : std_logic;
    signal compressed_illegal    : std_logic;

    signal rs1_data              : std_logic_vector(31 downto 0);
    signal rs2_data              : std_logic_vector(31 downto 0);
    signal rd_addr               : std_logic_vector(4 downto 0);
    signal rd_data               : std_logic_vector(31 downto 0);
    signal rd_write              : std_logic;
    signal rf_rd_write           : std_logic;

    signal exec_data_addr        : std_logic_vector(31 downto 0);
    signal exec_data_write       : std_logic;
    signal exec_data_width       : std_logic_vector(1 downto 0);
    signal exec_data_write_data  : std_logic_vector(31 downto 0);

    signal csr_req               : std_logic;
    signal csr_addr              : std_logic_vector(11 downto 0);
    signal csr_funct3            : std_logic_vector(2 downto 0);
    signal csr_rs1_data          : std_logic_vector(31 downto 0);
    signal csr_zimm              : std_logic_vector(4 downto 0);
    signal csr_read_data         : std_logic_vector(31 downto 0);
    signal csr_illegal           : std_logic;

    signal exec_exception        : std_logic;
    signal exec_exception_cause  : std_logic_vector(31 downto 0);
    signal exec_exception_tval   : std_logic_vector(31 downto 0);
    signal exec_mret             : std_logic;

    signal trap_active           : std_logic;
    signal trap_cause            : std_logic_vector(31 downto 0);
    signal trap_tval             : std_logic_vector(31 downto 0);
    signal csr_trap_enter        : std_logic;
    signal csr_mret              : std_logic;
    signal csr_retire            : std_logic;
    signal mtvec_base            : std_logic_vector(31 downto 0);
    signal mepc_value            : std_logic_vector(31 downto 0);
begin
    instr_addr <= pc;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            if trap_active = '1' then
                pc <= mtvec_base;
            elsif exec_mret = '1' then
                pc <= mepc_value;
            else
                pc <= exec_next_pc;
            end if;
        end if;
    end process;

    process(all)
    begin
        trap_active <= '0';
        trap_cause <= (others => '0');
        trap_tval <= (others => '0');

        if compressed_illegal = '1' then
            trap_active <= '1';
            trap_cause <= x"00000002";
            trap_tval <= instr_data;
        elsif exec_exception = '1' then
            trap_active <= '1';
            trap_cause <= exec_exception_cause;
            trap_tval <= exec_exception_tval;
        elsif csr_illegal = '1' then
            trap_active <= '1';
            trap_cause <= x"00000002";
            trap_tval <= instr_data;
        end if;
    end process;

    csr_trap_enter <= '1' when rst = '0' and trap_active = '1' else '0';
    csr_mret <= '1' when rst = '0' and trap_active = '0' and exec_mret = '1' else '0';
    csr_retire <= '1' when rst = '0' and trap_active = '0' else '0';

    rf_rd_write <= '1' when rst = '0' and trap_active = '0' and rd_write = '1' else '0';

    data_addr <= exec_data_addr;
    data_width <= exec_data_width;
    data_write <= '1' when rst = '0' and trap_active = '0' and exec_data_write = '1' else '0';
    data_write_data <= exec_data_write_data
        when rst = '0' and trap_active = '0' and exec_data_write = '1'
        else (others => '0');

    u_register_file : entity work.register_file
        port map (
            clk      => clk,
            rst      => rst,
            rs1_addr => canonical_instr(19 downto 15),
            rs2_addr => canonical_instr(24 downto 20),
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            rd_addr  => rd_addr,
            rd_data  => rd_data,
            rd_write => rf_rd_write
        );

    u_instruction_decompressor : entity work.instruction_decompressor
        port map (
            instr_data    => instr_data,
            instr         => canonical_instr,
            is_compressed => is_compressed,
            illegal       => compressed_illegal
        );

    u_execute_unit : entity work.execute_unit
        port map (
            instr             => canonical_instr,
            is_compressed     => is_compressed,
            compressed_illegal => compressed_illegal,
            raw_instr         => instr_data,
            pc                => pc,
            rs1_data          => rs1_data,
            rs2_data          => rs2_data,
            data_read_data    => data_read_data,
            csr_read_data     => csr_read_data,
            csr_illegal       => csr_illegal,
            rd_addr           => rd_addr,
            rd_data           => rd_data,
            rd_write          => rd_write,
            next_pc           => exec_next_pc,
            data_addr         => exec_data_addr,
            data_write        => exec_data_write,
            data_width        => exec_data_width,
            data_write_data   => exec_data_write_data,
            csr_req           => csr_req,
            csr_addr          => csr_addr,
            csr_funct3        => csr_funct3,
            csr_rs1_data      => csr_rs1_data,
            csr_zimm          => csr_zimm,
            exception         => exec_exception,
            exception_cause   => exec_exception_cause,
            exception_tval    => exec_exception_tval,
            mret              => exec_mret
        );

    u_csr_unit : entity work.csr_unit
        port map (
            clk           => clk,
            rst           => rst,
            csr_req       => csr_req,
            csr_addr      => csr_addr,
            csr_funct3    => csr_funct3,
            csr_rs1_data  => csr_rs1_data,
            csr_zimm      => csr_zimm,
            csr_read_data => csr_read_data,
            csr_illegal   => csr_illegal,
            trap_enter    => csr_trap_enter,
            trap_pc       => pc,
            trap_cause    => trap_cause,
            trap_tval     => trap_tval,
            mret          => csr_mret,
            retire        => csr_retire,
            mtvec_base    => mtvec_base,
            mepc_value    => mepc_value
        );
end structural;
