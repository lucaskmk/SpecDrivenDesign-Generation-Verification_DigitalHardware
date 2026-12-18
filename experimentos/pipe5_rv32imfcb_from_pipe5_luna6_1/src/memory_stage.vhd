library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity memory_stage is
    port(
        valid          : in  std_logic;
        is_load        : in  std_logic;
        mem_write_in   : in  std_logic;
        mem_width_in   : in  std_logic_vector(1 downto 0);
        mem_addr_in    : in  std_logic_vector(31 downto 0);
        store_data_in  : in  std_logic_vector(31 downto 0);
        alu_result_in  : in  std_logic_vector(31 downto 0);
        instr_funct3   : in  std_logic_vector(2 downto 0);
        data_read_data : in  std_logic_vector(31 downto 0);
        data_addr      : out std_logic_vector(31 downto 0);
        data_write     : out std_logic;
        data_width     : out std_logic_vector(1 downto 0);
        data_write_data: out std_logic_vector(31 downto 0);
        load_result    : out std_logic_vector(31 downto 0)
    );
end entity memory_stage;

architecture rtl of memory_stage is
begin
    process(all)
        variable selected_byte : std_logic_vector(7 downto 0);
        variable selected_half : std_logic_vector(15 downto 0);
        variable well_formed : boolean;
    begin
        data_addr       <= (others => '0');
        data_write      <= '0';
        data_width      <= "00";
        data_write_data <= (others => '0');
        load_result     <= (others => '0');
        selected_byte   := (others => '0');
        selected_half   := (others => '0');
        well_formed     := false;

        if valid = '1' then
            data_addr <= mem_addr_in;

            if is_load = '1' then
                case instr_funct3 is
                    when "000" =>
                        well_formed := mem_width_in = "00";
                    when "100" =>
                        well_formed := mem_width_in = "00";
                    when "001" =>
                        well_formed := mem_width_in = "01";
                    when "101" =>
                        well_formed := mem_width_in = "01";
                    when "010" =>
                        well_formed := mem_width_in = "10";
                    when others =>
                        well_formed := false;
                end case;

                if well_formed then
                    data_width <= mem_width_in;

                    case instr_funct3 is
                        when "000" =>
                            case mem_addr_in(1 downto 0) is
                                when "00"   => selected_byte := data_read_data(7 downto 0);
                                when "01"   => selected_byte := data_read_data(15 downto 8);
                                when "10"   => selected_byte := data_read_data(23 downto 16);
                                when others => selected_byte := data_read_data(31 downto 24);
                            end case;
                            load_result <= std_logic_vector(resize(signed(selected_byte), 32));

                        when "100" =>
                            case mem_addr_in(1 downto 0) is
                                when "00"   => selected_byte := data_read_data(7 downto 0);
                                when "01"   => selected_byte := data_read_data(15 downto 8);
                                when "10"   => selected_byte := data_read_data(23 downto 16);
                                when others => selected_byte := data_read_data(31 downto 24);
                            end case;
                            load_result <= std_logic_vector(resize(unsigned(selected_byte), 32));

                        when "001" =>
                            if mem_addr_in(1) = '0' then
                                selected_half := data_read_data(15 downto 0);
                            else
                                selected_half := data_read_data(31 downto 16);
                            end if;
                            load_result <= std_logic_vector(resize(signed(selected_half), 32));

                        when "101" =>
                            if mem_addr_in(1) = '0' then
                                selected_half := data_read_data(15 downto 0);
                            else
                                selected_half := data_read_data(31 downto 16);
                            end if;
                            load_result <= std_logic_vector(resize(unsigned(selected_half), 32));

                        when "010" =>
                            load_result <= data_read_data;

                        when others =>
                            null;
                    end case;
                end if;
            else
                load_result <= alu_result_in;

                if mem_write_in = '1' then
                    case instr_funct3 is
                        when "000" =>
                            well_formed := mem_width_in = "00";
                        when "001" =>
                            well_formed := mem_width_in = "01";
                        when "010" =>
                            well_formed := mem_width_in = "10";
                        when others =>
                            well_formed := false;
                    end case;

                    if well_formed then
                        data_write      <= '1';
                        data_width      <= mem_width_in;
                        data_write_data <= store_data_in;
                    end if;
                end if;
            end if;
        end if;
    end process;
end architecture rtl;
