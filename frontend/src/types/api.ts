export interface PagePreview {
  id: number
  page_number: number
  original_image: string
  enhanced_image: string
}

export interface ProcessedDocument {
  id: string
  filename: string
  original_pdf: string
  enhanced_pdf: string | null
  status: string
  page_previews: PagePreview[]
  preview_original: string[] | null
  preview_processed: string[] | null
}

export interface ProcessingBatch {
  id: string
  uploaded_file: string
  status: string
  created_at: string
  documents: ProcessedDocument[]
}

export interface BatchProgress {
  status: string
  completed_documents: number
  total_documents: number
}
