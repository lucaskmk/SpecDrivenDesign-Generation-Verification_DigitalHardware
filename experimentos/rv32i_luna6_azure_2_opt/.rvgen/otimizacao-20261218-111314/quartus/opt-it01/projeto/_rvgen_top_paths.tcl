project_open "rv32i_luna6_azure_2_opt" -revision padrao
create_timing_netlist
read_sdc
update_timing_netlist
set_operating_conditions -model slow -temperature 85 -voltage 1100
update_timing_netlist
set paths [get_timing_paths -setup -npaths 8 -pairs_only -detail full_path]
foreach_in_collection p $paths {
    set slk [get_path_info -slack $p]
    set src [get_node_info -name [get_path_info -from $p]]
    set dst [get_node_info -name [get_path_info -to $p]]
    set dd  [get_path_info -data_delay $p]
    set lvl [get_path_info -num_logic_levels $p]
    set ents {}
    catch {
        foreach_in_collection pt [get_path_info -arrival_points $p] {
            set nm [get_node_info -name [get_point_info -node $pt]]
            if {[regexp {([A-Za-z0-9_]+):[A-Za-z0-9_]+\|} $nm -> en]} {
                if {[lsearch -exact $ents $en] < 0} { lappend ents $en }
            }
        }
    }
    set ent_str [join $ents ","]
    puts "RVGEN_PATH|$slk|$dd|$lvl|$ent_str|$src|$dst"
}
delete_timing_netlist
project_close
