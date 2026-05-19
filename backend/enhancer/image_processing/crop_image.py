import cv2 as cv
import numpy as np

def crop(image: np.ndarray, bounding_box: tuple[int, int, int, int] | None) -> np.ndarray:
    """
    Crop an image to the specified bounding box.

    Args:
        image (np.ndarray): The source image.
        bounding_box (tuple[int, int, int, int] | None): Tuple of
            (x, y, width, height) defining the crop region.
            If None, the original image is returned.

    Returns:
        np.ndarray: The cropped image region.
    """
    if bounding_box is not None:
        x, y, width, height = map(int, bounding_box)
        cropped = image[y:y + height, x:x + width]
    else:
        cropped = image

    return cropped


def detect_crop_bbox(image: np.ndarray, noise_threshold_ratio: float = 0.001) -> tuple[int, int, int, int] | None:
    """
    Detect the minimal bounding box containing actual content in a
    document image.

    Uses morphological opening to filter out background noise, then
    projects pixels along rows and columns to locate the absolute
    geometric edges of text or content bodies.

    Args:
        image (np.ndarray): The input document image.
        noise_threshold_ratio (float): Ratio of image width determining
            the noise reduction kernel size.

    Returns:
        tuple[int, int, int, int] | None: The bounding box
            (x, y, width, height), or None if empty.
    """
    # Invert image so content is white (255) for boolean projection
    # checks.
    inverted_image = cv.bitwise_not(image)

    # Calculate kernel size dynamically based on resolution.
    kernel_size = int(image.shape[1] * noise_threshold_ratio)
    if kernel_size < 3:
        kernel_size = 3
    kernel = np.ones((kernel_size, kernel_size), dtype=np.uint8)

    # Morphological opening removes isolated noise pecks.
    cleaned_image = cv.morphologyEx(inverted_image, cv.MORPH_OPEN, kernel)

    # Compress 2D layout into 1D row/column boolean presence arrays.
    rows = np.any(cleaned_image, axis=1)
    cols = np.any(cleaned_image, axis=0)

    if not np.any(rows):
        return None  # No valid foreground content detected

    y_min, y_max = np.argmax(rows), len(rows) - np.argmax(rows[::-1])
    x_min, x_max = np.argmax(cols), len(cols) - np.argmax(cols[::-1])

    x = x_min
    y = y_min
    width = x_max - x_min
    height = y_max - y_min

    return (x, y, width, height)
