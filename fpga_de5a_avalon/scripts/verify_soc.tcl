# Read ISSP telemetry + RAM0 mailbox from DE5a-Net Avalon-MM SoC via quartus_stp.
# Usage: quartus_stp -t verify_soc.tcl [reset]

set do_reset 0
if {$argc >= 1 && [lindex $argv 0] eq "reset"} {
    set do_reset 1
}

set hw_name ""
foreach h [get_hardware_names] {
    if {[string match "*DE5*" $h] || [string match "*USB-Blaster*" $h]} {
        set hw_name $h
        break
    }
}
if {$hw_name eq ""} {
    set hw_name [lindex [get_hardware_names] 0]
}

set dev_name ""
foreach d [get_device_names -hardware_name $hw_name] {
    if {[string match "*10AX115*" $d]} {
        set dev_name $d
        break
    }
}
if {$dev_name eq ""} {
    set dev_name [lindex [get_device_names -hardware_name $hw_name] 0]
}

puts "HW=$hw_name"
puts "DEV=$dev_name"

start_insystem_source_probe -hardware_name $hw_name -device_name $dev_name
if {$do_reset} {
    write_source_data -instance_index 0 -value 1 -value_in_hex
    after 50
    write_source_data -instance_index 0 -value 0 -value_in_hex
}

set probe_hex ""
for {set attempt 0} {$attempt < 100} {incr attempt} {
    set probe_hex [read_probe_data -instance_index 0 -value_in_hex]
    set status_hex [string range $probe_hex 0 7]
    scan $status_hex "%x" status_val
    if {(($status_val >> 1) & 1) || (($status_val >> 2) & 1)} {
        break
    }
    after 100
}
end_insystem_source_probe
puts "ISSP_PROBE=$probe_hex"

set ram_idx -1
foreach inst [get_editable_mem_instances -hardware_name $hw_name -device_name $dev_name] {
    if {[lindex $inst 5] eq "RAM0"} {
        set ram_idx [lindex $inst 0]
        break
    }
}
if {$ram_idx < 0} {
    puts "ERR: RAM0 not found"
    exit 2
}

begin_memory_edit -hardware_name $hw_name -device_name $dev_name
set mem_hex [read_content_from_memory -instance_index $ram_idx -start_address 0 -word_count 16 -content_in_hex]
end_memory_edit
puts "RAM0_MAILBOX=$mem_hex"
