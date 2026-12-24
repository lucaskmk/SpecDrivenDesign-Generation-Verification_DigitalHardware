## Publica — incremento 1

Behavior: On a rising edge with reset, redirect and stall inactive, the unit advances: IF/ID captures the current PC and the sampled 32-bit instruction as a valid entry, and the PC moves to the next word.
Coverage gap: Normal advance (redirect and stall inactive) has no witness. The current suite never applies a clock edge, so IF/ID capture, id_valid assertion and sequential PC update for a 32-bit instruction are all unproven. This is the base prerequisite for the length-decode, stall, redirect, priority and boundary claims.
Prerequisites: Asynchronous reset gives a known public state with PC zero and an invalid IF/ID (witnessed by smoke_async_reset_outputs)
New factor: normal advance on a rising clock edge
Stimulus: Start from reset, release it away from the rising edge, and keep redirect and stall inactive. Present a non-zero, legal, uncompressed instruction and let one normal advance occur. Then present a second, distinct, legal, uncompressed instruction for one more advance of the same class, so that the captured PC is non-zero and cannot pass just by keeping its reset value.
Support/witness path: Reset is support only and sets the starting PC. The result is observed directly on instr_addr, id_valid, id_pc and id_raw after each advancing edge.
Public observations: After each advance, id_valid is asserted; After each advance, id_pc equals the instr_addr shown before that edge; After each advance, id_raw equals the full instruction word presented before that edge; After each advance, instr_addr is the previous address plus one 32-bit instruction length
Forbidden: Compressed-length instructions; Asserting redirect or stall; Mid-cycle input changes to probe combinational paths; Address wraparound or other arithmetic boundaries; Reserved, illegal or malformed instruction encodings; Access to internal signals

## Publica — incremento 2

Behavior: A normal advance on a compressed instruction moves the PC forward by two bytes.
Coverage gap: E2 length decode: a normal advance on a compressed (16-bit) instruction has no witness. The smoke test covers only reset values, and the approved advance case uses only 32-bit instructions with a PC step of four. Stall, redirect, priority, wraparound and the other strategy claims also lack witnesses, but they depend on a new control class or on a PC established through redirect.
Prerequisites: Already witnessed: reset leaves the PC at zero, and a normal advance with redirect and stall inactive captures PC and instr_data into IF/ID and advances the PC.
New factor: Compressed instruction length
Stimulus: After the usual reset and release, with stall and redirect inactive, perform a normal advance on a fetch word whose low parcel is a legal compressed instruction and whose upper half is non-zero and also comes from legal assembly source.
Support/witness path: No extra support transaction is needed. Reset gives a known starting PC, and the single advance is witnessed directly on the public outputs.
Public observations: After the advancing edge, instr_addr is the starting PC plus two, id_valid is asserted, id_pc is the starting PC, and id_raw is the full sampled word with its upper half unmodified.
Forbidden: Do not use redirect or stall. Do not add wraparound, a 32-bit instruction at a halfword address, or a sweep over all length encodings. Do not use reserved, illegal or malformed encodings. Do not access internal signals. Do not present reset or ordinary capture as newly covered behavior.

## Publica — incremento 3

Behavior: With redirect deasserted, asserting stall keeps the PC and a valid IF/ID entry unchanged over several consecutive rising edges, even while instr_data changes.
Coverage gap: E5 stall, holding a valid IF/ID entry: no current test asserts stall, so neither PC hold nor IF/ID hold has a public-port witness. Already witnessed: reset values from the initial reset, advance by 4 with capture, and advance by 2 with full-word capture. Redirect, priority, boundary and timing claims are also still unwitnessed, but they are not the focus of this case.
Prerequisites: Reset release starting from PC zero (witnessed by the advance tests); Normal advance that fills IF/ID with a valid entry (witnessed by the 32-bit and compressed advance tests)
New factor: stall hold
Stimulus: After reset release, perform one normal advance so that IF/ID is valid and the PC is non-zero. Then hold stall for at least three rising edges with redirect deasserted. Meanwhile, present changing legal instruction words that differ from the captured one and include both length classes, so that an unwanted capture or PC advance would be visible.
Support/witness path: Support only: a single normal advance establishes a non-zero PC and a valid captured entry, which are observed on instr_addr, id_valid, id_pc and id_raw before stall is asserted. This advance is not counted as new coverage.
Public observations: instr_addr stays at its pre-stall value after every stalled edge; id_valid stays asserted after every stalled edge; id_pc stays at its pre-stall value after every stalled edge; id_raw stays at its pre-stall value after every stalled edge
Forbidden: Asserting redirect at any point; Holding a bubble, whether after reset or after redirect; Adding release-after-stall behavior as a second focal assertion; Mid-cycle reset pulses or combinational-path checks; Reserved, illegal or malformed instruction encodings; Access to internal signals

## Publica — incremento 4

Behavior: With stall deasserted, a redirect loads the requested target into the PC and leaves IF/ID as a bubble.
Coverage gap: The redirect control class (E4, with stall deasserted) has no public-port witness. No passing test shows redirect loading the PC or turning a valid IF/ID entry into a bubble. The E6 priority, E7 boundary and redirect-bubble stall claims also depend on this behavior.
Prerequisites: Asynchronous reset forces the outputs to their reset values (witnessed by the smoke test).; A normal advance captures a valid IF/ID entry and moves the PC (witnessed by the 32-bit and compressed advance tests).
New factor: redirect
Stimulus: After a normal advance has produced a valid IF/ID entry, request one redirect with stall deasserted. Use a non-zero, even target that differs from both the current PC and the sequential next PC. The instruction data should be a non-zero legal instruction that differs from the one already captured.
Support/witness path: Support only: release reset and perform one normal advance with a legal instruction, confirming that id_valid is asserted and the PC is non-zero. Then apply the redirect and observe the outputs after it is sampled. The support advance does not count as new coverage.
Public observations: instr_addr equals the redirect target after the edge that samples the redirect.; id_valid is deasserted after that edge, having been asserted before it.
Forbidden: Comparing id_pc or id_raw to any value in the redirect bubble.; Asserting stall together with redirect.; Using an odd redirect target, which would add bit-0 clearing as a second factor.; Adding wraparound, consecutive redirects, redirect to the current PC, or stall on the bubble.; Accessing internal signals or using ports not declared on the entity.; Using reserved, illegal or malformed instruction encodings.

