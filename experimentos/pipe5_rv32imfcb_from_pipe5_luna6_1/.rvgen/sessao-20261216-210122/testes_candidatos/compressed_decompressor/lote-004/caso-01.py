import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_decode_ignores_upper_half(dut):
    # C.NOP has the same compressed low half in both inputs.
    inputs = (0x00000001, 0xA5C30001)
    expected = (0x00000013, 0x00000001, 1, 0)
    observed_outputs = []

    for value in inputs:
        dut.instr_data.value = value
        await Timer(1, unit="ns")

        observed = (
            int(dut.instr_canonical.value),
            int(dut.instr_raw.value),
            int(dut.is_compressed.value),
            int(dut.illegal.value),
        )
        assert observed == expected, (
            f"for instr_data=0x{value:08X}, expected {expected}, observed {observed}"
        )
        observed_outputs.append(observed)

    assert observed_outputs[0] == observed_outputs[1], (
        f"outputs changed with the compressed upper half: "
        f"{observed_outputs[0]} versus {observed_outputs[1]}"
    )
