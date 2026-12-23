# Load Linux 6.18.7 NOMMU Image (0x0000_0000 -> CPU 0x8000_0000) and
# DTB (0x0100_0000 -> CPU 0x8100_0000) straight into DDR4B via JTAG-Avalon Master.
set image_path "/home/soc/spec-riscv/linux_nommu/out/images/Image"
set dtb_path   "/home/soc/spec-riscv/linux_nommu/out/images/de5a_spechdl.dtb"

set masters [get_service_paths master]
if {[llength $masters] == 0} {
    error "Nenhum JTAG-to-Avalon Master encontrado!"
}
set m [lindex $masters 0]
puts "Abrindo master: $m"
set m [claim_service master $m "spechdl_linux_loader"]

set t0 [clock milliseconds]
puts "Enviando Image ($image_path) para DDR4B @ 0x00000000 (CPU 0x80000000)..."
master_write_from_file $m $image_path 0x00000000
set t1 [clock milliseconds]
set dt_img [expr {($t1 - $t0) / 1000.0}]
puts [format "Image carregada em %.2f s!" $dt_img]

puts "Enviando DTB ($dtb_path) para DDR4B @ 0x01000000 (CPU 0x81000000)..."
master_write_from_file $m $dtb_path 0x01000000
set t2 [clock milliseconds]
set dt_dtb [expr {($t2 - $t1) / 1000.0}]
puts [format "DTB carregada em %.2f s!" $dt_dtb]

# Quick readback sanity check (first 4 words of Image)
set chk [master_read_32 $m 0x00000000 4]
puts "Readback DDR4B @ 0x80000000 (4 words): $chk"

close_service master $m
puts "UPLOAD JTAG-MASTER CONCLUIDO!"
