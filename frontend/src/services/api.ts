import {useMutation, useQuery, UseMutationOptions, UseQueryOptions} from '@tanstack/react-query'

import {apiAxios} from './apiAxios'
import {ApiAxiosError} from './apiInterceptor'
import {BatchProgress, ProcessingBatch} from '../types/api'

const unwrap = <T>(promise: Promise<{data: T}>) => promise.then((response) => response.data)

export const batchQueryKeys = {
	all: ['batch'] as const,
	upload: () => [...batchQueryKeys.all, 'upload'] as const,
	progress: (batchId: string) => [...batchQueryKeys.all, batchId, 'progress'] as const,
	results: (batchId: string) => [...batchQueryKeys.all, batchId, 'results'] as const,
}

export const uploadPdfBatch = async (file: File) => {
	const formData = new FormData()
	formData.append('uploaded_file', file)

	return unwrap<ProcessingBatch>(
		apiAxios.post('/upload/', formData, {
			headers: {
				'Content-Type': 'multipart/form-data',
			},
		}),
	)
}

export const getBatchProgress = async (batchId: string) => {
	return unwrap<BatchProgress>(apiAxios.get(`/batch/${batchId}/progress/`))
}

export const getProcessingBatch = async (batchId: string) => {
	return unwrap<ProcessingBatch>(apiAxios.get(`/batch/${batchId}/`))
}

export const getBatchResults = async (batchId: string) => {
	return unwrap<ProcessingBatch>(apiAxios.get(`/batch/${batchId}/results/`))
}

export const useUploadBatchMutation = (
	options?: UseMutationOptions<ProcessingBatch, ApiAxiosError, File>,
) => {
	return useMutation({
		mutationKey: batchQueryKeys.upload(),
		mutationFn: uploadPdfBatch,
		...options,
	})
}

export const useBatchProgressQuery = (
	batchId: string | null | undefined,
	options?: Omit<UseQueryOptions<BatchProgress, ApiAxiosError>, 'queryKey' | 'queryFn'>,
) => {
	const {enabled = true, ...restOptions} = options ?? {}

	return useQuery({
		queryKey: batchId ? batchQueryKeys.progress(batchId) : [...batchQueryKeys.all, 'progress', 'idle'],
		queryFn: () => getBatchProgress(batchId as string),
		enabled: Boolean(batchId) && enabled,
		...restOptions,
	})
}

export const useBatchResultsQuery = (
	batchId: string | null | undefined,
	options?: Omit<UseQueryOptions<ProcessingBatch, ApiAxiosError>, 'queryKey' | 'queryFn'>,
) => {
	const {enabled = true, ...restOptions} = options ?? {}

	return useQuery({
		queryKey: batchId ? batchQueryKeys.results(batchId) : [...batchQueryKeys.all, 'results', 'idle'],
		queryFn: () => getBatchResults(batchId as string),
		enabled: Boolean(batchId) && enabled,
		...restOptions,
	})
}

export const useBatchQuery = (id: string) => {
	return useQuery({
		queryKey: ['batch', id],
		queryFn: () => getProcessingBatch(id),
		enabled: !!id,
	})
}

export const downloadBatch = async (batchId: string, config: Record<string, { selectedVersion: string; rotation: number }>) => {
	const response = await apiAxios.post(`/batch/${batchId}/download/`, config, {
		responseType: 'blob',
	})
	return response.data
}
