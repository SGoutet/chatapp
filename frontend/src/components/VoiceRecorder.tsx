import { useState, useRef, useEffect } from 'react';
import { IconButton, Tooltip } from '@mui/material';
import { Mic, Stop } from '@mui/icons-material';
import axios from 'axios';
import { AudioRecorder } from '../utils/audioRecorder';

interface VoiceRecorderProps {
  disabled: boolean;
  sessionToken: string;
  recipientId: number;
  onRecordingComplete: () => void;
  onRecordingStart?: (tempMessage: any) => void;
  username?: string;
  recipientUsername?: string;
}

export const VoiceRecorder = ({ disabled, sessionToken, recipientId, onRecordingComplete, onRecordingStart, username, recipientUsername }: VoiceRecorderProps) => {
  const [isRecording, setIsRecording] = useState(false);
  const [isAvailable, setIsAvailable] = useState(false);
  const audioRecorder = useRef<AudioRecorder | null>(null);
  const autoStopTimeout = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    // Check if the AudioRecorder is supported
    setIsAvailable(AudioRecorder.isSupported());
    
    // Initialize the AudioRecorder
    audioRecorder.current = new AudioRecorder();
    
    return () => {
      // Cleanup on unmount
      if (autoStopTimeout.current) {
        clearTimeout(autoStopTimeout.current);
      }
    };
  }, []);

  const resetRecording = () => {
    setIsRecording(false);
    if (autoStopTimeout.current) {
      clearTimeout(autoStopTimeout.current);
      autoStopTimeout.current = null;
    }
  };

  const handleRecordingComplete = async (audioBlob: Blob) => {
    const formData = new FormData();
    formData.append('file', audioBlob);

    // Create optimistic voice message
    const tempId = `temp-voice-${Date.now()}-${recipientId}`;
    const tempMessage = {
      id: -Math.random(),
      tempId: tempId,
      sender_id: 0, // Will be set by parent
      recipient_id: recipientId,
      content: '🎤 Voice message (uploading...)',
      status: 'unread' as const,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      sender_username: username || '',
      recipient_username: recipientUsername || '',
      pending: true,
      is_voice_message: true,
      audio_file_path: null,
      transcription: null
    };

    // Add optimistic message immediately
    if (onRecordingStart) {
      onRecordingStart(tempMessage);
    }

    try {
      const response = await axios.post('/api/messages/recording', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
          'session_token': sessionToken,
          'recipient-id': recipientId.toString()
        }
      });
      
      console.log('Voice message uploaded successfully:', response.data);
      
      // Don't call onRecordingComplete here - let WebSocket handle the real message
      // onRecordingComplete will be called for conversation list refresh only
      setTimeout(() => onRecordingComplete(), 500); // Small delay to let WebSocket message arrive first
    } catch (error) {
      console.error('Error uploading recording:', error);
      
      // TODO: On error, remove the optimistic message
      // This would need to be implemented with an onRecordingError callback
      // For now, the pending message will remain visible showing the error state
    }

    resetRecording();
  };

  const startRecording = async () => {
    if (!audioRecorder.current) return;

    try {
      // Set up event handlers
      audioRecorder.current.setEventHandlers({
        onStop: handleRecordingComplete,
        onError: (error) => {
          console.error('Recording error:', error);
          resetRecording();
        }
      });

      // Start recording with the improved AudioRecorder
      await audioRecorder.current.startRecording();
      setIsRecording(true);

      // Start silence detection with less aggressive settings
      audioRecorder.current.startSilenceDetection(1, 3000);

      // Auto-stop recording after 30 seconds
      autoStopTimeout.current = setTimeout(() => {
        if (audioRecorder.current && audioRecorder.current.getIsRecording()) {
          stopRecording();
        }
      }, 30000);

    } catch (error) {
      console.error('Error accessing microphone:', error);
      resetRecording();
    }
  };

  const stopRecording = async () => {
    if (audioRecorder.current && audioRecorder.current.getIsRecording()) {
      try {
        await audioRecorder.current.stopRecording();
      } catch (error) {
        console.error('Error stopping recording:', error);
        resetRecording();
      }
    }
  };

  if (!isAvailable) return null;

  return (
    <span>
      <Tooltip title={!disabled ? (isRecording ? "Stop recording" : "Record voice message") : ""}>
        <span>
          <IconButton
            color={isRecording ? "error" : "primary"}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={disabled}
          >
            {isRecording ? <Stop /> : <Mic />}
          </IconButton>
        </span>
      </Tooltip>
    </span>
  );
};