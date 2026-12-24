import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def csr_addr_follows_instruction_csr_field(dut):
    """csr_addr equals the CSR address written in the source instruction."""
    address_width = 12
    address_mask = 0xFFF

    walking_one = [1 << bit for bit in range(address_width)]
    walking_zero = [address_mask ^ (1 << bit) for bit in range(address_width)]
    named_addresses = [
        0x001,  # fflags
        0x300,  # mstatus
        0xC00,  # cycle
        0xF14,  # mhartid
    ]

    for csr_address in walking_one + walking_zero + named_addresses:
        # Register-form CSR access; only the CSR address varies.
        source = f"csrrs x5, 0x{csr_address:03X}, x10"
        words = assemble_rv32imfcb_zicond_zicsr(source)
        assert len(words) == 1, (
            f"'{source}': expected 1 assembled word, observed {len(words)}"
        )
        word = int(words[0])

        dut.instr.value = word
        await Timer(1, unit="ns")

        observed = int(dut.csr_addr.value)
        assert observed == csr_address, (
            f"instr=0x{word:08X} ('{source}'): csr_addr expected "
            f"0x{csr_address:03X}, observed 0x{observed:03X}"
        )
