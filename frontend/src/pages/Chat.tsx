import { useState, useEffect, useRef } from 'react'
import {
  Box,
  Drawer,
  AppBar,
  Toolbar,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemButton,
  IconButton,
  TextField,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Checkbox,
  Chip,
  Menu,
  MenuItem,
  CircularProgress,
  Paper,
  Avatar,
  Divider,
} from '@mui/material'
import {
  Send as SendIcon,
  Menu as MenuIcon,
  Delete as DeleteIcon,
  Logout as LogoutIcon,
  Settings as SettingsIcon,
  CheckCircle,
  RadioButtonUnchecked,
  Task,
  TaskAlt,
  PersonAdd as PersonAddIcon,
} from '@mui/icons-material'
import { ContactsDialog } from '../components/ContactsDialog'
import { VoiceRecorder } from '../components/VoiceRecorder'
import { VoiceMessage } from '../components/VoiceMessage'
import { useAuth } from '../contexts/AuthContext'
import { useWebSocket } from '../contexts/WebSocketContext'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const DRAWER_WIDTH = 300

interface User {
  id: number;
  username: string;
  profile_picture?: string;
}

interface ConversationPartner {
  user_id: number
  username: string
  last_message: string | null
  last_message_time: string | null
  unread_count: number
}

interface Message {
  id: number
  sender_id: number
  recipient_id: number
  content: string
  status: 'read' | 'unread' | 'todo' | 'done'
  created_at: string
  updated_at: string
  sender_username: string
  recipient_username: string
  pending?: boolean
  tempId?: string
  
  // Audio and transcription fields
  audio_file_path?: string | null
  transcription?: string | null
  is_voice_message?: boolean
  transcription_confidence?: string | null
}

type MessageStatus = 'read' | 'unread' | 'todo' | 'done'

export default function Chat() {
  const { user, setUser, sessionToken, logout, resetPassword } = useAuth()
  const { onMessage, connected } = useWebSocket()
  const navigate = useNavigate()
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const [conversations, setConversations] = useState<ConversationPartner[]>([])
  const [selectedConversations, setSelectedConversations] = useState<number[]>([])
  const [, setAllUsers] = useState<User[]>([])
  const [messages, setMessages] = useState<Message[]>([])
  const [newMessage, setNewMessage] = useState('')
  const [selectMode, setSelectMode] = useState(false)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [oldPassword, setOldPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
  const [loading, setLoading] = useState(false)
  const [contactsDialogOpen, setContactsDialogOpen] = useState(false)
  const [alexUserId, setAlexUserId] = useState<number | null>(null)
  const [contactsMessagingEnabled, setContactsMessagingEnabled] = useState(false)

  useEffect(() => {
    if (sessionToken) {
      loadConversations()
      loadAllUsers()
      loadAlexUserId()
      loadContactsMessagingConfig()
    }
  }, [sessionToken])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // WebSocket message handler
  useEffect(() => {
    const unsubscribe = onMessage((message) => {
      if (message.type === 'new_message') {
        const newMsg = message.message
        // Add message if:
        // 1. It's sent to/from a selected conversation, OR
        // 2. User is the sender and recipient is in selected conversations, OR
        // 3. User is the recipient and sender is in selected conversations
        const isRelevantMessage = 
          selectedConversations.includes(newMsg.sender_id) ||
          selectedConversations.includes(newMsg.recipient_id) ||
          (newMsg.sender_id === user?.id && selectedConversations.includes(newMsg.recipient_id)) ||
          (newMsg.recipient_id === user?.id && selectedConversations.includes(newMsg.sender_id))
        
        if (isRelevantMessage) {
          setMessages((prev) => {
            // Check if message already exists to avoid duplicates
            const exists = prev.some(msg => msg.id === newMsg.id)
            if (exists) {
              return prev
            }
            
            // If it's our own message, try to replace optimistic message
            if (newMsg.sender_id === user?.id) {
              // Look for pending message with similar properties
              const optimisticIndex = prev.findIndex(msg => {
                if (!msg.pending || msg.recipient_id !== newMsg.recipient_id || msg.sender_id !== user?.id) {
                  return false;
                }
                
                // Check for content match or voice message match
                const isContentMatch = msg.content === newMsg.content;
                const isVoiceMatch = (msg.content.includes('Voice message') && (newMsg.content.includes('Voice message') || newMsg.is_voice_message));
                const isUploadingMatch = (msg.content.includes('uploading') && (newMsg.is_voice_message || newMsg.content.includes('Voice message')));
                
                // Also match by timing (within last 30 seconds)
                const msgTime = new Date(msg.created_at).getTime();
                const newMsgTime = new Date(newMsg.created_at).getTime();
                const isRecentMatch = Math.abs(newMsgTime - msgTime) < 30000; // 30 seconds
                
                return (isContentMatch || isVoiceMatch || isUploadingMatch) && isRecentMatch;
              })
              
              if (optimisticIndex >= 0) {
                // Replace optimistic message with real one
                const updated = [...prev]
                updated[optimisticIndex] = newMsg
                return updated.sort((a, b) => 
                  new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
                )
              }
            }
            
            // Add new message and sort by timestamp
            const updated = [...prev, newMsg]
            return updated.sort((a, b) => 
              new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
            )
          })
        }
        // Reload conversations to update last message
        loadConversations()
      }
    })

    return unsubscribe
  }, [onMessage, selectedConversations, user?.id])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const loadConversations = async () => {
    try {
      const response = await axios.get('/api/conversations/partners', {
        headers: { session_token: sessionToken },
      })
      setConversations(response.data)
    } catch (error) {
      console.error('Failed to load conversations:', error)
    }
  }

  const loadAllUsers = async () => {
    try {
      const response = await axios.get('/api/users/all', {
        headers: { session_token: sessionToken },
      })
      setAllUsers(response.data)
    } catch (error) {
      console.error('Failed to load users:', error)
    }
  }

  const loadAlexUserId = async () => {
    try {
      const response = await axios.get('/api/users/alex', {
        headers: { session_token: sessionToken },
      })
      setAlexUserId(response.data.id)
    } catch (error) {
      console.error('Failed to load Alex user ID:', error)
    }
  }

  const loadContactsMessagingConfig = async () => {
    try {
      const response = await axios.get('/api/config/contacts-messaging-enabled', {
        headers: { session_token: sessionToken },
      })
      setContactsMessagingEnabled(response.data.enabled)
    } catch (error) {
      console.error('Failed to load contacts messaging config:', error)
      setContactsMessagingEnabled(false)
    }
  }

  const loadMessages = async (partnerId: number) => {
    try {
      const response = await axios.get(`/api/messages/conversation/${partnerId}`, {
        headers: { session_token: sessionToken },
      })
      
      // Combine all messages from selected conversations
      const allMsgs = response.data as Message[]
      const uniqueMsgs = Array.from(
        new Map(allMsgs.map((msg: Message) => [msg.id, msg])).values()
      ) as Message[]
      uniqueMsgs.sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime())
      
      setMessages(uniqueMsgs)
    } catch (error) {
      console.error('Failed to load messages:', error)
    }
  }

  const handleSelectConversation = async (partnerId: number) => {
    if (selectMode) {
      // Toggle selection
      if (selectedConversations.includes(partnerId)) {
        setSelectedConversations(selectedConversations.filter(id => id !== partnerId))
      } else {
        setSelectedConversations([...selectedConversations, partnerId])
      }
    } else {
      // Load conversation
      setSelectedConversations([partnerId])
      await loadMessages(partnerId)
    }
  }

  const handleStartSelect = () => {
    setSelectMode(true)
    setSelectedConversations([])
  }

  const handleCancelSelect = () => {
    setSelectMode(false)
    setSelectedConversations([])
  }

  const handleSelectAll = () => {
    setSelectedConversations(conversations.map(c => c.user_id))
  }

  const sendMessage = async () => {
    if (!newMessage.trim() || selectedConversations.length === 0) return

    const messageContent = newMessage.trim()
    setNewMessage('') // Clear input immediately for better UX

    // Create optimistic messages for immediate display
    const optimisticMessages = selectedConversations.map(recipientId => ({
      id: -Math.random(), // Temporary negative ID
      tempId: `temp-${Date.now()}-${recipientId}`,
      sender_id: user?.id || 0,
      recipient_id: recipientId,
      content: messageContent,
      status: 'unread' as MessageStatus,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      sender_username: user?.username || '',
      recipient_username: conversations.find(c => c.user_id === recipientId)?.username || '',
      pending: true
    }))

    // Add optimistic messages immediately
    setMessages(prev => {
      const updated = [...prev, ...optimisticMessages]
      return updated.sort((a, b) => 
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
      )
    })

    try {
      const promises = selectedConversations.map(recipientId =>
        axios.post(
          '/api/messages',
          {
            recipient_id: recipientId,
            content: messageContent,
          },
          {
            headers: { session_token: sessionToken },
          }
        )
      )

      const responses = await Promise.all(promises)
      
      // Replace optimistic messages with real ones
      setMessages(prev => {
        let updated = [...prev]
        
        responses.forEach((response, index) => {
          const tempId = optimisticMessages[index].tempId
          const realMessage = response.data
          
          // Remove optimistic message and add real one
          updated = updated.filter(msg => msg.tempId !== tempId)
          updated.push(realMessage)
        })
        
        return updated.sort((a, b) => 
          new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
        )
      })
      
      loadConversations()
    } catch (error) {
      console.error('Failed to send message:', error)
      
      // Remove failed optimistic messages
      setMessages(prev => 
        prev.filter(msg => !optimisticMessages.some(opt => opt.tempId === msg.tempId))
      )
    }
  }

  const updateMessageStatus = async (messageId: number, status: MessageStatus) => {
    try {
      await axios.put(
        `/api/messages/${messageId}/status`,
        { status },
        {
          headers: { session_token: sessionToken },
        }
      )
      // Reload messages
      if (selectedConversations.length === 1) {
        await loadMessages(selectedConversations[0])
      }
    } catch (error) {
      console.error('Failed to update message status:', error)
    }
  }

  const deleteMessage = async (messageId: number) => {
    try {
      await axios.delete(`/api/messages/${messageId}`, {
        headers: { session_token: sessionToken },
      })
      
      // Remove message from local state
      setMessages(prev => prev.filter(msg => msg.id !== messageId))
      
      // Reload conversation list to update last message
      await loadConversations()
    } catch (error) {
      console.error('Failed to delete message:', error)
    }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const handleResetPassword = async () => {
    if (newPassword !== confirmPassword) {
      alert('Passwords do not match')
      return
    }
    
    if (newPassword.length < 6) {
      alert('Password must be at least 6 characters')
      return
    }

    setLoading(true)
    try {
      await resetPassword(oldPassword, newPassword)
      alert('Password reset successfully')
      setSettingsOpen(false)
      setOldPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (error) {
      alert('Failed to reset password')
    } finally {
      setLoading(false)
    }
  }

  const getStatusIcon = (status: MessageStatus) => {
    switch (status) {
      case 'read':
        return <CheckCircle fontSize="small" color="success" />
      case 'unread':
        return <RadioButtonUnchecked fontSize="small" color="action" />
      case 'todo':
        return <Task fontSize="small" color="warning" />
      case 'done':
        return <TaskAlt fontSize="small" color="success" />
      default:
        return null
    }
  }

  // Status chip function - currently unused
  // const getStatusChip = (status: MessageStatus) => { ... }

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar
        position="fixed"
        sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="open drawer"
            edge="start"
            sx={{ mr: 2 }}
          >
            <MenuIcon />
          </IconButton>
          <Typography variant="h6" noWrap component="div" sx={{ flexGrow: 1 }}>
            Chat App
          </Typography>
          <Chip
            label={connected ? 'Connected' : 'Disconnected'}
            color={connected ? 'success' : 'error'}
            size="small"
            sx={{ mr: 2 }}
          />
          {contactsMessagingEnabled && (
            <IconButton
              color="inherit"
              onClick={() => setContactsDialogOpen(true)}
              sx={{ mr: 1 }}
            >
              <PersonAddIcon />
            </IconButton>
          )}
          <IconButton
            color="inherit"
            onClick={() => setSettingsOpen(true)}
            sx={{ mr: 1 }}
          >
            <SettingsIcon />
          </IconButton>
          <IconButton color="inherit" onClick={handleLogout}>
            <LogoutIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="permanent"
        sx={{
          width: DRAWER_WIDTH,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: DRAWER_WIDTH,
            boxSizing: 'border-box',
          },
        }}
      >
        <Toolbar />
        <Box sx={{ overflow: 'auto' }}>
          {selectMode && (
            <Box sx={{ p: 2 }}>
              <Button onClick={handleSelectAll} size="small" sx={{ mr: 1 }}>
                Select All
              </Button>
              <Button onClick={handleCancelSelect} size="small" color="error">
                Cancel
              </Button>
            </Box>
          )}
          {!selectMode && (
            <Box sx={{ p: 2 }}>
              <Button
                variant="contained"
                fullWidth
                onClick={handleStartSelect}
              >
                Select Contacts
              </Button>
            </Box>
          )}
          <List>
            <ListItem disablePadding>
                <ListItemButton
                  selected={selectedConversations.includes(user?.id ?? -1)}
                  onClick={() => handleSelectConversation(user?.id ?? -1)}
                >
                  <ListItemText
                    primary="Personal Notes"
                    secondary="Your private notes and todos"
                  />
                </ListItemButton>
              </ListItem>
              {alexUserId && (
                <>
                  <ListItem disablePadding>
                    <ListItemButton
                      selected={selectedConversations.includes(alexUserId)}
                      onClick={() => handleSelectConversation(alexUserId)}
                    >
                      <ListItemText
                        primary="Alex"
                        secondary="Chat with AI assistant"
                      />
                    </ListItemButton>
                  </ListItem>
                </>
              )}
              <Divider />
              {conversations.map((conv) => (
                <ListItem key={conv.user_id} disablePadding>
                  <ListItemButton
                    selected={selectedConversations.includes(conv.user_id)}
                    onClick={() => handleSelectConversation(conv.user_id)}
                >
                  {selectMode && (
                    <Checkbox
                      edge="start"
                      checked={selectedConversations.includes(conv.user_id)}
                      tabIndex={-1}
                      disableRipple
                    />
                  )}
                  <ListItemText
                    primary={conv.username}
                    secondary={
                      <Box>
                        <Typography variant="body2" noWrap>
                          {conv.last_message}
                        </Typography>
                        {conv.unread_count > 0 && (
                          <Chip
                            label={conv.unread_count}
                            size="small"
                            color="primary"
                          />
                        )}
                      </Box>
                    }
                  />
                </ListItemButton>
              </ListItem>
            ))}
          </List>
        </Box>
      </Drawer>

      <Box
        component="main"
        sx={{
       flexGrow: 1,
       bgcolor: 'background.default',
       p: { xs: 1, sm: 2, md: 3 },
       display: 'flex',
       flexDirection: 'column',
       height: '100vh',
       width: '100%',
       maxWidth: '100%',
       overflow: 'hidden',
        }}
      >
        <Toolbar />
        <Box 
          sx={{ 
            flexGrow: 1, 
            overflow: 'auto', 
            mb: 2,
            px: { xs: 1, sm: 2 },
            '& > *:not(:last-child)': {
              mb: 2
            }
          }}>
          {messages.map((message) => (
            <Box
              key={message.id}
              sx={{
                display: 'flex',
                justifyContent:
                  message.sender_id === user?.id ? 'flex-end' : 'flex-start',
                mb: 2,
              }}
            >
              <Paper
                elevation={1}
                sx={{
                  p: 2,
                    maxWidth: '85%',
                    minWidth: '40%',
                  bgcolor:
                    message.sender_id === user?.id
                      ? 'primary.light'
                      : 'grey.200',
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <Avatar 
                    src={`http://localhost:8000/${message.sender_id === user?.id ? user?.profile_picture : ''}`}
                    sx={{ width: 24, height: 24, mr: 1 }}
                  >
                    {message.sender_username[0].toUpperCase()}
                  </Avatar>
                  <Typography variant="caption" fontWeight="bold">
                    {message.sender_username}
                  </Typography>
                </Box>
                {message.is_voice_message && message.audio_file_path ? (
                  <>
                    <Typography variant="body2" color="text.secondary">Voice Message</Typography>
                    {(message.sender_id === user?.id || message.recipient_id === user?.id) && (
                      <VoiceMessage
                        audioUrl={message.audio_file_path}
                        sessionToken={sessionToken || ''}
                        messageId={message.id}
                        existingTranscription={message.transcription}
                        isVoiceMessage={message.is_voice_message}
                      />
                    )}
                  </>
                ) : message.is_voice_message && message.pending ? (
                  <>
                    <Typography variant="body2" color="text.secondary">Voice Message</Typography>
                    <Typography variant="body2" color="text.disabled" sx={{ fontStyle: 'italic' }}>
                      Uploading...
                    </Typography>
                  </>
                ) : message.content.startsWith('🎤 Voice message: ') ? (
                  // Backward compatibility for old format
                  <>
                    <Typography variant="body2" color="text.secondary">Voice Message (Legacy)</Typography>
                    {(message.sender_id === user?.id || message.recipient_id === user?.id) && (
                      <VoiceMessage
                        audioUrl={message.content.replace('🎤 Voice message: ', '')}
                        sessionToken={sessionToken || ''}
                      />
                    )}
                  </>
                ) : (
                  <Typography variant="body1">{message.content}</Typography>
                )}
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mt: 1 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center' }}>
                    <Typography variant="caption" sx={{ mr: 1 }}>
                      {new Date(message.created_at).toLocaleTimeString()}
                    </Typography>
                    {message.pending && (
                      <CircularProgress size={12} sx={{ mr: 1 }} />
                    )}
                    {message.recipient_id === user?.id && !message.pending && (
                      <>
                        {getStatusIcon(message.status)}
                        <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={() => setAnchorEl(null)}>
                          <MenuItem onClick={() => { updateMessageStatus(message.id, 'read'); setAnchorEl(null); }}>
                            Mark as Read
                          </MenuItem>
                          <MenuItem onClick={() => { updateMessageStatus(message.id, 'todo'); setAnchorEl(null); }}>
                            Mark as Todo
                          </MenuItem>
                          <MenuItem onClick={() => { updateMessageStatus(message.id, 'done'); setAnchorEl(null); }}>
                            Mark as Done
                          </MenuItem>
                        </Menu>
                        <IconButton
                          size="small"
                          onClick={(e) => {
                            e.currentTarget === e.target && setAnchorEl(e.currentTarget)
                            updateMessageStatus(
                              message.id,
                              message.status === 'todo' ? 'done' :
                              message.status === 'done' ? 'unread' :
                              message.status === 'unread' ? 'todo' : 'read'
                            )
                          }}
                        >
                          {getStatusIcon(message.status)}
                        </IconButton>
                      </>
                    )}
                  </Box>
                  {message.sender_id === user?.id && !message.pending && (
                    <IconButton
                      size="small"
                      onClick={() => {
                        if (window.confirm('Are you sure you want to delete this message?')) {
                          deleteMessage(message.id)
                        }
                      }}
                      sx={{ color: 'error.main' }}
                    >
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  )}
                </Box>
              </Paper>
            </Box>
          ))}
          <div ref={messagesEndRef} />
        </Box>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          <VoiceRecorder 
            disabled={selectedConversations.length === 0}
            sessionToken={sessionToken || ''}
            recipientId={selectedConversations[0] || -1}
            username={user?.username}
            recipientUsername={conversations.find(c => c.user_id === selectedConversations[0])?.username}
            onRecordingStart={(tempMessage) => {
              const messageWithUserId = {
                ...tempMessage,
                sender_id: user?.id || 0
              };
              setMessages(prev => {
                const updated = [...prev, messageWithUserId];
                return updated.sort((a, b) => 
                  new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
                );
              });
            }}
            onRecordingComplete={() => {
              // Just reload conversations, WebSocket will handle message updates
              loadConversations();
            }}
          />
          <TextField
            fullWidth
            placeholder="Type your message..."
            value={newMessage}
            onChange={(e) => setNewMessage(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter') {
                sendMessage()
              }
            }}
            disabled={selectedConversations.length === 0}
          />
          <IconButton
            color="primary"
            onClick={sendMessage}
            disabled={selectedConversations.length === 0}
          >
            <SendIcon />
          </IconButton>
        </Box>
        {selectMode && selectedConversations.length > 0 && (
          <Chip
            label={`${selectedConversations.length} selected`}
            color="primary"
            sx={{ mt: 1 }}
          />
        )}
      </Box>

      <Dialog open={settingsOpen} onClose={() => setSettingsOpen(false)}>
        <DialogTitle>Settings</DialogTitle>
        <DialogContent>
          <Box sx={{ mb: 3 }}>
            <Typography variant="h6" sx={{ mt: 2, mb: 1 }}>
              Profile Picture
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Avatar
                src={user?.profile_picture ? `http://localhost:8000/${user.profile_picture}` : undefined}
                sx={{ width: 64, height: 64 }}
              >
                {user?.username?.[0]?.toUpperCase()}
              </Avatar>
              <Button
                variant="contained"
                component="label"
              >
                Upload Picture
                <input
                  type="file"
                  hidden
                  accept="image/*"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      const formData = new FormData();
                      formData.append('file', file);
                      try {
                        await axios.post('/api/users/profile-picture', formData, {
                          headers: {
                            'Content-Type': 'multipart/form-data',
                            session_token: sessionToken
                          },
                        });
                        // Refresh user info to get new profile picture
                        const response = await axios.get('/api/users/me', {
                          headers: { session_token: sessionToken },
                        });
                        if (typeof response.data === 'object') {
                          setUser(response.data);
                        }
                      } catch (error) {
                        console.error('Error uploading profile picture:', error);
                      }
                    }
                  }}
                />
              </Button>
            </Box>
          </Box>
          <Divider sx={{ my: 2 }} />
          <Typography variant="h6" sx={{ mt: 2, mb: 1 }}>
            Reset Password
          </Typography>
          <TextField
            fullWidth
            label="Old Password"
            type="password"
            value={oldPassword}
            onChange={(e) => setOldPassword(e.target.value)}
            margin="normal"
          />
          <TextField
            fullWidth
            label="New Password"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            margin="normal"
          />
          <TextField
            fullWidth
            label="Confirm Password"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            margin="normal"
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSettingsOpen(false)}>Cancel</Button>
          <Button onClick={handleResetPassword} disabled={loading}>
            {loading ? <CircularProgress size={24} /> : 'Reset Password'}
          </Button>
        </DialogActions>
      </Dialog>

      {contactsMessagingEnabled && (
        <ContactsDialog
          open={contactsDialogOpen}
          onClose={() => setContactsDialogOpen(false)}
          onContactSelect={(contactId, _username) => {
            setSelectedConversations([contactId]);
            loadMessages(contactId);
            setContactsDialogOpen(false);
          }}
        />
      )}
    </Box>
  )
}

