# Real traces

Trace files of the mod from the game, played back by `tests/scenario/test_traces.py`: the mod must change state as it
did in the game, log no error, and keep its invariants under every mutation of the trace (calls doubled, dropped,
swapped).

To add one:

1. Play with `TRACE_LEVEL = 2` (or 3 for every frame) in `config.py`.
2. Copy `logs/sagtary.fps_ping/trace_<date>.log` from the game folder here, renamed to say what it holds, for example
   `random-battle_replay-rewind.log`.
3. Run the tests: `C:\Python27\python.exe -m unittest discover -s tests -t .`

`tools/trace_report.py <file>` shows what a trace holds: the timeline, the counts of each call, the update timing.
