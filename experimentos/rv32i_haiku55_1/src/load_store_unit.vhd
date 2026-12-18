-- src/load_store_unit.vhd
-- Purely combinational load/store data helper for the RV32I single-cycle CPU.
-- Selects and extends load data from the memory word, passes store data
-- through in its least significant lanes, and reports the access width.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        addr            : in  std_logic_vector(1 downto 0);
        funct3          : in  std_logic_vector(2 downto 0);
        store_data_in   : in  std_logic_vector(31 downto 0);
        mem_read_word   : in  std_logic_vector(31 downto 0);
        load_data       : out std_logic_vector(31 downto 0);
        data_width      : out std_logic_vector(1 downto 0);
        store_data_out  : out std_logic_vector(31 downto 0)
    );
end load_store_unit;

architecture rtl of load_store_unit is
    signal byte_sel : std_logic_vector(7 downto 0);
    signal half_sel : std_logic_vector(15 downto 0);
begin

    -- Width output: directly the low two bits of funct3.
    data_width <= funct3(1 downto 0);

    -- Byte selection by byte offset addr(1 downto 0), little-endian.
    byte_sel_proc : process(addr, mem_read_word)
    begin
        case addr is
            when "00"   => byte_sel <= mem_read_word(7 downto 0);
            when "01"   => byte_sel <= mem_read_word(15 downto 8);
            when "10"   => byte_sel <= mem_read_word(23 downto 16);
            when others => byte_sel <= mem_read_word(31 downto 24);
        end case;
    end process byte_sel_proc;

    -- Halfword selection depends only on addr(1).
    half_sel_proc : process(addr, mem_read_word)
    begin
        if addr(1) = '0' then
            half_sel <= mem_read_word(15 downto 0);
        else
            half_sel <= mem_read_word(31 downto 16);
        end if;
    end process half_sel_proc;

    -- Load data selection and extension.
    load_proc : process(funct3, byte_sel, half_sel, mem_read_word)
    begin
        case funct3 is
            when "000" =>   -- LB
                load_data <= std_logic_vector(resize(signed(byte_sel), 32));
            when "001" =>   -- LH
                load_data <= std_logic_vector(resize(signed(half_sel), 32));
            when "010" =>   -- LW
                load_data <= mem_read_word;
            when "100" =>   -- LBU
                load_data <= std_logic_vector(resize(unsigned(byte_sel), 32));
            when "101" =>   -- LHU
                load_data <= std_logic_vector(resize(unsigned(half_sel), 32));
            when others =>  -- unsupported encodings
                load_data <= (others => '0');
        end case;
    end process load_proc;

    -- Store data: least significant lanes, zero-filled for SB and SH,
    -- pass-through for everything else. Independent of addr.
    store_proc : process(funct3, store_data_in)
    begin
        case funct3 is
            when "000" =>   -- SB
                store_data_out <= (31 downto 8 => '0') & store_data_in(7 downto 0);
            when "001" =>   -- SH
                store_data_out <= (31 downto 16 => '0') & store_data_in(15 downto 0);
            when others =>  -- SW and unsupported encodings: pass-through
                store_data_out <= store_data_in;
        end case;
    end process store_proc;

end architecture rtl;
