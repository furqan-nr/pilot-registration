# Pilot registration

- `PROTOCOL.md`: the frozen protocol
- `studied_faults.csv`, `select_fresh_faults.py`: faults already seen, and the blind selection of fresh ones
- `tracer/`: loss tracer. Set `LOSS_ROOT` (working folder with the builds) and `CART_ROOT` (released selection package)
- `calibration/`: tracer calibration on 15 known faults
- `generation/`: prompts, session order and session runner

Check the files with `sha256sum -c SHA256SUMS`.
