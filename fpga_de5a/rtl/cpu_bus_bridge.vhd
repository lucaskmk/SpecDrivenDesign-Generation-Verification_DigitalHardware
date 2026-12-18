-- Bus bridge, byte-lane shifter, and MMIO telemetry for SpecHDL CPUs.
-- Memory map:
--   0x0000_0000 .. 0x0000_FFFF : ROM_D (read-only)
--   0x0001_0000 .. 0x0001_FFFF : RAM0  (read/write with byte enables)
--   0x0002_0000 .. 0x0002_001F : MMIO  (CYCLE_LO, CYCLE_HI, MARK, TOHOST)
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu_bus_bridge is
    port (
        clk_mem         : in  std_logic;
        rst             : in  std_logic;
        commit_en       : in  std_logic;

        -- CPU data interface (standardized SpecHDL entity cpu)
        data_addr       : in  std_logic_vector(31 downto 0);
        data_write      : in  std_logic;
        data_width      : in  std_logic_vector(1 downto 0);
        data_write_data : in  std_logic_vector(31 downto 0);
        data_read_data  : out std_logic_vector(31 downto 0);

        -- ROM_D interface
        rom_d_addr      : out std_logic_vector(13 downto 0);
        rom_d_q         : in  std_logic_vector(31 downto 0);

        -- RAM0 interface
        ram_addr        : out std_logic_vector(13 downto 0);
        ram_byteena     : out std_logic_vector(3 downto 0);
        ram_wren        : out std_logic;
        ram_data        : out std_logic_vector(31 downto 0);
        ram_q           : in  std_logic_vector(31 downto 0);

        -- Telemetry outputs
        hw_cycles_lo    : out std_logic_vector(31 downto 0);
        hw_cycles_hi    : out std_logic_vector(31 downto 0);
        tohost_out      : out std_logic_vector(31 downto 0);
        status_running  : out std_logic;
        status_pass     : out std_logic;
        status_fail     : out std_logic
    );
end entity cpu_bus_bridge;

architecture rtl of cpu_bus_bridge is
    signal sel_rom  : std_logic;
    signal sel_ram  : std_logic;
    signal sel_mmio : std_logic;

    signal cycles_cnt : unsigned(63 downto 0) := (others => '0');
    signal counting   : std_logic := '0';
    signal tohost_reg : std_logic_vector(31 downto 0) := (others => '0');
    signal pass_reg   : std_logic := '0';
    signal fail_reg   : std_logic := '0';
    signal mmio_rdata : std_logic_vector(31 downto 0);
begin
    -- Address decoding
    sel_rom  <= '1' when data_addr(31 downto 16) = x"0000" else '0';
    sel_ram  <= '1' when data_addr(31 downto 16) = x"0001" else '0';
    sel_mmio <= '1' when data_addr(31 downto 16) = x"0002" else '0';

    rom_d_addr <= data_addr(15 downto 2);
    ram_addr   <= data_addr(15 downto 2);

    -- Byte-lane replication & byte-enable generation for SB/SH/SW
    p_store_lanes : process(data_width, data_addr, data_write_data)
        variable b : std_logic_vector(7 downto 0);
        variable h : std_logic_vector(15 downto 0);
    begin
        b := data_write_data(7 downto 0);
        h := data_write_data(15 downto 0);
        case data_width is
            when "00" => -- SB
                ram_data <= b & b & b & b;
                case data_addr(1 downto 0) is
                    when "00"   => ram_byteena <= "0001";
                    when "01"   => ram_byteena <= "0010";
                    when "10"   => ram_byteena <= "0100";
                    when others => ram_byteena <= "1000";
                end case;
            when "01" => -- SH
                ram_data <= h & h;
                if data_addr(1) = '0' then
                    ram_byteena <= "0011";
                else
                    ram_byteena <= "1100";
                end if;
            when others => -- SW ("10")
                ram_data    <= data_write_data;
                ram_byteena <= "1111";
        end case;
    end process p_store_lanes;

    -- Atomic single-pulse RAM write at the end of each CPU cycle
    ram_wren <= '1' when (rst = '0' and sel_ram = '1' and data_write = '1' and commit_en = '1') else '0';

    -- MMIO registers (updated at commit_en = '1', i.e. once per CPU cycle)
    p_mmio : process(clk_mem)
    begin
        if rising_edge(clk_mem) then
            if rst = '1' then
                cycles_cnt <= (others => '0');
                counting   <= '0';
                tohost_reg <= (others => '0');
                pass_reg   <= '0';
                fail_reg   <= '0';
            elsif commit_en = '1' then
                -- Increment hardware cycle counter while MARK=1 is active
                if counting = '1' then
                    cycles_cnt <= cycles_cnt + 1;
                end if;

                -- MMIO writes
                if sel_mmio = '1' and data_write = '1' then
                    case data_addr(5 downto 2) is
                        when "0010" => -- 0x0002_0008 : MARK
                            if data_write_data = x"00000001" then
                                cycles_cnt <= (others => '0');
                                counting   <= '1';
                            elsif data_write_data = x"00000002" then
                                counting   <= '0';
                            end if;
                        when "0011" => -- 0x0002_000C : TOHOST
                            tohost_reg <= data_write_data;
                            if data_write_data = x"00000001" then
                                pass_reg <= '1';
                                fail_reg <= '0';
                            elsif data_write_data /= x"00000000" then
                                pass_reg <= '0';
                                fail_reg <= '1';
                            end if;
                        when others =>
                            null;
                    end case;
                end if;
            end if;
        end if;
    end process p_mmio;

    -- MMIO read mux
    p_mmio_rd : process(data_addr, cycles_cnt, tohost_reg, counting)
    begin
        case data_addr(5 downto 2) is
            when "0000" => mmio_rdata <= std_logic_vector(cycles_cnt(31 downto 0));
            when "0001" => mmio_rdata <= std_logic_vector(cycles_cnt(63 downto 32));
            when "0010" => mmio_rdata <= (31 downto 1 => '0') & counting;
            when "0011" => mmio_rdata <= tohost_reg;
            when others => mmio_rdata <= (others => '0');
        end case;
    end process p_mmio_rd;

    -- Read data mux back to CPU
    data_read_data <= rom_d_q    when sel_rom  = '1' else
                      ram_q      when sel_ram  = '1' else
                      mmio_rdata when sel_mmio = '1' else
                      (others => '0');

    hw_cycles_lo   <= std_logic_vector(cycles_cnt(31 downto 0));
    hw_cycles_hi   <= std_logic_vector(cycles_cnt(63 downto 32));
    tohost_out     <= tohost_reg;
    status_running <= not (pass_reg or fail_reg);
    status_pass    <= pass_reg;
    status_fail    <= fail_reg;
end architecture rtl;
