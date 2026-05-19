"""
URL configuration for the enhancer app.

Provides endpoints for:
- Uploading PDF/ZIP files
- Checking processing progress
- Retrieving enhanced images and logs
"""
from django.urls import path
from . import views

app_name = 'enhancer'

urlpatterns = [
    # Input Site: Upload endpoint
    path(
        'upload/',
        views.UploadBatchView.as_view(),
        name='upload'
    ),

    # Detail Site: Detail endpoint for full nested batch object
    path(
        'batch/<uuid:pk>/',
        views.BatchDetailView.as_view(),
        name='batch-detail'
    ),

    # Output Site: Download ZIP
    path(
        'batch/<uuid:pk>/download/',
        views.BatchDownloadView.as_view(),
        name='batch-download'
    ),

    # Processing Site: Progress tracking endpoint
    path(
        'batch/<uuid:pk>/progress/',
        views.BatchProgressView.as_view(),
        name='batch-progress'
    ),

    # Output Site: Results endpoint
    path(
        'batch/<uuid:pk>/results/',
        views.BatchResultDetailView.as_view(),
        name='batch-results'
    ),

    # Preview Site: On-the-fly PDF page rendering
path(
    'document/<int:doc_id>/preview/<str:version>/<int:page_num>/',
    views.DocumentPreviewPageView.as_view(),
    name='document_preview_page'
    ),
]
