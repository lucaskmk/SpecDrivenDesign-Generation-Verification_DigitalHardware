"""Standalone Cocotb test for the combinational `load_unit` entity.

Focal behavior (Class E - word-load passthrough): with the load active and
the word operation selected (funct3 = 0x2, the allocated LW encoding), the
`result` port must equal the entire `mem_data` word bit-for-bit.  The low
address bits must not alter the routed value, and no field extraction, lane
selection, or sign/zero extension may occur.

The unit is purely combinational and stateless: it declares no clock and no
reset port, so this test initializes all four public inputs to known values
before the first sample and waits only for combinational settling.  No
internal signal, hierarchy reference, or prior-test residue is used.
"""

import cocotb
from cocotb.triggers import Timer

# Allocated word-load selector from the normative contract table.
LW_FUNCT3 = 0x2  # "010"


@cocotb.test()
async def test_load_unit_word_passthrough(dut):
    """Active word load routes the whole mem_data word to result unchanged."""

    # ------------------------------------------------------------------
    # Initialization: drive every public input port to a known value.
    # The reference word has four distinct byte lanes (0x21, 0x43, 0x65,
    # 0x87) and a set most-significant bit, so any wrong lane mapping,
    # field extraction, or sign/zero fill would change the observed value.
    # The address has nonzero low bits, so an implementation that steered
    # or masked the word by addr(1:0) would diverge from the input word.
    # ------------------------------------------------------------------
    mem_data = 0x87654321
    addr = 0x00000003       # addr(1:0) = 0b11: nonzero low address bits
    funct3 = LW_FUNCT3      # word operation selected
    load = 1                # load active

    dut.mem_data.value = mem_data
    dut.addr.value = addr
    dut.funct3.value = funct3
    dut.load.value = load

    # Purely combinational unit: wait for settling, then sample result.
    await Timer(1, unit="ns")

    result = int(dut.result.value)
    assert result == mem_data, (
        "word-load passthrough failed: inputs (mem_data=0x{:08X}, "
        "addr=0x{:08X}, funct3=0x{:X}, load={}) -> expected result "
        "0x{:08X}, got 0x{:08X}".format(mem_data, addr, funct3, load,
                                        mem_data, result)
    )

    # ------------------------------------------------------------------
    # Same causal relation, address independence: the routed word must not
    # depend on the low address bits nor on addr(31:2).
    # ------------------------------------------------------------------
    for addr_value in (0x00000000, 0x00000001, 0x00000002,
                       0x00000003, 0x1234567C):
        dut.addr.value = addr_value
        await Timer(1, unit="ns")

        result = int(dut.result.value)
        assert result == mem_data, (
            "word-load passthrough depends on addr: inputs (mem_data=0x{:08X}, "
            "addr=0x{:08X}, funct3=0x{:X}, load={}) -> expected result "
            "0x{:08X}, got 0x{:08X}".format(mem_data, addr_value, funct3,
                                            load, mem_data, result)
        )

    # ------------------------------------------------------------------
    # Same causal relation, data tracking: result follows mem_data exactly
    # while the word operation stays selected and the load stays active.
    # ------------------------------------------------------------------
    dut.addr.value = 0x00000000
    for data_value in (0x00000000, 0xFFFFFFFF, 0xDEADBEEF):
        dut.mem_data.value = data_value
        await Timer(1, unit="ns")

        result = int(dut.result.value)
        assert result == data_value, (
            "word-load passthrough did not track mem_data: inputs "
            "(mem_data=0x{:08X}, addr=0x{:08X}, funct3=0x{:X}, load={}) -> "
            "expected result 0x{:08X}, got 0x{:08X}".format(
                data_value, 0x00000000, funct3, load, data_value, result)
        )

    # Leave the unit in a known, fully driven state.
    dut.mem_data.value = mem_data
    dut.addr.value = addr
    dut.funct3.value = funct3
    dut.load.value = load
    await Timer(1, unit="ns")
