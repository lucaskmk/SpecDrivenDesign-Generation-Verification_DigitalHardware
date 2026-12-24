library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_unit is
    port(
        mem_data : in std_logic_vector(31 downto 0);
        addr_low : in std_logic_vector(1 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        load_data : out std_logic_vector(31 downto 0)
    );
end load_unit;

architecture rtl of load_unit is
    signal byte_sel : std_logic_vector(7 downto 0);
    signal half_sel : std_logic_vector(15 downto 0);
begin

    -- Little-endian byte selection
    with addr_low select
        byte_sel <= mem_data(7 downto 0)   when "00",
                    mem_data(15 downto 8)  when "01",
                    mem_data(23 downto 16) when "10",
                    mem_data(31 downto 24) when others;

    -- Halfword selection ignores addr_low(0)
    half_sel <= mem_data(31 downto 16) when addr_low(1) = '1' else
                mem_data(15 downto 0);

    -- Extension and operation selection
    process(all)
    begin
        load_data <= (others => '0');
        case funct3 is
            when "000" => -- LB
                load_data <= std_logic_vector(resize(signed(byte_sel), 32));
            when "001" => -- LH
                load_data <= std_logic_vector(resize(signed(half_sel), 32));
            when "010" => -- LW
                load_data <= mem_data;
            when "100" => -- LBU
                load_data <= std_logic_vector(resize(unsigned(byte_sel), 32));
            when "101" => -- LHU
                load_data <= std_logic_vector(resize(unsigned(half_sel), 32));
            when others =>
                load_data <= (others => '0');
        end case;
    end process;

end rtl;
