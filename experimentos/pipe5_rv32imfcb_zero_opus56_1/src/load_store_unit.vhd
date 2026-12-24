library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        valid : in std_logic;
        mem_read : in std_logic;
        mem_write : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        addr : in std_logic_vector(31 downto 0);
        store_data : in std_logic_vector(31 downto 0);
        load_data : out std_logic_vector(31 downto 0);
        load_misaligned : out std_logic;
        store_misaligned : out std_logic;
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0)
    );
end load_store_unit;

architecture rtl of load_store_unit is
    signal misaligned : std_logic;
    signal sel_byte : std_logic_vector(7 downto 0);
    signal sel_half : std_logic_vector(15 downto 0);
begin

    -- The address is never masked; it is also used as mtval on a trap.
    data_addr <= addr;

    -- Load lane selection from the aligned little-endian word.
    with addr(1 downto 0) select sel_byte <=
        data_read_data(7 downto 0) when "00",
        data_read_data(15 downto 8) when "01",
        data_read_data(23 downto 16) when "10",
        data_read_data(31 downto 24) when others;

    sel_half <= data_read_data(31 downto 16) when addr(1) = '1'
                else data_read_data(15 downto 0);

    -- Access size, alignment and store data packing.
    size_proc : process(funct3, addr, store_data)
    begin
        -- Word access is the default, including reserved encodings.
        data_width <= "10";
        data_write_data <= store_data;
        misaligned <= addr(1) or addr(0);

        case funct3 is
            when "000" | "100" =>
                data_width <= "00";
                data_write_data <= std_logic_vector(resize(unsigned(store_data(7 downto 0)), 32));
                misaligned <= '0';
            when "001" | "101" =>
                data_width <= "01";
                data_write_data <= std_logic_vector(resize(unsigned(store_data(15 downto 0)), 32));
                misaligned <= addr(0);
            when others =>
                null;
        end case;
    end process size_proc;

    -- Load data extension.
    load_proc : process(funct3, sel_byte, sel_half, data_read_data)
    begin
        load_data <= data_read_data;

        case funct3 is
            when "000" =>
                load_data <= std_logic_vector(resize(signed(sel_byte), 32));
            when "001" =>
                load_data <= std_logic_vector(resize(signed(sel_half), 32));
            when "100" =>
                load_data <= std_logic_vector(resize(unsigned(sel_byte), 32));
            when "101" =>
                load_data <= std_logic_vector(resize(unsigned(sel_half), 32));
            when others =>
                null;
        end case;
    end process load_proc;

    -- Qualified write enable and misalignment flags.
    data_write <= valid and mem_write and (not misaligned);
    load_misaligned <= valid and mem_read and misaligned;
    store_misaligned <= valid and mem_write and misaligned;

end rtl;
