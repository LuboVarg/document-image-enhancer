import pymupdf as fitz
import cv2 as cv
import numpy as np
from dom import DOM

# Custom modules
from . import binarize_image, detect_boundary, correct_perspective, crop_image

def process_document_from_bytes(pdf_bytes: bytes) -> bytes | None:
    """
    Process a PDF document from a byte stream to enhance its images.

    Evaluates document size and content type to skip text-based or very
    small documents, sending only image-based documents through the
    enhancement pipeline.

    Args:
        pdf_bytes (bytes): Original PDF file as a byte stream.

    Returns:
        bytes | None: Enhanced PDF as a byte stream, or None if skipped or if 
                      no images were successfully processed.
    """
    file_size = len(pdf_bytes)
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    # Validation constraints
    if file_size < 30720:  # 30kB
        doc.close()
        return None  # Skip enhancement

    if is_text(doc) and file_size < 204800:  # 200kB
        doc.close()
        return None  # Skip enhancement
    
    # Process image-based document
    result_images = process_img_doc(doc)
    doc.close()

    # Convert results back to PDF bytes
    try:
        enhanced_pdf_bytes = images_to_pdf_bytes(result_images)
        return enhanced_pdf_bytes
    except ValueError:
        return None


def images_to_pdf_bytes(images: list[np.ndarray]) -> bytes:
    """
    Save a list of numpy array images as a multipage PDF in memory.

    Args:
        images (list[np.ndarray]): Processed image arrays.

    Returns:
        bytes: The resulting PDF encoded as a byte stream.

    Raises:
        ValueError: If the input images list is empty.
    """
    if not images:
        raise ValueError("No images returned from processing pipeline.")

    doc = fitz.open()

    for img_array in images:
        success, encoded_img = cv.imencode(".png", img_array)
        if not success:
            continue
            
        img_bytes = encoded_img.tobytes()
        height, width = img_array.shape[:2]
        page = doc.new_page(width=width, height=height)
        page.insert_image(page.rect, stream=img_bytes)

    # Save to a memory buffer instead of disk
    pdf_bytes = doc.tobytes(garbage=4, deflate=True)
    doc.close()
    
    return pdf_bytes


def is_text(document: fitz.Document) -> bool:
    """
    Check if the document contains embedded text content on the first page.

    Args:
        document (fitz.Document): Opened PDF document.

    Returns:
        bool: True if text is found, False otherwise.
    """
    page = document[0]
    return bool(page.get_text("text").strip())


def get_gray_image_from_page(page: fitz.Page, scale: int) -> np.ndarray:
    """
    Render a PDF page into a grayscale numpy array at a specified scale.

    Args:
        page (fitz.Page): The PDF page object to render.
        scale (int): Scaling factor for the coordinate matrix space.

    Returns:
        np.ndarray: Grayscale representation of the page.
    """
    matrix = fitz.Matrix(scale, scale)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    img_array = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width, pixmap.n)
    return cv.cvtColor(img_array, cv.COLOR_BGR2GRAY)


def process_img_doc(doc: fitz.Document) -> list[np.ndarray]:
    """
    Iterate through pages and apply the enhancement pipeline.

    Args:
        doc (fitz.Document): The opened PDF document containing raw images.

    Returns:
        list[np.ndarray]: A list of enhanced grayscale/restored cropped
            pages.
    """
    final_pages = []
    for page_num, page in enumerate(doc):
        print(f"  -> Processing page {page_num + 1}")
         
        min_dim = min(page.rect.width, page.rect.height)
        
        # Determine scales based on logic
        proc_scale = 2 if min_dim > 2000 else 4
        sharp_scale = 1 if min_dim > 2000 else 2

        # Extract the two separate base images needed for the pipeline
        grayscale_proc = get_gray_image_from_page(page, proc_scale)
        grayscale_sharp = get_gray_image_from_page(page, sharp_scale)

        processed_img = process_pipeline(grayscale_proc, grayscale_sharp)
        final_pages.append(processed_img)

    return final_pages


def process_pipeline(grayscale_proc: np.ndarray, grayscale_sharp: np.ndarray) -> np.ndarray:
    """
    Execute the core image processing workflow for a single page.

    Args:
        grayscale_proc (np.ndarray): Image scaled for image enhancement.
        grayscale_sharp (np.ndarray): Image scaled for DOM sharpness
            assessment.

    Returns:
        np.ndarray: Enhanced image.
    """
    
    # 1. Binarize both versions
    binarized_proc = binarize_image.process_img(grayscale_proc)
    binarized_sharp = binarize_image.process_img(grayscale_sharp)

    # 2. Measure sharpness on the dedicated sharpness image
    iqa = DOM()
    sharpness_score = iqa.get_sharpness(binarized_sharp)
    
    # 3. Determine base image for next steps
    if sharpness_score > 1.05:
        print(f"     Sharpness ({sharpness_score:.2f}): Using binarized image.")
        working_img = binarized_proc
    else:
        print(f"     Sharpness ({sharpness_score:.2f}): Using grayscale image.")
        working_img = grayscale_proc

    # 4. Detect boundary layout
    quad = detect_boundary.detect_paper(working_img, binary_threshold=binarized_proc)

    # 5. Perspective correction
    if quad is not None:
        persp_result = correct_perspective.warp_to_rect(working_img, quad)
    else:
        print("No quadrilateral detected, skipping perspective correction.")
        persp_result = working_img

    # 6. Cropping to content
    bbox = crop_image.detect_crop_bbox(persp_result)
    cropped = crop_image.crop(persp_result, bbox)

    return cropped