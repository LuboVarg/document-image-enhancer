import cv2 as cv
import numpy as np


def detect_paper(image: np.ndarray, binary_threshold: np.ndarray, approx_eps_ratio: float = 0.02) -> np.ndarray | None:
    """
    Detect the outer bounding quadrilateral of a document within an image.

    Args:
        image (np.ndarray): The source image (used primarily for
            dimensional scaling).
        binary_threshold (np.ndarray): The binarized representation
            utilized for contour extraction.
        approx_eps_ratio (float): Ratio of the contour perimeter used to
            scale the polygon approximation.

    Returns:
        np.ndarray | None: A 4x2 array of coordinate points
            representing the document corners, or None if no valid
            boundary is detected.
    """
    # Dynamically scale the structural element based on image
    # resolution.
    kernel_size = int(min(image.shape[:2]) * 0.003)
    if kernel_size % 2 == 0:
        kernel_size += 1

    kernel = np.ones((kernel_size, kernel_size), dtype=np.uint8)

    # Erode the white regions (expanding the black).
    eroded_threshold = cv.erode(binary_threshold, kernel, iterations=1)

    contours, _ = cv.findContours(eroded_threshold, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    if not contours:
        print("No contours found!")
        return None

    largest_contour = max(contours, key=cv.contourArea)
    area = cv.contourArea(largest_contour)

    # Reject the contour if it occupies under 15% of the image.
    if area < 0.15 * image.shape[0] * image.shape[1]:
        print("Contour area too small!")
        return None

    # Approximate the complex contour curve into a simple polygon.
    epsilon = approx_eps_ratio * cv.arcLength(largest_contour, True)
    approx_polygon = cv.approxPolyDP(largest_contour, epsilon, True)

    # Only accept quadrilateral
    if len(approx_polygon) == 4:
        quadrilateral = approx_polygon.reshape(4, 2).astype(np.float32)
        return quadrilateral
    else:
        return None
