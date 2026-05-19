import shutil
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import PagePreview, ProcessedDocument, ProcessingBatch


class EnhancerApiTests(APITestCase):
    """Small API test suite for upload, progress, and result endpoints."""

    def setUp(self):
        self.temp_media_root = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media_root)
        self.media_override.enable()

    def tearDown(self):
        self.media_override.disable()
        shutil.rmtree(self.temp_media_root, ignore_errors=True)

    def _pdf_file(self, name='sample.pdf'):
        return SimpleUploadedFile(
            name,
            b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n',
            content_type='application/pdf',
        )

    def _png_file(self, name='preview.png'):
        return SimpleUploadedFile(
            name,
            (
                b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
                b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
                b'\x00\x00\x00\nIDATx\x9cc`\x00\x00\x00\x02\x00\x01'
                b'\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82'
            ),
            content_type='image/png',
        )

    def test_upload_endpoint_creates_processing_batch(self):
        url = reverse('enhancer:upload')

        with patch('enhancer.views.async_task') as mocked_async_task:
            response = self.client.post(
                url,
                data={'uploaded_file': self._pdf_file('upload.pdf')},
                format='multipart',
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn(response.data['status'], ['processing', 'completed'])
        self.assertIn('uploaded_file', response.data)
        self.assertEqual(ProcessingBatch.objects.count(), 1)
        self.assertEqual(ProcessedDocument.objects.count(), 1)
        document = ProcessedDocument.objects.get()
        mocked_async_task.assert_called_once_with(
            'enhancer.services.process_document',
            document.id,
        )

    def test_batch_progress_returns_completed_vs_total_documents(self):
        batch = ProcessingBatch.objects.create(
            uploaded_file=self._pdf_file('batch.pdf'),
            status='processing',
        )
        ProcessedDocument.objects.create(
            batch=batch,
            filename='doc-1.pdf',
            original_pdf=self._pdf_file('doc-1.pdf'),
            status='completed',
        )
        ProcessedDocument.objects.create(
            batch=batch,
            filename='doc-2.pdf',
            original_pdf=self._pdf_file('doc-2.pdf'),
            status='processing',
        )

        url = reverse('enhancer:batch-progress', kwargs={'pk': batch.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'processing')
        self.assertEqual(response.data['completed_documents'], 1)
        self.assertEqual(response.data['total_documents'], 2)

    def test_batch_results_returns_preview_url_lists(self):
        batch = ProcessingBatch.objects.create(
            uploaded_file=self._pdf_file('results-batch.pdf'),
            status='completed',
        )
        document = ProcessedDocument.objects.create(
            batch=batch,
            filename='thesis-doc.pdf',
            original_pdf=self._pdf_file('original-doc.pdf'),
            enhanced_pdf=self._pdf_file('enhanced-doc.pdf'),
            status='completed',
        )
        PagePreview.objects.create(
            document=document,
            page_number=1,
            original_image=self._png_file('orig-1.png'),
            enhanced_image=self._png_file('enh-1.png'),
        )
        PagePreview.objects.create(
            document=document,
            page_number=2,
            original_image=self._png_file('orig-2.png'),
            enhanced_image=self._png_file('enh-2.png'),
        )

        url = reverse('enhancer:batch-results', kwargs={'pk': batch.id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(str(response.data['id']), str(batch.id))
        self.assertEqual(len(response.data['documents']), 1)
        
        doc_data = response.data['documents'][0]
        self.assertEqual(doc_data['filename'], 'thesis-doc.pdf')
        
        self.assertIn('preview_original', doc_data)
        self.assertIn('preview_processed', doc_data)
        self.assertEqual(len(doc_data['preview_original']), 2)
        self.assertEqual(len(doc_data['preview_processed']), 2)