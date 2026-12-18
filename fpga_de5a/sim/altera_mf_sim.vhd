-- Behavioral simulation models for Intel altera_mf (altsyncram + altsource_probe)
-- used to verify de5a_spechdl_top in GHDL before Quartus synthesis.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

package altera_mf_components is
    component altsyncram is
        generic (
            address_reg_b                      : string  := "CLOCK0";
            byte_size                          : integer := 8;
            clock_enable_input_a               : string  := "BYPASS";
            clock_enable_input_b               : string  := "BYPASS";
            clock_enable_output_a              : string  := "BYPASS";
            clock_enable_output_b              : string  := "BYPASS";
            indata_reg_b                       : string  := "CLOCK0";
            init_file                          : string  := "UNUSED";
            intended_device_family             : string  := "Arria 10";
            lpm_hint                           : string  := "UNUSED";
            lpm_type                           : string  := "altsyncram";
            numwords_a                         : integer := 16384;
            numwords_b                         : integer := 16384;
            operation_mode                     : string  := "SINGLE_PORT";
            outdata_aclr_a                     : string  := "NONE";
            outdata_aclr_b                     : string  := "NONE";
            outdata_reg_a                      : string  := "UNREGISTERED";
            outdata_reg_b                      : string  := "UNREGISTERED";
            power_up_uninitialized             : string  := "FALSE";
            ram_block_type                     : string  := "M20K";
            read_during_write_mode_mixed_ports : string  := "DONT_CARE";
            read_during_write_mode_port_a      : string  := "NEW_DATA_NO_NBE_READ";
            read_during_write_mode_port_b      : string  := "NEW_DATA_NO_NBE_READ";
            widthad_a                          : integer := 14;
            widthad_b                          : integer := 14;
            width_a                            : integer := 32;
            width_b                            : integer := 32;
            width_byteena_a                    : integer := 1;
            width_byteena_b                    : integer := 1;
            wrcontrol_wraddress_reg_b          : string  := "CLOCK0"
        );
        port (
            address_a : in  std_logic_vector(widthad_a - 1 downto 0);
            address_b : in  std_logic_vector(widthad_b - 1 downto 0) := (others => '0');
            byteena_a : in  std_logic_vector(width_byteena_a - 1 downto 0) := (others => '1');
            clock0    : in  std_logic;
            data_a    : in  std_logic_vector(width_a - 1 downto 0) := (others => '0');
            data_b    : in  std_logic_vector(width_b - 1 downto 0) := (others => '0');
            wren_a    : in  std_logic := '0';
            wren_b    : in  std_logic := '0';
            q_a       : out std_logic_vector(width_a - 1 downto 0);
            q_b       : out std_logic_vector(width_b - 1 downto 0)
        );
    end component;

    component altsource_probe is
        generic (
            enable_metastability    : string  := "NO";
            instance_id             : string  := "CTRL";
            probe_width             : integer := 128;
            sld_auto_instance_index : string  := "YES";
            sld_instance_index      : integer := 0;
            source_initial_value    : string  := "0";
            source_width            : integer := 4
        );
        port (
            probe  : in  std_logic_vector(probe_width - 1 downto 0);
            source : out std_logic_vector(source_width - 1 downto 0)
        );
    end component;
end package altera_mf_components;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity altsyncram is
    generic (
        address_reg_b                      : string  := "CLOCK0";
        byte_size                          : integer := 8;
        clock_enable_input_a               : string  := "BYPASS";
        clock_enable_input_b               : string  := "BYPASS";
        clock_enable_output_a              : string  := "BYPASS";
        clock_enable_output_b              : string  := "BYPASS";
        indata_reg_b                       : string  := "CLOCK0";
        init_file                          : string  := "UNUSED";
        intended_device_family             : string  := "Arria 10";
        lpm_hint                           : string  := "UNUSED";
        lpm_type                           : string  := "altsyncram";
        numwords_a                         : integer := 16384;
        numwords_b                         : integer := 16384;
        operation_mode                     : string  := "SINGLE_PORT";
        outdata_aclr_a                     : string  := "NONE";
        outdata_aclr_b                     : string  := "NONE";
        outdata_reg_a                      : string  := "UNREGISTERED";
        outdata_reg_b                      : string  := "UNREGISTERED";
        power_up_uninitialized             : string  := "FALSE";
        ram_block_type                     : string  := "M20K";
        read_during_write_mode_mixed_ports : string  := "DONT_CARE";
        read_during_write_mode_port_a      : string  := "NEW_DATA_NO_NBE_READ";
        read_during_write_mode_port_b      : string  := "NEW_DATA_NO_NBE_READ";
        widthad_a                          : integer := 14;
        widthad_b                          : integer := 14;
        width_a                            : integer := 32;
        width_b                            : integer := 32;
        width_byteena_a                    : integer := 1;
        width_byteena_b                    : integer := 1;
        wrcontrol_wraddress_reg_b          : string  := "CLOCK0"
    );
    port (
        address_a : in  std_logic_vector(widthad_a - 1 downto 0);
        address_b : in  std_logic_vector(widthad_b - 1 downto 0) := (others => '0');
        byteena_a : in  std_logic_vector(width_byteena_a - 1 downto 0) := (others => '1');
        clock0    : in  std_logic;
        data_a    : in  std_logic_vector(width_a - 1 downto 0) := (others => '0');
        data_b    : in  std_logic_vector(width_b - 1 downto 0) := (others => '0');
        wren_a    : in  std_logic := '0';
        wren_b    : in  std_logic := '0';
        q_a       : out std_logic_vector(width_a - 1 downto 0);
        q_b       : out std_logic_vector(width_b - 1 downto 0)
    );
end entity altsyncram;

architecture sim of altsyncram is
    type mem_t is array (0 to numwords_a - 1) of std_logic_vector(width_a - 1 downto 0);

    function hex_char_val(c : character) return integer is
    begin
        if c >= '0' and c <= '9' then
            return character'pos(c) - character'pos('0');
        elsif c >= 'a' and c <= 'f' then
            return 10 + character'pos(c) - character'pos('a');
        elsif c >= 'A' and c <= 'F' then
            return 10 + character'pos(c) - character'pos('A');
        else
            return -1;
        end if;
    end function;

    impure function load_mif(fname : string) return mem_t is
        variable m     : mem_t := (others => (others => '0'));
        file f         : text;
        variable st    : file_open_status;
        variable ln    : line;
        variable s     : string(1 to 256);
        variable slen  : integer;
        variable in_c  : boolean := false;
        variable pos_c : integer;
        variable addr  : integer;
        variable val   : unsigned(31 downto 0);
        variable d     : integer;
    begin
        if fname = "UNUSED" or fname = "" then
            return m;
        end if;
        file_open(st, f, fname, read_mode);
        assert st = open_ok report "Failed to open MIF file: " & fname severity failure;
        while not endfile(f) loop
            readline(f, ln);
            slen := ln'length;
            if slen > 256 then
                slen := 256;
            end if;
            for i in 1 to slen loop
                read(ln, s(i));
            end loop;
            if slen >= 5 and s(1 to 5) = "BEGIN" then
                in_c := true;
            elsif slen >= 3 and s(1 to 3) = "END" then
                in_c := false;
            elsif in_c then
                -- Skip range lines like [1523..3FFF] : 00000000;
                pos_c := 0;
                for i in 1 to slen loop
                    if s(i) = '[' then
                        pos_c := -1;
                        exit;
                    elsif s(i) = ':' then
                        pos_c := i;
                        exit;
                    end if;
                end loop;
                if pos_c > 1 then
                    addr := 0;
                    for i in 1 to pos_c - 1 loop
                        d := hex_char_val(s(i));
                        if d >= 0 then
                            addr := addr * 16 + d;
                        end if;
                    end loop;
                    val := (others => '0');
                    for i in pos_c + 1 to slen loop
                        if s(i) = ';' then
                            exit;
                        end if;
                        d := hex_char_val(s(i));
                        if d >= 0 then
                            val := shift_left(val, 4) + to_unsigned(d, 32);
                        end if;
                    end loop;
                    if addr >= 0 and addr < numwords_a then
                        m(addr) := std_logic_vector(val);
                    end if;
                end if;
            end if;
        end loop;
        file_close(f);
        return m;
    end function;

    signal mem : mem_t := load_mif(init_file);
begin
    process(clock0)
        variable ia : integer;
        variable ib : integer;
        variable w  : std_logic_vector(width_a - 1 downto 0);
    begin
        if rising_edge(clock0) then
            ia := to_integer(unsigned(address_a));
            ib := to_integer(unsigned(address_b));
            if wren_a = '1' then
                w := mem(ia);
                if width_byteena_a = 4 then
                    for b in 0 to 3 loop
                        if byteena_a(b) = '1' then
                            w(b*8 + 7 downto b*8) := data_a(b*8 + 7 downto b*8);
                        end if;
                    end loop;
                else
                    w := data_a;
                end if;
                mem(ia) <= w;
                q_a <= w;
            else
                q_a <= mem(ia);
            end if;
            if operation_mode = "BIDIR_DUAL_PORT" then
                q_b <= mem(ib);
            else
                q_b <= (others => '0');
            end if;
        end if;
    end process;
end architecture sim;

library ieee;
use ieee.std_logic_1164.all;

entity altsource_probe is
    generic (
        enable_metastability    : string  := "NO";
        instance_id             : string  := "CTRL";
        probe_width             : integer := 128;
        sld_auto_instance_index : string  := "YES";
        sld_instance_index      : integer := 0;
        source_initial_value    : string  := "0";
        source_width            : integer := 4
    );
    port (
        probe  : in  std_logic_vector(probe_width - 1 downto 0);
        source : out std_logic_vector(source_width - 1 downto 0)
    );
end entity altsource_probe;

architecture sim of altsource_probe is
begin
    source <= (others => '0');
end architecture sim;
