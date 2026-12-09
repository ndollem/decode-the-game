"""RF-DETR people and ball detection, optionally tiled so small players are seen."""
import numpy as np
import supervision as sv

from . import matte

SIZES = {"nano": "RFDETRNano", "small": "RFDETRSmall",
         "medium": "RFDETRMedium", "large": "RFDETRLarge"}


def keep_classes(detections, names=("person", "sports ball")):
    labels = np.asarray(detections.data.get("class_name", []))
    if len(labels) != len(detections):
        if len(detections):
            raise RuntimeError("detector returned no class names")
        return detections
    return detections[np.isin(labels, names)]


def pick_device():
    import torch

    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


class Detector:
    def __init__(self, size="medium", threshold=0.35, tile=0, device=None):
        import rfdetr

        self.model = getattr(rfdetr, SIZES[size])(device=device or pick_device())
        self.threshold = threshold
        self.slicer = sv.InferenceSlicer(
            callback=self._predict, slice_wh=(tile, tile), overlap_wh=(160, 160)
        ) if tile else None

    def _predict(self, bgr):
        rgb = np.ascontiguousarray(bgr[:, :, ::-1])
        return keep_classes(self.model.predict(rgb, threshold=self.threshold))

    def __call__(self, bgr):
        return self.slicer(bgr) if self.slicer else self._predict(bgr)


def on_pitch(bgr, box, hue, minimum=0.35):
    """False for people standing off the grass: photographers, bench, crowd."""
    x1, _, x2, y2 = (int(v) for v in box[:4])
    reach = x2 - x1  # also look beside the feet: they may be hidden or cut off by the frame
    band = bgr[max(0, y2 - 2):y2 + 10, max(0, x1 - reach):max(0, x2 + reach)]
    if not band.size:
        return True
    return bool(matte.is_grass(band, hue).mean() >= minimum)
