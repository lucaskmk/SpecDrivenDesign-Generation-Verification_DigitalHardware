library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_align is
    port(
        data_read_data : in std_logic_vector(31 downto 0);
        data_addr : in std_logic_vector(31 downto 0);
        load_sel : in std_logic_vector(2 downto 0);
        load_data : out std_logic_vector(31 downto 0);
        store_data : in std_logic_vector(31 downto 0);
        write_data : out std_logic_vector(31 downto 0)
    );
end load_align;

architecture rtl of load_align is

    -- Selected fields from the little-endian word on data_read_data.
    signal byte_field  : std_logic_vector(7 downto 0);
    signal half_field  : std_logic_vector(15 downto 0);

    -- Single driver for the aligned load result.
    signal aligned     : std_logic_vector(31 downto 0);

begin

    ----------------------------------------------------------------
    -- Byte selection: k = data_addr(1 downto 0), used unmasked.
    --   00 -> bits 7:0, 01 -> bits 15:8, 10 -> bits 23:16, 11 -> bits 31:24
    ----------------------------------------------------------------
    process(data_addr, data_read_data)
    begin
        case data_addr(1 downto 0) is
            when "00"   => byte_field <= data_read_data(7 downto 0);
            when "01"   => byte_field <= data_read_data(15 downto 8);
            when "10"   => byte_field <= data_read_data(23 downto 16);
            when others => byte_field <= data_read_data(31 downto 24);
        end case;
    end process;

    ----------------------------------------------------------------
    -- Halfword selection: h = data_addr(1) only; data_addr(0) is ignored.
    --   0 -> bits 15:0, 1 -> bits 31:16
    ----------------------------------------------------------------
    process(data_addr, data_read_data)
    begin
        if data_addr(1) = '0' then
            half_field <= data_read_data(15 downto 0);
        else
            half_field <= data_read_data(31 downto 16);
        end if;
    end process;

    ----------------------------------------------------------------
    -- Load alignment / extension. This is the ONLY driver of 'aligned'.
    --   000 LB  : sign-extended byte
    --   001 LH  : sign-extended halfword
    --   010 LW  : whole word
    --   100 LBU : zero-extended byte
    --   101 LHU : zero-extended halfword
    --   011/110/111 reserved : zero
    ----------------------------------------------------------------
    process(load_sel, byte_field, half_field, data_read_data)
    begin
        case load_sel is
            when "000"   =>  -- LB
                aligned <= std_logic_vector(resize(signed(byte_field), 32));
            when "001"   =>  -- LH
                aligned <= std_logic_vector(resize(signed(half_field), 32));
            when "010"   =>  -- LW
                aligned <= data_read_data;
            when "100"   =>  -- LBU
                aligned <= std_logic_vector(resize(unsigned(byte_field), 32));
            when "101"   =>  -- LHU
                aligned <= std_logic_vector(resize(unsigned(half_field), 32));
            when others =>  -- reserved encodings 011, 110, 111
                aligned <= (others => '0');
        end case;
    end process;

    load_data <= aligned;

    ----------------------------------------------------------------
    -- Store path: forward the register value bit-exact. The consumer
    -- applies data_width; nothing is masked, shifted or truncated here.
    ----------------------------------------------------------------
    write_data <= store_data;

end rtl;
