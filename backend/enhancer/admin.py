from django.contrib import admin
from .models import PagePreview, ProcessedDocument, ProcessingBatch


@admin.register(ProcessingBatch)
class ProcessingBatchAdmin(admin.ModelAdmin):
    """Admin interface for ProcessingBatch model."""

    list_display = (
        'id',
        'uploaded_file',
        'status',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('id',)
    readonly_fields = ('id', 'created_at')
    fieldsets = (
        ('Batch Information', {
            'fields': ('id', 'uploaded_file', 'status', 'created_at')
        }),
    )


@admin.register(ProcessedDocument)
class ProcessedDocumentAdmin(admin.ModelAdmin):
    """Admin interface for ProcessedDocument model."""

    list_display = (
        'id',
        'batch',
        'filename',
        'status',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('batch__id', 'filename')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Document Details', {
            'fields': ('batch', 'filename', 'status', 'created_at')
        }),
        ('PDF Files', {
            'fields': ('original_pdf', 'enhanced_pdf')
        }),
    )


@admin.register(PagePreview)
class PagePreviewAdmin(admin.ModelAdmin):
    """Admin interface for PagePreview model."""

    list_display = (
        'id',
        'document',
        'page_number',
        'created_at',
    )
    list_filter = ('created_at',)
    search_fields = ('document__filename',)
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Preview Details', {
            'fields': ('document', 'page_number', 'created_at')
        }),
        ('Preview Images', {
            'fields': ('original_image', 'enhanced_image')
        }),
    )
