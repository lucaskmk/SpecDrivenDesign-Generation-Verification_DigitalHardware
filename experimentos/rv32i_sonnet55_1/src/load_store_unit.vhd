library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        addr : in std_logic_vector(31 downto 0);
        store_data : in std_logic_vector(31 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        mem_write : in std_logic;
        width_in : in std_logic_vector(1 downto 0);
        data_read_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        load_data : out std_logic_vector(31 downto 0)
    );
end load_store_unit;

architecture rtl of load_store_unit is
begin
    -- Pass-through outputs
    data_addr       <= addr;
    data_write      <= mem_write;
    data_width      <= width_in;
    data_write_data <= store_data;

    -- Load formatting
    process(funct3, addr, data_read_data)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case addr(1 downto 0) is
            when "00"   => byte_v := data_read_data(7 downto 0);
            when "01"   => byte_v := data_read_data(15 downto 8);
            when "10"   => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;

        if addr(1) = '0' then
            half_v := data_read_data(15 downto 0);
        else
            half_v := data_read_data(31 downto 16);
        end if;

        case funct3 is
            when "000" =>
                load_data <= std_logic_vector(resize(signed(byte_v), 32));
            when "001" =>
                load_data <= std_logic_vector(resize(signed(half_v), 32));
            when "010" =>
                load_data <= data_read_data;
            when "100" =>
                load_data <= std_logic_vector(resize(unsigned(byte_v), 32));
            when "101" =>
                load_data <= std_logic_vector(resize(unsigned(half_v), 32));
            when others =>
                load_data <= (others => '0');
        end case;
    end process;
end rtl;
