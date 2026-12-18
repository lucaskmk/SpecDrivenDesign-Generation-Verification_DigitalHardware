import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_valid_ex_redirect_flushes_younger_stages(dut):
    async def check_outputs(expected):
        await Timer(1, unit="ns")
        for name, value in expected.items():
            observed = int(getattr(dut, name).value)
            assert observed == value, (
                f"{name}: expected {value}, observed {observed}"
            )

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
    dut.serialize_hold.value = 0

    await check_outputs({
        "pc_hold": 0,
        "pc_redirect": 0,
        "if_id_hold": 0,
        "if_id_flush": 0,
        "id_ex_hold": 0,
        "id_ex_flush": 0,
        "ex_mem_flush": 0,
    })

    dut.serialize_hold.value = 1
    await check_outputs({
        "pc_hold": 1,
        "pc_redirect": 0,
        "if_id_hold": 1,
        "if_id_flush": 0,
        "id_ex_hold": 0,
        "id_ex_flush": 1,
        "ex_mem_flush": 0,
    })

    dut.serialize_hold.value = 0
    dut.ex_valid.value = 1
    dut.ex_redirect.value = 1
    await check_outputs({
        "pc_hold": 0,
        "pc_redirect": 1,
        "if_id_hold": 0,
        "if_id_flush": 1,
        "id_ex_hold": 0,
        "id_ex_flush": 1,
        "ex_mem_flush": 0,
    })
