import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_result_wraparound(dut):
    program = assemble_rv32imb_zicond("addi x7, x5, 31")

    dut.instr.value = program[0x00000000]
    dut.pc.value = 0x00001000
    dut.valid.value = 1
    dut.rs1_data.value = 0xFFFFFFF0
    dut.rs2_data.value = 0x12345678
    dut.div_result.value = 0xDEADBEEF

    await Timer(1, unit="ns")

    expected = {
        "rd_addr": 0x07,
        "result": 0x0000000F,
        "reg_write": 1,
        "is_load": 0,
        "mem_write": 0,
        "mem_width": 0x02,
        "mem_addr": 0x00000000,
        "store_data": 0x00000000,
        "div_request": 0,
        "div_signed": 0,
        "div_remainder": 0,
        "div_dividend": 0x00000000,
        "div_divisor": 0x00000000,
        "redirect": 0,
        "redirect_target": 0x00001004,
    }

    for port, value in expected.items():
        observed = int(getattr(dut, port).value)
        assert observed == value, (
            f"{port}: expected 0x{value:08X}, observed 0x{observed:08X}"
        )
