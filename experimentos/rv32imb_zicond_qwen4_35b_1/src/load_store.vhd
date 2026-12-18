library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity load_store is
    port(
        rs1_data       : in  std_logic_vector(31 downto 0);
        rs2_data       : in  std_logic_vector(31 downto 0);
        imm_i          : in  std_logic_vector(31 downto 0);
        imm_s          : in  std_logic_vector(31 downto 0);
        opcode         : in  std_logic_vector(6 downto 0);
        funct3         : in  std_logic_vector(2 downto 0);
        data_read_data : in  std_logic_vector(31 downto 0);
        data_addr      : out std_logic_vector(31 downto 0);
        data_write     : out std_logic;
        data_width     : out std_logic_vector(1 downto 0);
        data_write_data: out std_logic_vector(31 downto 0);
        load_data      : out std_logic_vector(31 downto 0)
    );
end load_store;

architecture rtl of load_store is

    -- Architectural RV32I opcode encodings
    constant OP_LOAD  : std_logic_vector(6 downto 0) := "0000011";  -- 0x03
    constant OP_STORE : std_logic_vector(6 downto 0) := "0100011";  -- 0x23

begin

    -- Purely combinational data-access unit: no clock, no enable, no state.
    process (rs1_data, rs2_data, imm_i, imm_s, opcode, funct3, data_read_data)
        variable addr       : std_logic_vector(31 downto 0);
        variable byte_field : std_logic_vector(7 downto 0);
        variable half_field : std_logic_vector(15 downto 0);
    begin
        -- Defaults for every output so no latch is inferred.
        data_addr       <= (others => '0');
        data_write      <= '0';
        data_width      <= "00";
        data_write_data <= (others => '0');
        load_data       <= (others => '0');

        if opcode = OP_LOAD then
            ----------------------------------------------------------------
            -- LOAD: effective address = rs1_data + imm_i (modulo 2^32),
            -- low bits are NOT masked.
            ----------------------------------------------------------------
            addr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
            data_addr <= addr;
            data_write <= '0';

            case funct3 is

                when "000" =>  -- LB : byte select + sign extension
                    case addr(1 downto 0) is
                        when "00"   => byte_field := data_read_data(7 downto 0);
                        when "01"   => byte_field := data_read_data(15 downto 8);
                        when "10"   => byte_field := data_read_data(23 downto 16);
                        when others => byte_field := data_read_data(31 downto 24);
                    end case;
                    load_data <= std_logic_vector(resize(signed(byte_field), 32));

                when "001" =>  -- LH : halfword select + sign extension
                    if addr(1) = '0' then
                        half_field := data_read_data(15 downto 0);
                    else
                        half_field := data_read_data(31 downto 16);
                    end if;
                    load_data <= std_logic_vector(resize(signed(half_field), 32));

                when "010" =>  -- LW : full word, no extension of any kind
                    load_data <= data_read_data;

                when "100" =>  -- LBU : byte select + zero extension
                    case addr(1 downto 0) is
                        when "00"   => byte_field := data_read_data(7 downto 0);
                        when "01"   => byte_field := data_read_data(15 downto 8);
                        when "10"   => byte_field := data_read_data(23 downto 16);
                        when others => byte_field := data_read_data(31 downto 24);
                    end case;
                    load_data <= std_logic_vector(resize(unsigned(byte_field), 32));

                when "101" =>  -- LHU : halfword select + zero extension
                    if addr(1) = '0' then
                        half_field := data_read_data(15 downto 0);
                    else
                        half_field := data_read_data(31 downto 16);
                    end if;
                    load_data <= std_logic_vector(resize(unsigned(half_field), 32));

                when others =>
                    load_data <= (others => '0');

            end case;

        elsif opcode = OP_STORE then
            ----------------------------------------------------------------
            -- STORE: effective address = rs1_data + imm_s (modulo 2^32),
            -- low bits are NOT masked. Write is asserted for the whole
            -- cycle; rs2_data is passed through untruncated.
            ----------------------------------------------------------------
            addr := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
            data_addr       <= addr;
            data_write      <= '1';
            data_write_data <= rs2_data;

            case funct3 is
                when "000"  => data_width <= "00";  -- SB : byte
                when "001"  => data_width <= "01";  -- SH : halfword
                when "010"  => data_width <= "10";  -- SW : word
                when others => data_width <= "10";
            end case;

        else
            ----------------------------------------------------------------
            -- Non-memory instruction: never assert a write.
            ----------------------------------------------------------------
            data_write <= '0';
        end if;
    end process;

end architecture rtl;
