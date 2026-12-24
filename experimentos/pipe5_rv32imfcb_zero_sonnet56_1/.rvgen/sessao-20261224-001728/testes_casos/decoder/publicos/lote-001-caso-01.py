import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def register_indices_follow_only_their_own_slice(dut):
    """rd, rs1, rs2 and rs3 each follow only their own instruction field."""
    # Assembly operand order of FMADD.S: fd, fs1, fs2, fs3.
    outputs = ("rd", "rs1", "rs2", "rs3")
    base = {"rd": 5, "rs1": 10, "rs2": 19, "rs3": 28}

    for varied in outputs:
        for index in range(32):
            selected = dict(base)
            selected[varied] = index
            source = "fmadd.s f{rd}, f{rs1}, f{rs2}, f{rs3}".format(**selected)
            word = assemble_rv32imfcb_zicond_zicsr(source)[0]

            dut.instr.value = word
            await Timer(1, unit="ns")

            for name in outputs:
                observed = int(getattr(dut, name).value)
                expected = selected[name]
                assert observed == expected, (
                    f"sweeping {varied}, '{source}' (instr=0x{word:08X}): "
                    f"{name} expected 0x{expected:02X}, observed 0x{observed:02X}"
                )
