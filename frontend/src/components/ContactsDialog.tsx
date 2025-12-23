import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Typography,
  Tab,
  Tabs,
} from '@mui/material';
import { Delete as DeleteIcon, PersonAdd as PersonAddIcon } from '@mui/icons-material';
import axios from 'axios';
import { useAuth } from '../contexts/AuthContext';

interface Contact {
  id: number;
  user_id: number;
  contact_id: number;
  contact_username: string;
  created_at: string;
}

interface User {
  id: number;
  username: string;
}

export const ContactsDialog: React.FC<{
  open: boolean;
  onClose: () => void;
  onContactSelect?: (contactId: number, username: string) => void;
}> = ({ open, onClose, onContactSelect }) => {
  const { sessionToken } = useAuth();
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [availableUsers, setAvailableUsers] = useState<User[]>([]);
  const [tabValue, setTabValue] = useState(0);

  const fetchContacts = async () => {
    try {
      const response = await axios.get('/api/contacts', {
        headers: { session_token: sessionToken },
      });
      setContacts(response.data);
    } catch (error) {
      console.error('Error fetching contacts:', error);
    }
  };

  const fetchAvailableUsers = async () => {
    try {
      const response = await axios.get('/api/contacts/available', {
        headers: { session_token: sessionToken },
      });
      setAvailableUsers(response.data);
    } catch (error) {
      console.error('Error fetching available users:', error);
    }
  };

  const handleAddContact = async (userId: number) => {
    try {
      await axios.post(
        '/api/contacts',
        { contact_id: userId },
        { headers: { session_token: sessionToken } }
      );
      fetchContacts();
      fetchAvailableUsers();
    } catch (error) {
      console.error('Error adding contact:', error);
    }
  };

  const handleRemoveContact = async (contactId: number) => {
    try {
      await axios.delete(`/api/contacts/${contactId}`, {
        headers: { session_token: sessionToken },
      });
      fetchContacts();
      fetchAvailableUsers();
    } catch (error) {
      console.error('Error removing contact:', error);
    }
  };

  useEffect(() => {
    if (open) {
      fetchContacts();
      fetchAvailableUsers();
    }
  }, [open]);

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Contacts</DialogTitle>
      <DialogContent>
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange}>
            <Tab label="My Contacts" />
            <Tab label="Add Contacts" />
          </Tabs>
        </Box>
        
        {tabValue === 0 && (
          <List>
            {contacts.length === 0 ? (
              <Typography variant="body2" color="textSecondary" sx={{ p: 2 }}>
                No contacts yet. Add some from the "Add Contacts" tab!
              </Typography>
            ) : (
              contacts.map((contact) => (
                <ListItem
                  key={contact.id}
                  button
                  onClick={() => onContactSelect?.(contact.contact_id, contact.contact_username)}
                >
                  <ListItemText primary={contact.contact_username} />
                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => handleRemoveContact(contact.contact_id)}
                    >
                      <DeleteIcon />
                    </IconButton>
                  </ListItemSecondaryAction>
                </ListItem>
              ))
            )}
          </List>
        )}

        {tabValue === 1 && (
          <List>
            {availableUsers.length === 0 ? (
              <Typography variant="body2" color="textSecondary" sx={{ p: 2 }}>
                No users available to add as contacts.
              </Typography>
            ) : (
              availableUsers.map((user) => (
                <ListItem key={user.id}>
                  <ListItemText primary={user.username} />
                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="add"
                      onClick={() => handleAddContact(user.id)}
                    >
                      <PersonAddIcon />
                    </IconButton>
                  </ListItemSecondaryAction>
                </ListItem>
              ))
            )}
          </List>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
};