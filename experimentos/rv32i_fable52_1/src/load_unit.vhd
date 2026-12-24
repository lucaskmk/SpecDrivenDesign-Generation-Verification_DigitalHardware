library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_unit is
    port(
        data_read_data : in std_logic_vector(31 downto 0);
        addr_low : in std_logic_vector(1 downto 0);
        mem_width : in std_logic_vector(1 downto 0);
        load_unsigned : in std_logic;
        load_data : out std_logic_vector(31 downto 0)
    );
end load_unit;

architecture rtl of load_unit is
begin

    -- Purely combinational slice selection and extension.
    process(data_read_data, addr_low, mem_width, load_unsigned)
        variable byte_sel : std_logic_vector(7 downto 0);
        variable half_sel : std_logic_vector(15 downto 0);
    begin
        -- Default values (avoid latches).
        load_data <= data_read_data;

        -- Byte lane selection (little-endian).
        case addr_low is
            when "00" =>
                byte_sel := data_read_data(7 downto 0);
            when "01" =>
                byte_sel := data_read_data(15 downto 8);
            when "10" =>
                byte_sel := data_read_data(23 downto 16);
            when others =>
                byte_sel := data_read_data(31 downto 24);
        end case;

        -- Halfword lane selection: only addr_low(1) matters.
        if addr_low(1) = '1' then
            half_sel := data_read_data(31 downto 16);
        else
            half_sel := data_read_data(15 downto 0);
        end if;

        case mem_width is
            when "00" =>
                if load_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(byte_sel), 32));
                else
                    load_data <= std_logic_vector(resize(signed(byte_sel), 32));
                end if;
            when "01" =>
                if load_unsigned = '1' then
                    load_data <= std_logic_vector(resize(unsigned(half_sel), 32));
                else
                    load_data <= std_logic_vector(resize(signed(half_sel), 32));
                end if;
            when others =>
                -- Word ("10") and reserved ("11"): full word unchanged.
                load_data <= data_read_data;
        end case;
    end process;

end rtl;
