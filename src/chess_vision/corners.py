"""Find calibration-pattern corners in extracted frames, and save overlays to check them."""

from pathlib import Path

import cv2


class DetectionReport:
    """Frames where the pattern was found, and frames that failed with a reason."""

    def __init__(self):
        # One (image path, corners) pair for every frame where the pattern was found.
        self.found = []
        # One (image path, reason) pair for every frame that failed.
        self.failures = []


def detect_corners(img, pattern_size):
    """Return the pattern's inner corners in one image, or None if not found.

    pattern_size is (columns, rows) of inner corners, e.g. (9, 6).
    The corners come back in OpenCV's shape: (number of corners, 1, 2),
    with each point as (x, y).
    """
    # The detector needs a single-channel (greyscale) image.
    # A colour image has 3 dimensions: rows, columns, channels.
    if img.ndim == 3:
        img_gs = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        img_gs = img  # already greyscale

    # findChessboardCornersSB returns two things:
    # found   - True if the whole pattern was detected
    # corners - the corner positions (only meaningful when found is True)
    found, corners = cv2.findChessboardCornersSB(img_gs, pattern_size)

    if found:
        return corners
    else:
        return None


def draw_corners(img, img_path, corners, pattern_size, overlay_dir):
    """Save a copy of the frame with any detected corners drawn on it."""
    img_name = Path(img_path).stem  # "test1-3-center_flat.png" -> "test1-3-center_flat"

    if corners is not None:
        # Draws coloured markers and lines onto img itself (img is changed).
        cv2.drawChessboardCorners(img, pattern_size, corners, True)
        filename = f"{img_name}-detected.png"
    else:
        # Nothing to draw: save the frame unmarked so the failure can be inspected.
        filename = f"{img_name}-undetected.png"

    output_path = Path(overlay_dir) / filename
    saved_ok = cv2.imwrite(str(output_path), img)
    if not saved_ok:
        raise OSError(f"could not save overlay: {output_path}")


def detect_corners_in_folder(img_dir="data/frames", pattern_size=(9, 6),
                             overlay_dir="data/overlays"):
    """Detect corners in every frame under img_dir and report the results."""
    report = DetectionReport()

    # --- Prepare the overlay folder and remove overlays from a previous run. ---
    overlay_folder = Path(overlay_dir)
    overlay_folder.mkdir(parents=True, exist_ok=True)
    for old_overlay in overlay_folder.glob("*.png"):
        old_overlay.unlink()

    # --- Every PNG one folder down (one folder per clip), in alphabetical order. ---
    img_paths = sorted(Path(img_dir).glob("*/*.png"))

    for img_path in img_paths:
        # imread returns None if the file can't be read (it doesn't raise an error).
        img = cv2.imread(str(img_path))
        if img is None:
            report.failures.append((img_path, "could not read image"))
            continue

        corners = detect_corners(img, pattern_size)

        # Save an overlay either way: marked if found, unmarked if not.
        draw_corners(img, img_path, corners, pattern_size, overlay_dir)

        if corners is not None:
            report.found.append((img_path, corners))
        else:
            report.failures.append((img_path, "pattern not found"))

    return report