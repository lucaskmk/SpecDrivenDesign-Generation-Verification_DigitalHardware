# Read ISSP telemetry + RAM0 CoreMark mailbox from DE5a-Net via quartus_stp.
# Usage: quartus_stp -t verify_hw.tcl [reset]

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
    set hws [get_hardware_names]
    if {[llength $hws] == 0} {
        puts "ERR: No JTAG hardware found"
        exit 1
    }
    set hw_name [lindex $hws 0]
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

# 1. ISSP: optional reset pulse + poll until PASS/FAIL
start_insystem_source_probe -hardware_name $hw_name -device_name $dev_name

if {$do_reset} {
    write_source_data -instance_index 0 -value 1 -value_in_hex
    after 50
    write_source_data -instance_index 0 -value 0 -value_in_hex
}

set probe_hex ""
for {set attempt 0} {$attempt < 120} {incr attempt} {
    set probe_hex [read_probe_data -instance_index 0 -value_in_hex]
    # probe_hex is 32 hex chars (128 bits): status_word(8) tohost(8) last_pc(8) hw_cycles(8)
    set status_hex [string range $probe_hex 0 7]
    scan $status_hex "%x" status_val
    set is_pass [expr {($status_val >> 1) & 1}]
    set is_fail [expr {($status_val >> 2) & 1}]
    if {$is_pass || $is_fail} {
        break
    }
    after 100
}
end_insystem_source_probe

puts "ISSP_PROBE=$probe_hex"

# 2. Read RAM0 mailbox (words 0..15 at 0x0001_0000) via In-System Memory Content Editor
set ram_idx -1
foreach inst [get_editable_mem_instances -hardware_name $hw_name -device_name $dev_name] {
    set idx [lindex $inst 0]
    set name [lindex $inst 5]
    if {$name eq "RAM0"} {
        set ram_idx $idx
        break
    }
}

if {$ram_idx < 0} {
    puts "ERR: RAM0 editable memory instance not found"
    exit 2
}

begin_memory_edit -hardware_name $hw_name -device_name $dev_name
set mem_hex [read_content_from_memory -instance_index $ram_idx -start_address 0 -word_count 16 -content_in_hex]
end_memory_edit

puts "RAM0_MAILBOX=$mem_hex"
