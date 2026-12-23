# SpecHDL Avalon-MM CPU Interface — Draft v2 (Audited)

Status: proposed interface profile for LLM-generated VHDL targeting Intel/Altera
FPGAs (Quartus Prime / Platform Designer / DE5a-Net). This file does not
activate the profile. The current `cpu.md`, generator and validators still use
the existing fixed-latency memory interface until explicitly adapted together.

Normative language: MUST, MUST NOT and SHALL describe mandatory requirements.
This document defines a restricted project profile of **Intel Avalon Memory-Mapped
(Avalon-MM)** using Intel's Host/Agent terminology; project-specific
simplifications below are explicitly labeled and MUST NOT be interpreted as
universal Avalon-MM requirements.
Reference: Intel Avalon Interface Specifications (Avalon-MM).

This document is split into two parts:
- **Part A (Sections 1–5):** Generic Avalon-MM bus protocol rules
  (independent of any ISA).
- **Part B (Section 6):** RISC-V CPU binding (fetches, compressed instructions,
  redirects, traps, interrupts, and atomics).

---

# Part A — Generic Avalon-MM Bus Protocol

## 1. Scope and integration

- The master (Avalon-MM **Host**) exposes separate instruction (`imm_*`) and
  data (`dmm_*`) ports.
- Each port has at most **ONE outstanding transfer**. Both ports may operate
  simultaneously and independently.
- Variable-latency reads use `waitrequest` + `readdatavalid`. Bursts,
  `burstcount`, `beginbursttransfer`, `lock`, `writeresponsevalid`, and
  multiple pipelined outstanding requests are NOT used.
- All bus participants share the rising edge of `clk`. Clock-domain crossings
  require an external bridge; this protocol does not implement one.
- Data width is 32 bits, symbol (byte) granularity is 8 bits, byte order is
  little-endian.
- Addresses are 32-bit **BYTE** addresses. Every bus request is word-aligned:
  `address(1 downto 0) = "00"`.
- Memory, interconnect, arbitration and peripherals remain outside `entity cpu`.
- Memory map, RAM size, interrupt controller and OS specs are separate documents.

When selected, this profile REPLACES the legacy `instr_*` and `data_*` ports;
it does not expose two active memory interfaces. Existing profiles remain intact.

## 2. Exact memory ports

The entity has `clk : in std_logic` and `rst : in std_logic`, followed by these
memory ports (directions relative to the CPU Host):

```vhdl
-- Instruction port (read-only Avalon-MM Host)
imm_address       : out std_logic_vector(31 downto 0);
imm_read          : out std_logic;
imm_byteenable    : out std_logic_vector(3 downto 0);
imm_waitrequest   : in  std_logic;
imm_readdata      : in  std_logic_vector(31 downto 0);
imm_readdatavalid : in  std_logic;
imm_response      : in  std_logic_vector(1 downto 0);

-- Data port (read/write Avalon-MM Host)
dmm_address       : out std_logic_vector(31 downto 0);
dmm_read          : out std_logic;
dmm_write         : out std_logic;
dmm_byteenable    : out std_logic_vector(3 downto 0);
dmm_writedata     : out std_logic_vector(31 downto 0);
dmm_waitrequest   : in  std_logic;
dmm_readdata      : in  std_logic_vector(31 downto 0);
dmm_readdatavalid : in  std_logic;
dmm_response      : in  std_logic_vector(1 downto 0);
```

On the instruction port, `imm_byteenable` is always `"1111"` (`0xF`) during an
active read request.

Response encoding (standard Avalon-MM):
- `"00"` = `OKAY` (transfer succeeded).
- `"10"` = `SLAVEERROR` (agent/slave fault).
- `"11"` = `DECODEERROR` (unmapped address in interconnect).
- `"01"` = reserved (treat as error).

## 3. Transfer rules (apply independently to each port)

1. **Idle state:** `read = '0'` (and `write = '0'` on `dmm_*`). Outside reset,
   `address`, `byteenable` and `writedata` are don't-care while idle (keeping
   them registered at their previous values or zero is both legal; agents MUST
   ignore them when `read = '0'` and `write = '0'`). The host MUST make NO
   assumptions about the level of `waitrequest` while idle — it may be `'0'` or
   `'1'`.
2. **Registered host outputs (no combinational loop):** `read`, `write`,
   `address`, `byteenable` and `writedata` MUST be driven from registered state
   (FSM registers), NOT combinational logic depending on `waitrequest`,
   `readdatavalid`, `readdata` or `response`.
3. **Mutual exclusion:** `dmm_read` and `dmm_write` MUST NOT both be `'1'` on
   the same rising edge. `byteenable` MUST be nonzero on any active request.
4. **Request acceptance (address phase):** a request is accepted on the rising
   edge of `clk` where `(read = '1' or write = '1')` and `waitrequest = '0'`.
   - While `waitrequest = '1'`, the host MUST hold `read`, `write`, `address`,
     `byteenable` and `writedata` completely stable.
   - After acceptance, the host MUST deassert `read` / `write` to `'0'` on the
     next clock edge (unless immediately starting a brand-new **write** after a
     write; never hold `read = '1'` while waiting for `readdatavalid`).
5. **Write completion (single-phase):** in this profile (no
   `writeresponsevalid`), a write is committed **exactly once** on its
   acceptance edge (`write = '1' and waitrequest = '0'`).
6. **Read completion (split-phase, single outstanding):**
   - After a read is accepted, the host waits with `read = '0'` until a rising
     edge with `readdatavalid = '1'`.
   - Minimum read latency is **1 clock cycle after acceptance** (`readdatavalid`
     MUST NOT be asserted combinationally for a read on its acceptance edge).
   - Sample `readdata` and `response` ONLY on the rising edge where
     `readdatavalid = '1'`. Ignore them on all other cycles.
   - *Project simplification & throughput note:* allowing only 1 outstanding
     read simplifies the host FSM and eliminates reorder/tracking counters.
     Because read latency is ≥ 1 cycle after acceptance, each read takes **at
     least 2 clock cycles** (`≤ 0.5` reads/cycle/port). Without a prefetch buffer
     or cache, a scalar CPU has effective `CPI ≥ 2` on sequential fetches.
7. **Single response per accepted read:** agents MUST generate exactly one
   `readdatavalid` pulse per accepted read, and MUST NOT assert `readdatavalid`
   when no read is outstanding. Unmapped reads MUST return `readdatavalid = '1'`
   with `response = "11"` (`DECODEERROR`) rather than hanging forever.
8. **Side effects & read `byteenable`:** MMIO read side effects occur once per
   accepted read. Agents without read side effects may ignore `byteenable` on
   reads, **but agents with read side effects (e.g., FIFOs like `jtag_uart` or
   clear-on-read registers) MUST respect `byteenable` during reads** so partial
   accesses do not consume or clear unrequested byte lanes. The host MUST
   therefore drive accurate `byteenable` on BOTH reads and writes. Write side
   effects occur once on the write acceptance edge.

Example — delayed read followed by stalled write (values immediately BEFORE
each rising edge):

| Edge | read | write | waitreq | rvalid | resp | Result |
|---|---|---|---|---|---|---|
| E0 | 1 | 0 | 1 | 0 | XX | Read stalled; hold all request signals |
| E1 | 1 | 0 | 0 | 0 | XX | Read accepted; deassert `read` after edge |
| E2 | 0 | 0 | X | 0 | XX | Waiting for read data |
| E3 | 0 | 0 | X | 1 | 00 | Sample `readdata` & `response`; read done |
| E4 | 0 | 1 | 1 | 0 | XX | Write stalled; hold all request signals |
| E5 | 0 | 1 | 0 | 0 | XX | Write accepted & committed once |
| E6 | 0 | 0 | X | 0 | XX | Idle |

## 4. Data lanes, alignment and Intel IP compatibility

- Lane `n` corresponds to `data[8*n+7 : 8*n]` and byte address `address + n`.
- Write lane encoding (for `dmm_*`):
  - Byte write at `A`: `address = A & 0xFFFFFFFC`, `byteenable = 1 << A[1:0]`,
    source byte placed in the selected lane.
  - Halfword write at `A` (`A[0] = '0'`): `byteenable = 0x3` (offset 0) or
    `0xC` (offset 2), source halfword placed in the selected lanes.
  - Word write at `A` (`A[1:0] = "00"`): `byteenable = 0xF`, `writedata` =
    source word.
  - Unselected write lanes MUST be zero; `writedata` MUST be zero on reads.
- On reads, agents return selected bytes in their original lanes; unselected
  lanes are unspecified. The host extracts and extends the selected bytes.

Example: byte write of `0xAB` at `0x00010003` issues `address = 0x00010000`,
`byteenable = 0x8`, `writedata = 0xAB000000`. Halfword write of `0x1234` at
`0x00010002` issues `address = 0x00010000`, `byteenable = 0xC`,
`writedata = 0x12340000`.

### Connecting directly to Intel / Quartus Platform Designer IPs

| Aspect | This profile | Integration note |
|---|---|---|
| Addressing | 32-bit **byte** address (`address[1:0]="00"`) | Use `address[N+1:2]` for word-addressed agents (e.g., M20K RAM, `jtag_uart` regs) |
| `byteenable` | 4-bit active-high | Connects directly to 32-bit on-chip RAM/M20K `byteena` |
| `jtag_uart` | `altera_avalon_jtag_uart` | Native Avalon-MM; connect via thin interconnect/mux (tie `response="00"`) |
| Fixed-latency RAM | `readLatency = 1` (no `readdatavalid`) | Interconnect registers `rvalid <= read and not waitrequest` (1-cycle pulse) |
| Missing `response` | Host samples `response(1 downto 0)` on reads | Tie `"00"` for always-valid agents; drive `"11"` from interconnect for unmapped reads. In Platform Designer (`_hw.tcl`), do not enable `writeresponsevalid` without extending the host |
| `waitrequest` | Active-high stall (symmetric for read & write) | Tie `'0'` for agents that always accept immediately |

## 5. Reset coordination (asynchronous CPU reset ↔ synchronous bus reset)

To integrate the SpecHDL CPU's active-high asynchronous `rst` with synchronous
Avalon-MM interconnects and agents:

1. **Assertion:** `rst` may assert asynchronously. While `rst = '1'`, the host
   MUST immediately drive `read = '0'`, `write = '0'`, and zero `address`,
   `byteenable` and `writedata` on both ports.
2. **Minimum duration:** the external system reset controller MUST hold
   `rst = '1'` across **at least 2 rising edges of `clk`**.
3. **Synchronized release:** `rst` deassertion MUST be synchronized to `clk`
   (reset bridge / 2-FF synchronizer) so the host, interconnect and every agent
   exit reset on the **same rising edge** of `clk`.
4. **First post-reset edge:** hosts and agents MUST remain idle (`read='0'`,
   `write='0'`, `readdatavalid='0'`) on the release edge itself. Per the Intel
   Avalon-MM specification, agents SHOULD assert `waitrequest = '1'` while in
   reset to prevent premature command acceptance; the host MUST tolerate
   `waitrequest = '1'` during reset and immediately after release.
5. **In-flight reset semantics:** asserting `rst` may abort a pending read or
   unaccepted write, but cannot undo a write already accepted with
   `waitrequest = '0'`. Agents MUST clear pending `readdatavalid` pulses during
   reset so no pre-reset response leaks into post-reset execution.

---

# Part B — RISC-V CPU Binding

## 6. Fetch, stalls, traps, interrupts and atomics

These rules belong to the RISC-V CPU profile, not to generic Avalon-MM:

- **Instruction fetch & RV32C:** instruction reads return aligned 32-bit words.
  For compressed instructions (`Zca`/`Zcf`), the CPU selects the relevant
  halfword internally. A 32-bit instruction starting at byte offset `2` requires
  two sequential aligned fetches; assemble the first word's upper halfword and
  the second word's lower halfword in order.
- **Misaligned data accesses:** halfword (`A[0]='1'`) and word (`A[1:0]/="00"`)
  misalignments MUST raise the corresponding address-misaligned exception
  locally, without issuing a bus request. Automatic split data accesses are not
  supported.
- **Single-consumption guarantee:** stalls (`waitrequest`) or variable read
  latencies on one port MUST NOT corrupt an active transfer on the other port,
  advance an instruction twice, or duplicate a store.
- **Redirects during fetch:** on a branch/jump/trap redirect, the CPU MUST
  wait for any in-flight `imm_*` read to finish and discard its `readdatavalid`
  response (including any error `response`) when it belongs to the abandoned
  path. Do NOT execute stale instructions.
- **Non-speculative data side effects:** loads/stores to potentially
  side-effecting addresses (e.g., MMIO / `jtag_uart`) MUST NOT be issued
  speculatively; older control flow and traps must be resolved first.
- **Interrupt deferral:** while a `dmm_*` request is pending acceptance or
  awaiting `readdatavalid`, defer asynchronous interrupt entry until completion
  and the corresponding precise instruction boundary. A write accepted on the
  same edge an interrupt becomes pending is already committed and MUST NOT be
  replayed.
- **Bus error traps:**
  - Fetch `imm_readdatavalid='1'` with `imm_response /= "00"` → instruction
    access fault (`mcause = 1`), `mtval` = address of the failing instruction
    portion.
  - Load `dmm_readdatavalid='1'` with `dmm_response /= "00"` → load access
    fault (`mcause = 5`), `mtval` = original effective byte address.
  - Store write errors are not signaled synchronously in this profile (no
    `writeresponsevalid`); unmapped write ranges MUST be caught by simulation
    watchdogs/monitors or an optional write-response extension.
  - Do NOT commit a faulting instruction; set `mepc` to its instruction PC.
- **No implicit host timeout:** a system interconnect or agent may enforce a
  timeout returning `SLAVEERROR`. Simulation uses a watchdog to catch hangs.
- **Atomic operations (`RV32A` / `LR.W` / `SC.W` / `AMO*.W`):**
  - Because `lock` is not used, this profile **cannot** guarantee bus-level
    atomicity for a read-modify-write `AMO*` sequence against another master.
  - Enabling `RV32A` is valid ONLY under a separately validated single-master
    RAM policy (e.g., the CPU is the sole master of RAM, with no DMA, second
    hart, or live JTAG memory writer during execution).
  - Adding any DMA, debug writer, or multi-core arbiter requires an explicit
    locking/reservation-snooping extension; this spec MUST NOT be cited as
    multi-master `RV32A` support.

---

# Verification

## 7. Required executable verification before enabling this profile

The existing fixed-latency testbenches cannot validate this profile unchanged.
All checks below operate strictly on public ports.

### Executable artifacts to provide
1. **Avalon-MM BFM (agent responder):** supports `waitrequest` stalls (`0, 1, 2,
   7` cycles), variable `readdatavalid` latencies (`1, 2, 7` cycles), seeded
   random stalls/latencies, and programmable `response` error injection
   (`"10"`/`"11"`).
2. **Protocol monitor / formal assertions:** tailored to this single-outstanding
   profile (registered outputs / no combinational loop from `waitrequest` or
   `readdatavalid`, `read` & `write` mutual exclusion, stability while
   `waitrequest='1'`, `read='0'` while awaiting `readdatavalid`, exactly one
   `readdatavalid` per accepted read, minimum 1-cycle read latency, reset idle
   rules).

### Mandatory test matrix
1. Fetch/load/store with 0-wait acceptance + 1-cycle read latency, fixed delays
   (`1, 2, 7` cycles) on both `waitrequest` and `readdatavalid`, and seeded
   randomized combinations.
2. Stability of all request signals during `waitrequest='1'`, no combinational
   loop from agent inputs to host outputs, and no spurious `read`/`write` overlap.
3. Byte/halfword/word `byteenable` lane mapping and preservation of unselected
   bytes.
4. Side-effect counting: exactly one write per acceptance edge (`write &
   !waitrequest`), exactly one MMIO read per accepted read, including interrupts
   coincident with acceptance or `readdatavalid`.
5. Independent `imm_*` and `dmm_*` stalls/latencies with simultaneous requests.
6. Redirect during a pending fetch (both while stalled on `waitrequest` and
   while awaiting `readdatavalid`), including discarded error `response`.
7. Compressed (`RV32C`) fetches crossing a 4-byte word boundary.
8. Fetch/load `response` error traps (`mcause = 1, 5`), misaligned data
   accesses, and precise `mepc`/`mtval`.
9. Asynchronous `rst` asserted mid-transfer with synchronized release across
   ≥ 2 cycles; verify no stale `readdatavalid` leaks after reset.
10. Full ISA regressions under variable `waitrequest` + `readdatavalid`,
    followed by Quartus synthesis and timing verification (including integration
    with `altera_avalon_jtag_uart` and M20K RAM). Never infer CPU/SoC
    correctness from a bus-only test.
