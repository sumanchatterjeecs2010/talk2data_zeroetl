import React, { useState, useEffect } from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  IconButton,
  Typography,
  Button,
  useTheme
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import ChartSelector from './components/ChartSelector';
import JsonChartViewer from './components/JsonChartViewer';
import './components/ChartStyle.css';
import './App.css';

// Define the props interface for TypeScript
interface VisualizationAppProps {
  onClose: () => void;
  activeMode?: string;
}

function VisualizationApp({ onClose, activeMode }: VisualizationAppProps) {
  const theme = useTheme(); // Use theme from context
  const mode = theme.palette.mode;
  
  // Wrap log in conditional
  if (import.meta.env.DEV) {
    console.log("VisualizationApp [RENDER] with activeMode:", activeMode);
  }
  
  // Manually resolve which view to show based on very clear logic
  let initialView = 'builder'; // Default
  
  // 1. If activeMode prop is provided, it has highest priority
  if (activeMode) {
    initialView = activeMode;
    // Wrap log in conditional
    if (import.meta.env.DEV) {
      console.log("VisualizationApp [PRIORITY 1] Using activeMode prop:", activeMode);
    }
  } 
  // 2. Otherwise check localStorage
  else {
    const storedMode = localStorage.getItem('visualizationMode');
    if (storedMode) {
      initialView = storedMode;
      // Wrap log in conditional
      if (import.meta.env.DEV) {
        console.log("VisualizationApp [PRIORITY 2] Using localStorage:", storedMode);
      }
      localStorage.removeItem('visualizationMode'); // Clean up
    } 
    // 3. Check for chart data which implies jsonImport mode
    else if (localStorage.getItem('visualizationData')) {
      initialView = 'jsonImport';
      // Wrap log in conditional
      if (import.meta.env.DEV) {
        console.log("VisualizationApp [PRIORITY 3] Using jsonImport due to visualizationData");
      }
    }
    // 4. Check URL parameters
    else {
      const urlParams = new URLSearchParams(window.location.search);
      if (urlParams.get('mode') === 'import') {
        initialView = 'jsonImport';
        // Wrap log in conditional
        if (import.meta.env.DEV) {
          console.log("VisualizationApp [PRIORITY 4] Using jsonImport due to URL param");
        }
      } else {
        // Wrap log in conditional
        if (import.meta.env.DEV) {
          console.log("VisualizationApp [DEFAULT] Using builder mode");
        }
      }
    }
  }
  
  // State to manage the active view
  const [activeView, setActiveView] = useState(initialView);
  
  // Effect to update activeView when activeMode prop changes
  useEffect(() => {
    if (activeMode) {
      // Wrap log in conditional
      if (import.meta.env.DEV) {
        console.log("VisualizationApp [EFFECT] activeMode prop changed to:", activeMode);
      }
      setActiveView(activeMode);
    }
  }, [activeMode]);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', bgcolor: 'background.paper' }}>
      <AppBar
        position="static"
        elevation={1}
        sx={{
          backgroundColor: theme.palette.mode === 'dark' ? '#1e1e1e' : '#f8f9fa',
          color: theme.palette.text.primary,
          borderBottom: theme.palette.mode === 'dark' ? '1px solid #333' : '1px solid #e0e0e0',
          py: 0.5,
        }}
      >
        <Toolbar sx={{ justifyContent: 'center', minHeight: '56px', position: 'relative' }}>
          <IconButton
            edge="start"
            color="inherit"
            onClick={onClose}
            aria-label="close"
            sx={{ position: 'absolute', left: 16 }}
            title="Close Visualization"
          >
            <CloseIcon />
          </IconButton>

          <Typography
            variant="h6"
            component="h1"
            sx={{
              fontWeight: 'bold',
              color: 'inherit',
            }}
          >
            Visualization Module
          </Typography>

          <Box sx={{ position: 'absolute', right: 16 }}>
            <Button
              onClick={() => setActiveView('builder')}
              disabled={activeView === 'builder'}
              sx={{ color: 'inherit', mr: 1 }}
            >
              Chart Builder
            </Button>
            <Button
              onClick={() => setActiveView('jsonImport')}
              disabled={activeView === 'jsonImport'}
              sx={{ color: 'inherit' }}
            >
              JSON Import
            </Button>
          </Box>
        </Toolbar>
      </AppBar>

      <Box sx={{ 
        flexGrow: 1, 
        height: 'calc(100% - 64px)', 
        width: '100%', 
        overflowY: 'auto', 
        p: 2,
        minHeight: '600px'
      }}>
        {activeView === 'builder' && <ChartSelector themeMode={mode} />}
        {activeView === 'jsonImport' && <JsonChartViewer themeMode={mode} />}
      </Box>
    </Box>
  );
}

export default VisualizationApp;
