import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_invalid_addi_defaults(dut):
    program = assemble_rv32imb_zicond("addi x5, x3, 7")
    pc = next(iter(program))

    dut.pc.value = pc
    dut.instr.value = program[pc]
    dut.valid.value = 0
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x87654321
    dut.div_result.value = 0xDEADBEEF

    await Timer(1, unit="ns")

    assert int(dut.reg_write.value) == 0, "expected reg_write 0, observed nonzero"
    assert int(dut.is_load.value) == 0, "expected is_load 0, observed nonzero"
    assert int(dut.mem_write.value) == 0, "expected mem_write 0, observed nonzero"
    assert int(dut.redirect.value) == 0, "expected redirect 0, observed nonzero"
    assert int(dut.div_request.value) == 0, "expected div_request 0, observed nonzero"
    assert int(dut.div_signed.value) == 0, "expected div_signed 0, observed nonzero"
    assert int(dut.div_remainder.value) == 0, "expected div_remainder 0, observed nonzero"

    assert int(dut.result.value) == 0x00000000, (
        f"expected result 0x00000000, observed {int(dut.result.value):#010x}"
    )
    assert int(dut.mem_addr.value) == 0x00000000, (
        f"expected mem_addr 0x00000000, observed {int(dut.mem_addr.value):#010x}"
    )
    assert int(dut.store_data.value) == 0x00000000, (
        f"expected store_data 0x00000000, observed {int(dut.store_data.value):#010x}"
    )
    assert int(dut.div_dividend.value) == 0x00000000, (
        f"expected div_dividend 0x00000000, observed {int(dut.div_dividend.value):#010x}"
    )
    assert int(dut.div_divisor.value) == 0x00000000, (
        f"expected div_divisor 0x00000000, observed {int(dut.div_divisor.value):#010x}"
    )
    assert int(dut.mem_width.value) == 0x2, (
        f"expected mem_width 0x2, observed {int(dut.mem_width.value):#x}"
    )
    expected_target = (pc + 4) & 0xFFFFFFFF
    assert int(dut.redirect_target.value) == expected_target, (
        f"expected redirect_target {expected_target:#010x}, "
        f"observed {int(dut.redirect_target.value):#010x}"
    )
    assert int(dut.rd_addr.value) == 0x05, (
        f"expected rd_addr 0x5, observed {int(dut.rd_addr.value):#x}"
    )
