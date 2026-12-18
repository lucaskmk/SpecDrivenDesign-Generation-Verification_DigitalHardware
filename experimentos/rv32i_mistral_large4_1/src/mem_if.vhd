library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity mem_if is
    port(
        alu_result : in std_logic_vector(31 downto 0);
        rs2_data : in std_logic_vector(31 downto 0);
        mem_write : in std_logic;
        mem_width : in std_logic_vector(1 downto 0);
        load_en : in std_logic;
        load_signed : in std_logic;
        data_read_data : in std_logic_vector(31 downto 0);
        data_addr : out std_logic_vector(31 downto 0);
        data_write : out std_logic;
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        load_data : out std_logic_vector(31 downto 0)
    );
end mem_if;

architecture rtl of mem_if is
begin
    data_addr <= alu_result;
    data_write <= mem_write;
    data_width <= mem_width;
    data_write_data <= rs2_data;

    load_proc: process(alu_result, mem_width, load_en, load_signed, data_read_data)
        variable offset : std_logic_vector(1 downto 0);
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        load_data <= (others => '0');

        if load_en = '1' then
            offset := alu_result(1 downto 0);

            case mem_width is
                when "10" =>
                    load_data <= data_read_data;

                when "01" =>
                    if offset(1) = '0' then
                        half_v := data_read_data(15 downto 0);
                    else
                        half_v := data_read_data(31 downto 16);
                    end if;

                    if load_signed = '1' then
                        load_data <= std_logic_vector(resize(signed(half_v), 32));
                    else
                        load_data <= std_logic_vector(resize(unsigned(half_v), 32));
                    end if;

                when "00" =>
                    case offset is
                        when "00" =>
                            byte_v := data_read_data(7 downto 0);
                        when "01" =>
                            byte_v := data_read_data(15 downto 8);
                        when "10" =>
                            byte_v := data_read_data(23 downto 16);
                        when others =>
                            byte_v := data_read_data(31 downto 24);
                    end case;

                    if load_signed = '1' then
                        load_data <= std_logic_vector(resize(signed(byte_v), 32));
                    else
                        load_data <= std_logic_vector(resize(unsigned(byte_v), 32));
                    end if;

                when others =>
                    load_data <= (others => '0');
            end case;
        end if;
    end process load_proc;

end rtl;
