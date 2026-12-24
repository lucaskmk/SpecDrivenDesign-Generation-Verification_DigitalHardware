import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_wait_holds_front_and_bubbles_ex_mem(dut):
    """ex_wait alone holds PC, IF/ID and ID/EX and bubbles EX/MEM."""
    # ID stage inputs: valid ordinary integer instruction reading x6 and x9
    dut.id_valid.value = 1
    dut.id_serialize.value = 0
    dut.id_rs1.value = 0x06
    dut.id_rs2.value = 0x09
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 1
    dut.id_use_rs2.value = 1
    dut.id_use_fs1.value = 0
    dut.id_use_fs2.value = 0
    dut.id_use_fs3.value = 0

    # ID/EX stage inputs: valid integer divide writing x7, still waiting
    dut.ex_valid.value = 1
    dut.ex_serialize.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_int_we.value = 1
    dut.ex_fp_we.value = 0
    dut.ex_rd.value = 0x07
    dut.ex_rs1.value = 0x05
    dut.ex_rs2.value = 0x0A
    dut.ex_rs3.value = 0x13
    dut.ex_wait.value = 1
    dut.ex_redirect.value = 0

    # EX/MEM stage inputs: bubble
    dut.mem_valid.value = 0
    dut.mem_serialize.value = 0
    dut.mem_mem_read.value = 0
    dut.mem_int_we.value = 0
    dut.mem_fp_we.value = 0
    dut.mem_rd.value = 0x00
    dut.mem_redirect.value = 0

    # MEM/WB stage inputs: bubble
    dut.wb_valid.value = 0
    dut.wb_int_we.value = 0
    dut.wb_fp_we.value = 0
    dut.wb_rd.value = 0x00

    await Timer(1, unit="ns")

    expected_outputs = (
        ("stall_pc", dut.stall_pc, 1),
        ("stall_if_id", dut.stall_if_id, 1),
        ("stall_id_ex", dut.stall_id_ex, 1),
        ("flush_if_id", dut.flush_if_id, 0),
        ("flush_id_ex", dut.flush_id_ex, 0),
        ("flush_ex_mem", dut.flush_ex_mem, 1),
        ("fwd_rs1", dut.fwd_rs1, 0x0),
        ("fwd_rs2", dut.fwd_rs2, 0x0),
        ("fwd_fs1", dut.fwd_fs1, 0x0),
        ("fwd_fs2", dut.fwd_fs2, 0x0),
        ("fwd_fs3", dut.fwd_fs3, 0x0),
    )
    for name, signal, expected in expected_outputs:
        observed = int(signal.value)
        assert observed == expected, (
            f"{name} with only ex_wait active: "
            f"expected 0x{expected:X}, observed 0x{observed:X}"
        )
