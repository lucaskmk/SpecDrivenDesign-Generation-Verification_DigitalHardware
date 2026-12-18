library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity cpu is
    port(
        clk             : in  std_logic;
        rst             : in  std_logic;
        instr_addr      : out std_logic_vector(31 downto 0);
        instr_data      : in  std_logic_vector(31 downto 0);
        data_addr       : out std_logic_vector(31 downto 0);
        data_write      : out std_logic;
        data_width      : out std_logic_vector(1 downto 0);
        data_write_data : out std_logic_vector(31 downto 0);
        data_read_data  : in  std_logic_vector(31 downto 0)
    );
end entity cpu;

architecture rtl of cpu is
    signal pc              : std_logic_vector(31 downto 0);
    signal next_pc         : std_logic_vector(31 downto 0);
    signal rs1_data        : std_logic_vector(31 downto 0);
    signal rs2_data        : std_logic_vector(31 downto 0);
    signal alu_result      : std_logic_vector(31 downto 0);
    signal register_write  : std_logic;
    signal register_result : std_logic_vector(31 downto 0);
begin
    u_register_file : entity work.register_file
        port map (
            clk          => clk,
            rst          => rst,
            rs1_index    => instr_data(19 downto 15),
            rs2_index    => instr_data(24 downto 20),
            rd_index     => instr_data(11 downto 7),
            write_enable => register_write,
            write_data   => register_result,
            rs1_data     => rs1_data,
            rs2_data     => rs2_data
        );

    u_integer_alu : entity work.integer_alu
        port map (
            instr    => instr_data,
            rs1_data => rs1_data,
            rs2_data => rs2_data,
            result   => alu_result
        );

    instr_addr <= pc;

    process(clk, rst)
    begin
        if rst = '1' then
            pc <= (others => '0');
        elsif rising_edge(clk) then
            pc <= next_pc;
        end if;
    end process;

    process(all)
        variable imm_i       : std_logic_vector(31 downto 0);
        variable imm_s       : std_logic_vector(31 downto 0);
        variable imm_b       : std_logic_vector(31 downto 0);
        variable imm_u       : std_logic_vector(31 downto 0);
        variable imm_j       : std_logic_vector(31 downto 0);
        variable raw_s       : std_logic_vector(11 downto 0);
        variable raw_b       : std_logic_vector(12 downto 0);
        variable raw_j       : std_logic_vector(20 downto 0);
        variable pc_plus_4   : std_logic_vector(31 downto 0);
        variable target      : std_logic_vector(31 downto 0);
        variable address_v   : std_logic_vector(31 downto 0);
        variable selected_b  : std_logic_vector(7 downto 0);
        variable selected_h  : std_logic_vector(15 downto 0);
        variable byte_offset : natural range 0 to 3;
        variable taken       : boolean;
    begin
        imm_i := std_logic_vector(resize(signed(instr_data(31 downto 20)), 32));
        raw_s := instr_data(31 downto 25) & instr_data(11 downto 7);
        raw_b := instr_data(31) & instr_data(7) &
                 instr_data(30 downto 25) & instr_data(11 downto 8) & '0';
        raw_j := instr_data(31) & instr_data(19 downto 12) &
                 instr_data(20) & instr_data(30 downto 21) & '0';
        imm_s := std_logic_vector(resize(signed(raw_s), 32));
        imm_b := std_logic_vector(resize(signed(raw_b), 32));
        imm_j := std_logic_vector(resize(signed(raw_j), 32));
        imm_u := instr_data(31 downto 12) & x"000";

        pc_plus_4 := std_logic_vector(unsigned(pc) + to_unsigned(4, 32));
        target := pc_plus_4;
        address_v := (others => '0');
        selected_b := (others => '0');
        selected_h := (others => '0');
        byte_offset := 0;
        taken := false;

        next_pc         <= pc_plus_4;
        register_write  <= '0';
        register_result <= (others => '0');
        data_addr       <= (others => '0');
        data_write      <= '0';
        data_width      <= "10";
        data_write_data <= rs2_data;

        case instr_data(6 downto 0) is
            when "0110011" | "0010011" =>
                register_write  <= '1';
                register_result <= alu_result;

            when "0110111" =>
                register_write  <= '1';
                register_result <= imm_u;

            when "0010111" =>
                register_write  <= '1';
                register_result <= std_logic_vector(unsigned(pc) + unsigned(imm_u));

            when "1101111" =>
                register_write  <= '1';
                register_result <= pc_plus_4;
                next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_j));

            when "1100111" =>
                if instr_data(14 downto 12) = "000" then
                    register_write  <= '1';
                    register_result <= pc_plus_4;
                    target := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                    target(0) := '0';
                    next_pc <= target;
                end if;

            when "1100011" =>
                case instr_data(14 downto 12) is
                    when "000" => taken := rs1_data = rs2_data;
                    when "001" => taken := rs1_data /= rs2_data;
                    when "100" => taken := signed(rs1_data) < signed(rs2_data);
                    when "101" => taken := signed(rs1_data) >= signed(rs2_data);
                    when "110" => taken := unsigned(rs1_data) < unsigned(rs2_data);
                    when "111" => taken := unsigned(rs1_data) >= unsigned(rs2_data);
                    when others => null;
                end case;
                if taken then
                    next_pc <= std_logic_vector(unsigned(pc) + unsigned(imm_b));
                end if;

            when "0000011" =>
                address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_i));
                data_addr <= address_v;
                byte_offset := to_integer(unsigned(address_v(1 downto 0)));
                selected_b := data_read_data(byte_offset * 8 + 7 downto byte_offset * 8);
                if address_v(1) = '0' then
                    selected_h := data_read_data(15 downto 0);
                else
                    selected_h := data_read_data(31 downto 16);
                end if;

                case instr_data(14 downto 12) is
                    when "000" =>
                        data_width <= "00";
                        register_write <= '1';
                        register_result <= std_logic_vector(resize(signed(selected_b), 32));
                    when "001" =>
                        data_width <= "01";
                        register_write <= '1';
                        register_result <= std_logic_vector(resize(signed(selected_h), 32));
                    when "010" =>
                        data_width <= "10";
                        register_write <= '1';
                        register_result <= data_read_data;
                    when "100" =>
                        data_width <= "00";
                        register_write <= '1';
                        register_result <= std_logic_vector(resize(unsigned(selected_b), 32));
                    when "101" =>
                        data_width <= "01";
                        register_write <= '1';
                        register_result <= std_logic_vector(resize(unsigned(selected_h), 32));
                    when others => null;
                end case;

            when "0100011" =>
                address_v := std_logic_vector(unsigned(rs1_data) + unsigned(imm_s));
                data_addr <= address_v;
                case instr_data(14 downto 12) is
                    when "000" =>
                        data_width <= "00";
                        if rst = '0' then
                            data_write <= '1';
                        end if;
                    when "001" =>
                        data_width <= "01";
                        if rst = '0' then
                            data_write <= '1';
                        end if;
                    when "010" =>
                        data_width <= "10";
                        if rst = '0' then
                            data_write <= '1';
                        end if;
                    when others => null;
                end case;

            when others => null;
        end case;
    end process;
end architecture rtl;
