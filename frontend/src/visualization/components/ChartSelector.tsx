import React, { useState, useRef, useEffect } from 'react';
import { 
  Box, 
  Paper, 
  Typography, 
  List, 
  ListItem, 
  ListItemButton, 
  ListItemText, 
  Divider, 
  IconButton, 
  useTheme,
  Tooltip
} from '@mui/material';
import BarChartIcon from '@mui/icons-material/BarChart';
import ShowChartIcon from '@mui/icons-material/ShowChart';
import PieChartIcon from '@mui/icons-material/PieChart';
import DonutLargeIcon from '@mui/icons-material/DonutLarge';
import ScatterPlotIcon from '@mui/icons-material/ScatterPlot';
import BubbleChartIcon from '@mui/icons-material/BubbleChart';
import RadarIcon from '@mui/icons-material/Radar';
import VisibilityIcon from '@mui/icons-material/Visibility';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';
import html2canvas from 'html2canvas';
import { jsPDF } from 'jspdf';
import autoTable from 'jspdf-autotable';
import BarChart from './BarChart';
import LineChart from './LineChart';
import PieChart from './PieChart';
import RadarChart from './RadarChart';
import ScatterChart from './ScatterChart';
import BubbleChart from './BubbleChart';
import PolarAreaChart from './PolarAreaChart';
import AreaChart from './AreaChart';
import MixedChart from './MixedChart';
import ChartCustomizationForm, { ChartCustomization, ChartType } from './ChartCustomizationForm';

// Add autoTable to jsPDF 
declare module 'jspdf' {
  interface jsPDF {
    autoTable: (options: any) => jsPDF;
  }
}

type ChartSelectorProps = {
  themeMode: 'light' | 'dark';
};

const ChartSelector: React.FC<ChartSelectorProps> = ({ themeMode }) => {
  const [selectedChart, setSelectedChart] = useState<ChartType>('bar-vertical');
  const [chartCustomization, setChartCustomization] = useState<ChartCustomization | null>(null);
  const [showCustomization, setShowCustomization] = useState<boolean>(true);
  const theme = useTheme();
  const chartContainerRef = useRef<HTMLDivElement>(null);

  const handleCustomizationChange = (customization: ChartCustomization) => {
    // Update chart options with theme-based colors
    const updatedCustomization = {
      ...customization,
      options: {
        ...customization.options,
        backgroundColor: themeMode === 'dark' ? '#1e1e1e' : '#ffffff',
        borderColor: themeMode === 'dark' ? '#333333' : '#e0e0e0',
        color: themeMode === 'dark' ? '#ffffff' : '#000000'
      }
    };
    
    // Make sure we create a new object reference to trigger re-renders
    setChartCustomization(JSON.parse(JSON.stringify(updatedCustomization)));
  };

  // Add effect to update chart when theme changes
  useEffect(() => {
    // Only update if we already have chart customization
    if (chartCustomization) {
      // Make sure to create a deep copy to trigger re-render
      const updatedCustomization = {
        ...chartCustomization,
        options: {
          ...chartCustomization.options,
          backgroundColor: themeMode === 'dark' ? '#1e1e1e' : '#ffffff',
          borderColor: themeMode === 'dark' ? '#333333' : '#e0e0e0',
          color: themeMode === 'dark' ? '#ffffff' : '#000000'
        }
      };
      
      // Force update by creating new reference
      setChartCustomization(JSON.parse(JSON.stringify(updatedCustomization)));
    }
  }, [themeMode]); // Re-run effect when theme changes

  const toggleCustomization = () => {
    setShowCustomization(!showCustomization);
  };

  // Download chart as an image
  const handleDownloadImage = () => {
    if (chartContainerRef.current) {
      const chartElement = chartContainerRef.current.querySelector('.chart-container-wrapper');
      if (chartElement) {
        html2canvas(chartElement as HTMLElement).then(canvas => {
          const url = canvas.toDataURL('image/png');
          const link = document.createElement('a');
          link.download = `${chartCustomization?.title || 'chart'}-${selectedChart}.png`.toLowerCase().replace(/\s+/g, '-');
          link.href = url;
          link.click();
        });
      }
    }
  };

  // Download chart as PDF with table data
  const handleDownloadPDF = () => {
    if (chartContainerRef.current && chartCustomization) {
      const chartElement = chartContainerRef.current.querySelector('.chart-container-wrapper');
      if (chartElement) {
        html2canvas(chartElement as HTMLElement).then(canvas => {
          const imgData = canvas.toDataURL('image/png');
          const pdf = new jsPDF('landscape', 'mm', 'a4');
          const imgProps = pdf.getImageProperties(imgData);
          const pdfWidth = pdf.internal.pageSize.getWidth();
          const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width;
          
          // Add title
          pdf.setFontSize(18);
          pdf.text(chartCustomization.title || selectedChart, 14, 20);
          
          // Add chart image
          pdf.addImage(imgData, 'PNG', 14, 30, pdfWidth - 28, pdfHeight - 40);
          
          // Create data for table
          const tableData = chartCustomization.datasets.map(dataset => {
            // Handle both simple arrays and arrays of objects or arrays
            let rowData: (string | number)[] = [dataset.label];
            
            dataset.data.forEach((item: any, idx: number) => {
              if (idx < chartCustomization.labels.length) {
                if (Array.isArray(item)) {
                  // For datasets with array data (like floating bar)
                  rowData.push(item.join(' - '));
                } else if (typeof item === 'object' && item !== null) {
                  // For datasets with object data (like scatter)
                  const obj = item as { x: number; y: number; r?: number };
                  const value = obj.r !== undefined
                    ? `x:${obj.x}, y:${obj.y}, r:${obj.r}`
                    : `x:${obj.x}, y:${obj.y}`;
                  rowData.push(value);
                } else {
                  // Regular datasets with simple number values
                  rowData.push(item.toString());
                }
              }
            });
            
            return rowData;
          });
          
          // Add table
          pdf.addPage();
          pdf.setFontSize(16);
          pdf.text('Chart Data', 14, 20);
          
          // Add header row with labels
          const tableHeaders = ['Dataset', ...chartCustomization.labels];
          
          // Use autoTable with proper typing
          autoTable(pdf, {
            head: [tableHeaders],
            body: tableData,
            startY: 30,
            theme: themeMode === 'dark' ? 'grid' : 'striped',
            headStyles: {
              fillColor: themeMode === 'dark' ? [45, 52, 54] : [76, 110, 245],
              textColor: [255, 255, 255],
              fontStyle: 'bold'
            },
            styles: {
              font: 'helvetica',
              fontStyle: 'normal',
              fontSize: 10,
            },
          });
          
          pdf.save(`${chartCustomization.title || selectedChart}-with-data.pdf`.toLowerCase().replace(/\s+/g, '-'));
        });
      }
    }
  };

  const renderChart = () => {
    if (!chartCustomization) return null;

    // Common chart props
    const chartProps = {
      customization: chartCustomization,
      themeMode: themeMode
    };

    switch (selectedChart) {
      case 'bar-vertical':
        return <BarChart chartType="vertical" {...chartProps} />;
      case 'bar-horizontal':
        return <BarChart chartType="horizontal" {...chartProps} />;
      case 'bar-stacked':
        return <BarChart chartType="stacked" {...chartProps} />;
      case 'bar-floating':
        return <BarChart chartType="floating" {...chartProps} />;
      case 'line-basic':
        return <LineChart chartType="basic" {...chartProps} />;
      case 'line-multi-axis':
        return <LineChart chartType="multi-axis" {...chartProps} />;
      case 'pie':
        return <PieChart chartType="pie" {...chartProps} />;
      case 'doughnut':
        return <PieChart chartType="doughnut" {...chartProps} />;
      case 'radar':
        return <RadarChart {...chartProps} />;
      case 'scatter':
        return <ScatterChart {...chartProps} />;
      case 'bubble':
        return <BubbleChart {...chartProps} />;
      case 'polar-area':
        return <PolarAreaChart {...chartProps} />;
      case 'area-basic':
        return <AreaChart chartType="basic" {...chartProps} />;
      case 'area-stacked':
        return <AreaChart chartType="stacked" {...chartProps} />;
      case 'histogram':
        return <BarChart chartType="histogram" {...chartProps} />;
      case 'timeseries':
        return <LineChart chartType="timeseries" {...chartProps} />;
      case 'mixed':
        return <MixedChart {...chartProps} />;
      default:
        return <Box>Select a chart type</Box>;
    }
  };

  // Helper function to get icon for each chart type
  const getChartIcon = (chartType: string) => {
    if (chartType.startsWith('bar')) return <BarChartIcon />;
    if (chartType.startsWith('line')) return <ShowChartIcon />;
    if (chartType.startsWith('area')) return <ShowChartIcon />; 
    if (chartType === 'pie') return <PieChartIcon />;
    if (chartType === 'doughnut') return <DonutLargeIcon />;
    if (chartType === 'scatter') return <ScatterPlotIcon />;
    if (chartType === 'bubble') return <BubbleChartIcon />;
    if (chartType === 'radar') return <RadarIcon />;
    if (chartType === 'polar-area') return <PieChartIcon />;
    if (chartType === 'histogram') return <BarChartIcon />;
    if (chartType === 'timeseries') return <ShowChartIcon />;
    return <BarChartIcon />;
  };

  return (
    <Box sx={{ 
      display: 'flex', 
      height: '100%',
      width: '100%'
    }}>
      {/* Left sidebar for chart type selection */}
      <Box sx={{ 
        width: { xs: '100%', md: '220px' }, 
        flexShrink: 0,
        display: { xs: 'none', md: 'block' }
      }}>
        <Paper 
          elevation={2} 
          sx={{ 
            height: '100%', 
            overflow: 'auto',
            p: 2,
            borderRadius: 0,
            bgcolor: 'background.paper'
          }}
        >
          <Typography variant="h6" color="text.primary" gutterBottom>Chart Type</Typography>
          
          <List component="nav" dense sx={{ width: '100%' }}>
            <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 2, mb: 1, px: 2 }}>Bar Charts</Typography>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'bar-vertical'} 
                onClick={() => setSelectedChart('bar-vertical')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem', color: 'text.secondary' }} />
                <ListItemText 
                  primary="Vertical Bar" 
                  primaryTypographyProps={{ color: 'text.primary' }}
                />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'bar-horizontal'} 
                onClick={() => setSelectedChart('bar-horizontal')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem', transform: 'rotate(90deg)' }} />
                <ListItemText primary="Horizontal Bar" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'bar-stacked'} 
                onClick={() => setSelectedChart('bar-stacked')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Stacked Bar" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'bar-floating'} 
                onClick={() => setSelectedChart('bar-floating')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Floating Bar" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'histogram'} 
                onClick={() => setSelectedChart('histogram')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Histogram" />
              </ListItemButton>
            </ListItem>
            
            <Divider sx={{ my: 1 }} />
            <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 2, mb: 1, px: 2 }}>Line Charts</Typography>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'line-basic'} 
                onClick={() => setSelectedChart('line-basic')}
              >
                <ShowChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Basic Line" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'line-multi-axis'} 
                onClick={() => setSelectedChart('line-multi-axis')}
              >
                <ShowChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Multi-axis Line" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'timeseries'} 
                onClick={() => setSelectedChart('timeseries')}
              >
                <ShowChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Time Series" />
              </ListItemButton>
            </ListItem>
            
            <Divider sx={{ my: 1 }} />
            <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 2, mb: 1, px: 2 }}>Area Charts</Typography>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'area-basic'} 
                onClick={() => setSelectedChart('area-basic')}
              >
                <ShowChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Basic Area" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'area-stacked'} 
                onClick={() => setSelectedChart('area-stacked')}
              >
                <ShowChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Stacked Area" />
              </ListItemButton>
            </ListItem>
            
            <Divider sx={{ my: 1 }} />
            <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 2, mb: 1, px: 2 }}>Pie Charts</Typography>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'pie'} 
                onClick={() => setSelectedChart('pie')}
              >
                <PieChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Pie Chart" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'doughnut'} 
                onClick={() => setSelectedChart('doughnut')}
              >
                <DonutLargeIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Doughnut Chart" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'polar-area'} 
                onClick={() => setSelectedChart('polar-area')}
              >
                <PieChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Polar Area Chart" />
              </ListItemButton>
            </ListItem>
            
            <Divider sx={{ my: 1 }} />
            <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 2, mb: 1, px: 2 }}>Other Charts</Typography>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'radar'} 
                onClick={() => setSelectedChart('radar')}
              >
                <RadarIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Radar Chart" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'scatter'} 
                onClick={() => setSelectedChart('scatter')}
              >
                <ScatterPlotIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Scatter Chart" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'bubble'} 
                onClick={() => setSelectedChart('bubble')}
              >
                <BubbleChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Bubble Chart" />
              </ListItemButton>
            </ListItem>
            <ListItem disablePadding>
              <ListItemButton 
                selected={selectedChart === 'mixed'} 
                onClick={() => setSelectedChart('mixed')}
              >
                <BarChartIcon sx={{ mr: 1, fontSize: '1.2rem' }} />
                <ListItemText primary="Mixed Chart" />
              </ListItemButton>
            </ListItem>
          </List>
        </Paper>
      </Box>
      
      {/* Middle section for the chart display */}
      <Box sx={{ 
        flexGrow: 1,
        width: { 
          xs: '100%', 
          md: showCustomization ? 'calc(100% - 570px)' : 'calc(100% - 220px)' 
        }
      }}>
        <Paper 
          elevation={3} 
          sx={{ 
            height: '100%', 
            display: 'flex', 
            flexDirection: 'column', 
            overflow: 'hidden',
            borderRadius: 0,
            bgcolor: 'background.paper'
          }}
        >
          <Box 
            sx={{ 
              display: 'flex', 
              justifyContent: 'space-between', 
              alignItems: 'center', 
              borderBottom: 1, 
              borderColor: 'divider',
              px: 3, 
              py: 1.5,
              bgcolor: themeMode === 'dark' ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.02)'
            }}
          >
            <Typography variant="h6" color="text.primary">
              {chartCustomization?.title || "Select a chart type"}
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              {/* Wrap disabled IconButton in span for Tooltip */}
              <Tooltip title="Download as Image">
                <span>
                <IconButton 
                  size="small" 
                  onClick={handleDownloadImage}
                  color="primary"
                  disabled={!chartCustomization}
                >
                  <DownloadIcon fontSize="small" />
                </IconButton>
                </span>
              </Tooltip>
              {/* Wrap disabled IconButton in span for Tooltip */}
              <Tooltip title="Download as PDF with data">
                <span>
                <IconButton 
                  size="small" 
                  onClick={handleDownloadPDF}
                  color="primary"
                  disabled={!chartCustomization}
                >
                  <PictureAsPdfIcon fontSize="small" />
                </IconButton>
                </span>
              </Tooltip>
              <Tooltip title={showCustomization ? "Hide Customization" : "Show Customization"}>
                {/* This one doesn't need wrapping as it's not disabled */}
              <IconButton 
                  size="small"
                onClick={toggleCustomization}
                color="primary"
              >
                  {showCustomization ? <VisibilityIcon fontSize="small" /> : <VisibilityOffIcon fontSize="small" />}
              </IconButton>
              </Tooltip>
            </Box>
          </Box>
          <Box 
            sx={{ 
              flexGrow: 1, 
              p: 3, 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center', 
              overflow: 'auto',
              height: 'calc(100% - 64px)',
              minHeight: '600px'
            }}
            className="chart-wrapper"
            ref={chartContainerRef}
          >
            {renderChart()}
          </Box>
        </Paper>
      </Box>
      
      {/* Right sidebar for customization */}
      {showCustomization && (
        <Box sx={{ 
          width: { xs: '100%', md: '350px' },
          flexShrink: 0,
          display: { xs: 'none', md: 'block' }
        }}>
          <Paper 
            elevation={2} 
            sx={{ 
              height: '100%', 
              overflow: 'auto',
              p: 2,
              borderRadius: 0,
              bgcolor: 'background.paper'
            }}
          >
            <ChartCustomizationForm 
              chartType={selectedChart} 
              onCustomizationChange={handleCustomizationChange} 
            />
          </Paper>
        </Box>
      )}
    </Box>
  );
};

export default ChartSelector; 