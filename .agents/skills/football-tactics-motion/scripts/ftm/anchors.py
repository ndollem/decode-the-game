"""Turn the names used in edit-map.json into image points."""
import numpy as np

from . import camera

HOLD = 10  # frames an effect keeps following the last known position while it fades


def shot_of(frame, cuts):
    return sum(1 for cut in cuts if frame >= cut)


class Resolver:
    def __init__(self, paths, named, matrices, ball, cuts=()):
        self.paths, self.named, self.matrices = paths, named, matrices
        self.ball, self.cuts = ball, list(cuts)

    def _same_shot(self, a, b):
        return shot_of(a, self.cuts) == shot_of(b, self.cuts)

    def point(self, ref, frame):
        """(x, y, height, alpha) in the picture of `frame`, or None."""
        if isinstance(ref, dict):
            seen_in = int(ref["frame"])
            if not self._same_shot(seen_in, frame):
                return None
            x, y = camera.transfer(self.matrices, ref["at"], seen_in, frame)
            return (x, y, 0.0, 1.0)
        if ref in self.named:
            return self.point(self.named[ref], frame)
        if ref == "ball":
            if not self.ball:
                return None
            at = min(self.ball, key=lambda seen: abs(seen - frame))   # trails leave gaps
            if not self._same_shot(at, frame):
                return None
            x, y = camera.apply(np.linalg.inv(self.matrices[frame]), self.ball[at])
            return (x, y, 0.0, 1.0)
        path = self.paths.get(ref)
        if not path:
            return None
        if frame in path:
            return (*path[frame], 1.0)
        near = min(path, key=lambda f: abs(f - frame))
        gap = abs(near - frame)
        if gap > HOLD or not self._same_shot(near, frame):
            return None
        x, y, h = path[near]
        x, y = camera.transfer(self.matrices, (x, y), near, frame)
        return (x, y, h, 1.0 - gap / (HOLD + 1))
