library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity memory_access is
    port(
        is_store : in std_logic;
        funct3 : in std_logic_vector(2 downto 0);
        effective_addr : in std_logic_vector(31 downto 0);
        store_data : in std_logic_vector(31 downto 0);
        read_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        load_data : out std_logic_vector(31 downto 0)
    );
end memory_access;

architecture rtl of memory_access is
    signal byte_sel : std_logic_vector(7 downto 0);
    signal half_sel : std_logic_vector(15 downto 0);
    signal dw : std_logic_vector(1 downto 0);
    signal wr : std_logic;
    signal load_val : std_logic_vector(31 downto 0);
begin
    -- Address and store data pass through unchanged.
    data_addr <= effective_addr;
    data_write_data <= store_data;

    -- Little-endian byte selection based on the low address bits.
    with effective_addr(1 downto 0) select
        byte_sel <= read_data(7 downto 0) when "00",
                    read_data(15 downto 8) when "01",
                    read_data(23 downto 16) when "10",
                    read_data(31 downto 24) when others;

    -- Halfword selection based on address bit 1.
    with effective_addr(1) select
        half_sel <= read_data(15 downto 0) when '0',
                    read_data(31 downto 16) when others;

    process(is_store, funct3, byte_sel, half_sel, read_data)
    begin
        dw <= "10";
        wr <= '0';
        load_val <= (others => '0');

        if is_store = '1' then
            case funct3 is
                when "000" =>
                    dw <= "00";
                    wr <= '1';
                when "001" =>
                    dw <= "01";
                    wr <= '1';
                when "010" =>
                    dw <= "10";
                    wr <= '1';
                when others =>
                    dw <= "10";
                    wr <= '0';
            end case;
        elsif is_store = '0' then
            case funct3 is
                when "000" =>
                    dw <= "00";
                    load_val <= std_logic_vector(resize(signed(byte_sel), 32));
                when "001" =>
                    dw <= "01";
                    load_val <= std_logic_vector(resize(signed(half_sel), 32));
                when "010" =>
                    dw <= "10";
                    load_val <= read_data;
                when "100" =>
                    dw <= "00";
                    load_val <= std_logic_vector(resize(unsigned(byte_sel), 32));
                when "101" =>
                    dw <= "01";
                    load_val <= std_logic_vector(resize(unsigned(half_sel), 32));
                when others =>
                    dw <= "10";
                    load_val <= (others => '0');
            end case;
        else
            dw <= "10";
            wr <= '0';
            load_val <= (others => '0');
        end if;
    end process;

    data_width <= dw;
    data_write <= wr;
    load_data <= load_val;
end rtl;
