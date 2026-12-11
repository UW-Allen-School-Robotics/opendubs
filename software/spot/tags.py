"""AprilTags (Tag36h11) in Spot's camera images, as poses in Spot's fiducial convention.

Spot's own fiducial frame (Boston Dynamics, concepts/geometry_and_frames): the origin is the tag's
centre; looking at the tag, +x points up, +y left and +z out of the page, toward the viewer. Every tag
pose the player uses is in that convention, whether Spot's world-object service found the tag or
detect() did.

detect() reads a tag of any size in one image, with the camera's pinhole intrinsics. It takes the
camera's frame as the optical one (+z out of the lens, +x to the image's right, +y down), as OpenCV
does. Bench step 1 checks that on Spot: the hand camera and Spot's body cameras must agree on the same
146 mm tag (see notes/design/spot-guided-grasp.md).
"""
import numpy as np

import cv2
from bosdyn.client.math_helpers import Quat, SE3Pose

# OpenCV's marker frame (origin at the centre, +x right, +y up, +z out of the face) turned a quarter
# turn about z gives Spot's (+x up, +y left): cv_T_spot.
CV_TO_SPOT = SE3Pose(0, 0, 0, Quat.from_yaw(np.pi / 2))
DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
MIN_SIDE_PX = 30                # a tag shorter than this on its shortest side is not trusted


def _detector():
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(DICTIONARY, params)


def object_points(size_m):
    """The tag's corners in OpenCV's marker frame, in the order the detector reports them and
    SOLVEPNP_IPPE_SQUARE needs: top-left, top-right, bottom-right, bottom-left."""
    h = size_m / 2
    return np.array([[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]], dtype=np.float64)


def camera_matrix(fx, fy, cx, cy):
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float64)


def detect(gray, tag_id, size_m, K):
    """camera_T_tag (SE3Pose, Spot's fiducial convention) of tag `tag_id` in a grayscale image, or None
    when it is not there or too small to trust. Also returns its shortest side in pixels."""
    corners, ids, _ = _detector().detectMarkers(gray)
    if ids is None:
        return None, 0.0
    for c, i in zip(corners, ids.flatten()):
        if int(i) != int(tag_id):
            continue
        pts = c.reshape(4, 2).astype(np.float64)
        side = min(np.linalg.norm(pts[k] - pts[(k + 1) % 4]) for k in range(4))
        if side < MIN_SIDE_PX:
            return None, float(side)
        ok, rvec, tvec = cv2.solvePnP(object_points(size_m), pts, K, None, flags=cv2.SOLVEPNP_IPPE_SQUARE)
        if not ok:
            return None, float(side)
        R, _ = cv2.Rodrigues(rvec)
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = R, tvec.flatten()
        return SE3Pose.from_matrix(m) * CV_TO_SPOT, float(side)
    return None, 0.0


def render(tag_id, size_m, K, camera_T_tag, shape=(720, 1280), border_px=40):
    """A synthetic grayscale image of the tag seen at camera_T_tag (Spot's convention): for checking
    detect() and its frame change with no camera. The tag is drawn with its white border."""
    side_px = 400
    tag = cv2.aruco.generateImageMarker(DICTIONARY, int(tag_id), side_px)
    tag = cv2.copyMakeBorder(tag, border_px, border_px, border_px, border_px, cv2.BORDER_CONSTANT, value=255)
    full = side_px + 2 * border_px
    scale = size_m / side_px                                  # metres per tag pixel
    src = np.array([[0, 0], [full, 0], [full, full], [0, full]], dtype=np.float64)
    h = full * scale / 2
    corners_cv = np.array([[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]])     # with the border
    cam_T_cv = (camera_T_tag * CV_TO_SPOT.inverse()).to_matrix()
    world = (cam_T_cv[:3, :3] @ corners_cv.T).T + cam_T_cv[:3, 3]
    img_pts = (K @ world.T).T
    img_pts = img_pts[:, :2] / img_pts[:, 2:3]
    H = cv2.getPerspectiveTransform(src.astype(np.float32), img_pts.astype(np.float32))
    out = cv2.warpPerspective(tag, H, (shape[1], shape[0]), borderValue=128)
    return out
