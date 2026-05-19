import cv2 as cv
import numpy as np

def compute_ksize(height: int, width: int) -> int:
    """
    Compute a dynamic kernel size for Gaussian blur based on image
    dimensions.

    Args:
        height (int): Image height in pixels.
        width (int): Image width in pixels.

    Returns:
        int: Odd integer representing the kernel size.
    """
    ksize = int(min(height, width) * 0.003)
    if ksize % 2 == 0:
        ksize += 1
    return max(3, min(ksize, 15))


def compute_block_size(height: int, width: int) -> int:
    """
    Compute a dynamic block size for adaptive thresholding based on image
    dimensions.

    Sets the localized neighborhood to roughly 1% of the smallest
    dimension.

    Args:
        height (int): Image height in pixels.
        width (int): Image width in pixels.

    Returns:
        int: Odd integer representing the block size.
    """
    block_size = max(3, (min(height, width) // 100))
    return block_size + 1 if block_size % 2 == 0 else block_size


def hysteresis_growth(grayscale_image: np.ndarray, adaptive_binary: np.ndarray, low_thresh_value: int) -> np.ndarray:
    """
    Perform morphological hysteresis growth to reconstruct degraded text
    components.

    Iteratively dilates strong text pixels (from adaptive binarization)
    into connected weak text pixels (from global thresholding) to
    restore broken writting strokes.

    Args:
        grayscale_image (np.ndarray): Grayscale input.
        adaptive_binary (np.ndarray): High-confidence text mask
            (0=text, 255=background).
        low_thresh_value (int): Threshold for potential weak text
            candidate pixels.

    Returns:
        np.ndarray: Reconstructed binary image (0=text, 255=background).
    """
    height, width = grayscale_image.shape[:2]
    # Bound iterative spreading to 5% of image diagonal to prevent
    # infinite loops.
    max_iters = int(np.sqrt(height**2 + width**2) * 0.05)

    strong_text = cv.bitwise_not(adaptive_binary)

    _, potential_text = cv.threshold(grayscale_image, low_thresh_value, 255, cv.THRESH_BINARY_INV)

    current_text = strong_text.copy()

    kernel = np.ones((3, 3), np.uint8)

    for _ in range(max_iters):
        expanded = cv.dilate(current_text, kernel, iterations=1)
        # Limit expansion only to defined 'potential_text' areas.
        valid_expansion = cv.bitwise_and(expanded, potential_text)

        prev_text = current_text.copy()
        current_text = cv.bitwise_or(current_text, valid_expansion)

        if np.array_equal(current_text, prev_text):
            break

    final_binary = cv.bitwise_not(current_text)

    return final_binary


def process_img(image: np.ndarray) -> np.ndarray:
    """
    Binarize a document image using adaptive thresholding and recontruct
    degraded text components.

    Args:
        image (np.ndarray): Input grayscale document image.

    Returns:
        np.ndarray: Binarized document image (0=text, 255=background).
    """
    height, width = image.shape[:2]
    block_size = compute_block_size(height, width)
    ksize = compute_ksize(height, width)

    # Denoising
    denoised_image = cv.GaussianBlur(image, (ksize, ksize), 0)

    # Adaptive thresholding
    adaptive_threshold = cv.adaptiveThreshold(
        denoised_image, 255, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY, block_size, block_size / 5
    )

    # Text reconstruction
    reconstructed_image = hysteresis_growth(denoised_image, adaptive_threshold, low_thresh_value=50)

    return reconstructed_image