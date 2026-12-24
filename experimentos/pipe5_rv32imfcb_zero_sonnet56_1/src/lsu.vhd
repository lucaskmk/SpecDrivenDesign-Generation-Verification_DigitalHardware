library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity lsu is
    port(
        ex_funct3 : in std_logic_vector(2 downto 0);
        ex_addr_lo : in std_logic_vector(1 downto 0);
        ex_misaligned : out std_logic;
        mem_funct3 : in std_logic_vector(2 downto 0);
        mem_addr_lo : in std_logic_vector(1 downto 0);
        mem_store_value : in std_logic_vector(31 downto 0);
        data_read_data : in std_logic_vector(31 downto 0);
        data_width : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        load_result : out std_logic_vector(31 downto 0)
    );
end lsu;

architecture rtl of lsu is
begin

    -- EX side: misalignment detection
    ex_check : process(ex_funct3, ex_addr_lo)
    begin
        ex_misaligned <= '0';
        case ex_funct3(1 downto 0) is
            when "01" =>
                ex_misaligned <= ex_addr_lo(0);
            when "10" =>
                ex_misaligned <= ex_addr_lo(1) or ex_addr_lo(0);
            when others =>
                ex_misaligned <= '0';
        end case;
    end process;

    -- MEM side: width and store data pass-through
    data_width <= mem_funct3(1 downto 0);
    data_write_data <= mem_store_value;

    -- MEM side: load lane selection and extension
    load_format : process(mem_funct3, mem_addr_lo, data_read_data)
        variable byte_v : std_logic_vector(7 downto 0);
        variable half_v : std_logic_vector(15 downto 0);
    begin
        case mem_addr_lo is
            when "00" => byte_v := data_read_data(7 downto 0);
            when "01" => byte_v := data_read_data(15 downto 8);
            when "10" => byte_v := data_read_data(23 downto 16);
            when others => byte_v := data_read_data(31 downto 24);
        end case;

        if mem_addr_lo(1) = '1' then
            half_v := data_read_data(31 downto 16);
        else
            half_v := data_read_data(15 downto 0);
        end if;

        case mem_funct3(1 downto 0) is
            when "00" =>
                if mem_funct3(2) = '1' then
                    load_result <= std_logic_vector(resize(unsigned(byte_v), 32));
                else
                    load_result <= std_logic_vector(resize(signed(byte_v), 32));
                end if;
            when "01" =>
                if mem_funct3(2) = '1' then
                    load_result <= std_logic_vector(resize(unsigned(half_v), 32));
                else
                    load_result <= std_logic_vector(resize(signed(half_v), 32));
                end if;
            when others =>
                load_result <= data_read_data;
        end case;
    end process;

end rtl;
