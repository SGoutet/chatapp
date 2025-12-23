
import { useState, useEffect } from 'react';
import { Box, IconButton, LinearProgress, Button, CircularProgress, Typography } from '@mui/material';
import { PlayArrow, Pause, Download } from '@mui/icons-material';
import axios from 'axios';

interface VoiceMessageProps {
  audioUrl: string;
  sessionToken: string;
  messageId?: number;
  existingTranscription?: string | null;
  isVoiceMessage?: boolean;
}

export const VoiceMessage = ({ 
  audioUrl, 
  sessionToken, 
  messageId,
  existingTranscription,
  isVoiceMessage = true
}: VoiceMessageProps) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [audio] = useState(new Audio());
  const [transcribing, setTranscribing] = useState(false);
  const [transcription, setTranscription] = useState<string | null>(existingTranscription || null);
  const [blobUrl, setBlobUrl] = useState<string | null>(null);

  // Clean up blob URL on unmount
  useEffect(() => {
    return () => {
      if (blobUrl) {
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [blobUrl]);

  // Set up audio event listeners
  audio.onplay = () => setIsPlaying(true);
  audio.onpause = () => setIsPlaying(false);
  audio.onended = () => {
    setIsPlaying(false);
    setProgress(0);
  };
  audio.ontimeupdate = () => {
    setProgress((audio.currentTime / audio.duration) * 100);
  };

  const togglePlay = () => {
    if (isPlaying) {
      audio.pause();
    } else {
      // If we already have a blob URL, use it
      if (blobUrl) {
        audio.src = blobUrl;
        audio.play();
        return;
      }

      // Otherwise fetch the audio with authentication
      const headers = new Headers();
      headers.append('session_token', sessionToken);
      
      fetch(`http://localhost:8000${audioUrl}`, { headers })
        .then(response => response.blob())
        .then(blob => {
          // Clean up old blob URL if it exists
          if (blobUrl) {
            URL.revokeObjectURL(blobUrl);
          }
          const url = URL.createObjectURL(blob);
          setBlobUrl(url);
          audio.src = url;
          audio.play();
        })
        .catch(error => console.error('Error playing audio:', error));
    }
  };

  const handleDownload = async () => {
    try {
      const response = await fetch(`http://localhost:8000${audioUrl}`, {
        headers: {
          'session_token': sessionToken
        }
      });
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = audioUrl.split('/').pop() || 'voice-message.webm';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Error downloading audio:', error);
    }
  };

  const handleTranscribe = async () => {
    setTranscribing(true);
    try {
      let response;
      
      if (messageId && transcription) {
        // Request retranscription if we have a message ID and existing transcription
        response = await axios.post(
          `/api/messages/${messageId}/retranscribe`,
          {},
          { headers: { session_token: sessionToken } }
        );
      } else {
        // Original transcription method for backward compatibility
        const filename = audioUrl.split('/').pop();
        response = await axios.post(
          '/api/messages/transcribe',
          { filename },
          { headers: { session_token: sessionToken } }
        );
      }
      
      setTranscription(response.data.text);
    } catch (error: any) {
      setTranscription('Transcription failed.');
      console.error('Transcription error:', error);
    } finally {
      setTranscribing(false);
    }
  };

  return (
    <Box sx={{ mt: 1 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <IconButton onClick={togglePlay} size="small">
          {isPlaying ? <Pause /> : <PlayArrow />}
        </IconButton>
        <Box sx={{ flexGrow: 1, mx: 1 }}>
          <LinearProgress
            variant="determinate"
            value={progress}
            sx={{
              height: 4,
              borderRadius: 2,
              bgcolor: 'rgba(0,0,0,0.1)',
              '& .MuiLinearProgress-bar': {
                borderRadius: 2,
              }
            }}
          />
        </Box>
        <IconButton onClick={handleDownload} size="small">
          <Download />
        </IconButton>
        <Button
          size="small"
          variant="outlined"
          onClick={handleTranscribe}
          disabled={transcribing}
          sx={{ minWidth: 120 }}
        >
          {transcribing ? (
            <CircularProgress size={16} />
          ) : transcription ? (
            'Re-transcribe'
          ) : (
            'Transcribe'
          )}
        </Button>
      </Box>
      {transcription && (
        <Box sx={{ mt: 1, p: 1, backgroundColor: 'rgba(0, 0, 0, 0.04)', borderRadius: 1 }}>
          <Typography variant="caption" color="primary" sx={{ fontWeight: 'bold' }}>
            Transcription:
          </Typography>
          <Typography variant="body2" sx={{ mt: 0.5, whiteSpace: 'pre-line' }} color="text.secondary">
            {transcription}
          </Typography>
        </Box>
      )}
    </Box>
  );
};