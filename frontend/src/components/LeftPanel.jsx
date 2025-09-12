import React, { useState, useEffect } from 'react';
import {
  Box,
  Drawer,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Typography,
  Button,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  Paper,
  IconButton,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  CircularProgress,
  LinearProgress,
  Switch,
  FormControlLabel,
  FormGroup,
  Tooltip,
  Link,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import AddIcon from '@mui/icons-material/Add';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import RefreshIcon from '@mui/icons-material/Refresh';
import InfoIcon from '@mui/icons-material/Info';
import PersonIcon from '@mui/icons-material/Person';
import LogoutIcon from '@mui/icons-material/Logout';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import DownloadIcon from '@mui/icons-material/Download';
import BarChartIcon from '@mui/icons-material/BarChart';
import LaunchIcon from '@mui/icons-material/Launch';
import DeleteIcon from '@mui/icons-material/Delete';
import { styled } from '@mui/material/styles';
import { useSnackbar } from 'notistack';
import { useTheme } from '@mui/material/styles';
import { saveConversation, uploadStructured, uploadZeroETL, getDuckDBCatalog, deleteStructuredFile } from '../services/api';

const drawerWidth = 300;

const StyledDrawer = styled(Drawer)(({ theme }) => ({
  width: drawerWidth,
  flexShrink: 0,
  '& .MuiDrawer-paper': {
    width: drawerWidth,
    boxSizing: 'border-box',
    backgroundColor: theme.palette.background.default,
    fontFamily: '"IBM Plex Sans", sans-serif',
  },
}));

const LogoContainer = styled(Box)(({ theme }) => ({
  padding: theme.spacing(2),
  display: 'flex',
  alignItems: 'center',
  gap: theme.spacing(1),
  borderBottom: `1px solid ${theme.palette.divider}`,
  '& .MuiTypography-root': {
    fontFamily: '"IBM Plex Sans", sans-serif',
    fontWeight: 600,
  },
}));

const FileUploadBox = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(2),
  textAlign: 'center',
  cursor: 'pointer',
  border: `2px dashed ${theme.palette.divider}`,
  minHeight: '200px',
  display: 'flex',
  flexDirection: 'column',
  justifyContent: 'center',
  alignItems: 'center',
  '&:hover': {
    borderColor: theme.palette.primary.main,
  },
  '& .MuiTypography-root': {
    fontFamily: '"IBM Plex Sans", sans-serif',
  },
}));

const ModelTypeLabel = styled(Typography)(({ theme }) => ({
  fontFamily: '"IBM Plex Sans", sans-serif',
  fontWeight: 500,
  marginBottom: theme.spacing(0.5),
  display: 'flex',
  alignItems: 'center',
  gap: theme.spacing(1)
}));

const LeftPanel = ({ user, onLogout, onNewThread, onModelChange, onLoadChatHistory, onFeatureToggle, isVisualizationOpen, onToggleVisualization, modelInfo, messages }) => {
  const theme = useTheme();
  const [modelType, setModelType] = useState('openai');
  const [modelName, setModelName] = useState('gpt-4o');
  const [pendingModelType, setPendingModelType] = useState('openai');
  const [pendingModelName, setPendingModelName] = useState('gpt-4o');
  const [uploadStatus, setUploadStatus] = useState('');
  const [processingStatus, setProcessingStatus] = useState('');
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [chatHistories, setChatHistories] = useState([]);
  const { enqueueSnackbar } = useSnackbar();
  const [expanded, setExpanded] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [availableModels, setAvailableModels] = useState({
    ollama: ['gemma3:4b'],
    openai: ['gpt-4o', 'o3-mini'],
    perplexity: ['sonar', 'sonar-pro']
  });
  const [isModelLoading, setIsModelLoading] = useState(true);
  const [clearingStatus, setClearingStatus] = useState('');
  const [deletedFilesList, setDeletedFilesList] = useState([]);
  const [isClearConfirmOpen, setIsClearConfirmOpen] = useState(false);
  
  // Add state variables for toggle switches
  const [enableRAG, setEnableRAG] = useState(false);
  const [enableMCP, setEnableMCP] = useState(false);
  const [enableKG, setEnableKG] = useState(false);
  
  // Add state variables for ZeroETL processing
  const [zeroETLStatus, setZeroETLStatus] = useState('');
  const [isZeroETLProcessing, setIsZeroETLProcessing] = useState(false);
  const [zeroETLProgress, setZeroETLProgress] = useState(0);
  const [zeroETLFileName, setZeroETLFileName] = useState('');
  
  // Add state variables for file deletion processing
  const [deleteStatus, setDeleteStatus] = useState('');
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteProgress, setDeleteProgress] = useState(0);
  const [deleteFileName, setDeleteFileName] = useState('');
  
  // Add state variables for catalog and file management
  const [duckDBCatalog, setDuckDBCatalog] = useState(null);
  const [showCatalogDialog, setShowCatalogDialog] = useState(false);
  const [showFileManagerDialog, setShowFileManagerDialog] = useState(false);
  const [selectedSchema, setSelectedSchema] = useState(null);
  const [selectedTable, setSelectedTable] = useState(null);

  // Fetch available models when component mounts
  useEffect(() => {
    if (import.meta.env.DEV) {
      console.log("Fetching available models...");
    }
    fetchAvailableModels();
  }, []);

  // Sync with modelInfo prop from parent only if it's valid and different
  useEffect(() => {
    if (
      modelInfo && 
      modelInfo.modelType && 
      modelInfo.modelName &&
      (modelInfo.modelType !== modelType || modelInfo.modelName !== modelName)
    ) {
      if (import.meta.env.DEV) {
        console.log("Applying modelInfo prop update from parent:", modelInfo);
      }
      setModelType(modelInfo.modelType);
      setModelName(modelInfo.modelName);
      setPendingModelType(modelInfo.modelType);
      setPendingModelName(modelInfo.modelName);
    } else {
      // Optional: Log if prop is invalid or same as current state
      // console.log("Skipping modelInfo prop update (invalid or same):", modelInfo);
    }
  }, [modelInfo, modelType, modelName]); // Add modelType/Name to dependency array

  // Load chat histories when component mounts or user changes
  useEffect(() => {
    if (user) {
      loadChatHistories();
    }
  }, [user]);

  const fetchAvailableModels = async () => {
    setIsModelLoading(true);
    try {
      if (import.meta.env.DEV) {
        console.log("Making API request to fetch models...");
      }
      const response = await fetch('/api/models');
      
      if (!response.ok) {
        throw new Error(`Failed to fetch available models: ${response.status} ${response.statusText}`);
      }
      
      const data = await response.json();
      if (import.meta.env.DEV) {
        console.log("Received model data:", data);
      }
      
      if (!data || Object.keys(data).length === 0) {
        throw new Error('No model data received from server');
      }
      
      setAvailableModels(data);
      
      // If the current pending model doesn't exist in the newly fetched list for the provider,
      // reset the pending model name to the first available one for that provider.
      // This handles cases where the backend might return different models than the initial state.
      if (data[pendingModelType] && Array.isArray(data[pendingModelType]) && !data[pendingModelType].includes(pendingModelName)) {
        if (import.meta.env.DEV) {
          console.warn(`Current pending model ${pendingModelName} not found for provider ${pendingModelType} after fetch. Resetting.`);
        }
        if (data[pendingModelType].length > 0) {
           setPendingModelName(data[pendingModelType][0]);
        } else {
           setPendingModelName(''); // No models available
        }
      }
      // No need to explicitly set defaults here anymore as initial state handles it.
      // The useEffect hook for modelInfo prop will handle overriding if needed.

    } catch (error) {
      if (import.meta.env.DEV) {
        console.error('Error fetching models:', error);
      }
      enqueueSnackbar(`Error loading models: ${error.message}`, { variant: 'error' });
      
      // Keep the initially set fallback models if fetch fails
      if (import.meta.env.DEV) {
        console.warn('Using initial/fallback models due to fetch error.');
      }
      // Ensure pending model name is valid within the fallback models
      const fallbackModels = {
        ollama: ['gemma3:4b'],
        openai: ['gpt-4o', 'o3-mini'],
        perplexity: ['sonar', 'sonar-pro']
      };
      if (!fallbackModels[pendingModelType] || !fallbackModels[pendingModelType].includes(pendingModelName)) {
           setPendingModelType('openai');
           setPendingModelName('gpt-4o');
      }
    } finally {
      setIsModelLoading(false);
    }
  };

  const loadChatHistories = async () => {
    try {
      const response = await fetch(`/api/chat-history/${user.userId}`, {
        headers: {
          'X-User-ID': user.userId
        }
      });

      if (!response.ok) {
        throw new Error('Failed to load conversation histories');
      }

      const data = await response.json();
      setChatHistories(data.histories);
      if (import.meta.env.DEV) {
        console.log('Loaded conversation histories:', data.histories);
      }
    } catch (error) {
      if (import.meta.env.DEV) {
        console.error('Error loading conversation histories:', error);
      }
      enqueueSnackbar(`Error loading conversation histories: ${error.message}`, { variant: 'error' });
    }
  };

  const handleModelTypeChange = (newType) => {
    if (import.meta.env.DEV) {
      console.log(`Changing model type to: ${newType}`);
    }
    
    setPendingModelType(newType);
    
    // Select first model of the new type
    if (availableModels[newType] && Array.isArray(availableModels[newType]) && availableModels[newType].length > 0) {
      const newModelName = availableModels[newType][0];
      if (import.meta.env.DEV) {
        console.log(`Auto-selecting model: ${newModelName} for provider: ${newType}`);
      }
      setPendingModelName(newModelName);
    } else {
      if (import.meta.env.DEV) {
        console.warn(`No models available for provider ${newType}`);
      }
      setPendingModelName('');
    }
  };

  const handleModelNameChange = (newName) => {
    if (import.meta.env.DEV) {
      console.log(`Changing model name to: ${newName}`);
    }
    setPendingModelName(newName);
  };

  const handleConfirmModel = () => {
    if (import.meta.env.DEV) {
      console.log(`Applying model selection: ${pendingModelType}/${pendingModelName}`);
    }
    
    // 1. Update the local state (Current Model display in UI)
    setModelType(pendingModelType);
    setModelName(pendingModelName);
    
    // 2. Notify parent component to update global modelInfo
    onModelChange?.({
      modelType: pendingModelType,
      modelName: pendingModelName
    });
    
    // Show success message
    enqueueSnackbar(`Model changed to ${pendingModelType}/${pendingModelName}`, { variant: 'success' });
  };

  const handleFileUpload = async (event) => {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    setUploadStatus('uploading');
    const formData = new FormData();

    // Append each file to FormData
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            headers: {
                'X-User-ID': user.userId
            },
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Upload failed: ${response.statusText}`);
        }

        const data = await response.json();
        if (import.meta.env.DEV) {
            console.log('Upload response:', data);
        }

        if (data.status === 'success') {
            setUploadStatus('success');
            enqueueSnackbar('Files uploaded successfully', { variant: 'success' });
            
            // Update uploaded files list
            const newFiles = Array.from(files).map(file => ({
                name: file.name,
                size: file.size,
                type: file.type,
                status: 'success'
            }));
            setUploadedFiles(prev => [...prev, ...newFiles]);
        } else {
            throw new Error(data.message || 'Upload failed');
        }
    } catch (error) {
        if (import.meta.env.DEV) {
            console.error('Upload error:', error);
        }
        setUploadStatus('error');
        enqueueSnackbar(`Upload failed: ${error.message}`, { variant: 'error' });
    }
  };

  const handleRefreshDataStore = async () => {
    setProcessingStatus('Refreshing data store...');
    setClearingStatus('');
    setDeletedFilesList([]);
    try {
      const response = await fetch('/api/refresh-rag', {
        method: 'POST',
        headers: {
            'X-User-ID': user.userId
        }
      });

      if (!response.ok) {
        throw new Error('Failed to refresh data store');
      }

      const data = await response.json();
      
      if (data.status === 'success') {
        setProcessingStatus('Data store refreshed successfully');
        enqueueSnackbar(data.message, { variant: 'success' });
        
        // Show detailed results
        const details = data.details;
        enqueueSnackbar(
          `Processed: ${details.new_files} new, ${details.modified_files} modified, ${details.skipped_files} skipped, ${details.failed_files} failed`,
          { variant: 'info' }
        );

        // Show individual file results
        data.results.forEach(result => {
          if (result.status === 'error') {
            enqueueSnackbar(`Failed to process ${result.filename}: ${result.message}`, { variant: 'error' });
          }
        });
      } else {
        throw new Error(data.message || 'Failed to refresh data store');
      }
    } catch (error) {
      setProcessingStatus('Failed to refresh data store');
      enqueueSnackbar(`Error refreshing data store: ${error.message}`, { variant: 'error' });
    }
  };

  const handleClearDataStore = () => {
    setIsClearConfirmOpen(true);
  };

  const handleCloseClearConfirm = () => {
    setIsClearConfirmOpen(false);
    setClearingStatus('Clear operation cancelled.');
  };

  const confirmClearDataStore = async () => {
    setIsClearConfirmOpen(false);
    setClearingStatus('Clearing data store...');
    setProcessingStatus('');
    setDeletedFilesList([]);

    try {
      const response = await fetch('/api/clear-datastore', {
        method: 'DELETE',
        headers: {
          'X-User-ID': user.userId,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || `Failed to clear data store: ${response.statusText}`);
      }

      setClearingStatus('Data store cleared successfully.');
      enqueueSnackbar(data.message || 'Data store cleared successfully', { variant: 'success' });
      setDeletedFilesList(data.deleted_files || []);

      if (data.deleted_files && data.deleted_files.length > 0) {
        enqueueSnackbar(`Deleted files: ${data.deleted_files.join(', ')}`, { variant: 'info', autoHideDuration: 8000 });
        if (import.meta.env.DEV) {
          console.log('Deleted files:', data.deleted_files);
        }
      } else {
        enqueueSnackbar('No files were found to delete.', { variant: 'info' });
      }

    } catch (error) {
      if (import.meta.env.DEV) {
        console.error('Error clearing data store:', error);
      }
      setClearingStatus(`Error: ${error.message}`);
      enqueueSnackbar(`Error clearing data store: ${error.message}`, { variant: 'error' });
      setDeletedFilesList([]);
    }
  };

  const handleAccordionChange = (panel) => (event, isExpanded) => {
    setExpanded(isExpanded ? panel : false);
    
    // Reset status messages when accordion is closed
    if (!isExpanded) {
        switch (panel) {
            case 'file-upload':
                setUploadStatus('');
                setUploadedFiles([]);
                break;
            case 'data-store':
                setProcessingStatus('');
                setClearingStatus('');
                setDeletedFilesList([]);
                break;
            case 'model-selection':
                // Don't reset model values on accordion close
                break;
            case 'chat-history':
                // Handle chat history accordion change
                break;
            case 'structured-upload':
                setZeroETLStatus('');
                setIsZeroETLProcessing(false);
                setZeroETLProgress(0);
                setZeroETLFileName('');
                setDeleteStatus('');
                setIsDeleting(false);
                setDeleteProgress(0);
                setDeleteFileName('');
                break;
            default:
                break;
        }
    }
  };

  const handleLoadChatHistory = (history) => {
    if (onLoadChatHistory) {
      onLoadChatHistory(history);
    }
  };

  // Add handlers for toggle switches
  const handleRAGToggle = (event) => {
    const isEnabled = event.target.checked;
    setEnableRAG(isEnabled);
    if (import.meta.env.DEV) {
      console.log(`RAG is now ${isEnabled ? 'enabled' : 'disabled'}`);
    }
    enqueueSnackbar(`RAG (Retrieval Augmented Generation) is now ${isEnabled ? 'enabled' : 'disabled'}`, { 
      variant: isEnabled ? 'success' : 'info'
    });
    // Notify parent component
    if (onFeatureToggle) {
      onFeatureToggle('rag', isEnabled);
    }
  };

  const handleMCPToggle = (event) => {
    const isEnabled = event.target.checked;
    setEnableMCP(isEnabled);
    if (import.meta.env.DEV) {
      console.log(`Multi-Channel Prompts is now ${isEnabled ? 'enabled' : 'disabled'}`);
    }
    enqueueSnackbar(`Multi-Channel Prompts is now ${isEnabled ? 'enabled' : 'disabled'}`, { 
      variant: isEnabled ? 'success' : 'info'
    });
    // Notify parent component
    if (onFeatureToggle) {
      onFeatureToggle('mcp', isEnabled);
    }
  };

  const handleKGToggle = (event) => {
    const isEnabled = event.target.checked;
    setEnableKG(isEnabled);
    if (import.meta.env.DEV) {
      console.log(`Knowledge Graphs is now ${isEnabled ? 'enabled' : 'disabled'}`);
    }
    enqueueSnackbar(`Knowledge Graphs is now ${isEnabled ? 'enabled' : 'disabled'}`, { 
      variant: isEnabled ? 'success' : 'info'
    });
    // Notify parent component
    if (onFeatureToggle) {
      onFeatureToggle('kg', isEnabled);
    }
  };

  // Enhanced handleNewThread function
  const handleNewThread = async () => {
    // Check if there are messages to save
    if (messages && messages.length > 0) {
      try {
        // Use a simple title without timestamp since backend adds its own timestamp
        const conversationTitle = `AutoSaved`;
        const userId = user?.userId || 'default-user';
        
        await saveConversation(conversationTitle, messages, userId);
        enqueueSnackbar('Previous conversation saved successfully', { variant: 'success' });
        
        // Call the parent component's onNewThread handler to clear messages
        if (onNewThread) {
          onNewThread();
        }
        
        // Refresh chat histories list
        await loadChatHistories();
        
        // Reload the page to fully reset the app state
        if (import.meta.env.DEV) {
          console.log("LeftPanel: Reloading page");
        }
        window.location.reload();
        
      } catch (error) {
        if (import.meta.env.DEV) {
          console.error('Error saving conversation:', error);
        }
        enqueueSnackbar(`Error saving conversation: ${error.message}`, { variant: 'warning' });
        
        // Still clear the conversation even if save fails
        if (onNewThread) {
          onNewThread();
        }
      }
    } else {
      // If no messages, just call the parent's onNewThread
      if (onNewThread) {
        onNewThread();
      }
    }
  };

  return (
    <StyledDrawer variant="permanent">
      <LogoContainer>
        <img 
          src="/assets/images/talk2datawide.png" 
          alt="Talk2Data Logo" 
          style={{ height: '125px', width: '270px', display: 'block', margin: '0 auto' }}
        />
      </LogoContainer>

      <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', height: '100%' }}>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          fullWidth
          sx={{ 
            mb: 2,
            fontFamily: '"IBM Plex Sans", sans-serif',
            fontWeight: 500,
          }}
          onClick={handleNewThread}
        >
          New Thread
        </Button>
        
        <Button
          variant="contained"
          startIcon={<BarChartIcon />}
          endIcon={<LaunchIcon fontSize="small" />}
          fullWidth
          sx={{ 
            mb: 2,
            fontFamily: '"IBM Plex Sans", sans-serif',
            fontWeight: 500,
            backgroundColor: isVisualizationOpen ? theme.palette.warning.main : theme.palette.success.main,
            '&:hover': {
              backgroundColor: isVisualizationOpen ? theme.palette.warning.dark : theme.palette.success.dark,
            }
          }}
          onClick={() => {
            if (import.meta.env.DEV) {
              console.log("LeftPanel: Launch Visualization button clicked");
            }
            // For toggling closed, no need for mode
            if (isVisualizationOpen) {
              if (import.meta.env.DEV) {
                console.log("LeftPanel: Visualization already open, closing it");
              }
              // Clear any existing mode when closing
              localStorage.removeItem('visualizationMode');
              onToggleVisualization(false);
            } else {
              // For opening, DIRECTLY set builder mode in localStorage
              if (import.meta.env.DEV) {
                console.log("LeftPanel: DIRECT SET localStorage visualizationMode=builder");
              }
              localStorage.setItem('visualizationMode', 'builder');
              
              // Force a small delay to ensure localStorage is set
              setTimeout(() => {
                if (import.meta.env.DEV) {
                  console.log("LeftPanel: Opening visualization with builder mode");
                }
                onToggleVisualization(true, 'builder');
              }, 10);
            }
          }}
        >
          {isVisualizationOpen ? 'Close Visualization' : 'Launch Visualization'}
        </Button>

        <Accordion 
          expanded={expanded === 'library'} 
          onChange={handleAccordionChange('library')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              Library
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <List>
              <ListItem 
                component={Link}
                href="/assets/files/Talk2Data - Sample Prompts.pdf"
                target="_blank"
                rel="noopener noreferrer"
                sx={{ display: 'flex', justifyContent: 'space-between' }}
              >
                <ListItemText 
                  primary="Prompt Templates"
                  primaryTypographyProps={{
                    sx: { fontFamily: '"IBM Plex Sans", sans-serif' }
                  }}
                />
                <DownloadIcon color="primary" fontSize="small" />
              </ListItem>
              <ListItem 
                component={Link}
                href="/assets/files/Talk2Data - Features.pdf"
                target="_blank"
                rel="noopener noreferrer"
                sx={{ display: 'flex', justifyContent: 'space-between' }}
              >
                <ListItemText 
                  primary="Features"
                  primaryTypographyProps={{
                    sx: { fontFamily: '"IBM Plex Sans", sans-serif' }
                  }}
                />
                <DownloadIcon color="primary" fontSize="small" />
              </ListItem>
            </List>
          </AccordionDetails>
        </Accordion>

        <Accordion 
          expanded={expanded === 'structured-upload'} 
          onChange={handleAccordionChange('structured-upload')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              Structured Data (ZeroETL)
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <FileUploadBox 
              component="label"
              sx={{
                opacity: isZeroETLProcessing ? 0.6 : 1,
                pointerEvents: isZeroETLProcessing ? 'none' : 'auto'
              }}
            >
              <input
                type="file"
                hidden
                accept=".csv"
                disabled={isZeroETLProcessing}
                onChange={async (e) => {
                  const file = e.target.files[0];
                  if (!file) return;
                  
                  setIsZeroETLProcessing(true);
                  setZeroETLFileName(file.name);
                  setZeroETLStatus('Uploading file...');
                  setZeroETLProgress(10);
                  
                  try {
                    setZeroETLStatus('Analyzing CSV structure...');
                    setZeroETLProgress(20);
                    
                    // Simulate progress updates
                    setTimeout(() => {
                      setZeroETLStatus('Extracting business entities...');
                      setZeroETLProgress(35);
                    }, 2000);
                    setTimeout(() => {
                      setZeroETLStatus('Creating demo schema view...');
                      setZeroETLProgress(50);
                    }, 4000);
                    setTimeout(() => {
                      setZeroETLStatus('Generating federation views...');
                      setZeroETLProgress(65);
                    }, 6000);
                    setTimeout(() => {
                      setZeroETLStatus('Building analytics views...');
                      setZeroETLProgress(80);
                    }, 8000);
                    setTimeout(() => {
                      setZeroETLStatus('Creating semantic views...');
                      setZeroETLProgress(90);
                    }, 10000);
                    setTimeout(() => {
                      setZeroETLStatus('Updating knowledge graph...');
                      setZeroETLProgress(95);
                    }, 12000);
                    setTimeout(() => {
                      setZeroETLStatus('Finalizing views...');
                      setZeroETLProgress(98);
                    }, 14000);
                    
                    const result = await uploadZeroETL(file, '', modelType, modelName);
                    
                    setZeroETLStatus('Processing completed successfully!');
                    setZeroETLProgress(100);
                    enqueueSnackbar(result.message || 'ZeroETL processing completed', { variant: 'success' });
                    
                    // Show details about created views
                    if (result.views_created && result.views_created.length > 0) {
                      const viewDetails = result.views_created.map(view => 
                        `${view.schema}.${view.view_name} (${view.type})`
                      ).join(', ');
                      enqueueSnackbar(`Created views: ${viewDetails}`, { variant: 'info' });
                    }
                  } catch (err) {
                    setZeroETLStatus('Processing failed');
                    setZeroETLProgress(0);
                    enqueueSnackbar(err.message || 'ZeroETL upload failed', { variant: 'error' });
                  } finally {
                    setIsZeroETLProcessing(false);
                    // Clear status after 5 seconds
                    setTimeout(() => {
                      setZeroETLStatus('');
                      setZeroETLProgress(0);
                      setZeroETLFileName('');
                    }, 5000);
                  }
                }}
              />
              {isZeroETLProcessing ? (
                <CircularProgress sx={{ fontSize: 40, mb: 1 }} />
              ) : (
                <CloudUploadIcon sx={{ fontSize: 40, mb: 1 }} />
              )}
              <Typography>
                {isZeroETLProcessing ? 'Processing CSV...' : 'Drop CSV for ZeroETL Processing'}
              </Typography>
              <Typography variant="caption" color="textSecondary">
                Creates intelligent views across demo, federation, analytics, and semantic layers
              </Typography>
            </FileUploadBox>
            
            {/* ZeroETL Processing Status */}
            {zeroETLStatus && (
              <Box sx={{ mt: 2, p: 2, bgcolor: 'background.paper', borderRadius: 1, border: '1px solid', borderColor: 'divider' }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  {isZeroETLProcessing && <CircularProgress size={16} />}
                  <Box>
                    <Typography 
                      variant="body2" 
                      color={zeroETLStatus.includes('failed') ? 'error' : 'primary'}
                      sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
                    >
                      {zeroETLStatus}
                    </Typography>
                    {zeroETLFileName && (
                      <Typography variant="caption" color="textSecondary" sx={{ display: 'block' }}>
                        Processing: {zeroETLFileName}
                      </Typography>
                    )}
                  </Box>
                </Box>
                
                {/* Progress Bar */}
                {isZeroETLProcessing && zeroETLProgress > 0 && (
                  <Box sx={{ mb: 1 }}>
                    <LinearProgress 
                      variant="determinate" 
                      value={zeroETLProgress} 
                      sx={{ 
                        height: 6, 
                        borderRadius: 3,
                        backgroundColor: 'rgba(0,0,0,0.1)',
                        '& .MuiLinearProgress-bar': {
                          borderRadius: 3,
                        }
                      }} 
                    />
                    <Typography variant="caption" color="textSecondary" sx={{ mt: 0.5, display: 'block' }}>
                      {zeroETLProgress}% complete
                    </Typography>
                  </Box>
                )}
                
                {isZeroETLProcessing && (
                  <Typography variant="caption" color="textSecondary" sx={{ display: 'block' }}>
                    This may take 30-60 seconds depending on file size and complexity...
                  </Typography>
                )}
              </Box>
            )}

            <Button
              variant="outlined"
              fullWidth
              sx={{ mt: 2, fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}
              onClick={async () => {
                try {
                  const catalog = await getDuckDBCatalog();
                  setDuckDBCatalog(catalog);
                  setShowCatalogDialog(true);
                  enqueueSnackbar(`DuckDB Catalog Loaded`, { variant: 'success' });
                } catch (err) {
                  enqueueSnackbar(err.message || 'Failed to load catalog', { variant: 'error' });
                }
              }}
            >
              View DuckDB Catalog
            </Button>

            <Button
              variant="outlined"
              fullWidth
              sx={{ mt: 1, fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}
              onClick={async () => {
                try {
                  const catalog = await getDuckDBCatalog();
                  setDuckDBCatalog(catalog);
                  setShowFileManagerDialog(true);
                  enqueueSnackbar(`File Manager Loaded`, { variant: 'success' });
                } catch (err) {
                  enqueueSnackbar(err.message || 'Failed to load file manager', { variant: 'error' });
                }
              }}
            >
              Manage Files
            </Button>
          </AccordionDetails>
        </Accordion>

        <Accordion 
          expanded={expanded === 'model-selection'} 
          onChange={handleAccordionChange('model-selection')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              Model Selection
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              {isModelLoading ? (
                <Typography sx={{ textAlign: 'center', py: 2 }}>Loading models...</Typography>
              ) : (
                <>
              <FormControl fullWidth>
                <InputLabel sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}>
                      Model Provider
                </InputLabel>
                <Select
                      value={pendingModelType}
                      label="Model Provider"
                      onChange={(e) => handleModelTypeChange(e.target.value)}
                      disabled={false}
                  sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
                >
                      {Object.keys(availableModels).map((type) => (
                    <MenuItem key={type} value={type}>
                      {type}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <FormControl fullWidth>
                <InputLabel sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}>
                  Model Name
                </InputLabel>
                <Select
                      value={pendingModelName}
                  label="Model Name"
                      onChange={(e) => handleModelNameChange(e.target.value)}
                      disabled={false}
                  sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
                >
                      {availableModels[pendingModelType] && Array.isArray(availableModels[pendingModelType]) ? (
                        availableModels[pendingModelType].map((model) => (
                    <MenuItem key={model} value={model}>
                      {model}
                    </MenuItem>
                        ))
                      ) : (
                        <MenuItem disabled>No models available</MenuItem>
                      )}
                </Select>
              </FormControl>

                  {/* Current Model Information */}
                  <Paper sx={{ p: 1.5, mt: 2, bgcolor: theme.palette.background.paper, borderRadius: 1 }}>
                    <Typography variant="subtitle2" gutterBottom sx={{ fontWeight: 'bold', borderBottom: `1px solid ${theme.palette.divider}`, pb: 0.5 }}>
                      Current Model
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                      <ModelTypeLabel>
                        <Typography component="span" sx={{ fontWeight: 'bold', fontSize: '0.875rem' }}>
                          Provider:
                        </Typography>
                        <Typography component="span" sx={{ fontSize: '0.875rem' }}>
                          {modelType}
                        </Typography>
                      </ModelTypeLabel>
                      
                      <ModelTypeLabel>
                        <Typography component="span" sx={{ fontWeight: 'bold', fontSize: '0.875rem' }}>
                          Model Name:
                        </Typography>
                        <Typography component="span" sx={{ fontSize: '0.875rem' }}>
                          {modelName}
                        </Typography>
                      </ModelTypeLabel>
                    </Box>
                  </Paper>

                  {/* Debug information - keep this for troubleshooting */}
                  <Box sx={{ mt: 1, p: 1, bgcolor: 'rgba(0,0,0,0.03)', fontSize: '0.75rem', display: 'none' }}>
                    <div>Current Provider: {modelType}</div>
                    <div>Current Model: {modelName}</div>
                    <div>Pending Provider: {pendingModelType}</div>
                    <div>Pending Model: {pendingModelName}</div>
                    <div>Available Providers: {Object.keys(availableModels).join(', ')}</div>
                    <div>Available Models for {pendingModelType}: {
                      availableModels[pendingModelType] && Array.isArray(availableModels[pendingModelType]) 
                        ? availableModels[pendingModelType].join(', ') 
                        : 'None'
                    }</div>
                  </Box>

                  <Button
                    variant="contained"
                    color="primary"
                    fullWidth
                    onClick={handleConfirmModel}
                    disabled={!pendingModelName || (pendingModelType === modelType && pendingModelName === modelName)}
                    startIcon={<CheckCircleIcon />}
                    sx={{ 
                      mt: 2,
                      fontFamily: '"IBM Plex Sans", sans-serif',
                      fontWeight: 500,
                    }}
                  >
                    Apply Model Selection
                  </Button>
                </>
              )}
            </Box>
          </AccordionDetails>
        </Accordion>

        <Accordion 
          expanded={expanded === 'file-upload'} 
          onChange={handleAccordionChange('file-upload')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              File Upload
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <FileUploadBox component="label">
              <input
                type="file"
                hidden
                accept=".csv,.xlsx,.xls,.ppt,.pptx,.doc,.docx,.pdf,.txt,.jpg,.jpeg,.png,.html,.md"
                onChange={handleFileUpload}
                multiple
              />
              <CloudUploadIcon sx={{ fontSize: 40, mb: 1 }} />
              <Typography>Drag and drop files here</Typography>
              <Typography variant="caption" color="textSecondary">
                Supported formats: CSV, Excel, PowerPoint, Word, PDF, TXT, Images, HTML, Markdown
              </Typography>
            </FileUploadBox>
            <Button
              variant="contained"
              component="label"
              startIcon={<CloudUploadIcon />}
              fullWidth
              sx={{ 
                mt: 2,
                fontFamily: '"IBM Plex Sans", sans-serif',
                fontWeight: 500,
              }}
            >
              Upload File
              <input
                type="file"
                hidden
                accept=".csv,.xlsx,.xls,.ppt,.pptx,.doc,.docx,.pdf,.txt,.jpg,.jpeg,.png,.html,.md"
                onChange={handleFileUpload}
                multiple
              />
            </Button>
            
            {/* Upload Status */}
            {uploadStatus && (
              <Typography 
                variant="caption" 
                color="primary" 
                sx={{ 
                  mt: 1,
                  fontFamily: '"IBM Plex Sans", sans-serif',
                }}
              >
                {uploadStatus}
              </Typography>
            )}

            {/* Uploaded Files List */}
            {uploadedFiles.length > 0 && (
              <Box sx={{ mt: 2 }}>
                <Typography 
                  variant="subtitle2" 
                  sx={{ 
                    fontFamily: '"IBM Plex Sans", sans-serif',
                    fontWeight: 500,
                    mb: 1
                  }}
                >
                  Uploaded Files:
                </Typography>
                <List dense>
                  {uploadedFiles.map((file, index) => (
                    <ListItem 
                      key={index}
                      sx={{ 
                        py: 0.5,
                        borderBottom: '1px solid',
                        borderColor: 'divider',
                        '&:last-child': {
                          borderBottom: 'none'
                        }
                      }}
                    >
                      <ListItemText
                        primary={
                          <Typography 
                            variant="body2"
                            sx={{ 
                              fontFamily: '"IBM Plex Sans", sans-serif',
                              color: file.status === 'success' ? 'success.main' : 'error.main'
                            }}
                          >
                            {file.name}
                          </Typography>
                        }
                        secondary={
                          <Typography 
                            variant="caption"
                            sx={{ 
                              fontFamily: '"IBM Plex Sans", sans-serif',
                              color: file.status === 'success' ? 'success.main' : 'error.main'
                            }}
                          >
                            {file.size.toLocaleString()} bytes
                          </Typography>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}
          </AccordionDetails>
        </Accordion>

        <Accordion 
          expanded={expanded === 'data-store'} 
          onChange={handleAccordionChange('data-store')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              Data Store
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <FormGroup sx={{ mb: 2 }}>
              <FormControlLabel 
                control={
                  <Switch 
                    checked={enableRAG} 
                    onChange={handleRAGToggle} 
                    color="primary"
                  />
                } 
                label={
                  <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}>
                    Enable RAG
                  </Typography>
                }
              />
              <Tooltip title="Model Control Protocol - Feature coming soon" placement="right">
                <FormControlLabel 
                  disabled
                  control={
                    <Switch 
                      checked={enableMCP} 
                      onChange={handleMCPToggle} 
                      color="primary"
                      disabled
                    />
                  } 
                  label={
                    <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}>
                      Enable MCP
                    </Typography>
                  }
                />
              </Tooltip>
              <Tooltip title="Knowledge Graphs integration - Enhanced intent classification and hybrid queries" placement="right">
                <FormControlLabel 
                  control={
                    <Switch 
                      checked={enableKG} 
                      onChange={handleKGToggle} 
                      color="primary"
                    />
                  } 
                  label={
                    <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}>
                      Enable Knowledge Graphs
                    </Typography>
                  }
                />
              </Tooltip>
            </FormGroup>
            
            <Divider sx={{ my: 1 }} />
            
            <Button
              variant="outlined"
              startIcon={<RefreshIcon />}
              fullWidth
              onClick={handleRefreshDataStore}
              sx={{ 
                fontFamily: '"IBM Plex Sans", sans-serif',
                fontWeight: 500,
                mb: 1
              }}
            >
              Refresh MyDataStore
            </Button>
            {processingStatus && (
              <Typography 
                variant="caption" 
                color="primary" 
                sx={{ 
                  display: 'block',
                  textAlign: 'center',
                  mt: 0.5,
                  mb: 1,
                  fontFamily: '"IBM Plex Sans", sans-serif',
                }}
              >
                {processingStatus}
              </Typography>
            )}

            <Button
              variant="outlined"
              color="error"
              startIcon={<DeleteIcon />}
              fullWidth
              onClick={handleClearDataStore}
              sx={{ 
                fontFamily: '"IBM Plex Sans", sans-serif',
                fontWeight: 500,
              }}
            >
              Clear MyDataStore
            </Button>
            {clearingStatus && (
              <Typography 
                variant="caption" 
                color={clearingStatus.startsWith('Error:') || clearingStatus === 'Clear operation cancelled.' ? 'error' : 'primary'}
                sx={{ 
                  display: 'block',
                  textAlign: 'center',
                  mt: 0.5,
                  fontFamily: '"IBM Plex Sans", sans-serif',
                }}
              >
                {clearingStatus}
              </Typography>
            )}
          </AccordionDetails>
        </Accordion>

        <Accordion 
          expanded={expanded === 'chat-history'} 
          onChange={handleAccordionChange('chat-history')}
          sx={{ mb: 1 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}>
              Conversation History
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {chatHistories.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  No saved conversation histories
                </Typography>
              ) : (
                chatHistories.map((history, index) => {
                  // Extract datetime from filename if available
                  let datetime = history.updated_at;
                  if (history.filename) {
                    const parts = history.filename.split('-');
                    if (parts.length >= 3) {
                      // Last part contains the datetime (before .json extension)
                      const datePart = parts[parts.length - 2] + '-' + parts[parts.length - 1].replace('.json', '');
                      // Format: YYYYMMDD-HHMMSS
                      if (/^\d{8}-\d{6}/.test(datePart)) {
                        const year = datePart.substring(0, 4);
                        const month = datePart.substring(4, 6);
                        const day = datePart.substring(6, 8);
                        const hour = datePart.substring(9, 11);
                        const minute = datePart.substring(11, 13);
                        const second = datePart.substring(13, 15);
                        datetime = `${year}-${month}-${day} ${hour}:${minute}:${second}`;
                      }
                    }
                  }
                  
                  return (
                    <Tooltip 
                      key={index}
                      title={`Saved on ${new Date(history.updated_at || datetime).toLocaleString()}`}
                      placement="right"
                    >
                      <Paper
                        sx={{
                          p: 1,
                          cursor: 'pointer',
                          '&:hover': {
                            bgcolor: 'action.hover'
                          },
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center'
                        }}
                      >
                        <Box
                          onClick={() => handleLoadChatHistory(history)}
                          sx={{ flexGrow: 1 }}
                        >
                          <Typography variant="subtitle2" noWrap>
                            {history.title}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {new Date(history.updated_at || datetime).toLocaleDateString()}
                          </Typography>
                        </Box>
                        <IconButton 
                          size="small" 
                          onClick={(e) => {
                            e.stopPropagation();
                            // Create a JSON blob and trigger download
                            const blob = new Blob([JSON.stringify(history, null, 2)], { type: 'application/json' });
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = history.filename || `${user.userId}-${history.title}-${new Date().toISOString().replace(/:/g, '-')}.json`;
                            document.body.appendChild(a);
                            a.click();
                            document.body.removeChild(a);
                            URL.revokeObjectURL(url);
                          }}
                          title="Download conversation"
                        >
                          <DownloadIcon color="primary" fontSize="small"/>
                        </IconButton>
                      </Paper>
                    </Tooltip>
                  );
                })
              )}
            </Box>
          </AccordionDetails>
        </Accordion>

        <Box sx={{ mt: 'auto', pt: 2 }}>
          <Paper sx={{ p: 2, bgcolor: 'background.paper' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
              <PersonIcon sx={{ mr: 1 }} />
              <Typography 
                variant="subtitle2"
                sx={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 600 }}
              >
                {user.fullName}
              </Typography>
            </Box>
            <Typography 
              variant="caption" 
              color="textSecondary" 
              display="block"
              sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
            >
              Logged in: {new Date().toLocaleString()}
            </Typography>
            <Button
              variant="outlined"
              color="error"
              startIcon={<LogoutIcon />}
              fullWidth
              onClick={onLogout}
              sx={{ 
                mt: 1,
                fontFamily: '"IBM Plex Sans", sans-serif',
                fontWeight: 500,
              }}
            >
              Logout
            </Button>
          </Paper>
        </Box>
      </Box>

      <Dialog
        open={isClearConfirmOpen}
        onClose={handleCloseClearConfirm}
        aria-labelledby="alert-dialog-title"
        aria-describedby="alert-dialog-description"
      >
        <DialogTitle id="alert-dialog-title">
          {"Talk2Data Confirmation"}
        </DialogTitle>
        <DialogContent>
          <DialogContentText id="alert-dialog-description">
            Are you sure you want to permanently delete all files in your Uploads and Docs folders? This action cannot be undone.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseClearConfirm} color="primary">
            Cancel
          </Button>
          <Button onClick={confirmClearDataStore} color="error" autoFocus>
            Confirm Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* DuckDB Catalog Dialog */}
      <Dialog 
        open={showCatalogDialog} 
        onClose={() => setShowCatalogDialog(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>DuckDB Catalog</DialogTitle>
        <DialogContent>
          {duckDBCatalog && duckDBCatalog.schemas ? (
            <Box>
              {duckDBCatalog.schemas.map((schema, schemaIndex) => (
                <Accordion key={schemaIndex} sx={{ mb: 1 }}>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Typography variant="h6">
                      {schema.name} ({schema.tables?.length || 0} tables)
                    </Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    {schema.tables && schema.tables.length > 0 ? (
                      schema.tables.map((table, tableIndex) => (
                        <Accordion key={tableIndex} sx={{ mb: 1 }}>
                          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                            <Typography variant="subtitle1">
                              {table.name} ({table.columns?.length || 0} columns)
                            </Typography>
                          </AccordionSummary>
                          <AccordionDetails>
                            {table.columns && table.columns.length > 0 ? (
                              <List dense>
                                {table.columns.map((column, colIndex) => (
                                  <ListItem key={colIndex}>
                                    <ListItemText 
                                      primary={column.name}
                                      secondary={column.type}
                                    />
                                  </ListItem>
                                ))}
                              </List>
                            ) : (
                              <Typography variant="body2" color="textSecondary">
                                No columns found
                              </Typography>
                            )}
                          </AccordionDetails>
                        </Accordion>
                      ))
                    ) : (
                      <Typography variant="body2" color="textSecondary">
                        No tables found in this schema
                      </Typography>
                    )}
                  </AccordionDetails>
                </Accordion>
              ))}
            </Box>
          ) : (
            <Typography>No catalog data available</Typography>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowCatalogDialog(false)}>Close</Button>
        </DialogActions>
      </Dialog>

      {/* File Manager Dialog */}
      <Dialog 
        open={showFileManagerDialog} 
        onClose={() => setShowFileManagerDialog(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>File Manager</DialogTitle>
        <DialogContent>
          {duckDBCatalog && duckDBCatalog.schemas ? (
            <Box>
              <Typography variant="h6" sx={{ mb: 2 }}>Discovered Data Sources</Typography>
              
              {/* File Deletion Status */}
              {deleteStatus && (
                <Box sx={{ mb: 3, p: 2, bgcolor: 'background.paper', borderRadius: 1, border: '1px solid', borderColor: 'divider' }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                    {isDeleting && <CircularProgress size={16} />}
                    <Box>
                      <Typography 
                        variant="body2" 
                        color={deleteStatus.includes('failed') ? 'error' : 'primary'}
                        sx={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
                      >
                        {deleteStatus}
                      </Typography>
                      {deleteFileName && (
                        <Typography variant="caption" color="textSecondary" sx={{ display: 'block' }}>
                          Deleting: {deleteFileName}
                        </Typography>
                      )}
                    </Box>
                  </Box>
                  
                  {/* Progress Bar */}
                  {isDeleting && deleteProgress > 0 && (
                    <Box sx={{ mb: 1 }}>
                      <LinearProgress 
                        variant="determinate" 
                        value={deleteProgress} 
                        sx={{ 
                          height: 6, 
                          borderRadius: 3,
                          backgroundColor: 'rgba(0,0,0,0.1)',
                          '& .MuiLinearProgress-bar': {
                            borderRadius: 3,
                          }
                        }} 
                      />
                      <Typography variant="caption" color="textSecondary" sx={{ mt: 0.5, display: 'block' }}>
                        {deleteProgress}% complete
                      </Typography>
                    </Box>
                  )}
                  
                  {isDeleting && (
                    <Typography variant="caption" color="textSecondary" sx={{ display: 'block' }}>
                      This may take a few seconds to complete...
                    </Typography>
                  )}
                </Box>
              )}
              
              {/* Demo Schema Files */}
              {duckDBCatalog.schemas.find(s => s.name === 'demo') && (
                <Box sx={{ mb: 3 }}>
                  <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 'bold' }}>
                    CSV Files (demo_data/)
                  </Typography>
                  {duckDBCatalog.schemas.find(s => s.name === 'demo').tables.map((table, index) => (
                    <Paper key={index} sx={{ p: 2, mb: 1, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Box>
                        <Typography variant="body1">{table.name}.csv</Typography>
                        <Typography variant="caption" color="textSecondary">
                          {table.columns?.length || 0} columns
                        </Typography>
                      </Box>
                      <Button 
                        variant="outlined" 
                        color="error" 
                        size="small"
                        startIcon={isDeleting && deleteFileName === `${table.name}.csv` ? <CircularProgress size={16} /> : <DeleteIcon />}
                        disabled={isDeleting}
                        onClick={async () => {
                          if (window.confirm(`Are you sure you want to delete ${table.name}.csv? This action cannot be undone.`)) {
                            setIsDeleting(true);
                            setDeleteFileName(`${table.name}.csv`);
                            setDeleteStatus('Preparing to delete file...');
                            setDeleteProgress(10);
                            
                            try {
                              setDeleteStatus('Removing file from filesystem...');
                              setDeleteProgress(30);
                              
                              setTimeout(() => {
                                setDeleteStatus('Dropping database views...');
                                setDeleteProgress(60);
                              }, 1000);
                              
                              setTimeout(() => {
                                setDeleteStatus('Cleaning up demo schema...');
                                setDeleteProgress(80);
                              }, 2000);
                              
                              setTimeout(() => {
                                setDeleteStatus('Removing related views...');
                                setDeleteProgress(90);
                              }, 3000);
                              
                              await deleteStructuredFile(`${table.name}.csv`);
                              
                              setDeleteStatus('File deleted successfully!');
                              setDeleteProgress(100);
                              enqueueSnackbar(`${table.name}.csv deleted successfully`, { variant: 'success' });
                              
                              // Refresh the catalog
                              const catalog = await getDuckDBCatalog();
                              setDuckDBCatalog(catalog);
                              
                            } catch (err) {
                              setDeleteStatus('Deletion failed');
                              setDeleteProgress(0);
                              enqueueSnackbar(err.message || 'Failed to delete file', { variant: 'error' });
                            } finally {
                              setIsDeleting(false);
                              // Clear status after 3 seconds
                              setTimeout(() => {
                                setDeleteStatus('');
                                setDeleteProgress(0);
                                setDeleteFileName('');
                              }, 3000);
                            }
                          }
                        }}
                      >
                        {isDeleting && deleteFileName === `${table.name}.csv` ? 'Deleting...' : 'Delete'}
                      </Button>
                    </Paper>
                  ))}
                </Box>
              )}

              {/* Other Schemas */}
              {duckDBCatalog.schemas.filter(s => s.name !== 'demo' && s.name !== 'information_schema' && s.name !== 'pg_catalog' && s.name !== 'main').map((schema, schemaIndex) => (
                <Box key={schemaIndex} sx={{ mb: 2 }}>
                  <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 'bold' }}>
                    {schema.name} Schema
                  </Typography>
                  {schema.tables && schema.tables.map((table, tableIndex) => (
                    <Paper key={tableIndex} sx={{ p: 2, mb: 1 }}>
                      <Typography variant="body1">{table.name}</Typography>
                      <Typography variant="caption" color="textSecondary">
                        {table.columns?.length || 0} columns
                      </Typography>
                    </Paper>
                  ))}
                </Box>
              ))}
            </Box>
          ) : (
            <Typography>No file data available</Typography>
          )}
        </DialogContent>
        <DialogActions>
          <Button 
            onClick={async () => {
              try {
                const catalog = await getDuckDBCatalog();
                setDuckDBCatalog(catalog);
                enqueueSnackbar('File Manager refreshed', { variant: 'success' });
              } catch (err) {
                enqueueSnackbar(err.message || 'Failed to refresh catalog', { variant: 'error' });
              }
            }}
            startIcon={<RefreshIcon />}
            disabled={isDeleting}
          >
            Refresh
          </Button>
          <Button onClick={() => setShowFileManagerDialog(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </StyledDrawer>
  );
};

export default LeftPanel; 