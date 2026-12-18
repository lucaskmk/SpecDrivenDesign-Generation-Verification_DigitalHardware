/* Linker script for SpecHDL Golden Top-Level on DE5a-Net (64 KB ROM + 64 KB RAM). */
OUTPUT_ARCH("riscv")
ENTRY(_start)

MEMORY
{
  rom (rx)  : ORIGIN = 0x00000000, LENGTH = 64K
  ram (rwx) : ORIGIN = 0x00010000, LENGTH = 64K
}

SECTIONS
{
  .text.init 0x00000000 : {
    KEEP(*(.text.init))
  } > rom

  .text : {
    *(.text .text.*)
  } > rom

  .rodata : {
    *(.rodata .rodata.* .srodata .srodata.*)
  } > rom

  . = ALIGN(4);
  __data_lma = .;

  /* Fixed-address result mailbox at RAM word 0..15 (0x0001_0000..0x0001_003F) */
  .mailbox 0x00010000 (NOLOAD) : {
    KEEP(*(.mailbox))
    . = ALIGN(64);
  } > ram

  .data : AT(__data_lma) {
    . = ALIGN(4);
    __data_start = .;
    *(.data .data.* .sdata .sdata.*)
    . = ALIGN(4);
    __data_end = .;
  } > ram

  .bss (NOLOAD) : {
    . = ALIGN(4);
    __bss_start = .;
    *(.sbss .sbss.* .bss .bss.* COMMON)
    . = ALIGN(4);
    __bss_end = .;
  } > ram

  __stack_top = ORIGIN(ram) + LENGTH(ram);
  _end = .;
}
