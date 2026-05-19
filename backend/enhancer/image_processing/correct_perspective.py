import cv2 as cv
import numpy as np

def order_points(points: np.ndarray | list) -> np.ndarray:
    """
    Order a set of 4 coordinates consistently: top-left, top-right,
    bottom-right, bottom-left.

    Args:
        points (np.ndarray | list): A list or array of 4 (x, y)
            coordinates.

    Returns:
        np.ndarray: The ordered coordinates as a float32 array.
        
    Raises:
        ValueError: If the input array does not contain exactly 4 points
            in 2D space.
    """
    points_array = np.asarray(points, dtype=np.float32)
    if points_array.shape != (4, 2):
        raise ValueError("points must be of shape (4, 2)")

    coord_sums = points_array.sum(axis=1)
    coord_diffs = np.diff(points_array, axis=1).reshape(4)

    top_left = points_array[np.argmin(coord_sums)]
    bottom_right = points_array[np.argmax(coord_sums)]
    top_right = points_array[np.argmin(coord_diffs)]
    bottom_left = points_array[np.argmax(coord_diffs)]

    ordered_points = np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)
    return ordered_points

def find_rect_size(quad_points: np.ndarray) -> tuple[int, int]:
    """
    Calculate the bounding dimensions (width, height) of an unwarped
    quadrilateral.

    Uses the maximum Euclidean distance between opposite points to
    ensure the entire document content fits in the warped output
    mapping without clipping.

    Args:
        quad_points (np.ndarray): Ordered 4x2 array containing
            quadrilateral vertices.

    Returns:
        tuple[int, int]: Computed maximum width and maximum height.
    """
    (top_left, top_right, bottom_right, bottom_left) = quad_points

    width_bottom = np.linalg.norm(bottom_right - bottom_left)
    width_top = np.linalg.norm(top_right - top_left)
    max_width = int(round(max(width_bottom, width_top)))

    height_right = np.linalg.norm(top_right - bottom_right)
    height_left = np.linalg.norm(top_left - bottom_left)
    max_height = int(round(max(height_right, height_left)))

    # Avoid zero dimensions
    max_width = max(1, max_width)
    max_height = max(1, max_height)

    return max_width, max_height

def warp_to_rect(
    image: np.ndarray, 
    quad_points: np.ndarray | list, 
    output_size: tuple[int, int] | None = None, 
    border_mode: int = cv.BORDER_REPLICATE,
    interp: int = cv.INTER_CUBIC
) -> np.ndarray:
    """
    Apply a 2D perspective transformation mapping a quadrilateral to a
    flat rectangle.

    Args:
        image (np.ndarray): Target image to warp.
        quad_points (np.ndarray | list): Quadrilateral coordinates
            bounding the document.
        output_size (tuple[int, int] | None): Expected output (width,
            height). Inferred if None.
        border_mode (int): Edge padding strategy.
        interp (int): Interpolation method.

    Returns:
        np.ndarray: The orthographically corrected, un-skewed
            rectangular array.
    """
    ordered_quad = order_points(quad_points)

    if output_size is None:
        width, height = find_rect_size(ordered_quad)
    else:
        width, height = output_size

    # Establish the normalized Cartesian corners
    destination_rect = np.array([
        [0, 0],
        [width - 1, 0],
        [width - 1, height - 1],
        [0, height - 1]
    ], dtype=np.float32)

    transform_matrix = cv.getPerspectiveTransform(ordered_quad, destination_rect)
    warped_image = cv.warpPerspective(
        image, 
        transform_matrix, 
        (width, height), 
        flags=interp, 
        borderMode=border_mode
    )

    return warped_image


