import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_negative_immediate_sign_extension(dut):
    program = assemble_rv32imb_zicond("addi x5, x1, -17")

    pc = 0x00000000
    dut.pc.value = pc
    dut.instr.value = program[pc]
    dut.valid.value = 1
    dut.rs1_data.value = 0x00000010
    dut.rs2_data.value = 0x87654321
    dut.div_result.value = 0xDEADBEEF

    await Timer(1, unit="ns")

    expected_result = 0xFFFFFFFF
    actual_result = int(dut.result.value)
    assert actual_result == expected_result, (
        f"expected result 0x{expected_result:08X}, observed 0x{actual_result:08X}"
    )

    actual_reg_write = int(dut.reg_write.value)
    assert actual_reg_write == 1, (
        f"expected reg_write 0x1, observed 0x{actual_reg_write:X}"
    )

    expected_outputs = {
        "rd_addr": 0x05,
        "is_load": 0x0,
        "mem_write": 0x0,
        "mem_width": 0x2,
        "mem_addr": 0x00000000,
        "store_data": 0x00000000,
        "div_request": 0x0,
        "div_signed": 0x0,
        "div_remainder": 0x0,
        "div_dividend": 0x00000000,
        "div_divisor": 0x00000000,
        "redirect": 0x0,
        "redirect_target": 0x00000004,
    }
    for port, expected in expected_outputs.items():
        actual = int(getattr(dut, port).value)
        assert actual == expected, (
            f"expected {port} 0x{expected:X}, observed 0x{actual:X}"
        )
