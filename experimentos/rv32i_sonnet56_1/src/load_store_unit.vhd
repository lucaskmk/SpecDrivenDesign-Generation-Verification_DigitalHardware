library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        funct3 : in std_logic_vector(2 downto 0);
        is_mem : in std_logic;
        addr_low : in std_logic_vector(1 downto 0);
        data_read_data : in std_logic_vector(31 downto 0);
        data_width : out std_logic_vector(1 downto 0);
        load_data : out std_logic_vector(31 downto 0)
    );
end load_store_unit;

architecture rtl of load_store_unit is
    signal byte_sel : std_logic_vector(7 downto 0);
    signal half_sel : std_logic_vector(15 downto 0);
begin
    -- Bus width code: follows funct3 only for memory accesses.
    data_width <= funct3(1 downto 0) when is_mem = '1' else "10";

    -- Little-endian byte lane selection.
    with addr_low select
        byte_sel <= data_read_data(7 downto 0)   when "00",
                    data_read_data(15 downto 8)  when "01",
                    data_read_data(23 downto 16) when "10",
                    data_read_data(31 downto 24) when others;

    -- Little-endian halfword lane selection.
    half_sel <= data_read_data(31 downto 16) when addr_low(1) = '1'
                else data_read_data(15 downto 0);

    -- Load formatting with sign or zero extension.
    process(funct3, byte_sel, half_sel, data_read_data)
    begin
        case funct3 is
            when "000" =>
                load_data <= std_logic_vector(resize(signed(byte_sel), 32));
            when "001" =>
                load_data <= std_logic_vector(resize(signed(half_sel), 32));
            when "100" =>
                load_data <= std_logic_vector(resize(unsigned(byte_sel), 32));
            when "101" =>
                load_data <= std_logic_vector(resize(unsigned(half_sel), 32));
            when others =>
                load_data <= data_read_data;
        end case;
    end process;
end rtl;
