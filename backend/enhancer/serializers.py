"""
Provide REST framework serializers for the document enhancement API.

This module defines serializers to transform complex database models into
JSON representations, facilitating API endpoints for file uploads,
processing status, and document visualization.

Core Components:
- Batch Serialization: Represents the top-level upload batch and its
    processing status.
- Document Serialization: Maps individual PDFs within a batch,
    providing paths to original and enhanced files.
- Dynamic Previews: Generates API routes and URLs for pre-rendered and
    dynamic per-page visual comparisons.
"""
import fitz
import logging
from django.urls import reverse
from rest_framework import serializers

from .models import PagePreview, ProcessedDocument, ProcessingBatch

logger = logging.getLogger(__name__)


class PagePreviewSerializer(serializers.ModelSerializer):
    """
    Serialize per-page original and enhanced preview images for visual
    comparison.
    """

    class Meta:
        model = PagePreview
        fields = [
            'id',
            'page_number',
            'original_image',
            'enhanced_image',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class ProcessedDocumentSerializer(serializers.ModelSerializer):
    """
    Serialize processed PDF documents with optimized, pre-rendered page
    previews included.
    """

    # Defines custom fields to match the expected frontend data
    # structure.
    preview_original = serializers.SerializerMethodField()
    preview_processed = serializers.SerializerMethodField()

    class Meta:
        model = ProcessedDocument
        fields = [
            'id',
            'filename',
            'original_pdf',
            'enhanced_pdf',
            'status',
            'created_at',
            'preview_original',
            'preview_processed',
        ]
        read_only_fields = ['id', 'created_at']

    def get_preview_original(self, obj):
        """
        Construct absolute URLs for all pre-rendered original page
        preview images.
        """
        request = self.context.get('request')
        urls = []
        # Explicitly order by page_number to ensure correct display
        # sequence on the frontend.
        for preview in obj.page_previews.order_by('page_number'):
            if preview.original_image:
                url = preview.original_image.url
                urls.append(request.build_absolute_uri(url) if request else url)
        return urls

    def get_preview_processed(self, obj):
        """
        Construct absolute URLs for all pre-rendered enhanced page
        preview images.
        """
        request = self.context.get('request')
        urls = []
        for preview in obj.page_previews.order_by('page_number'):
            if preview.enhanced_image:
                url = preview.enhanced_image.url
                urls.append(request.build_absolute_uri(url) if request else url)
        return urls


class ProcessingBatchSerializer(serializers.ModelSerializer):
    """
    Serialize processing batches with nested processed documents.
    """

    documents = ProcessedDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = ProcessingBatch
        fields = [
            'id',
            'uploaded_file',
            'status',
            'created_at',
            'documents',
        ]
        read_only_fields = ['id', 'created_at']


class ProcessingBatchDetailDocumentSerializer(serializers.ModelSerializer):
    """
    Serialize detailed document information, generating dynamic preview
    API routes for each PDF page.
    """

    preview_original = serializers.SerializerMethodField()
    preview_processed = serializers.SerializerMethodField()

    class Meta:
        model = ProcessedDocument
        fields = [
            'id',
            'status',
            'filename',
            'original_pdf',
            'enhanced_pdf',
            'preview_original',
            'preview_processed',
        ]

    def get_preview_original(self, obj):
        """
        Generate relative API routes dynamically for each page of the
        original source PDF.
        """
        if not obj.original_pdf:
            logger.warning(f"No original_pdf found for document {obj.id}")
            return []

        try:
            with obj.original_pdf.open('rb') as f:
                with fitz.open(stream=f.read(), filetype="pdf") as doc:
                    page_count = doc.page_count

            request = self.context.get('request')
            if not request:
                return []

            urls = []
            for i in range(page_count):
                path = reverse('enhancer:document_preview_page', args=[obj.id, 'original', i])
                urls.append(request.build_absolute_uri(path))
            return urls
        except Exception as e:
            logger.error(f"Error generating preview URLs for doc {obj.id}: {e}")
            return []

    def get_preview_processed(self, obj):
        """
        Generate relative API routes dynamically for each page of the
        enhanced target PDF.
        """
        if not getattr(obj, 'enhanced_pdf', None):
            logger.warning(f"No enhanced_pdf found for document {obj.id}")
            return []

        try:
            with obj.enhanced_pdf.open('rb') as f:
                with fitz.open(stream=f.read(), filetype="pdf") as doc:
                    page_count = doc.page_count

            request = self.context.get('request')
            if not request:
                return []

            urls = []
            for i in range(page_count):
                path = reverse('enhancer:document_preview_page', args=[obj.id, 'processed', i])
                urls.append(request.build_absolute_uri(path))
            return urls
        except Exception as e:
            logger.error(f"Error generating preview URLs for doc {obj.id}: {e}")
            return []


class ProcessingBatchDetailSerializer(serializers.ModelSerializer):
    """
    Provide a deep nested representation of a batch containing direct
    document preview and download routes.
    """

    documents = ProcessingBatchDetailDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = ProcessingBatch
        fields = [
            'id',
            'uploaded_file',
            'status',
            'created_at',
            'documents',
        ]
        read_only_fields = ['id', 'created_at']


class BatchProgressSerializer(serializers.ModelSerializer):
    """
    Serialize abbreviated batch status tracking completion progress
    across nested documents.
    """

    completed_documents = serializers.SerializerMethodField()
    total_documents = serializers.SerializerMethodField()

    class Meta:
        model = ProcessingBatch
        fields = ['id', 'status', 'completed_documents', 'total_documents']

    def get_completed_documents(self, obj):
        """
        Calculate the total number of successfully completed documents in
        the batch.
        """
        return obj.documents.filter(status='completed').count()

    def get_total_documents(self, obj):
        """
        Retrieve the absolute number of documents assigned to the batch.
        """
        return obj.documents.count()
