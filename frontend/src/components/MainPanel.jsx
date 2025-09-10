import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  TextField,
  IconButton,
  Paper,
  Typography,
  CircularProgress,
  Container,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  AppBar,
  Toolbar,
  Button,
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import ClearIcon from '@mui/icons-material/Clear';
import { styled, useTheme } from '@mui/material/styles';
import ConversationMessage from './ConversationMessage';
import { sendMessage, saveConversation } from '../services/api';
import { useSnackbar } from 'notistack';

const ChatContainer = styled(Box)(({ theme }) => ({
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: theme.palette.background.default,
  minHeight: 0, // Ensures flex items respect container boundaries
}));

const HeaderBar = styled(AppBar)(({ theme }) => ({
  position: 'sticky',
  top: 0,
  backgroundColor: theme.palette.background.paper,
  color: theme.palette.text.primary,
  boxShadow: '0 1px 3px rgba(0,0,0,0.12)',
  zIndex: 100,
  flexShrink: 0, // Prevents the header from shrinking
}));

const MessagesContainer = styled(Box)(({ theme }) => ({
  flex: 1,
  overflow: 'auto',
  padding: theme.spacing(2),
  minHeight: 0, // Critical for proper scrolling in a flex container
}));

const InputContainer = styled(Box)(({ theme }) => ({
  padding: theme.spacing(2),
  backgroundColor: theme.palette.background.paper,
  borderTop: `1px solid ${theme.palette.divider}`,
  display: 'flex',
  alignItems: 'center',
  gap: theme.spacing(1),
  position: 'sticky', // Keep it fixed at the bottom
  bottom: 0,
  zIndex: 100,
  flexShrink: 0, // Prevents the input area from shrinking
}));

const StyledTableContainer = styled(TableContainer)(({ theme }) => ({
  margin: theme.spacing(2, 0),
  '& .MuiTableCell-root': {
    fontFamily: '"IBM Plex Sans", sans-serif',
  },
  '& .MuiTableCell-head': {
    backgroundColor: theme.palette.primary.main,
    color: theme.palette.primary.contrastText,
  },
}));

const MainPanel = ({ user, onMessagesChange, modelInfo, title, featureFlags }) => {
  const theme = useTheme();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const messagesEndRef = useRef(null);
  const { enqueueSnackbar } = useSnackbar();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Update parent component when messages change
  useEffect(() => {
    onMessagesChange?.(messages);
  }, [messages, onMessagesChange]);

  const handleSaveConversation = async () => {
    if (messages.length === 0) {
      enqueueSnackbar("No messages to save", { variant: "warning" });
      return;
    }
    
    // Ensure we have a valid user ID
    const userId = user?.userId || 'default-user';
    const conversationTitle = title || 'Conversation ' + new Date().toLocaleString();
    
    setIsSaving(true);
    try {
      const result = await saveConversation(conversationTitle, messages, userId);
      enqueueSnackbar("Conversation saved successfully", { variant: "success" });
      console.log('Saved conversation:', result);
    } catch (error) {
      enqueueSnackbar(`Error saving conversation: ${error.message}`, { variant: "error" });
    } finally {
      setIsSaving(false);
    }
  };

  const handleSend = async () => {
    if (!input.trim()) return;

    // Check if the input is conversational text
    if (input.trim().length < 2) {
      enqueueSnackbar("Please enter a conversational message", { variant: "warning" });
      return;
    }

    // Check if the message might be a code block or command
    if ((input.includes('{') && input.includes('}')) || 
        (input.includes('<') && input.includes('>')) ||
        (input.startsWith('/')) || 
        (input.trim().startsWith('```') && input.trim().endsWith('```'))) {
      const willProceed = window.confirm("Your message appears to contain code or commands. For best results, please use natural conversational language. Do you want to proceed anyway?");
      if (!willProceed) return;
    }

    // Create a simpler user message for the API
    const userMessage = {
      role: 'user',
      content: input.trim()
    };
    
    // For display in the UI, we use a richer object format
    const displayUserMessage = {
      role: 'user',
      content: {
        type: 'text',
        value: input.trim()
      },
      timestamp: new Date().toISOString()
    };
    
    // Ensure we have a valid user ID
    const userId = user?.userId || 'default-user';
    
    // Add user message to chat (for display purposes)
    setMessages(prev => [...prev, displayUserMessage]);
    setInput('');
    setIsLoading(true);

    try {
      // Get model information from props, or use defaults
      const modelType = modelInfo?.modelType || 'openai';
      const modelName = modelInfo?.modelName || 'gpt-4o';
      
      // Prepare messages to send (previous messages + new user message)
      const previousMessages = messages.map(msg => {
        // For each message, ensure content is a string
        let content = '';
        
        if (typeof msg.content === 'string') {
          content = msg.content;
        } else if (typeof msg.content === 'object') {
          if (msg.content.value !== undefined) {
            content = msg.content.value;
          } else if (msg.content.text !== undefined) {
            content = msg.content.text;
          } else {
            content = JSON.stringify(msg.content);
          }
        } else if (msg.content !== undefined && msg.content !== null) {
          content = String(msg.content);
        }
        
        return {
          role: msg.role,
          content: content
        };
      });
      
      // Add the new user message to the array
      const messagesToSend = [...previousMessages, userMessage];
      
      // Debug logs - wrap in conditional
      if (import.meta.env.DEV) {
        console.log('=====================');
        console.log(`Sending message with model: ${modelType}/${modelName}`);
        console.log('User ID:', userId);
        console.log('Feature flags:', featureFlags);
        console.log('Messages format:', JSON.stringify(messagesToSend, null, 2));
        console.log('=====================');
      }
      
      // Send all messages to maintain conversation context
      const response = await sendMessage(
        messagesToSend, 
        userId,
        modelType,
        modelName,
        featureFlags?.rag || false, // Use RAG flag
        featureFlags?.mcp || false, // Use MCP flag
        featureFlags?.kg || false   // Use KG flag
      );
      
      // Wrap log in conditional
      if (import.meta.env.DEV) { 
        console.log('Received response:', response);
      }
      
      // Check if we got a response with status and response fields (new format)
      if (response && response.status) {
        if (response.status === 'error') {
          console.error('Error from backend:', response.response);
          
          // Add an error message to the chat
          const errorContent = response.response?.content || 
                              response.response?.error ||
                              (typeof response.response === 'string' ? response.response : 'An error occurred');
          
          const errorMessage = {
            role: 'assistant',
            content: {
              type: 'error',
              value: errorContent
            },
            model: response.response?.model || `${modelType}/${modelName}`,
            timestamp: new Date().toISOString()
          };
          
          setMessages(prev => [...prev, errorMessage]);
          enqueueSnackbar('Error generating response', { variant: 'error' });
          return;
        }
        
        if (response.status === 'success' && response.response) {
          // Check if this is a chart response
          if (response.response.content_type === 'chart') {
            console.log('Detected chart response:', response.response);
            const assistantMessage = {
              role: 'assistant',
              content_type: 'chart',
              content: response.response.content,
              model: response.response.model || `${modelType}/${modelName}`,
              sources: response.response.sources || [],
              table_names: response.response.table_names || [],
              attachments: response.response.attachments || [],
              timestamp: new Date().toISOString()
            };
            
            setMessages(prev => [...prev, assistantMessage]);
            return;
          }
          
          // Check if this is a table response (DuckDB-only queries)
          if (response.response.content_type === 'table') {
            console.log('Detected table response:', response.response);
            const assistantMessage = {
              role: 'assistant',
              content_type: 'table',
              content: response.response.content,
              model: response.response.model || `${modelType}/${modelName}`,
              sources: response.response.sources || [],
              table_names: response.response.table_names || [],
              attachments: response.response.attachments || [],
              timestamp: new Date().toISOString()
            };
            
            setMessages(prev => [...prev, assistantMessage]);
            return;
          }
          
          // For regular text responses
          const assistantMessage = {
            role: 'assistant',
            content: {
              type: 'markdown',
              value: response.response.content
            },
            model: response.response.model || `${modelType}/${modelName}`,
            sources: response.response.sources || [],
            table_names: response.response.table_names || [],
            attachments: response.response.attachments || [],
            timestamp: new Date().toISOString()
          };
          
          setMessages(prev => [...prev, assistantMessage]);
          return;
        }
      }
      
      // If we get here, we have an unexpected response format
      // Fall back to legacy format handling
      const fallbackContent = response?.response || response?.content || 'Received an unexpected response format';
      const fallbackAssistantMessage = {
        role: 'assistant',
        content: {
          type: 'markdown',
          value: fallbackContent
        },
        model: response?.model || `${modelType}/${modelName}`,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, fallbackAssistantMessage]);
    } catch (error) {
      // Wrap error log in conditional
      if (import.meta.env.DEV) { 
        console.error('Error in sendMessage:', error);
      }
      
      // Show a snackbar with the error
      enqueueSnackbar(`Error: ${error.message || 'Failed to send message'}`, { 
        variant: 'error',
        autoHideDuration: 5000
      });
      
      // Add error message to chat
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: {
          type: 'error',
          value: `Error: ${error.message || 'Failed to communicate with the server. Please try again or select a different model.'}`
        }
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClear = () => {
    setMessages([]);
    setInput('');
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSend();
    }
  };

  return (
    <ChatContainer>
      <HeaderBar elevation={1}>
        <Toolbar variant="dense">
          <Typography variant="h7" component="div" sx={{ flexGrow: 1 }}>
            {title || 'Conversation Flow'}
          </Typography>
          {modelInfo && (
            <Typography variant="body2" sx={{ mr: 1 }}>
              {`${modelInfo.modelType}/${modelInfo.modelName}`}
            </Typography>
          )}
        </Toolbar>
      </HeaderBar>
      <MessagesContainer>
        {messages.map((message, index) => (
          <ConversationMessage
            key={index}
            message={message}
            isUser={message.role === 'user'}
          />
        ))}
        {isLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
            <CircularProgress />
          </Box>
        )}
        <div ref={messagesEndRef} />
      </MessagesContainer>
      <InputContainer>
        <TextField
          fullWidth
          placeholder="Type a message..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          sx={{
            '& .MuiInputBase-root': {
              fontFamily: '"IBM Plex Sans", sans-serif',
            },
          }}
        />
        <IconButton onClick={handleSend} color="primary" disabled={isLoading || !input.trim()}>
          <SendIcon />
        </IconButton>
        <IconButton onClick={handleClear} color="error" title="Clear conversation">
          <ClearIcon />
        </IconButton>
      </InputContainer>
    </ChatContainer>
  );
};

export default MainPanel; 