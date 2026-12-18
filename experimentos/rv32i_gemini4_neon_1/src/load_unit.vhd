library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_unit is
    port(
        mem_data    : in  std_logic_vector(31 downto 0);
        addr_offset : in  std_logic_vector(1 downto 0);
        funct3      : in  std_logic_vector(2 downto 0);
        load_data   : out std_logic_vector(31 downto 0)
    );
end entity load_unit;

architecture rtl of load_unit is
begin
    process(mem_data, addr_offset, funct3)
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
                selected_byte := mem_data(7 downto 0);
            when "01" =>
                selected_byte := mem_data(15 downto 8);
            when "10" =>
                selected_byte := mem_data(23 downto 16);
            when "11" =>
                selected_byte := mem_data(31 downto 24);
            when others =>
                selected_byte := (others => '0');
        end case;

        -- Select little-endian halfword lane using bit 1 of byte offset
        if addr_offset(1) = '0' then
            selected_half := mem_data(15 downto 0);
        else
            selected_half := mem_data(31 downto 16);
        end if;

        -- Format output according to RV32I load funct3 encoding
        case funct3 is
            when "000" => -- LB: sign-extended byte
                load_data <= std_logic_vector(resize(signed(selected_byte), 32));
            when "001" => -- LH: sign-extended halfword
                load_data <= std_logic_vector(resize(signed(selected_half), 32));
            when "010" => -- LW: full 32-bit word
                load_data <= mem_data;
            when "100" => -- LBU: zero-extended byte
                load_data <= std_logic_vector(resize(unsigned(selected_byte), 32));
            when "101" => -- LHU: zero-extended halfword
                load_data <= std_logic_vector(resize(unsigned(selected_half), 32));
            when others => -- Reserved funct3 encodings
                load_data <= (others => '0');
        end case;
    end process;
end architecture rtl;
