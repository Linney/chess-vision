"""Extract one frame per row of a timestamp CSV, for camera calibration."""

import csv
from pathlib import Path

import cv2

from chess_vision.open_video import open_video


class ExtractionReport:
    """Frames that were saved, and poses that failed with a reason."""

    def __init__(self):
        # Paths of every PNG that was written successfully.
        self.saved = []
        # One (clip, pose, reason) tuple for every pose that could not be saved.
        self.failures = []


def read_timestamps(timestamps_csv):
    """Read the CSV and group its rows by clip name.

    Returns a dictionary like:
        {"test1.mp4": [row, row, ...], "test2.mp4": [row, ...]}
    where each row is a dictionary with the keys "clip", "time_s" and "pose".
    """
    poses_by_clip = {}

    with open(timestamps_csv, newline="") as file:
        # DictReader uses the CSV's header line as the keys for each row,
        # so we can write row["clip"] instead of row[0].
        for row in csv.DictReader(file):
            clip = row["clip"]

            # First time we see this clip: start an empty list for it.
            if clip not in poses_by_clip:
                poses_by_clip[clip] = []

            poses_by_clip[clip].append(row)

    return poses_by_clip


def clear_old_frames(clip_dir):
    """Delete any PNGs left in this clip's folder from a previous run."""
    # glob("*.png") finds every file in the folder ending in .png.
    for old_frame in clip_dir.glob("*.png"):
        old_frame.unlink()  # unlink() deletes the file


def frame_extractor(timestamps_csv, video_dir, output_dir="data/frames"):
    """Save one PNG per CSV row and report what succeeded and what failed."""
    report = ExtractionReport()
    poses_by_clip = read_timestamps(timestamps_csv)

    for clip, rows in poses_by_clip.items():

        # --- Open the clip. If it fails, every pose in it fails. ---
        video_path = Path(video_dir) / clip
        try:
            capture = open_video(video_path)
        except (OSError, ValueError) as error:
            for row in rows:
                report.failures.append((clip, row["pose"], str(error)))
            continue  # skip to the next clip; old frames are left untouched

        # --- Prepare this clip's output folder. ---
        clip_name = Path(clip).stem  # "test1.mp4" -> "test1"
        clip_dir = Path(output_dir) / clip_name
        clip_dir.mkdir(parents=True, exist_ok=True)  # create it if missing
        clear_old_frames(clip_dir)

        # --- Work out the clip length (an estimate from the file's metadata). ---
        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        if fps > 0:
            duration = frame_count / fps
        else:
            duration = 0.0  # unknown fps: every time will fail the range check

        # --- Extract one frame per pose. ---
        for row in rows:
            pose = row["pose"]
            time_text = row["time_s"].strip()  # strip() removes stray spaces

            # Check the time is a number.
            try:
                time_s = float(time_text)
            except ValueError:
                report.failures.append((clip, pose, f"invalid time: '{time_text}'"))
                continue

            # Check the time falls inside the clip.
            if time_s < 0 or time_s >= duration:
                reason = f"time {time_s} s outside clip (0 to {duration:.1f} s)"
                report.failures.append((clip, pose, reason))
                continue

            # Jump to the time (OpenCV wants milliseconds) and read one frame.
            capture.set(cv2.CAP_PROP_POS_MSEC, time_s * 1000)
            ok, frame = capture.read()
            if not ok:
                # Can happen near the end, because duration is only an estimate.
                report.failures.append((clip, pose, f"could not read frame at {time_s} s"))
                continue

            # Build the filename, e.g. "test1-14-bottom_flat.png".
            pose_name = pose.strip().replace(" ", "_")
            filename = f"{clip_name}-{time_text}-{pose_name}.png"
            path = clip_dir / filename

            # imwrite returns False if the file could not be written.
            saved_ok = cv2.imwrite(str(path), frame)
            if not saved_ok:
                report.failures.append((clip, pose, f"could not save {path}"))
                continue

            report.saved.append(path)

        capture.release()  # close the video file

    return report