#!/usr/bin/env python3
"""
find_can_gaps.py

Scans a CAN trace in ASC format (Vector CANalyzer/CANoe) for time gaps between
consecutive messages.

Example frame line of an ASC file:
394.392068 1 1F000090 Rx   d 8 10 40 04 20 00 00 00 24
<timestamp> <channel> <CAN-ID> <Rx/Tx> d <DLC> <data bytes...>

Usage:
    python find_can_gaps.py trace.asc
    python find_can_gaps.py trace.asc --threshold 0.5
    python find_can_gaps.py trace.asc --threshold 1.0 --csv gaps.csv
"""

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from typing import List

# Matches lines that start with a timestamp (float) followed by a channel
# number -- the standard layout of a CAN frame line in ASC files. Header/meta
# lines (date, base, internal events, statistics ...) are excluded this way.
LINE_RE = re.compile(
    r"^\s*(?P<time>\d+\.\d+)\s+(?P<channel>\S+)\s+(?P<can_id>\S+)\s+(?P<rest>.*)$"
)


@dataclass
class Frame:
    line_no: int
    time: float
    channel: str
    can_id: str
    raw: str


@dataclass
class Gap:
    start_frame: Frame
    end_frame: Frame

    @property
    def duration(self) -> float:
        return self.end_frame.time - self.start_frame.time


def parse_asc(path: str) -> List[Frame]:
    """Reads the ASC file and extracts all CAN frame lines with a timestamp."""
    frames: List[Frame] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, start=1):
            stripped = line.strip()
            if not stripped:
                continue

            match = LINE_RE.match(stripped)
            if not match:
                continue

            # Lines such as "date ...", "base hex timestamps ..." or
            # "Begin Triggerblock ..." do not start with a number and are
            # already filtered out by the regex. Lines without any payload
            # after the CAN ID are skipped as well.
            rest = match.group("rest")
            if not rest:
                continue
            # "<t> Start of measurement" is a logger event, not a CAN frame.
            if stripped.split(None, 1)[1].lower().startswith("start of measurement"):
                continue

            try:
                timestamp = float(match.group("time"))
            except ValueError:
                continue

            frames.append(
                Frame(
                    line_no=line_no,
                    time=timestamp,
                    channel=match.group("channel"),
                    can_id=match.group("can_id"),
                    raw=stripped,
                )
            )
    return frames


def find_gaps(frames: List[Frame], threshold: float) -> List[Gap]:
    """Finds all gaps between consecutive frames that are >= threshold (seconds)."""
    gaps: List[Gap] = []
    for prev, curr in zip(frames, frames[1:]):
        delta = curr.time - prev.time
        if delta >= threshold:
            gaps.append(Gap(start_frame=prev, end_frame=curr))
    return gaps


def print_report(gaps: List[Gap], total_frames: int, threshold: float) -> None:
    if not gaps:
        print(f"No gaps >= {threshold:.3f}s found ({total_frames} frames checked).")
        return

    print(f"{len(gaps)} gap(s) >= {threshold:.3f}s found "
          f"(out of {total_frames} frames):\n")

    header = (f"{'Line':>8}  {'Before gap (t)':>15}  {'After gap (t)':>15}  {'Duration (s)':>12}  "
              f"{'CAN-ID before':>13}  {'CAN-ID after':>13}")
    print(header)
    print("-" * len(header))
    for gap in gaps:
        print(
            f"{gap.start_frame.line_no:>8}  "
            f"{gap.start_frame.time:>15.6f}  "
            f"{gap.end_frame.time:>15.6f}  "
            f"{gap.duration:>12.3f}  "
            f"{gap.start_frame.can_id:>13}  "
            f"{gap.end_frame.can_id:>13}"
        )

    total_gap_time = sum(g.duration for g in gaps)
    print(f"\nTotal 'silent' time: {total_gap_time:.3f}s")
    longest = max(gaps, key=lambda g: g.duration)
    print(f"Longest gap: {longest.duration:.3f}s (line {longest.start_frame.line_no} -> "
          f"{longest.end_frame.line_no}, at t={longest.start_frame.time:.6f}s)")


def write_csv(gaps: List[Gap], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "line_before", "line_after",
            "time_before", "time_after",
            "gap_duration_s",
            "can_id_before", "can_id_after",
        ])
        for gap in gaps:
            writer.writerow([
                gap.start_frame.line_no, gap.end_frame.line_no,
                f"{gap.start_frame.time:.6f}", f"{gap.end_frame.time:.6f}",
                f"{gap.duration:.6f}",
                gap.start_frame.can_id, gap.end_frame.can_id,
            ])
    print(f"\nCSV written to: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Finds time gaps in a CAN trace in ASC format."
    )
    parser.add_argument("trace_file", help="path to the .asc file")
    parser.add_argument(
        "--threshold", "-t", type=float, default=0.5,
        help="minimum gap duration in seconds to report (default: 0.5)"
    )
    parser.add_argument(
        "--csv", type=str, default=None,
        help="optional: path of a CSV file to write the gaps to"
    )
    args = parser.parse_args()

    try:
        frames = parse_asc(args.trace_file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.trace_file}", file=sys.stderr)
        sys.exit(1)

    if not frames:
        print("No CAN frame lines with a timestamp found. Is the format correct?", file=sys.stderr)
        sys.exit(1)

    gaps = find_gaps(frames, args.threshold)
    print_report(gaps, len(frames), args.threshold)

    if args.csv:
        write_csv(gaps, args.csv)


if __name__ == "__main__":
    main()
