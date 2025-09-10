import React, { useState } from 'react';
import {
  AppBar,
  Toolbar,
  IconButton,
  Box,
  Typography,
  Button,
  TextField,
} from '@mui/material';
import Brightness4Icon from '@mui/icons-material/Brightness4';
import Brightness7Icon from '@mui/icons-material/Brightness7';
import SaveIcon from '@mui/icons-material/Save';
import { useTheme } from '@mui/material/styles';
import { useSnackbar } from 'notistack';
import LogoutIcon from '@mui/icons-material/Logout';
import { saveConversation } from '../services/api';

const Header = ({ onToggleColorMode, user, onLogout, messages }) => {
  const theme = useTheme();
  const isDarkMode = theme.palette.mode === 'dark';
  const [isEditing, setIsEditing] = useState(false);
  const [title, setTitle] = useState('Add your title');
  const { enqueueSnackbar } = useSnackbar();

  const handleTitleClick = () => {
    setIsEditing(true);
  };

  const handleTitleChange = (e) => {
    setTitle(e.target.value);
  };

  const handleTitleKeyPress = (e) => {
    if (e.key === 'Enter') {
      setIsEditing(false);
      if (title.trim()) {
        enqueueSnackbar('Title updated successfully', { variant: 'success' });
      }
    } else if (e.key === 'Escape') {
      setIsEditing(false);
      setTitle('Add your title');
    }
  };

  const handleSaveClick = async () => {
    if (!messages || messages.length === 0) {
      enqueueSnackbar('No messages to save', { variant: 'warning' });
      return;
    }

    try {
      const result = await saveConversation(title.trim(), messages, user.userId);
      enqueueSnackbar(result.message || 'Chat history saved successfully', { variant: 'success' });
    } catch (error) {
      console.error('Error saving chat history:', error);
      enqueueSnackbar(`Error saving chat history: ${error.message}`, { variant: 'error' });
    }
  };

  return (
    <AppBar position="static" color="default" elevation={1}>
      <Toolbar>
        <Box sx={{ flexGrow: 1, display: 'flex', alignItems: 'center' }}>
          {isEditing ? (
            <TextField
              autoFocus
              fullWidth
              value={title}
              onChange={handleTitleChange}
              onKeyPress={handleTitleKeyPress}
              onKeyDown={handleTitleKeyPress}
              variant="standard"
              sx={{
                '& .MuiInputBase-root': {
                  fontSize: '1.25rem',
                  fontWeight: 500,
                }
              }}
            />
          ) : (
            <Typography
              variant="h6"
              component="div"
              sx={{
                flexGrow: 1,
                cursor: 'pointer',
                '&:hover': {
                  opacity: 0.8
                }
              }}
              onClick={handleTitleClick}
            >
              {title}
            </Typography>
          )}
          <IconButton onClick={handleSaveClick} color="inherit">
            <SaveIcon />
          </IconButton>
          <IconButton onClick={onToggleColorMode} color="inherit">
            {isDarkMode ? <Brightness7Icon /> : <Brightness4Icon />}
          </IconButton>
          <Button
            color="inherit"
            onClick={onLogout}
            startIcon={<LogoutIcon />}
            sx={{ ml: 2 }}
          >
            Logout
          </Button>
        </Box>
      </Toolbar>
    </AppBar>
  );
};

export default Header; 