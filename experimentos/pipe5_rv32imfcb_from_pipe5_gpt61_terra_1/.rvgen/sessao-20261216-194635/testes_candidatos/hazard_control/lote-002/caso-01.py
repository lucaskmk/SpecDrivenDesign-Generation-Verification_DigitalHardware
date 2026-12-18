import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_isolated_serialization_bubble(dut):
    inputs = {
        "id_valid": 0,
        "ex_valid": 0,
        "id_index1": 0x0,
        "id_index2": 0x0,
        "id_index3": 0x0,
        "ex_rd": 0x0,
        "id_kind1": 0x0,
        "id_kind2": 0x0,
        "id_kind3": 0x0,
        "ex_dst_kind": 0x0,
        "ex_mem_read": 0,
        "ex_multicycle": 0,
        "ex_done": 0,
        "ex_trap": 0,
        "ex_redirect": 0,
        "serialize_hold": 0,
    }
    for name, value in inputs.items():
        getattr(dut, name).value = value

    async def check_outputs(expected):
        await Timer(1, unit="ns")
        for name, value in expected.items():
            observed = int(getattr(dut, name).value)
            assert observed == value, (
                f"{name}: expected {value}, observed {observed}"
            )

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
