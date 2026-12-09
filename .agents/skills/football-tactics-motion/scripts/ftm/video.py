"""Video input and output."""
import subprocess

import cv2
import numpy as np


def probe(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise FileNotFoundError(f"cannot open video: {path}")
    info = {
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
    }
    cap.release()
    return info


def normalize(src, dst, fps=30):
    """Constant frame rate copy so a frame number always means the same instant."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf", f"fps={fps}",
         "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-g", str(fps),
         "-movflags", "+faststart", str(dst)],
        check=True,
    )


def read_frames(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise FileNotFoundError(f"cannot open video: {path}")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                return
            yield frame
    finally:
        cap.release()


def frames_by_index(path, indices):
    """The frames with these numbers, in the order asked. Going back restarts the decoder."""
    stream, current, frame = None, -1, None
    for wanted in indices:
        if stream is None or wanted < current:
            stream, current = enumerate(read_frames(path)), -1
        while current < wanted:
            try:
                current, frame = next(stream)
            except StopIteration:
                raise ValueError(f"frame {wanted} is past the end of {path}") from None
        yield frame


def write_video(frames, path, size, fps, alpha=False):
    width, height = size
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
           "-pix_fmt", "bgra" if alpha else "bgr24",
           "-s", f"{width}x{height}", "-r", str(fps), "-i", "-"]
    if alpha:
        cmd += ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28",
                "-row-mt", "1", "-cpu-used", "4", "-auto-alt-ref", "0", "-g", str(fps)]
    else:
        cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-g", str(fps),
                "-movflags", "+faststart"]
    proc = subprocess.Popen(cmd + [str(path)], stdin=subprocess.PIPE)
    try:
        for frame in frames:
            proc.stdin.write(np.ascontiguousarray(frame).tobytes())
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg failed writing {path}")
