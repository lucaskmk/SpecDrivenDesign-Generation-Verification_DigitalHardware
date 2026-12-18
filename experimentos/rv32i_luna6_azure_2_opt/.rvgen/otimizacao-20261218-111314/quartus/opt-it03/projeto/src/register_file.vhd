library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity register_file is
    port(
        clk : in std_logic;
        rst : in std_logic;
        rs1_addr : in std_logic_vector(4 downto 0);
        rs2_addr : in std_logic_vector(4 downto 0);
        rs1_data : out std_logic_vector(31 downto 0);
        rs2_data : out std_logic_vector(31 downto 0);
        rd_we : in std_logic;
        rd_addr : in std_logic_vector(4 downto 0);
        rd_data : in std_logic_vector(31 downto 0)
    );
end register_file;

architecture rtl of register_file is
    type register_array is array (0 to 31) of std_logic_vector(31 downto 0);
    type bank_array is array (0 to 3) of std_logic_vector(31 downto 0);

    signal registers : register_array;
    signal rs1_bank_data : bank_array;
    signal rs2_bank_data : bank_array;
begin
    process(clk, rst)
    begin
        if rst = '1' then
            for i in 0 to 31 loop
                registers(i) <= (others => '0');
            end loop;
        elsif rising_edge(clk) then
            if rd_we = '1' and rd_addr /= "00000" then
                registers(to_integer(unsigned(rd_addr))) <= rd_data;
            end if;
        end if;
    end process;

    bank_reads : for bank in 0 to 3 generate
        process(all)
        begin
            rs1_bank_data(bank) <= (others => '0');
            case rs1_addr(2 downto 0) is
                when "000" => rs1_bank_data(bank) <= registers(bank * 8);
                when "001" => rs1_bank_data(bank) <= registers(bank * 8 + 1);
                when "010" => rs1_bank_data(bank) <= registers(bank * 8 + 2);
                when "011" => rs1_bank_data(bank) <= registers(bank * 8 + 3);
                when "100" => rs1_bank_data(bank) <= registers(bank * 8 + 4);
                when "101" => rs1_bank_data(bank) <= registers(bank * 8 + 5);
                when "110" => rs1_bank_data(bank) <= registers(bank * 8 + 6);
                when "111" => rs1_bank_data(bank) <= registers(bank * 8 + 7);
                when others => null;
            end case;
        end process;

        process(all)
        begin
            rs2_bank_data(bank) <= (others => '0');
            case rs2_addr(2 downto 0) is
                when "000" => rs2_bank_data(bank) <= registers(bank * 8);
                when "001" => rs2_bank_data(bank) <= registers(bank * 8 + 1);
                when "010" => rs2_bank_data(bank) <= registers(bank * 8 + 2);
                when "011" => rs2_bank_data(bank) <= registers(bank * 8 + 3);
                when "100" => rs2_bank_data(bank) <= registers(bank * 8 + 4);
                when "101" => rs2_bank_data(bank) <= registers(bank * 8 + 5);
                when "110" => rs2_bank_data(bank) <= registers(bank * 8 + 6);
                when "111" => rs2_bank_data(bank) <= registers(bank * 8 + 7);
                when others => null;
            end case;
        end process;
    end generate bank_reads;

    process(all)
    begin
        rs1_data <= (others => '0');
        rs2_data <= (others => '0');

        if rst = '0' then
            if rs1_addr /= "00000" then
                case rs1_addr(4 downto 3) is
                    when "00" => rs1_data <= rs1_bank_data(0);
                    when "01" => rs1_data <= rs1_bank_data(1);
                    when "10" => rs1_data <= rs1_bank_data(2);
                    when "11" => rs1_data <= rs1_bank_data(3);
                    when others => null;
                end case;
            end if;

            if rs2_addr /= "00000" then
                case rs2_addr(4 downto 3) is
                    when "00" => rs2_data <= rs2_bank_data(0);
                    when "01" => rs2_data <= rs2_bank_data(1);
                    when "10" => rs2_data <= rs2_bank_data(2);
                    when "11" => rs2_data <= rs2_bank_data(3);
                    when others => null;
                end case;
            end if;
        end if;
    end process;
end rtl;
