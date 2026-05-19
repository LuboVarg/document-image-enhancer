'use client';

import React, { useState, useEffect, use } from 'react';
import {
  Box,
  Stack,
  Typography,
  IconButton,
  Button,
  CircularProgress,
  Alert,
  Radio,
  FormControlLabel,
} from '@mui/material';
import {
  ChevronLeft,
  ChevronRight,
  RotateLeft,
  RotateRight,
} from '@mui/icons-material';
import HomeIcon from '@mui/icons-material/Home';
import { useRouter } from 'next/navigation';

import { useBatchQuery, downloadBatch } from '../../../src/services/api';

interface DocumentConfig {
  selectedVersion: 'original' | 'processed';
  rotation: number;
}

interface PageProps {
  params: Promise<{ id: string }>;
}

export default function ResultsPage({ params }: PageProps) {
  const { id } = use(params);
  const router = useRouter();

  const { data, isPending, isError } = useBatchQuery(id);

  // State Management
  const [currentIndex, setCurrentIndex] = useState<number>(0);
  const [config, setConfig] = useState<Record<string, DocumentConfig>>({});
  const [isDownloading, setIsDownloading] = useState<boolean>(false);
  const [imageScales, setImageScales] = useState<Record<string, number>>({});
  const [visitedIndices, setVisitedIndices] = useState<Set<number>>(new Set([0]));

  // Initialize config when data loads
  useEffect(() => {
    if (data?.documents && data.documents.length > 0) {
      setConfig((prev) => {
        const newConfig = { ...prev };
        let hasChanges = false;

        data.documents.forEach((doc: { id: string }) => {
          // Only initialize if this document hasn't been configured yet
          if (!newConfig[doc.id]) {
            newConfig[doc.id] = {
              selectedVersion: 'processed',
              rotation: 0,
            };
            hasChanges = true;
          }
        });

        // If nothing changed, return the exact same prev state to avoid re-renders
        return hasChanges ? newConfig : prev;
      });
    }
  }, [data]);

  // Keep track of which documents have been viewed so we can lazy-load them
  useEffect(() => {
    setVisitedIndices((prev) => {
      const newSet = new Set(prev);
      newSet.add(currentIndex);
      return newSet;
    });
  }, [currentIndex]);

  // Edge cases
  if (isPending) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="50vh">
        <CircularProgress />
      </Box>
    );
  }

  if (isError || !data?.documents) {
    return (
      <Box p={3}>
        <Alert severity="error">Chyba pri načítaní dát dávky s ID {id}.</Alert>
      </Box>
    );
  }

  // Derive current document info
  const currentDoc = data?.documents?.[currentIndex];
  const currentConfig = config[currentDoc?.id] || { selectedVersion: 'processed', rotation: 0 };

  // Handlers
  const handleNext = () => {
    if (currentIndex < (data?.documents?.length || 1) - 1) setCurrentIndex((prev) => prev + 1);
  };

  const handlePrev = () => {
    if (currentIndex > 0) setCurrentIndex((prev) => prev - 1);
  };

  const updateCurrentConfig = (updates: Partial<DocumentConfig>) => {
    if (!currentDoc) return;
    setConfig((prev) => ({
      ...prev,
      [currentDoc.id]: {
        ...prev[currentDoc.id],
        ...updates,
      },
    }));
  };

  const handleImageLoad = (e: React.SyntheticEvent<HTMLImageElement>, key: string) => {
    const { naturalWidth, naturalHeight } = e.currentTarget;
    if (naturalWidth && naturalHeight) {
      // Scale factor to fit a rotated rectangle within its original unrotated width/height
      const scale = Math.min(naturalWidth / naturalHeight, naturalHeight / naturalWidth);
      setImageScales((prev) => ({ ...prev, [key]: scale }));
    }
  };

  const handleRotateLeft = () => updateCurrentConfig({ rotation: currentConfig.rotation - 90 });
  const handleRotateRight = () => updateCurrentConfig({ rotation: currentConfig.rotation + 90 });
  const handleVersionChange = (version: 'original' | 'processed') => updateCurrentConfig({ selectedVersion: version });

  const handleDownload = async () => {
    try {
      setIsDownloading(true);
      const response = await downloadBatch(id, config);
      const url = window.URL.createObjectURL(new Blob([response]));
      const link = document.createElement('a');
      const isSingleFile = Object.keys(config).length === 1;
      let filename = 'processed_batch.zip';

      if (isSingleFile) {
        const docId = Object.keys(config)[0];
        const doc = data?.documents?.find((d: { id: string; filename?: string }) => d.id === docId);
        if (doc && doc.filename) {
          // Remove the extension and add _out.pdf
          const baseName = doc.filename.replace(/\.[^/.]+$/, "");
          filename = `${baseName}_out.pdf`;
        } else {
          filename = 'document_out.pdf';
        }
      }
      
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Download failed:', error);
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', width: '100%', bgcolor: 'common.white', m: 0, p: 0 }}>
      <Box sx={{ p: 4, maxWidth: '1200px', mx: 'auto' }}>
        {/* Header UI */}
        <Stack direction="row" justifyContent="space-between" alignItems="flex-start" mb={4} spacing={2}>
          <Stack spacing={{xs: 1.5, sm: 2}}>
          <Typography
            component="h1"
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontWeight: 800,
              fontStyle: 'italic',
              fontSize: {xs: 24, sm: 30, md: 36},
              lineHeight: 1.2,
              color: 'common.black',
              textTransform: 'uppercase',
            }}
          >
            Úprava Dokončená
          </Typography>
          <Typography
            component="p"
            sx={{
              fontFamily: 'Poppins, sans-serif',
              fontWeight: 400,
              fontSize: {xs: 12, sm: 16, md: 22},
              lineHeight: 1.3,
              color: 'common.black',
            }}
          >
            Vyber verziu dokumentu, ktorú chceš exportovať.
            <br />
            Ak je dokument zle orientovaný, môžeš ho otočiť.
          </Typography>
        </Stack>
        <Stack direction="row" spacing={3} alignItems="center">
          <Button
            onClick={handleDownload}
            disabled={isDownloading}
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
              {isDownloading && <CircularProgress size={20} color="inherit" />}
              {isDownloading ? 'SŤAHUJE SA...' : 'STIAHNUŤ'}
            </Typography>
          </Button>
          <Button
            onClick={() => router.push('/')}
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
                fontSize: {xs: 20, sm: 24, md: 28},
                display: 'flex',
                alignItems: 'center',
              }}
            >
              <HomeIcon color="inherit" fontSize="inherit" />
            </Typography>
          </Button>
        </Stack>
      </Stack>

      {/* Control Toolbar UI */}
      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        mb={3}
        sx={{ py: 2, px: 1, backgroundColor: '#fff', borderRadius: 1, boxShadow: 0 }}
      >
        {/* Left Paginator + Original toggle */}
        <Stack direction="row" alignItems="center" spacing={1} sx={{ flex: 1 }}>
          <IconButton onClick={handlePrev} disabled={currentIndex === 0} aria-label="predchádzajúci">
            <ChevronLeft />
          </IconButton>
          <Box sx={{ flex: 1, display: 'flex', justifyContent: 'center' }}>
            <FormControlLabel
              control={
                <Radio
                  checked={currentConfig.selectedVersion === 'original'}
                  onChange={() => handleVersionChange('original')}
                  color="default"
                />
              }
              label={<Typography fontWeight="bold">ORIGINÁL</Typography>}
            />
          </Box>
        </Stack>

        {/* Center Controls */}
        <Stack alignItems="center" sx={{ px: 2 }}>
          <Typography sx={{ fontWeight: 'bold', fontSize: { xs: 16, sm: 20 }, color: 'common.black' }}>
            {currentIndex + 1} / {data?.documents?.length || 1}
          </Typography>
          <Stack direction="row" spacing={1}>
            <IconButton onClick={handleRotateLeft} aria-label="otočiť vľavo">
              <RotateLeft />
            </IconButton>
            <IconButton onClick={handleRotateRight} aria-label="otočiť vpravo">
              <RotateRight />
            </IconButton>
          </Stack>
        </Stack>

        {/* Right Paginator + Processed toggle */}
        <Stack direction="row" alignItems="center" spacing={1} sx={{ flex: 1 }}>
          <Box sx={{ flex: 1, display: 'flex', justifyContent: 'center' }}>
            <FormControlLabel
              control={
                <Radio
                  checked={currentConfig.selectedVersion === 'processed'}
                  onChange={() => handleVersionChange('processed')}
                  color="default"
                />
              }
              label={<Typography fontWeight="bold">UPRAVENÉ</Typography>}
              labelPlacement="start"
            />
          </Box>
          <IconButton onClick={handleNext} disabled={currentIndex === (data?.documents?.length || 1) - 1} aria-label="ďalší">
            <ChevronRight />
          </IconButton>
        </Stack>
      </Stack>

      {/* Main Content Viewer */}
      <Box
        sx={{
          overflowY: 'auto',
          maxHeight: 'calc(100vh - 220px)',
          width: '100%',
          p: 2,
          bgcolor: '#f8f9fa',
        }}
      >
        {(data?.documents || []).map((doc: any, docIndex: number) => {
          const isVisible = docIndex === currentIndex;
          // Render if visited, OR if it's the very next document in the queue
          const shouldRender = visitedIndices.has(docIndex) || docIndex === currentIndex + 1;
          const docConfig = config[doc.id] || { selectedVersion: 'processed', rotation: 0 };
          const isSideways = docConfig.rotation % 180 !== 0;

          return (
            <Box key={doc.id} sx={{ display: isVisible ? 'block' : 'none', width: '100%' }}>
              <Stack direction="row" spacing={4} sx={{ minHeight: '600px' }}>
                {/* Left Column (Original) */}
                <Box sx={{ flex: 1, display: 'flex', justifyContent: 'center', alignItems: 'flex-start' }}>
                  <Box
                    sx={{
                      border: docConfig.selectedVersion === 'original' ? '3px solid #1976d2' : '3px solid transparent',
                      borderRadius: 1,
                      p: 1,
                      transition: 'border 0.3s ease-in-out',
                      bgcolor: 'white',
                      boxShadow: 2,
                    }}
                  >
                    {shouldRender && doc?.preview_original && doc.preview_original.length > 0 ? (
                      <Stack spacing={isSideways ? 0 : 4} alignItems="center" width="100%">
                        {(Array.isArray(doc.preview_original) ? doc.preview_original : [doc.preview_original]).map((url: string, index: number) => {
                          const scaleKey = `${doc.id}-${index}-orig`;
                          const scaleFactor = isSideways ? (imageScales[scaleKey] || 1) : 1;
                          return (
                            <img
                              key={scaleKey}
                              src={url}
                              alt={`Originál strana ${index + 1}`}
                              onLoad={(e) => handleImageLoad(e, scaleKey)}
                              style={{
                                transform: `rotate(${docConfig.rotation}deg) scale(${scaleFactor})`,
                                transition: 'transform 0.3s ease-in-out',
                                maxWidth: '100%',
                                height: 'auto',
                                display: 'block',
                              }}
                            />
                          );
                        })}
                      </Stack>
                    ) : (
                      <Typography color="text.secondary">
                        {!shouldRender ? 'Načítava sa...' : 'Náhľad nie je k dispozícii'}
                      </Typography>
                    )}
                  </Box>
                </Box>

                {/* Right Column (Processed) */}
                <Box sx={{ flex: 1, display: 'flex', justifyContent: 'center', alignItems: 'flex-start' }}>
                  <Box
                    sx={{
                      border: docConfig.selectedVersion === 'processed' ? '3px solid #1976d2' : '3px solid transparent',
                      borderRadius: 1,
                      p: 1,
                      transition: 'border 0.3s ease-in-out',
                      bgcolor: 'white',
                      boxShadow: 2,
                    }}
                  >
                    {shouldRender && doc?.preview_processed && doc.preview_processed.length > 0 ? (
                      <Stack spacing={isSideways ? 0 : 4} alignItems="center" width="100%">
                        {(Array.isArray(doc.preview_processed) ? doc.preview_processed : [doc.preview_processed]).map((url: string, index: number) => {
                          const scaleKey = `${doc.id}-${index}-proc`;
                          const scaleFactor = isSideways ? (imageScales[scaleKey] || 1) : 1;
                          return (
                            <img
                              key={scaleKey}
                              src={url}
                              alt={`Upravené strana ${index + 1}`}
                              onLoad={(e) => handleImageLoad(e, scaleKey)}
                              style={{
                                transform: `rotate(${docConfig.rotation}deg) scale(${scaleFactor})`,
                                transition: 'transform 0.3s ease-in-out',
                                maxWidth: '100%',
                                height: 'auto',
                                display: 'block',
                              }}
                            />
                          );
                        })}
                      </Stack>
                    ) : (
                      <Typography color="text.secondary">
                        {!shouldRender ? 'Načítava sa...' : 'Náhľad nie je k dispozícii'}
                      </Typography>
                    )}
                  </Box>
                </Box>
              </Stack>
            </Box>
          );
        })}
      </Box>
    </Box>
  </Box>
  );
}