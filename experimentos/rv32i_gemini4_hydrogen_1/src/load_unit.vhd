library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_unit is
    port(
        raw_data    : in  std_logic_vector(31 downto 0);
        addr_offset : in  std_logic_vector(1 downto 0);
        width       : in  std_logic_vector(1 downto 0);
        is_unsigned : in  std_logic;
        load_data   : out std_logic_vector(31 downto 0)
    );
end load_unit;

architecture rtl of load_unit is
begin
    process(raw_data, addr_offset, width, is_unsigned)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
    begin
        -- Default assignments to prevent latch inference
        selected_byte := (others => '0');
        selected_half := (others => '0');
        load_data     <= (others => '0');

        -- Select little-endian byte lane
        case addr_offset is
            when "00" =>
                selected_byte := raw_data(7 downto 0);
            when "01" =>
                selected_byte := raw_data(15 downto 8);
            when "10" =>
                selected_byte := raw_data(23 downto 16);
            when "11" =>
                selected_byte := raw_data(31 downto 24);
            when others =>
                selected_byte := (others => '0');
        end case;

        -- Select little-endian halfword lane
        case addr_offset is
            when "00" | "01" =>
                selected_half := raw_data(15 downto 0);
            when "10" | "11" =>
                selected_half := raw_data(31 downto 16);
            when others =>
                selected_half := (others => '0');
        end case;

        -- Apply transfer width and sign/zero extension
        case width is
            when "00" =>
                if is_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(selected_byte), 32));
                else
                    load_data <= std_logic_vector(resize(signed(selected_byte), 32));
                end if;
            when "01" =>
                if is_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(selected_half), 32));
                else
                    load_data <= std_logic_vector(resize(signed(selected_half), 32));
                end if;
            when "10" =>
                load_data <= raw_data;
            when others =>
                load_data <= (others => '0');
        end case;
    end process;
end rtl;
