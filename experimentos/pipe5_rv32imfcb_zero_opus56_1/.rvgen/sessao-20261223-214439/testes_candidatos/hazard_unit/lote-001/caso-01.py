import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_wb_integer_forward_to_rs1(dut):
    """A valid MEM/WB integer producer matching only ex_rs1 selects 0x2."""
    # ID stage inputs: inactive, distinct source indices
    dut.id_valid.value = 0
    dut.id_serialize.value = 0
    dut.id_rs1.value = 0x06
    dut.id_rs2.value = 0x09
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 0
    dut.id_use_rs2.value = 0
    dut.id_use_fs1.value = 0
    dut.id_use_fs2.value = 0
    dut.id_use_fs3.value = 0

    # ID/EX stage inputs: distinct source indices, no hazard or redirect
    dut.ex_valid.value = 0
    dut.ex_serialize.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_int_we.value = 0
    dut.ex_fp_we.value = 0
    dut.ex_rd.value = 0x00
    dut.ex_rs1.value = 0x05
    dut.ex_rs2.value = 0x0A
    dut.ex_rs3.value = 0x13
    dut.ex_wait.value = 0
    dut.ex_redirect.value = 0

    # EX/MEM stage inputs: invalid and not matching
    dut.mem_valid.value = 0
    dut.mem_serialize.value = 0
    dut.mem_mem_read.value = 0
    dut.mem_int_we.value = 0
    dut.mem_fp_we.value = 0
    dut.mem_rd.value = 0x00
    dut.mem_redirect.value = 0

    # MEM/WB stage inputs: valid integer producer writing x5
    dut.wb_valid.value = 1
    dut.wb_int_we.value = 1
    dut.wb_fp_we.value = 0
    dut.wb_rd.value = 0x05

    await Timer(1, unit="ns")

    expected_outputs = (
        ("fwd_rs1", dut.fwd_rs1, 0x2),
        ("fwd_rs2", dut.fwd_rs2, 0x0),
        ("fwd_fs1", dut.fwd_fs1, 0x0),
        ("fwd_fs2", dut.fwd_fs2, 0x0),
        ("fwd_fs3", dut.fwd_fs3, 0x0),
        ("stall_pc", dut.stall_pc, 0),
        ("stall_if_id", dut.stall_if_id, 0),
        ("stall_id_ex", dut.stall_id_ex, 0),
        ("flush_if_id", dut.flush_if_id, 0),
        ("flush_id_ex", dut.flush_id_ex, 0),
        ("flush_ex_mem", dut.flush_ex_mem, 0),
    )
    for name, signal, expected in expected_outputs:
        observed = int(signal.value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:X}, observed 0x{observed:X} "
            "with a MEM/WB integer producer matching only ex_rs1"
        )
