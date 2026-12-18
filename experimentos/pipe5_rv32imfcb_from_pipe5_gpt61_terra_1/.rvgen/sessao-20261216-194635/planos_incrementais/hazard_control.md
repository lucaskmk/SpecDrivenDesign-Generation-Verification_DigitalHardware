## Publica — incremento 1

Behavior: All seven control outputs are inactive when no class requiring a hold, flush, or redirect is selected.
Coverage gap: Normal advance when no hazard or control event applies.
Prerequisites: The current suite witnesses only pc_hold asserted during serialization with invalid ID and EX; it does not verify the other outputs.; No additional behavior must be established before testing normal advance.
New factor: Absence of serialization
Stimulus: Invalid ID and EX, inactive event indications, no operand kinds, and serialization inactive.
Support/witness path: None; normal advance is directly observable at the public outputs.
Public observations: {'pc_hold': 0, 'pc_redirect': 0, 'if_id_hold': 0, 'if_id_flush': 0, 'id_ex_hold': 0, 'id_ex_flush': 0, 'ex_mem_flush': 0}
Forbidden: Requiring internal signals, a clock, or reset.; Counting external CPU integration behavior as covered.

## Publica — incremento 2

Behavior: Serialization requests an ID/EX flush while holding the front end and allowing EX/MEM to advance.
Coverage gap: The ID/EX bubble requested by an isolated serialization stall has no public-port witness.
Prerequisites: Normal advance is witnessed on all seven outputs. An isolated serialization request is witnessed only on pc_hold.
New factor: Serialization requests an ID/EX bubble.
Stimulus: An isolated serialization request with invalid ID and EX instructions and no other asserted control event.
Support/witness path: None required; the focal behavior is directly observable.
Public observations: {'pc_hold': 1, 'pc_redirect': 0, 'if_id_hold': 1, 'if_id_flush': 0, 'id_ex_hold': 0, 'id_ex_flush': 1, 'ex_mem_flush': 0}
Forbidden: Do not use internal signals or assume a clock or reset.; Do not claim evidence for external pipeline effects, retirement, or instruction decoding.

## Publica — incremento 3

Behavior: A valid EX redirect requests redirection and flushes younger pipeline stages without flushing EX/MEM.
Coverage gap: An isolated valid EX redirect has no public-port witness.
Prerequisites: Normal advance has a complete seven-output witness.; An isolated serialization stall has a complete seven-output witness with invalid ID and EX inputs.
New factor: Valid EX redirect
Stimulus: A valid EX control transfer requests a redirect with no competing trap, multicycle wait, serialization, or load-use request.
Support/witness path: None; the redirect controls are directly observable.
Public observations: {'pc_hold': 0, 'pc_redirect': 1, 'if_id_hold': 0, 'if_id_flush': 1, 'id_ex_hold': 0, 'id_ex_flush': 1, 'ex_mem_flush': 0}
Forbidden: Do not access internal signals or require a clock.; Do not introduce competing control classes or test their priority in this case.; Do not require observation of the redirect target or external pipeline state.

## Publica — incremento 4

Behavior: A valid EX trap requests redirection and flushes IF/ID, ID/EX, and EX/MEM without holding the front end.
Coverage gap: Isolated accepted EX trap output class.
Prerequisites: Normal advance has a complete seven-output witness.; Serialization with invalid ID and EX has a complete seven-output witness.; An isolated valid EX redirect has a complete seven-output witness.; Priority between simultaneous classes, typed dependencies, multicycle waits, and external integration remain unwitnessed.
New factor: Accepted EX trap
Stimulus: A valid EX instruction signals a trap, with no wait, redirect, serialization, or load-use indication.
Support/witness path: None; the selected class is directly observable through the control outputs.
Public observations: {'pc_hold': 0, 'pc_redirect': 1, 'if_id_hold': 0, 'if_id_flush': 1, 'id_ex_hold': 0, 'id_ex_flush': 1, 'ex_mem_flush': 1}
Forbidden: Do not assert trap priority over another active class in this case.; Do not require a clock, internal signals, trap target, architectural side effects, or retirement behavior.

