import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_x0_suppresses_write(dut):
    # The approved scenario's input values were not supplied; these are
    # representative values for the requested negative-immediate case.
    pc = 0x00000000
    rs1 = 0x00000011
    rs2 = 0x12345678
    read_data = 0x89ABCDEF
    immediate = -5

    program = assemble_rv32i("addi x0, x2, -5\n")

    dut.rst.value = 0
    dut.pc.value = pc
    dut.instr.value = program[pc]
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.data_read_data.value = read_data

    await Timer(1, unit="ns")

    expected_vectors = {
        "next_pc": (pc + 4) & 0xFFFFFFFF,
        "rd_data": (rs1 + immediate) & 0xFFFFFFFF,
        "data_addr": 0x00000000,
        "data_width": 0x2,
        "data_write_data": rs2,
    }
    for name, expected in expected_vectors.items():
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

    for name in ("rd_write", "data_write"):
        observed = int(getattr(dut, name).value)
        assert observed == 0, f"{name}: expected 0, observed {observed}"
