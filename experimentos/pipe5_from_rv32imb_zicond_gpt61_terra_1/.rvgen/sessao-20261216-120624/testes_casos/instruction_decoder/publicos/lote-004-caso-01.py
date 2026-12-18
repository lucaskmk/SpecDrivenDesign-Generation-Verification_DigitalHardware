import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_invalid_addi_suppresses_controls(dut):
    instruction = assemble_rv32imb_zicond("addi x5, x0, -1")[0]

    dut.valid.value = 0
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    vectors = (
        ("rs1_index", dut.rs1_index, 0x00),
        ("rs2_index", dut.rs2_index, 0x1F),
        ("rd_index", dut.rd_index, 0x05),
        ("mem_width", dut.mem_width, 0x0),
        ("immediate", dut.immediate, 0x00000000),
    )
    for name, signal, expected in vectors:
        observed = int(signal.value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:X}, observed 0x{observed:X}"
        )

    controls = (
        ("uses_rs1", dut.uses_rs1),
        ("uses_rs2", dut.uses_rs2),
        ("reg_write", dut.reg_write),
        ("mem_read", dut.mem_read),
        ("mem_write", dut.mem_write),
        ("load_unsigned", dut.load_unsigned),
        ("is_div", dut.is_div),
    )
    for name, signal in controls:
        observed = int(signal.value)
        assert observed == 0, f"{name}: expected 0, observed {observed}"
