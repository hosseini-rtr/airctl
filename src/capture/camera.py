from contextlib import contextmanager

import cv2


@contextmanager
def camera(index=0, width=None, height=None):
    cam = cv2.VideoCapture(index)

    if not cam.isOpened():
        raise RuntimeError(f"Could not open webcam at index {index}")

    if width:
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    if height:
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    try:
        yield cam

    finally:
        cam.release()
        cv2.destroyAllWindows()
