"""
Provide business logic and orchestration services for document processing.

This module handles the execution of the image enhancement pipeline on
uploaded documents, preview generation, and scheduled maintenance tasks
for data retention.

Core Capabilities:
- Document Processing: Orchestrates PDF extraction, enhancement, and
    saving of processed files.
- Preview Generation: Creates lightweight JPEG previews of original and
    enhanced pages for frontend comparison.
- Data Cleanup: Purges expired processing batches and their associated
    physical storage files.
"""
from pathlib import Path
from datetime import timedelta

from django.core.files.base import ContentFile
from django.utils import timezone
import fitz

from .models import PagePreview, ProcessedDocument, ProcessingBatch

from .image_processing.pipeline import process_document_from_bytes


def process_document(document_id):
    """
    Orchestrate the asynchronous extraction, enhancement, and preview
    generation for a single PDF document.
    """
    document = ProcessedDocument.objects.select_related('batch').get(id=document_id)
    batch = document.batch

    document.status = 'processing'
    document.save(update_fields=['status'])

    if batch.status != 'processing':
        batch.status = 'processing'
        batch.save(update_fields=['status'])

    try:
        # Clear existing previews to ensure idempotency during
        # processing retries.
        document.page_previews.all().delete()

        with document.original_pdf.open('rb') as source_file:
            original_pdf_bytes = source_file.read()

        enhanced_bytes = process_document_from_bytes(original_pdf_bytes)
        base_name = Path(document.filename).stem or f'document-{document.id}'

        if enhanced_bytes:
            enhanced_pdf_name = f'{base_name}_enhanced.pdf'
            document.enhanced_pdf.save(
                enhanced_pdf_name,
                ContentFile(enhanced_bytes),
                save=False,
            )
        else:
            document.enhanced_pdf.save(
                document.filename,
                ContentFile(original_pdf_bytes),
                save=False,
            )

        # Generate lightweight JPEG previews for frontend visual
        # comparison.
        matrix = fitz.Matrix(0.5, 0.5)

        doc_orig = fitz.open(stream=original_pdf_bytes, filetype="pdf")

        # Fallback to original bytes if the enhancement pipeline was
        # bypassed or skipped.
        bytes_for_enhanced = enhanced_bytes if enhanced_bytes else original_pdf_bytes
        doc_enh = fitz.open(stream=bytes_for_enhanced, filetype="pdf")

        try:
            page_count = min(doc_orig.page_count, doc_enh.page_count) # Just to be safe

            for page_index in range(page_count):
                page_orig = doc_orig.load_page(page_index)
                pix_orig = page_orig.get_pixmap(matrix=matrix, alpha=False)
                # Output as JPEG rather than PNG to significantly reduce
                # storage footprint.
                orig_preview_bytes = pix_orig.tobytes("jpeg")

                page_enh = doc_enh.load_page(page_index)
                pix_enh = page_enh.get_pixmap(matrix=matrix, alpha=False)
                enh_preview_bytes = pix_enh.tobytes("jpeg")

                preview = PagePreview(
                    document=document,
                    page_number=page_index + 1,
                )

                preview.original_image.save(
                    f'{base_name}_page_{page_index + 1}_orig.jpeg',
                    ContentFile(orig_preview_bytes),
                    save=False,
                )
                preview.enhanced_image.save(
                    f'{base_name}_page_{page_index + 1}_enh.jpeg',
                    ContentFile(enh_preview_bytes),
                    save=False,
                )
                preview.save()
        finally:
            doc_orig.close()
            doc_enh.close()

        document.status = 'completed'
        document.save(update_fields=['enhanced_pdf', 'status'])

        if batch.documents.exclude(status='completed').exists():
            batch.status = 'processing'
        else:
            batch.status = 'completed'
        batch.save(update_fields=['status'])

    except Exception:
        document.status = 'failed'
        document.save(update_fields=['status'])
        batch.status = 'failed'
        batch.save(update_fields=['status'])
        raise


def cleanup_old_data(hours_old=24):
    """
    Purge expired processing batches and their associated physical
    storage files.
    """
    cutoff_time = timezone.now() - timedelta(hours=hours_old)
    old_batches = ProcessingBatch.objects.filter(created_at__lt=cutoff_time)

    deleted_count = 0

    for batch in old_batches:
        if batch.uploaded_file:
            batch.uploaded_file.delete(save=False)

        for doc in batch.documents.all():
            if doc.original_pdf:
                doc.original_pdf.delete(save=False)
            if doc.enhanced_pdf:
                doc.enhanced_pdf.delete(save=False)

            for preview in doc.page_previews.all():
                if preview.original_image:
                    preview.original_image.delete(save=False)
                if preview.enhanced_image:
                    preview.enhanced_image.delete(save=False)

        batch.delete()
        deleted_count += 1

    return f"Successfully deleted {deleted_count} batches older than {hours_old} hours."