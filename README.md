# can-trace-gap-detector

A small command-line tool that finds **time gaps in CAN bus traces** recorded in Vector's
**ASC format** (CANalyzer / CANoe and many loggers that export `.asc`). Useful to spot logger
dropouts, bus-off phases, ECUs going silent or sleep/wake cycles in long recordings.

```text
$ python3 find_can_gaps.py examples/sample.asc --threshold 1.0
2 gap(s) >= 1.000s found (out of 9 frames):

    Line   Before gap (t)    After gap (t)  Duration (s)  CAN-ID before   CAN-ID after
--------------------------------------------------------------------------------------
      10         0.040000         1.240000         1.200            123            123
      13         1.260000         3.760000         2.500      1F000090x            123

Total 'silent' time: 3.700s
Longest gap: 2.500s (line 13 -> 14, at t=1.260000s)
```

## Features

- Parses ASC frame lines (`<timestamp> <channel> <CAN-ID> <Rx/Tx> d <DLC> <data…>`) and ignores
  header/meta lines (`date`, `base`, `Begin Triggerblock`, comments, measurement start).
- Reports every gap ≥ a threshold between consecutive frames, with line numbers, timestamps and
  the CAN IDs before/after the gap, plus total silent time and the longest gap.
- Optional CSV export for further analysis.
- Streams the file line by line; standard library only (Python 3.8+).

Note: gaps are measured across **all** frames of the trace (all channels and IDs together), i.e.
it finds periods where the whole recording was silent – not missing cycles of one specific ID.

## Setup

```bash
git clone https://github.com/MKLinux22/can-trace-gap-detector.git
cd can-trace-gap-detector
python3 find_can_gaps.py examples/sample.asc
```

No installation or dependencies needed. `pytest` is only needed for the tests.

## Usage

```bash
python3 find_can_gaps.py trace.asc                          # default threshold 0.5 s
python3 find_can_gaps.py trace.asc --threshold 0.1
python3 find_can_gaps.py trace.asc -t 1.0 --csv gaps.csv    # also write a CSV
```

| Option | Default | Meaning |
|---|---|---|
| `trace_file` | – | path to the `.asc` file |
| `-t`, `--threshold` | `0.5` | minimum gap in seconds that is reported |
| `--csv FILE` | – | write the gaps to a CSV file |

CSV columns: `line_before, line_after, time_before, time_after, gap_duration_s, can_id_before, can_id_after`.

Exit code `1` if the file is missing or contains no frame lines, otherwise `0`.

## systemd example: analyse traces dropped into a folder

A path unit starts a oneshot service whenever files appear in an `incoming` folder;
`examples/process_incoming.sh` writes `<name>.gaps.txt` and `<name>.gaps.csv` and moves the
trace to `done`.

```ini
# /etc/systemd/system/can-gap-detector.path
[Unit]
Description=Watch for new CAN traces

[Path]
DirectoryNotEmpty=/srv/can-traces/incoming

[Install]
WantedBy=multi-user.target
```

```ini
# /etc/systemd/system/can-gap-detector.service
[Unit]
Description=Find gaps in new CAN traces (ASC)

[Service]
Type=oneshot
User=can
Environment=INCOMING=/srv/can-traces/incoming
Environment=DONE=/srv/can-traces/done
Environment=THRESHOLD=0.5
ExecStart=/opt/can-trace-gap-detector/examples/process_incoming.sh
```

```bash
sudo cp -r . /opt/can-trace-gap-detector
sudo cp systemd/can-gap-detector.{path,service} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now can-gap-detector.path
```

## Configuration

The CLI is configured only via its arguments. The folder-watch wrapper reads these environment
variables:

| Variable | Default | Meaning |
|---|---|---|
| `INCOMING` | `/srv/can-traces/incoming` | folder that is scanned for `*.asc` |
| `DONE` | `/srv/can-traces/done` | traces and reports are moved/written here |
| `THRESHOLD` | `0.5` | passed to `--threshold` |
| `TOOL` | `/opt/can-trace-gap-detector/find_can_gaps.py` | path of the script |

## Tests

```bash
python3 -m pytest -q
```

`examples/sample.asc` is a small synthetic trace.

## License

MIT – see [LICENSE](LICENSE).
