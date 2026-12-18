import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def reference_addi_nonzero_rd(pc, rs1_data, rs2_data, immediate):
    mask = 0xFFFFFFFF
    return {
        "rd_write": 1,
        "next_pc": (pc + 4) & mask,
        "rd_data": (rs1_data + immediate) & mask,
        "data_addr": 0x00000000,
        "data_write": 0,
        "data_width": 0x2,
        "data_write_data": rs2_data,
    }


@cocotb.test()
async def test_addi_nonzero_destination_write_authorization(dut):
    pc = 0x00000000
    rs1_data = 0x12345678
    rs2_data = 0xA1B2C3D4
    read_data = 0x56789ABC
    immediate = -37

    program = assemble_rv32i("""
        addi x7, x3, -37
    """)

    dut.rst.value = 0
    dut.pc.value = pc
    dut.instr.value = program[pc]
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.data_read_data.value = read_data

    await Timer(1, unit="ns")

    expected = reference_addi_nonzero_rd(pc, rs1_data, rs2_data, immediate)
    scalar_outputs = {"rd_write", "data_write"}
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        if name in scalar_outputs:
            assert observed == value, (
                f"{name}: expected {value}, observed {observed}"
            )
        else:
            assert observed == value, (
                f"{name}: expected 0x{value:08X}, observed 0x{observed:08X}"
            )
