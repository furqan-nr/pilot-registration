# Deviations in Part B

## 1. Attempts rejected by the usage limit (26 December 2026, during generation, before any program was read or run)

- **Rule in the runner:** a session that ends without an answer for a technical reason is repeated once. After two such attempts the runner stops and the authors decide.
- **What happened:** the usage limit was already reached when session `source/16781/2` was started twice (10:49 and 10:53 UTC). Both attempts were rejected at once. The records hold no message of the model, only the notice of the limit.
- **Decision:** an attempt that was rejected before the model wrote anything does not count as an attempt. The same rule holds for every later session of both arms.
- **Unchanged:** a session that stops in the middle still counts. Two of those still stop the run. Prompts, order, model, audit and the runner file are the same.
- **How:** `execution/continue_sessions.py` starts the frozen runner after checking its hash, and applies this one rule. All rejected attempts stay in the session log and are reported.
- **Effect on the results:** none is expected, because no answer existed that could have been replaced.
