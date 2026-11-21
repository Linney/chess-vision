"""Open a video so its frames come out in the sensor's raw orientation."""

import cv2

DEFAULT_SHAPE = (1080, 1920, 3)


def open_video(video_path):
    """Open a clip with auto-rotation off and check its frame shape."""
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise OSError(f"could not open video: {video_path}")

    # Ignore the phone's rotation tag, so every clip has the same orientation.
    capture.set(cv2.CAP_PROP_ORIENTATION_AUTO, 0)

    ok, frame = capture.read()
    if not ok:
        capture.release()
        raise OSError(f"could not read first frame: {video_path}")

    if frame.shape != DEFAULT_SHAPE:
        capture.release()
        raise ValueError(
            f"unexpected frame shape {frame.shape} in {video_path}, "
            f"expected {DEFAULT_SHAPE}"
        )

    return capture