import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_serialization_holds_pc(dut):
    dut.id_valid.value = 0
    dut.ex_valid.value = 0
    dut.id_index1.value = 0x0
    dut.id_index2.value = 0x0
    dut.id_index3.value = 0x0
    dut.ex_rd.value = 0x0
    dut.id_kind1.value = 0x0
    dut.id_kind2.value = 0x0
    dut.id_kind3.value = 0x0
    dut.ex_dst_kind.value = 0x0
    dut.ex_mem_read.value = 0
    dut.ex_multicycle.value = 0
    dut.ex_done.value = 0
    dut.ex_trap.value = 0
    dut.ex_redirect.value = 0
    dut.serialize_hold.value = 1

    await Timer(1, unit="ns")

    observed = int(dut.pc_hold.value)
    assert observed == 1, f"expected pc_hold=1, observed {observed}"
