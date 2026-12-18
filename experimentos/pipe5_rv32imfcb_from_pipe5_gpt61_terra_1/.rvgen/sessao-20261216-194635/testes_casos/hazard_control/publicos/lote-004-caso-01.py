import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_valid_ex_trap_flushes_pipeline(dut):
    dut.id_valid.value = 1
    dut.ex_valid.value = 1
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
    dut.ex_trap.value = 1
    dut.ex_redirect.value = 0
    dut.serialize_hold.value = 0

    await Timer(1, unit="ns")

    expected = {
        "pc_hold": 0,
        "pc_redirect": 1,
        "if_id_hold": 0,
        "if_id_flush": 1,
        "id_ex_hold": 0,
        "id_ex_flush": 1,
        "ex_mem_flush": 1,
    }
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"expected {name}={value}, observed {observed}"
        )
