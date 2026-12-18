library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_unit is
    port(
        mem_data : in std_logic_vector(31 downto 0);
        addr : in std_logic_vector(31 downto 0);
        funct3 : in std_logic_vector(2 downto 0);
        load : in std_logic;
        result : out std_logic_vector(31 downto 0)
    );
end load_unit;

architecture rtl of load_unit is

begin

    -- Purely combinational alignment and extension unit.
    -- All field selection uses local variables so that the selected field is
    -- available immediately in the same evaluation (no delta-cycle latency).
    process(load, funct3, addr, mem_data)
        variable byte_sel : std_logic_vector(7 downto 0);
        variable half_sel : std_logic_vector(15 downto 0);
    begin
        -- Default: defined zero result (inactive load or reserved encoding).
        result <= (others => '0');

        if load = '1' then
            case funct3 is

                when "000" =>  -- LB: sign-extended byte lane
                    case addr(1 downto 0) is
                        when "00"   => byte_sel := mem_data(7 downto 0);
                        when "01"   => byte_sel := mem_data(15 downto 8);
                        when "10"   => byte_sel := mem_data(23 downto 16);
                        when others => byte_sel := mem_data(31 downto 24);
                    end case;
                    result <= std_logic_vector(resize(signed(byte_sel), 32));

                when "001" =>  -- LH: sign-extended halfword
                    if addr(1) = '0' then
                        half_sel := mem_data(15 downto 0);
                    else
                        half_sel := mem_data(31 downto 16);
                    end if;
                    result <= std_logic_vector(resize(signed(half_sel), 32));

                when "010" =>  -- LW: full word passthrough, address ignored
                    result <= mem_data;

                when "100" =>  -- LBU: zero-extended byte lane
                    case addr(1 downto 0) is
                        when "00"   => byte_sel := mem_data(7 downto 0);
                        when "01"   => byte_sel := mem_data(15 downto 8);
                        when "10"   => byte_sel := mem_data(23 downto 16);
                        when others => byte_sel := mem_data(31 downto 24);
                    end case;
                    result <= std_logic_vector(resize(unsigned(byte_sel), 32));

                when "101" =>  -- LHU: zero-extended halfword
                    if addr(1) = '0' then
                        half_sel := mem_data(15 downto 0);
                    else
                        half_sel := mem_data(31 downto 16);
                    end if;
                    result <= std_logic_vector(resize(unsigned(half_sel), 32));

                when others =>  -- "011", "110", "111": reserved, defined zero
                    result <= (others => '0');

            end case;
        end if;
    end process;

end rtl;
