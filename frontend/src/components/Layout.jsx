import React, { useEffect } from 'react';
import { Box, CssBaseline, useTheme, Modal, Paper } from '@mui/material';
import LeftPanel from './LeftPanel';
import Header from './Header';
import MainPanel from './MainPanel';
import VisualizationApp from '../visualization/VisualizationApp';

const Layout = ({ 
  onToggleColorMode, 
  user, 
  onLogout, 
  isVisualizationDialogOpen, 
  onToggleVisualizationDialog,
  onCloseVisualizationDialog,
  messages,
  onMessagesChange, 
  modelInfo,
  onModelChange,
  featureFlags,
  onFeatureToggle,
  onNewThread,
  visualizationMode
}) => {
  const theme = useTheme();

  const drawerWidth = 300;
  const headerHeight = 64;

  // Make toggleVisualization available globally
  useEffect(() => {
    window.toggleVisualization = (open, mode) => {
      if (import.meta.env.DEV) {
        console.log("Layout: toggleVisualization called with", { open, mode });
      }
      
      // ALWAYS set the mode directly in localStorage FIRST for compatibility
      if (mode) {
        if (import.meta.env.DEV) {
          console.log(`Layout: DIRECTLY setting visualizationMode="${mode}" in localStorage`);
        }
        localStorage.setItem('visualizationMode', mode);
      } else {
        if (import.meta.env.DEV) {
          console.log("Layout: Removing visualizationMode from localStorage");
        }
        localStorage.removeItem('visualizationMode');
      }
      
      // Then call the toggle function with the mode parameter
      onToggleVisualizationDialog(open, mode);
    };
    
    // Clean up on unmount
    return () => {
      delete window.toggleVisualization;
    };
  }, [onToggleVisualizationDialog]);

  return (
    <Box sx={{ display: 'flex', height: '100vh' }}>
      <CssBaseline />
      <LeftPanel 
        user={user} 
        onLogout={onLogout} 
        onNewThread={onNewThread}
        onModelChange={onModelChange}
        onFeatureToggle={onFeatureToggle}
        isVisualizationOpen={isVisualizationDialogOpen}
        onToggleVisualization={onToggleVisualizationDialog}
        modelInfo={modelInfo}
        messages={messages}
      />
      <Box sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', position: 'relative' }}>
        <Header 
          onToggleColorMode={onToggleColorMode} 
          user={user} 
          onLogout={onLogout}
          messages={messages}
          modelInfo={modelInfo}
        />
        <MainPanel 
          user={user} 
          onMessagesChange={onMessagesChange}
          modelInfo={modelInfo}
          featureFlags={featureFlags}
        />
      </Box>

      {/* Using Modal instead of Dialog for better accessibility */}
      <Modal
        open={isVisualizationDialogOpen}
        onClose={onCloseVisualizationDialog}
        aria-labelledby="visualization-modal-title"
        aria-describedby="visualization-modal-description"
        disableEnforceFocus={false}
        disableAutoFocus={false}
        disableRestoreFocus={false}
        keepMounted={false}
        BackdropProps={{
          sx: { backgroundColor: 'transparent' }
        }}
        container={document.body}
      >
        <Paper
          elevation={0}
          sx={{
            position: 'absolute',
            top: `${headerHeight}px`,
            left: `${drawerWidth}px`,
            width: `calc(100% - ${drawerWidth}px)`,
            height: `calc(100% - ${headerHeight}px)`,
            outline: 'none',
            bgcolor: 'background.default',
            boxShadow: 'none',
            overflow: 'hidden'
          }}
        >
          <VisualizationApp 
            onClose={onCloseVisualizationDialog}
            activeMode={visualizationMode}
          />
        </Paper>
      </Modal>
    </Box>
  );
};

export default Layout; 