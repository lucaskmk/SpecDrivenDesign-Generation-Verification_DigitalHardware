library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store_unit is
    port(
        funct3 : in std_logic_vector(2 downto 0);
        addr : in std_logic_vector(31 downto 0);
        mem_read : in std_logic;
        mem_write : in std_logic;
        store_data_in : in std_logic_vector(31 downto 0);
        read_data : in std_logic_vector(31 downto 0);
        data_width : out std_logic_vector(1 downto 0);
        store_data_out : out std_logic_vector(31 downto 0);
        load_data : out std_logic_vector(31 downto 0);
        misaligned_load : out std_logic;
        misaligned_store : out std_logic
    );
end load_store_unit;

architecture rtl of load_store_unit is
    signal misaligned : std_logic;
begin

    -- Store value is passed through unshifted and unmasked.
    store_data_out <= store_data_in;

    -- Access size from funct3(1 downto 0); "11" is treated as word.
    width_proc : process(funct3)
    begin
        case funct3(1 downto 0) is
            when "00" =>
                data_width <= "00";
            when "01" =>
                data_width <= "01";
            when others =>
                data_width <= "10";
        end case;
    end process width_proc;

    -- Misalignment detection by size class.
    misalign_proc : process(funct3, addr)
    begin
        misaligned <= '0';
        case funct3(1 downto 0) is
            when "00" =>
                misaligned <= '0';
            when "01" =>
                if addr(0) = '1' then
                    misaligned <= '1';
                else
                    misaligned <= '0';
                end if;
            when others =>
                if addr(1 downto 0) /= "00" then
                    misaligned <= '1';
                else
                    misaligned <= '0';
                end if;
        end case;
    end process misalign_proc;

    misaligned_load  <= mem_read and misaligned;
    misaligned_store <= mem_write and misaligned;

    -- Load data selection and extension.
    load_proc : process(funct3, addr, read_data)
        variable sel_byte : std_logic_vector(7 downto 0);
        variable sel_half : std_logic_vector(15 downto 0);
    begin
        load_data <= read_data;

        case addr(1 downto 0) is
            when "00" =>
                sel_byte := read_data(7 downto 0);
            when "01" =>
                sel_byte := read_data(15 downto 8);
            when "10" =>
                sel_byte := read_data(23 downto 16);
            when others =>
                sel_byte := read_data(31 downto 24);
        end case;

        if addr(1) = '1' then
            sel_half := read_data(31 downto 16);
        else
            sel_half := read_data(15 downto 0);
        end if;

        case funct3(1 downto 0) is
            when "00" =>
                if funct3(2) = '0' then
                    load_data <= std_logic_vector(resize(signed(sel_byte), 32));
                else
                    load_data <= std_logic_vector(resize(unsigned(sel_byte), 32));
                end if;
            when "01" =>
                if funct3(2) = '0' then
                    load_data <= std_logic_vector(resize(signed(sel_half), 32));
                else
                    load_data <= std_logic_vector(resize(unsigned(sel_half), 32));
                end if;
            when others =>
                load_data <= read_data;
        end case;
    end process load_proc;

end rtl;
