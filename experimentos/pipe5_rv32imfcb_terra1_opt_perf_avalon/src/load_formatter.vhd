library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_formatter is
    port(
        read_data     : in  std_logic_vector(31 downto 0);
        address_low   : in  std_logic_vector(1 downto 0);
        width         : in  std_logic_vector(1 downto 0);
        load_unsigned : in  std_logic;
        result        : out std_logic_vector(31 downto 0)
    );
end entity load_formatter;

architecture rtl of load_formatter is
begin
    process(all)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
    begin
        selected_byte := (others => '0');
        selected_half := (others => '0');
        result <= (others => '0');

        case width is
            when "00" =>
                case address_low is
                    when "00"   => selected_byte := read_data(7 downto 0);
                    when "01"   => selected_byte := read_data(15 downto 8);
                    when "10"   => selected_byte := read_data(23 downto 16);
                    when others => selected_byte := read_data(31 downto 24);
                end case;

                if load_unsigned = '1' then
                    result <= std_logic_vector(resize(unsigned(selected_byte), 32));
                else
                    result <= std_logic_vector(resize(signed(selected_byte), 32));
                end if;

            when "01" =>
                if address_low(1) = '0' then
                    selected_half := read_data(15 downto 0);
                else
                    selected_half := read_data(31 downto 16);
                end if;

                if load_unsigned = '1' then
                    result <= std_logic_vector(resize(unsigned(selected_half), 32));
                else
                    result <= std_logic_vector(resize(signed(selected_half), 32));
                end if;

            when "10" =>
                result <= read_data;

            when others =>
                null;
        end case;
    end process;
end architecture rtl;
