'use client'

import {
  Box,
  Button,
  Card,
  Stack,
  Typography,
  CircularProgress,
  Alert,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions
} from '@mui/material'
import {FC, useCallback, useState} from 'react'
import {useDropzone} from 'react-dropzone'
import {useRouter} from 'next/navigation'
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined'

import {useUploadBatchMutation} from '../../services/api'

const formatSize = (bytes: number): string => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

const UploadZone: FC = () => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [infoOpen, setInfoOpen] = useState<boolean>(false)
  const router = useRouter()

  const uploadMutation = useUploadBatchMutation({
    onSuccess: (batch) => {
      router.push(`/processing/${batch.id}`)
    },
  })

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setSelectedFile(acceptedFiles[0])
    }
  }, [])

  const MAX_FILE_SIZE = 100 * 1024 * 1024; // 100MB in bytes

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected: (fileRejections) => {
      // Handle specific errors gracefully
      const error = fileRejections[0]?.errors[0]
      if (error?.code === 'file-too-large') {
        alert('Súbor je príliš veľký. Maximálna povolená veľkosť je 100MB.')
      } else if (error?.code === 'file-invalid-type') {
        alert('Nepodporovaný formát. Nahrajte prosím PDF alebo ZIP.')
      } else {
        alert('Nastala chyba pri nahrávaní súboru.')
      }
    },
    multiple: false,
    maxSize: MAX_FILE_SIZE, // Enforce the size limit
    disabled: uploadMutation.isPending,
    accept: {
      'application/pdf': ['.pdf'],
      'application/zip': ['.zip'],
      'application/x-zip-compressed': ['.zip'],
    },
  });

  const handleStartClick = (): void => {
    if (selectedFile) {
      uploadMutation.mutate(selectedFile);
    }
  };

  const handleClearClick = (e: React.MouseEvent): void => {
    e.stopPropagation()
    setSelectedFile(null)
    uploadMutation.reset()
  }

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
      <IconButton
        onClick={() => setInfoOpen(true)}
        sx={{
          position: 'absolute',
          top: { xs: 16, sm: 24, md: 32 },
          right: { xs: 16, sm: 24, md: 32 },
          color: 'common.black',
        }}
        aria-label="informácie o aplikácii"
      >
        <InfoOutlinedIcon fontSize="large" />
      </IconButton>

      <Dialog open={infoOpen} onClose={() => setInfoOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle
          sx={{
            fontFamily: 'Poppins, sans-serif',
            fontWeight: 800,
            fontStyle: 'italic',
            textTransform: 'uppercase',
            fontSize: {xs: 18, sm: 22, md: 26},
          }}
        >
          O aplikácii
        </DialogTitle>
        <DialogContent>
          <Typography
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontSize: {xs: 14, sm: 16, md: 18},
            }}
          >
            Táto webová aplikácia vznikla ako bakalárska práca na Fakulte informatiky Masarykovej
            univerzity v spolupráci s občianskym združením STROM.
            <br />
            <br />
            Jej cieľom je automaticky opraviť nedostatky vo fotografiách ručne písaných riešení
            matematických úloh. Systém vylepšuje čitateľnosť dokumentov, čím organizátorom
            uľahčuje a zrýchľuje proces ich opravovania a hodnotenia.
          </Typography>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button 
            onClick={() => setInfoOpen(false)}
            variant="text"
            sx={{
                border: 0,
                borderRadius: 0,
                px: '10px',
                pb: '4px',
                minWidth: 'unset',
                color: 'common.black',
                bgcolor: 'common.white',
                alignItems: 'end',
                '&:disabled': {
                  color: '#CCC',
                  bgcolor: 'transparent',
                },
                '&:not(:disabled):hover': {
                  bgcolor: 'common.black',
                  color: 'common.white',
                },
              }}
          >
            <Typography
                variant="button3"
                sx={{
                  borderBottom: '5px solid',
                  borderBottomColor: 'currentColor',
                  textTransform: 'uppercase',
                  fontSize: {xs: 14, sm: 18, md: 22},
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1,
                }}
              >
                ZAVRIEŤ
              </Typography>
          </Button>
        </DialogActions>
      </Dialog>
      <Stack
        spacing={{xs: 3, sm: 4, md: 5}}
        sx={{
          width: '100%',
          maxWidth: 1100,
          alignItems: 'center',
          pt: {xs: '12vh', sm: '16vh', md: '20vh'},
        }}
      >
        <Stack spacing={{xs: 1.5, sm: 2}} sx={{maxWidth: 1060, alignItems: 'center'}}>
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
            ÚPRAVA FOTIEK RIEŠENÍ ÚLOH
          </Typography>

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
            Nahraj riešenia → Počkaj na spracovanie → Vyber najlepšiu verziu a stiahni
          </Typography>
        </Stack>

        <Stack spacing={{xs: 2, sm: 3}} sx={{width: '100%', alignItems: 'center'}}>
          <Card
            {...getRootProps()}
            sx={{
              width: '100%',
              maxWidth: 880,
              minHeight: {xs: 110, sm: 128},
              px: {xs: 2, sm: 3},
              py: {xs: 2.5, sm: 3},
              borderRadius: 0,
              boxShadow: 'none',
              border: isDragActive ? '3px dashed' : '2px solid',
              borderColor: isDragActive ? 'primary.main' : 'common.black',
              bgcolor: isDragActive ? '#DDD' : '#EEE',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              textAlign: 'center',
              '&:hover': {
                bgcolor: '#DDD',
              },
            }}
          >
            <input {...getInputProps()} />
            {selectedFile ? (
              <Stack alignItems="center" spacing={1}>
                <Typography
                  sx={{
                    fontFamily: 'Poppins, sans-serif',
                    fontWeight: 800,
                    fontStyle: 'italic',
                    color: 'common.black',
                    fontSize: {xs: 18, sm: 22, md: 26},
                    lineHeight: 1.2,
                    wordBreak: 'break-all',
                  }}
                >
                  {selectedFile.name}
                </Typography>
                <Typography
                  sx={{
                    fontFamily: 'Poppins, sans-serif',
                    fontWeight: 600,
                    color: '#666',
                    fontSize: {xs: 14, sm: 16, md: 18},
                  }}
                >
                  {formatSize(selectedFile.size)}
                </Typography>
              </Stack>
            ) : (
            <Typography
              sx={{
                fontFamily: 'Poppins, sans-serif',
                fontWeight: 800,
                fontStyle: 'italic',
                textTransform: 'uppercase',
                color: isDragActive ? '#888' : '#BBB',
                letterSpacing: '0.02em',
                fontSize: {xs: 14, sm: 18, md: 22},
                lineHeight: 1.2,
              }}
            >
              {isDragActive
                ? 'PUSTI SÚBOR PRE PRIDANIE'
                : 'VLOŽ RIEŠENIA VO FORMÁTE PDF ALEBO ZIP PDF SÚBOROV'}
            </Typography>
            )}
          </Card>

          {uploadMutation.isError && (
            <Alert severity="error" sx={{width: '100%', maxWidth: 880}}>
              {uploadMutation.error?.message || 'Nahrávanie zlyhalo. Skúste to znova.'}
            </Alert>
          )}

          <Stack direction="row" spacing={3} alignItems="center">
            {selectedFile && (
              <Button
                onClick={handleClearClick}
                disabled={uploadMutation.isPending}
                variant="text"
                sx={{
                  border: 0,
                  borderRadius: 0,
                  px: '10px',
                  pb: '4px',
                  minWidth: 'unset',
                  color: 'error.main',
                  bgcolor: 'common.white',
                  alignItems: 'end',
                  '&:disabled': {
                    color: '#CCC',
                    bgcolor: 'transparent',
                  },
                  '&:not(:disabled):hover': {
                    bgcolor: 'error.main',
                    color: 'common.white',
                  },
                }}
              >
                <Typography
                  variant="button3"
                  sx={{
                    borderBottom: '5px solid',
                    borderBottomColor: 'currentColor',
                    textTransform: 'uppercase',
                    fontSize: {xs: 14, sm: 18, md: 22},
                  }}
                >
                  ZRUŠIŤ
                </Typography>
              </Button>
            )}

            <Button
              onClick={handleStartClick}
              disabled={!selectedFile || uploadMutation.isPending}
              variant="text"
              sx={{
                border: 0,
                borderRadius: 0,
                px: '10px',
                pb: '4px',
                minWidth: 'unset',
                color: 'common.black',
                bgcolor: 'common.white',
                alignItems: 'end',
                '&:disabled': {
                  color: '#CCC',
                  bgcolor: 'transparent',
                },
                '&:not(:disabled):hover': {
                  bgcolor: 'common.black',
                  color: 'common.white',
                },
              }}
            >
              <Typography
                variant="button3"
                sx={{
                  borderBottom: '5px solid',
                  borderBottomColor: 'currentColor',
                  textTransform: 'uppercase',
                  fontSize: {xs: 14, sm: 18, md: 22},
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1,
                }}
              >
                {uploadMutation.isPending && <CircularProgress size={20} color="inherit" />}
                {uploadMutation.isPending ? 'NAHRÁVA SA...' : 'SPUSTIŤ'}
              </Typography>
            </Button>
          </Stack>
        </Stack>
      </Stack>
    </Box>
  )
}

export default UploadZone