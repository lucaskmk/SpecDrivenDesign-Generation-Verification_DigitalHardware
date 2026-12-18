/* Linker script for CoreMark targeting SpecHDL CPUs (reset PC = 0x00000000). */
OUTPUT_ARCH("riscv")
ENTRY(_start)

MEMORY
{
  ram (rwx) : ORIGIN = 0x00000000, LENGTH = 0x800000
}

SECTIONS
{
  .text.init 0x00000000 : {
    KEEP(*(.text.init))
  } > ram

  .text : {
    *(.text .text.*)
  } > ram

  .rodata : {
    *(.rodata .rodata.* .srodata .srodata.*)
  } > ram

  . = ALIGN(16);
  .data : {
    *(.data .data.* .sdata .sdata.*)
  } > ram

  . = ALIGN(16);
  .tohost : {
    KEEP(*(.tohost))
  } > ram

  . = ALIGN(16);
  .bss : {
    __bss_start = .;
    *(.sbss .sbss.* .bss .bss.* COMMON)
    . = ALIGN(16);
    __bss_end = .;
  } > ram

  . = ALIGN(16);
  __stack_bottom = .;
  . += 0x10000;
  __stack_top = .;
  _end = .;
}
