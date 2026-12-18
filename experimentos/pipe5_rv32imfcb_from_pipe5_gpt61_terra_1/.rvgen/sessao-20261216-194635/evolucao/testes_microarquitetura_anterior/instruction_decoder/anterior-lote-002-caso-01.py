import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_addi_uses_x0_as_source(dut):
    async def decode(assembly):
        program = assemble_rv32imfcb_zicond_zicsr(assembly)
        dut.instr.value = program[0] & 0xFFFFFFFF
        await Timer(1, unit="ns")

    dut.valid.value = 1
    await decode("addi x5, x0, -1")

    expected = {
        "rs1_index": 0x00,
        "rs2_index": 0x1F,
        "rd_index": 0x05,
        "immediate": 0xFFFFFFFF,
        "mem_read": 0,
        "mem_write": 0,
        "mem_width": 0x0,
        "load_unsigned": 0,
    }

    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"{name}: expected 0x{value:X}, observed 0x{observed:X}"
        )

    addi_src1_kind = int(dut.src1_kind.value)
    addi_dst_kind = int(dut.dst_kind.value)
    addi_operation = int(dut.operation.value)

    # Changing the integer source and immediate must not change ADDI's
    # source kind, destination kind, or operation.
    await decode("addi x5, x1, 0")
    for name, value in {
        "src1_kind": addi_src1_kind,
        "dst_kind": addi_dst_kind,
        "operation": addi_operation,
    }.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"{name}: expected 0x{value:X}, observed 0x{observed:X}"
        )

    # An FP source must be distinguished from ADDI's integer source.
    await decode("fmv.x.w x5, f0")
    fp_src1_kind = int(dut.src1_kind.value)
    assert fp_src1_kind != addi_src1_kind, (
        f"src1_kind: expected FP source to differ from integer source "
        f"0x{addi_src1_kind:X}, observed 0x{fp_src1_kind:X}"
    )

    # ADDI writes an integer destination; a store writes no destination.
    await decode("sw x5, 0(x0)")
    store_dst_kind = int(dut.dst_kind.value)
    assert store_dst_kind != addi_dst_kind, (
        f"dst_kind: expected store destination to differ from integer "
        f"destination 0x{addi_dst_kind:X}, observed 0x{store_dst_kind:X}"
    )

    # Division must be distinguishable from ADDI.
    await decode("div x5, x0, x31")
    div_operation = int(dut.operation.value)
    assert div_operation != addi_operation, (
        f"operation: expected DIV to differ from ADDI operation "
        f"0x{addi_operation:X}, observed 0x{div_operation:X}"
    )
