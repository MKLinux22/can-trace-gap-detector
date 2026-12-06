import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import find_can_gaps as fg  # noqa: E402

SAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sample.asc"


def test_parse_skips_header_and_meta_lines():
    frames = fg.parse_asc(str(SAMPLE))
    assert len(frames) == 9                       # "Start of measurement" is not a frame
    assert frames[0].can_id == "123" and frames[0].channel == "1"
    assert frames[1].can_id == "1F000090x"


def test_find_gaps_threshold():
    frames = fg.parse_asc(str(SAMPLE))
    gaps = fg.find_gaps(frames, 0.5)
    assert [round(g.duration, 3) for g in gaps] == [1.2, 2.5]
    assert fg.find_gaps(frames, 3.0) == []
    assert len(fg.find_gaps(frames, 0.005)) == 8


def test_csv_output(tmp_path):
    frames = fg.parse_asc(str(SAMPLE))
    out = tmp_path / "gaps.csv"
    fg.write_csv(fg.find_gaps(frames, 1.0), str(out))
    rows = list(csv.DictReader(out.open()))
    assert len(rows) == 2
    assert rows[1]["gap_duration_s"] == "2.500000"
    assert rows[1]["can_id_before"] == "1F000090x"
