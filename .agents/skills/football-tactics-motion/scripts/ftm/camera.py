"""Camera motion: one homography per frame back to the first frame of its shot."""
import cv2
import numpy as np

# scoreboard (top left) and competition logo (top right), as fractions of the frame
DEFAULT_IGNORE = [(0.0, 0.0, 0.36, 0.17), (0.86, 0.0, 1.0, 0.17)]


def feature_mask(shape, boxes, ignore=DEFAULT_IGNORE):
    """White where features may be picked: not on players, not on static overlays."""
    height, width = shape[:2]
    mask = np.full((height, width), 255, np.uint8)
    for x1, y1, x2, y2 in ignore:
        mask[int(y1 * height):int(y2 * height), int(x1 * width):int(x2 * width)] = 0
    for box in boxes:
        x1, y1, x2, y2 = (int(v) for v in box[:4])
        mask[max(0, y1 - 4):max(0, y2 + 4), max(0, x1 - 4):max(0, x2 + 4)] = 0
    return mask


def frame_motion(prev_gray, gray, mask):
    """Homography mapping points of `gray` onto `prev_gray`; identity when unsure."""
    points = cv2.goodFeaturesToTrack(gray, maxCorners=600, qualityLevel=0.01,
                                     minDistance=12, mask=mask)
    if points is None or len(points) < 12:
        return np.eye(3), 0
    moved, status, _ = cv2.calcOpticalFlowPyrLK(gray, prev_gray, points, None,
                                                winSize=(31, 31), maxLevel=4)
    ok = status.ravel() == 1
    if ok.sum() < 12:
        return np.eye(3), 0
    matrix, inliers = cv2.findHomography(points[ok], moved[ok], cv2.RANSAC, 2.0)
    if matrix is None or inliers.sum() < 12:
        return np.eye(3), 0
    return matrix, int(inliers.sum())


def is_cut(prev_bgr, bgr, threshold=0.6):
    def histogram(image):
        hsv = cv2.cvtColor(cv2.resize(image, (320, 180)), cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
        return cv2.normalize(hist, hist).flatten()

    return cv2.compareHist(histogram(prev_bgr), histogram(bgr), cv2.HISTCMP_CORREL) < threshold


def estimate(frames, boxes_per_frame, ignore=DEFAULT_IGNORE):
    matrices, cuts, inliers = [], [], []
    prev_bgr = prev_gray = None
    for index, bgr in enumerate(frames):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        matrix, count = np.eye(3), 0
        if prev_gray is not None:
            if is_cut(prev_bgr, bgr):
                cuts.append(index)
            else:
                mask = feature_mask(gray.shape, boxes_per_frame[index], ignore)
                step, count = frame_motion(prev_gray, gray, mask)
                matrix = matrices[-1] @ step
                matrix = matrix / matrix[2, 2]
        matrices.append(matrix)
        inliers.append(count)
        prev_bgr, prev_gray = bgr, gray
    return matrices, cuts, inliers


def apply(matrix, point):
    v = matrix @ np.array([point[0], point[1], 1.0])
    return float(v[0] / v[2]), float(v[1] / v[2])


def transfer(matrices, point, src_frame, dst_frame):
    """Where the pitch point seen at `point` in src_frame appears in dst_frame."""
    return apply(np.linalg.inv(matrices[dst_frame]) @ matrices[src_frame], point)
