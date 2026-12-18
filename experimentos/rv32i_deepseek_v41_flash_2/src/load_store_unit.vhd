library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        addr           : in  std_logic_vector(31 downto 0);
        store_data_in  : in  std_logic_vector(31 downto 0);
        read_data      : in  std_logic_vector(31 downto 0);
        funct3         : in  std_logic_vector(2 downto 0);
        is_load        : in  std_logic;
        is_store       : in  std_logic;
        load_data      : out std_logic_vector(31 downto 0);
        store_data_out : out std_logic_vector(31 downto 0);
        data_width     : out std_logic_vector(1 downto 0)
    );
end load_store_unit;

architecture combinational of load_store_unit is

    -- Selected byte lane (based on addr(1 downto 0)).
    signal byte_lane : std_logic_vector(7 downto 0);

    -- Selected halfword lane (based on addr(1)).
    signal half_lane : std_logic_vector(15 downto 0);

    -- Classified operation flags.
    signal load_active  : std_logic;
    signal store_active : std_logic;

begin

    -- Byte lane selection: offset 00 -> bits 7:0, 01 -> 15:8,
    -- 10 -> 23:16, 11 -> 31:24.
    byte_lane <= read_data(7 downto 0)   when addr(1 downto 0) = "00" else
                 read_data(15 downto 8)  when addr(1 downto 0) = "01" else
                 read_data(23 downto 16) when addr(1 downto 0) = "10" else
                 read_data(31 downto 24);

    -- Halfword lane selection: uses only addr(1); addr(0) is ignored.
    half_lane <= read_data(15 downto 0)  when addr(1) = '0' else
                 read_data(31 downto 16);

    -- Control qualification: a load is active only for the valid load
    -- funct3 encodings; a store is active only for the valid store ones.
    load_active <= '1' when (is_load = '1' and is_store = '0' and
                             (funct3 = "000" or funct3 = "001" or funct3 = "010" or
                              funct3 = "100" or funct3 = "101")) else
                   '0';

    store_active <= '1' when (is_store = '1' and is_load = '0' and
                              (funct3 = "000" or funct3 = "001" or funct3 = "010")) else
                    '0';

    -- Load data formatting (inactive -> all zeros).
    process(load_active, funct3, byte_lane, half_lane, read_data)
    begin
        load_data <= (others => '0');
        if load_active = '1' then
            case funct3 is
                when "000" =>  -- LB: sign-extend byte
                    load_data <= std_logic_vector(resize(signed(byte_lane), 32));
                when "100" =>  -- LBU: zero-extend byte
                    load_data <= std_logic_vector(resize(unsigned(byte_lane), 32));
                when "001" =>  -- LH: sign-extend halfword
                    load_data <= std_logic_vector(resize(signed(half_lane), 32));
                when "101" =>  -- LHU: zero-extend halfword
                    load_data <= std_logic_vector(resize(unsigned(half_lane), 32));
                when "010" =>  -- LW: word pass-through
                    load_data <= read_data;
                when others =>
                    load_data <= (others => '0');
            end case;
        end if;
    end process;

    -- Store data formatting: full 32-bit pass-through when active,
    -- all zeros otherwise.
    process(store_active, store_data_in)
    begin
        if store_active = '1' then
            store_data_out <= store_data_in;
        else
            store_data_out <= (others => '0');
        end if;
    end process;

    -- data_width depends only on control + funct3.
    process(load_active, store_active, funct3)
    begin
        if load_active = '1' then
            case funct3 is
                when "000" | "100" => data_width <= "00";  -- byte
                when "001" | "101" => data_width <= "01";  -- halfword
                when "010"         => data_width <= "10";  -- word
                when others        => data_width <= "00";
            end case;
        elsif store_active = '1' then
            case funct3 is
                when "000"  => data_width <= "00";  -- byte
                when "001"  => data_width <= "01";  -- halfword
                when "010"  => data_width <= "10";  -- word
                when others => data_width <= "00";
            end case;
        else
            data_width <= "00";
        end if;
    end process;

end combinational;
