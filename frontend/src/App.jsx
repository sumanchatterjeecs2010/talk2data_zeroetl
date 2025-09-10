import React, { useState, useMemo } from 'react';
import { Box } from '@mui/material';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Login from './components/Login';
import { saveConversation } from './services/api';

// Using fonts from public/assets/fonts instead of npm packages
// The fonts are loaded via the <link> tag in index.html

const ProtectedRoute = ({ user, children }) => {
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return children;
};

function App() {
  const [mode, setMode] = useState(() => {
    const savedUser = localStorage.getItem('user');
    return savedUser ? 'dark' : 'light';
  });
  const [user, setUser] = useState(() => {
    const savedUser = localStorage.getItem('user');
    return savedUser ? JSON.parse(savedUser) : null;
  });
  const [isVisualizationDialogOpen, setIsVisualizationDialogOpen] = useState(false);
  const [visualizationMode, setVisualizationMode] = useState('builder');
  const [messages, setMessages] = useState([]);
  const [modelInfo, setModelInfo] = useState({
    modelType: 'openai',
    modelName: 'gpt-4o'
  });
  const [featureFlags, setFeatureFlags] = useState({
    rag: false,
    mcp: false,
    kg: false
  });

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode,
          primary: {
            main: '#007AFF',
          },
          background: {
            default: mode === 'dark' ? '#121212' : '#f8f9fa',
            paper: mode === 'dark' ? '#1e1e1e' : '#ffffff',
          },
          appBar: {
            defaultBg: mode === 'dark' ? '#1e1e1e' : '#f8f9fa',
          },
          drawer: {
            defaultBg: mode === 'dark' ? '#1e1e1e' : '#f8f9fa',
          },
        },
        typography: {
          fontFamily: '"IBM Plex Sans", "IBM Plex Serif", sans-serif',
          code: {
            fontFamily: '"Roboto Mono", monospace',
          },
        },
        components: {
          MuiCssBaseline: {
            styleOverrides: `
              /* Google fonts can also be imported here as an alternative */
              body {
                font-family: 'IBM Plex Sans', sans-serif;
              }
            `,
          },
          MuiAppBar: {
            styleOverrides: {
              root: {
                backgroundColor: mode === 'dark' ? '#1e1e1e' : '#f8f9fa',
                color: mode === 'dark' ? '#ffffff' : '#000000',
                borderBottom: mode === 'dark' ? '1px solid #333' : '1px solid #e0e0e0',
              },
            },
          },
          MuiDrawer: {
            styleOverrides: {
              paper: {
                backgroundColor: mode === 'dark' ? '#1e1e1e' : '#f8f9fa',
                borderRight: mode === 'dark' ? '1px solid #333' : '1px solid #e0e0e0',
              },
            },
          },
          MuiPaper: {
            styleOverrides: {
              root: {
                backgroundImage: 'none',
                boxShadow: mode === 'dark' 
                  ? '0px 2px 4px rgba(0,0,0,0.2)' 
                  : '0px 2px 4px rgba(0,0,0,0.05)',
              },
            },
          },
        },
      }),
    [mode]
  );

  const toggleColorMode = () => {
    setMode((prevMode) => (prevMode === 'light' ? 'dark' : 'light'));
  };

  const handleLogin = (userData) => {
    setUser(userData);
    setMode('dark');
    localStorage.setItem('user', JSON.stringify(userData));
  };

  const handleCloseVisualizationDialog = () => {
    setIsVisualizationDialogOpen(false);
  };

  const handleLogout = () => {
    handleCloseVisualizationDialog();
    setUser(null);
    setMode('light');
    localStorage.removeItem('user');
  };

  const handleToggleVisualizationDialog = (value, mode) => {
    if (import.meta.env.DEV) { 
      console.log("App: handleToggleVisualizationDialog called with", { value, mode, current: isVisualizationDialogOpen });
    }
    
    // Calculate new dialog state
    const newDialogState = value !== undefined ? value : !isVisualizationDialogOpen;
    
    // CRITICAL FIX: Set the visualization mode state DIRECTLY in App.jsx
    if (mode) {
      if (import.meta.env.DEV) { 
        console.log(`App: Setting visualizationMode state to "${mode}"`);
      }
      setVisualizationMode(mode);
    }
    
    // Set localStorage for backwards compatibility with direct loading
    if (newDialogState === true && mode) {
      localStorage.setItem('visualizationMode', mode);
    } else {
      localStorage.removeItem('visualizationMode'); 
    }
    
    // Update dialog state
    setIsVisualizationDialogOpen(newDialogState);
  };

  const handleNewThread = async () => {
    handleCloseVisualizationDialog();
    
    if (messages && messages.length > 0) {
      try {
        const conversationTitle = `AutoSaved`;
        const userId = user?.userId || 'default-user';
        
        await saveConversation(conversationTitle, messages, userId);
        if (import.meta.env.DEV) { 
          console.log('Previous conversation saved successfully via App.jsx');
        }
        
        setMessages([]);
        
        window.location.reload(); 
        
      } catch (error) {
        if (import.meta.env.DEV) { 
          console.error('Error saving conversation from App.jsx:', error);
        }
        
        setMessages([]); 
      }
    } else {
      setMessages([]); 
    }
  };

  const handleModelChange = (newModelInfo) => {
    if (import.meta.env.DEV) { 
      console.log('Model changed in App:', newModelInfo);
    }
    setModelInfo({
      modelType: newModelInfo.modelType,
      modelName: newModelInfo.modelName
    });
  };
  
  const handleFeatureToggle = (feature, isEnabled) => {
    if (import.meta.env.DEV) { 
      console.log(`Feature ${feature} toggled in App to ${isEnabled}`);
    }
    setFeatureFlags(prev => ({
      ...prev,
      [feature]: isEnabled
    }));
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Routes>
        <Route 
          path="/login" 
          element={user ? <Navigate to="/" /> : <Login onLogin={handleLogin} />} 
        />
        <Route 
          path="/" 
          element={
            <ProtectedRoute user={user}>
              <Layout 
                user={user} 
                onLogout={handleLogout}
                onToggleColorMode={toggleColorMode}
                isVisualizationDialogOpen={isVisualizationDialogOpen}
                onToggleVisualizationDialog={handleToggleVisualizationDialog}
                onCloseVisualizationDialog={handleCloseVisualizationDialog}
                messages={messages}
                onMessagesChange={setMessages}
                modelInfo={modelInfo}
                onModelChange={handleModelChange}
                featureFlags={featureFlags}
                onFeatureToggle={handleFeatureToggle}
                onNewThread={handleNewThread}
                visualizationMode={visualizationMode}
              />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to={user ? "/" : "/login"} />} /> 
      </Routes>
    </ThemeProvider>
  );
}

export default App; 