"""Extract one frame per row of a timestamp CSV, for camera calibration."""

import csv
from dataclasses import dataclass, field
from pathlib import Path

import cv2

from chess_vision.open_video import open_video


@dataclass
class ExtractionReport:
    """Frames that were saved, and poses that failed with a reason."""
    saved: list[Path] = field(default_factory=list)
    failures: list[tuple[str, str, str]] = field(default_factory=list)


def frame_extractor(timestamps_csv, video_dir, output_dir="data/frames"):
    """Save one PNG per CSV row and report what succeeded and what failed."""
    report = ExtractionReport()

    poses_by_clip = {}
    with open(timestamps_csv, newline="") as file:
        for row in csv.DictReader(file):
            poses_by_clip.setdefault(row["clip"], []).append(row)

    for clip, rows in poses_by_clip.items():
        try:
            capture = open_video(Path(video_dir) / clip)
        except (OSError, ValueError) as error:
            for row in rows:
                report.failures.append((clip, row["pose"], str(error)))
            continue

        clip_name = Path(clip).stem
        clip_dir = Path(output_dir) / clip_name
        clip_dir.mkdir(parents=True, exist_ok=True)
        for old_frame in clip_dir.glob("*.png"):
            old_frame.unlink()

        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        duration = frame_count / fps if fps > 0 else 0.0

        for row in rows:
            pose = row["pose"]
            time_text = row["time_s"].strip()

            try:
                time_s = float(time_text)
            except ValueError:
                report.failures.append((clip, pose, f"invalid time: {time_text!r}"))
                continue

            if not 0 <= time_s < duration:
                report.failures.append(
                    (clip, pose, f"time {time_s} s outside clip (0 to {duration:.1f} s)")
                )
                continue

            capture.set(cv2.CAP_PROP_POS_MSEC, time_s * 1000)
            ok, frame = capture.read()
            if not ok:
                report.failures.append((clip, pose, f"could not read frame at {time_s} s"))
                continue

            pose_name = pose.strip().replace(" ", "_")
            path = clip_dir / f"{clip_name}-{time_text}-{pose_name}.png"
            if not cv2.imwrite(str(path), frame):
                report.failures.append((clip, pose, f"could not save {path}"))
                continue

            report.saved.append(path)

        capture.release()

    return report