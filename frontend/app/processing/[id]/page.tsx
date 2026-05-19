'use client'

import {Box, LinearProgress, Stack, Typography, CircularProgress, Alert} from '@mui/material'
import {useRouter} from 'next/navigation'
import {FC, use, useEffect} from 'react'

import {useBatchProgressQuery} from '../../../src/services/api'

interface ProcessingPageProps {
  params: Promise<{id: string}>
}

const ProcessingPage: FC<ProcessingPageProps> = ({params}) => {
  // Extract id resolving the params Promise as required by Next.js 15+ App Router
  const {id} = use(params)
  const router = useRouter()

  const {data, isLoading, isError, error} = useBatchProgressQuery(id, {
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (
        status === 'Completed' ||
        status === 'Failed' ||
        status === 'completed' ||
        status === 'failed'
      ) {
        return false
      }
      return 3000
    },
  })

  useEffect(() => {
    let timeoutId: NodeJS.Timeout

    if (data?.status === 'Completed' || data?.status === 'completed') {
      timeoutId = setTimeout(() => {
        router.push(`/results/${id}`)
      }, 1000)
    }

    return () => {
      if (timeoutId) {
        clearTimeout(timeoutId)
      }
    }
  }, [data?.status, id, router])

  if (isLoading) {
    return (
      <Box
        sx={{
          minHeight: '100dvh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          bgcolor: 'common.white',
        }}
      >
        <CircularProgress color="inherit" />
      </Box>
    )
  }

  if (isError) {
    const isNotFound = error?.response?.status === 404
    return (
      <Box
        sx={{
          minHeight: '100dvh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          bgcolor: 'common.white',
          px: 2,
        }}
      >
        <Stack spacing={2} alignItems="center">
          <Alert severity={isNotFound ? 'warning' : 'error'} sx={{maxWidth: 500, width: '100%'}}>
            {isNotFound ? 'Dávka sa nenašla' : 'Vyskytla sa chyba pri načítaní.'}
          </Alert>
        </Stack>
      </Box>
    )
  }

  const total = data?.total_documents || 0
  const completed = data?.completed_documents || 0
  const progressPercent = total === 0 ? 0 : (completed / total) * 100

  return (
    <Box
      sx={{
        minHeight: '100dvh',
        width: '100%',
        bgcolor: 'common.white',
        display: 'flex',
        justifyContent: 'center',
        px: {xs: 2, sm: 3, md: 4},
        py: {xs: 4, sm: 5},
      }}
    >
      <Stack
        spacing={{xs: 3, sm: 4, md: 5}}
        sx={{
          width: '100%',
          maxWidth: 800,
          alignItems: 'center',
          pt: {xs: '12vh', sm: '16vh', md: '20vh'},
        }}
      >
        <Stack spacing={{xs: 1.5, sm: 2}} sx={{width: '100%', alignItems: 'center'}}>
          <Typography
            component="h1"
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontWeight: 800,
              fontStyle: 'italic',
              fontSize: {xs: 24, sm: 30, md: 36},
              lineHeight: 1.2,
              textAlign: 'center',
              color: 'common.black',
              textTransform: 'uppercase',
            }}
          >
            PREBIEHA ÚPRAVA
          </Typography>

          <Box sx={{width: '100%', mt: {xs: 4, sm: 6}, mb: {xs: 3, sm: 5}}}>
            <LinearProgress
              variant="determinate"
              value={progressPercent}
              sx={{
                height: 20,
                borderRadius: 10,
                bgcolor: '#EEE',
                border: '2px solid black',
                '& .MuiLinearProgress-bar': {
                  bgcolor: 'common.black',
                  transition: 'transform 0.4s ease-in-out',
                },
              }}
            />
          </Box>

          <Typography
            component="p"
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontWeight: 400,
              fontSize: {xs: 16, sm: 20, md: 26},
              lineHeight: 1.3,
              textAlign: 'center',
              color: 'common.black',
            }}
          >
            Spracované: {completed} / {total}
          </Typography>

          <Typography
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontWeight: 600,
              fontSize: {xs: 12, sm: 14},
              color: '#666',
              textAlign: 'center',
              pt: 1,
            }}
          >
            Nezatváraj toto okno.
          </Typography>
        </Stack>

        <Typography
          sx={{
            fontFamily: 'monospace',
            fontSize: 12,
            color: '#BBB',
            mt: 'auto',
            pt: 10,
          }}
        >
          Batch ID: {id}
        </Typography>
      </Stack>
    </Box>
  )
}

export default ProcessingPage
