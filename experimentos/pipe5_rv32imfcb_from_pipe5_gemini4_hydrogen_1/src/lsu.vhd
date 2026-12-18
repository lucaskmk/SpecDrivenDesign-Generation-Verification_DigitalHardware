library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity lsu is
    port(
        addr_low      : in  std_logic_vector(1 downto 0);
        data_width    : in  std_logic_vector(1 downto 0);
        load_unsigned : in  std_logic;
        mem_read_data : in  std_logic_vector(31 downto 0);
        load_data     : out std_logic_vector(31 downto 0)
    );
end lsu;

architecture rtl of lsu is
begin
    process(addr_low, data_width, load_unsigned, mem_read_data)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
    begin
        load_data     <= (others => '0');
        selected_byte := (others => '0');
        selected_half := (others => '0');

        case data_width is
            when "00" =>
                case addr_low is
                    when "00" =>
                        selected_byte := mem_read_data(7 downto 0);
                    when "01" =>
                        selected_byte := mem_read_data(15 downto 8);
                    when "10" =>
                        selected_byte := mem_read_data(23 downto 16);
                    when others =>
                        selected_byte := mem_read_data(31 downto 24);
                end case;

                if load_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(selected_byte), 32));
                else
                    load_data <= std_logic_vector(resize(signed(selected_byte), 32));
                end if;

            when "01" =>
                if addr_low(1) = '0' then
                    selected_half := mem_read_data(15 downto 0);
                else
                    selected_half := mem_read_data(31 downto 16);
                end if;

                if load_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(selected_half), 32));
                else
                    load_data <= std_logic_vector(resize(signed(selected_half), 32));
                end if;

            when "10" =>
                load_data <= mem_read_data;

            when others =>
                load_data <= mem_read_data;
        end case;
    end process;
end rtl;
