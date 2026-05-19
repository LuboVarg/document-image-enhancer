"""
Define the REST API views for the document enhancement application.

This module provides the endpoints required to upload files, track
asynchronous processing progress, fetch document details, stream visual
previews, and download the final results.

Core Endpoints:
- Upload & Processing: Handles PDF/ZIP uploads and triggers asynchronous
    enhancement tasks.
- Tracking & Details: Supplies batch progress status and deep-nested
    document information.
- Live Previews: Renders and streams individual PDF pages as images on
    the fly.
- Export & Download: Packages user-selected document versions and
    transformations into downloadable PDFs or ZIP archives.
"""
from pathlib import Path

from django.core.files.base import ContentFile
from django_q.tasks import async_task
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
import io
import fitz
import zipfile
from django.http import HttpResponse
from rest_framework.generics import RetrieveAPIView
from django.shortcuts import get_object_or_404
from .models import ProcessedDocument, ProcessingBatch
from .serializers import BatchProgressSerializer, ProcessingBatchSerializer, ProcessingBatchDetailSerializer


# ============================================================================
# API Views
# ============================================================================

class UploadBatchView(APIView):
    """
    Provide a POST endpoint to receive and initialize processing for PDF
    or ZIP uploads.
    """

    def post(self, request, *args, **kwargs):
        """
        Handle incoming file uploads, creating a new processing batch and
        enqueuing async tasks.
        """
        uploaded_file = request.FILES.get('uploaded_file')
        if not uploaded_file:
            return Response(
                {'uploaded_file': ['This field is required.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_extension = Path(uploaded_file.name).suffix.lower()
        if file_extension not in ['.pdf', '.zip']:
            return Response(
                {'uploaded_file': ['Only PDF or ZIP uploads are supported.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_bytes = uploaded_file.read()
        if not file_bytes:
            return Response(
                {'uploaded_file': ['Uploaded file is empty.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_name = uploaded_file.name
        batch = ProcessingBatch.objects.create(
            uploaded_file=ContentFile(file_bytes, name=file_name),
            status='processing',
        )

        try:
            if file_extension == '.pdf':
                document = ProcessedDocument.objects.create(
                    batch=batch,
                    filename=file_name,
                    original_pdf=ContentFile(file_bytes, name=file_name),
                    status='processing',
                )
                async_task('enhancer.services.process_document', document.id)

            elif file_extension == '.zip':
                with zipfile.ZipFile(io.BytesIO(file_bytes)) as zip_obj:
                    for file_info in zip_obj.infolist():
                        # Exclude directories, MacOS metadata, and
                        # non-PDF files to prevent processing errors.
                        if file_info.is_dir() or file_info.filename.endswith('.DS_Store') or not file_info.filename.lower().endswith('.pdf'):
                            continue

                        pdf_bytes = zip_obj.read(file_info.filename)
                        # Flatten any nested directory structure from the
                        # archive.
                        clean_filename = Path(file_info.filename).name

                        document = ProcessedDocument.objects.create(
                            batch=batch,
                            filename=clean_filename,
                            original_pdf=ContentFile(pdf_bytes, name=clean_filename),
                            status='processing',
                        )
                        async_task('enhancer.services.process_document', document.id)

                # Ensure the batch was populated with at least one viable
                # document.
                if not batch.documents.exists():
                    batch.status = 'failed'
                    batch.save(update_fields=['status'])
                    return Response(
                        {'uploaded_file': ['The ZIP archive contained no valid PDFs.']},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        except Exception as exc:
            batch.status = 'failed'
            batch.save(update_fields=['status'])
            # Mark any partially created documents as failed.
            batch.documents.filter(status='processing').update(status='failed')

            serializer = ProcessingBatchSerializer(batch)
            return Response(
                {
                    'detail': 'Failed to enqueue processing tasks.',
                    'error': str(exc),
                    'batch': serializer.data,
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        serializer = ProcessingBatchSerializer(batch)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BatchProgressView(APIView):
    """
    Provide a GET endpoint for tracking lightweight document completion
    progress within a batch.
    """

    def get(self, request, pk, *args, **kwargs):
        """
        Get progress information for a specific batch.

        URL parameter:
        - pk: UUID of the processing batch
        """
        batch = get_object_or_404(ProcessingBatch, id=pk)
        serializer = BatchProgressSerializer(batch)
        return Response(serializer.data, status=status.HTTP_200_OK)


class BatchResultDetailView(APIView):
    """
    Provide a GET endpoint exposing nested batch results and document
    previews.
    """

    def get(self, request, pk, *args, **kwargs):
        """
        Get detailed nested results.

        URL parameter:
        - pk: UUID of the processing batch
        """
        # Fetch documents and their page previews in advance.
        optimized_queryset = ProcessingBatch.objects.prefetch_related(
            'documents',
            'documents__page_previews'
        )

        batch = get_object_or_404(optimized_queryset, id=pk)
        serializer = ProcessingBatchSerializer(batch)
        return Response(serializer.data, status=status.HTTP_200_OK)


class BatchDetailView(RetrieveAPIView):
    """
    GET endpoint resolving the full processing batch and nested
    documents with previews.
    """

    # Prefetch related documents and previews to minimize database
    # query volume.
    queryset = ProcessingBatch.objects.prefetch_related(
        'documents',
        'documents__page_previews'
    )
    serializer_class = ProcessingBatchDetailSerializer
    lookup_field = 'id'
    lookup_url_kwarg = 'pk'


class DocumentPreviewPageView(APIView):
    """
    Render and serve a specific page of a PDF document as a PNG image
    on the fly.
    """

    def get(self, request, doc_id, version, page_num, *args, **kwargs):
        """
        Extract and stream a single PDF page image buffer based on the
        requested version.
        """
        document = get_object_or_404(ProcessedDocument, id=doc_id)

        if version == 'processed':
            pdf_field = document.enhanced_pdf
        else:
            pdf_field = document.original_pdf

        if not pdf_field:
            return HttpResponse(status=404)

        try:
            with pdf_field.open('rb') as f:
                file_bytes = f.read()
            doc = fitz.open("pdf", file_bytes)

            try:
                if page_num < 0 or page_num >= doc.page_count:
                    return HttpResponse(status=404)

                page = doc[page_num]
                matrix = fitz.Matrix(2, 2)
                pix = page.get_pixmap(matrix=matrix)
                image_bytes = pix.tobytes("png")
            finally:
                doc.close()
            
            return HttpResponse(image_bytes, content_type="image/png")
        except Exception:
            return HttpResponse(status=500)


class BatchDownloadView(APIView):
    """
    Generate and serve a downloaded payload of user-selected document
    versions.
    """

    def post(self, request, pk, *args, **kwargs):
        """
        Process requested document transformations and package them into
        a PDF or ZIP response.
        """
        batch = get_object_or_404(ProcessingBatch, id=pk)
        config = request.data  # dict of { doc_id: { 'selectedVersion': '...', 'rotation': 0 } }

        # SINGLE DOCUMENT DIRECT DOWNLOAD
        if len(config) == 1:
            # Stream a single document directly as a PDF attachment.
            doc_id, doc_config = list(config.items())[0]
            document = get_object_or_404(ProcessedDocument, id=doc_id, batch=batch)

            if doc_config.get('selectedVersion') == 'processed' and hasattr(document, 'enhanced_pdf') and document.enhanced_pdf:
                with document.enhanced_pdf.open('rb') as f:
                    file_bytes = f.read()
            else:
                with document.original_pdf.open('rb') as f:
                    file_bytes = f.read()

            rotation_to_apply = doc_config.get('rotation', 0)
            
            if rotation_to_apply == 0:
                processed_bytes = file_bytes
            else:
                doc = fitz.open("pdf", file_bytes)
                try:
                    for page in doc:
                        page.set_rotation((page.rotation + rotation_to_apply) % 360)
                    processed_bytes = doc.tobytes()
                finally:
                    doc.close()

            base_name = Path(document.filename).stem
            out_filename = f"{base_name}_out.pdf"

            response = HttpResponse(processed_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{out_filename}"'

            return response

        # MULTIPLE DOCUMENTS ZIP DOWNLOAD
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for doc_id, doc_config in config.items():
                document = get_object_or_404(ProcessedDocument, id=doc_id, batch=batch)

                # Retrieve correct version based on user selection.
                if doc_config.get('selectedVersion') == 'processed' and hasattr(document, 'enhanced_pdf') and document.enhanced_pdf:
                    with document.enhanced_pdf.open('rb') as f:
                        file_bytes = f.read()
                else:
                    with document.original_pdf.open('rb') as f:
                        file_bytes = f.read()

                # Apply layout transformations in memory to avoid disk
                # I/O overhead.
                rotation_to_apply = doc_config.get('rotation', 0)

                if rotation_to_apply == 0:
                    processed_bytes = file_bytes
                else:
                    doc = fitz.open("pdf", file_bytes)
                    try:
                        for page in doc:
                            page.set_rotation((page.rotation + rotation_to_apply) % 360)

                        processed_bytes = doc.tobytes()
                    finally:
                        doc.close()

                # Write to zip, ensuring the output ends with .pdf.
                base_name = Path(document.filename).stem
                out_filename = f"{base_name}_out.pdf"
                zip_file.writestr(out_filename, processed_bytes)

        buffer.seek(0)
        response = HttpResponse(buffer.read(), content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="export.zip"'
        return response
