import React, { useState, useEffect } from 'react';
import './ChartStyle.css';
import { 
  Accordion, 
  AccordionSummary, 
  AccordionDetails, 
  Typography, 
  TextField, 
  Box,
  Button,
  IconButton,
  Stack,
  Paper,
  Divider,
  Checkbox,
  FormControlLabel,
  Slider,
  Select,
  MenuItem,
  InputLabel,
  FormControl,
  useTheme
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import DeleteIcon from '@mui/icons-material/Delete';
import AddIcon from '@mui/icons-material/Add';

export type ChartType =
  | 'bar-vertical'
  | 'bar-horizontal'
  | 'bar-stacked'
  | 'bar-floating'
  | 'line-basic'
  | 'line-multi-axis'
  | 'pie'
  | 'doughnut'
  | 'radar'
  | 'scatter'
  | 'bubble'
  | 'polar-area'
  | 'area-basic'
  | 'area-stacked'
  | 'histogram'
  | 'timeseries'
  | 'mixed';

type ChartCustomizationFormProps = {
  chartType: ChartType;
  onCustomizationChange: (customization: ChartCustomization) => void;
  initialCustomization?: ChartCustomization;
};

export type ChartCustomization = {
  title: string;
  subtitle?: string;
  labels: string[];
  datasets: ChartDataset[];
  options: {
    backgroundColor?: string;
    borderColor?: string;
    responsive?: boolean;
    maintainAspectRatio?: boolean;
    tooltipPointStyle?: 'circle' | 'cross' | 'dash' | 'rectRounded' | 'star' | 'triangle';
    legendPointStyle?: 'circle' | 'cross' | 'dash' | 'rectRounded' | 'star' | 'triangle';
    scales?: {
      yMin?: number;
      yMax?: number;
      xMin?: number;
      xMax?: number;
    };
  };
};

// For TypeScript to recognize the proper types for datasets
export interface ChartDataset {
  label: string;
  data: number[];
  backgroundColor?: string | string[];
  borderColor?: string | string[];
  borderWidth?: number;
  yAxisID?: string;
  tension?: number;
  pointRadius?: number;
  pointHoverRadius?: number;
  pointBorderWidth?: number;
  pointBackgroundColor?: string;
  pointBorderColor?: string;
  pointHitRadius?: number;
  pointHoverBackgroundColor?: string;
  pointHoverBorderColor?: string;
  lineStyle?: 'solid' | 'dashed' | 'dotted';
  pointStyle?: 'circle' | 'cross' | 'crossRot' | 'dash' | 'line' | 'rect' | 'rectRounded' | 'rectRot' | 'star' | 'triangle';
  fill?: boolean;
  cubicInterpolationMode?: 'default' | 'monotone';
  stepped?: boolean | 'before' | 'after' | 'middle';
  // Histogram specific properties
  barPercentage?: number;
  categoryPercentage?: number;
  // Timeseries specific properties
  parsing?: {
    xAxisKey?: string;
    yAxisKey?: string;
  };
  spanGaps?: boolean; // For handling missing data in timeseries
}

const INITIAL_LABELS = ['January', 'February', 'March', 'April', 'May', 'June', 'July'];
const PIE_INITIAL_LABELS = ['Red', 'Blue', 'Yellow', 'Green', 'Purple', 'Orange'];
const RADAR_INITIAL_LABELS = ['Speed', 'Power', 'Strength', 'Agility', 'Stamina', 'Technique'];

const DEFAULT_COLORS = [
  'rgba(255, 99, 132, 0.5)',
  'rgba(53, 162, 235, 0.5)',
  'rgba(75, 192, 192, 0.5)',
  'rgba(255, 206, 86, 0.5)',
  'rgba(153, 102, 255, 0.5)',
  'rgba(255, 159, 64, 0.5)',
];

const DEFAULT_BORDER_COLORS = [
  'rgba(255, 99, 132, 1)',
  'rgba(53, 162, 235, 1)',
  'rgba(75, 192, 192, 1)',
  'rgba(255, 206, 86, 1)',
  'rgba(153, 102, 255, 1)',
  'rgba(255, 159, 64, 1)',
];

// CollapsibleSection component with MUI Accordion
const CollapsibleSection: React.FC<{
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}> = ({ title, children, defaultOpen = false }) => {
  const [expanded, setExpanded] = useState(defaultOpen);
  const theme = useTheme();
  
  const handleChange = () => {
    setExpanded(!expanded);
  };
  
  return (
    <Accordion 
      expanded={expanded} 
      onChange={handleChange}
      sx={{ 
        mb: 2,
        '&:before': {
          display: 'none',
        },
        '& .MuiAccordionSummary-root': {
          color: theme => theme.palette.text.primary,
        },
      }}
    >
      <AccordionSummary
        expandIcon={<ExpandMoreIcon color="primary" />}
        aria-controls={`panel-${title}-content`}
        id={`panel-${title}-header`}
      >
        <Typography variant="subtitle2" color="text.primary">{title}</Typography>
      </AccordionSummary>
      <AccordionDetails>
        {children}
      </AccordionDetails>
    </Accordion>
  );
};

const ChartCustomizationForm: React.FC<ChartCustomizationFormProps> = ({ 
  chartType, 
  onCustomizationChange,
  initialCustomization 
}) => {
  // Add theme usage
  const theme = useTheme();
  
  // Reusable text field styling for dark mode compatibility
  const textFieldStyle = {
    '& .MuiInputBase-input': { fontSize: '0.875rem' },
    '& .MuiInputLabel-root': { color: 'text.secondary' },
    '& .MuiOutlinedInput-root': { 
      '& fieldset': { borderColor: 'text.disabled' },
      '&:hover fieldset': { borderColor: 'text.secondary' },
      '&.Mui-focused fieldset': { borderColor: 'primary.main' }
    },
    '& .MuiSelect-icon': { color: 'text.secondary' },
    '& .MuiFormLabel-root': { color: 'text.secondary' }
  };
  
  // Initialize based on chart type or use initialCustomization if provided
  const getInitialCustomization = (): ChartCustomization => {
    if (initialCustomization) {
      return initialCustomization;
    }
    // Default values
    let initialLabels = INITIAL_LABELS;
    let initialDatasets: ChartDataset[] = [{ 
      label: 'Dataset 1', 
      data: initialLabels.map(() => Math.floor(Math.random() * 100)), 
      backgroundColor: DEFAULT_COLORS[0], 
      borderColor: DEFAULT_BORDER_COLORS[0] 
    }];
    
    if (chartType.startsWith('pie') || chartType === 'doughnut' || chartType === 'polar-area') {
      initialLabels = PIE_INITIAL_LABELS;
      initialDatasets = [{
        label: 'Dataset 1',
        data: [12, 19, 3, 5, 2, 3],
        backgroundColor: DEFAULT_COLORS as string[],
        borderColor: DEFAULT_BORDER_COLORS as string[]
      }];
    } else if (chartType === 'radar') {
      initialLabels = RADAR_INITIAL_LABELS;
      initialDatasets = [
        {
          label: 'Player 1',
          data: [65, 59, 90, 81, 56, 55],
          backgroundColor: 'rgba(255, 99, 132, 0.2)',
          borderColor: 'rgba(255, 99, 132, 1)'
        },
        {
          label: 'Player 2',
          data: [28, 48, 40, 19, 96, 27],
          backgroundColor: 'rgba(53, 162, 235, 0.2)',
          borderColor: 'rgba(53, 162, 235, 1)'
        }
      ];
    } else if (chartType === 'scatter' || chartType === 'bubble') {
      initialLabels = [];
      const dataPoints = chartType === 'bubble' 
        ? [25, 30, 15, 40, 60, 10, 55, 45, 8, 75, 40, 12, 60, 54, 18] // x, y, r triplets for bubble
        : Array.from({ length: 20 }, () => Math.floor(Math.random() * 100));
      
      initialDatasets = [
        {
          label: 'Group A',
          data: dataPoints,
          backgroundColor: 'rgba(255, 99, 132, 0.5)',
          borderColor: 'rgba(255, 99, 132, 1)'
        },
        {
          label: 'Group B',
          data: chartType === 'bubble' 
            ? [60, 20, 8, 30, 70, 12, 45, 25, 20, 15, 50, 5, 35, 80, 10] // x, y, r triplets for bubble
            : Array.from({ length: 20 }, () => Math.floor(Math.random() * 100)),
          backgroundColor: 'rgba(53, 162, 235, 0.5)',
          borderColor: 'rgba(53, 162, 235, 1)'
        }
      ];
    } else if (chartType === 'histogram') {
      initialLabels = ['0-10', '11-20', '21-30', '31-40', '41-50', '51-60', '61-70', '71-80', '81-90', '91-100'];
      initialDatasets = [{
        label: 'Frequency',
        data: [8, 12, 19, 27, 23, 17, 14, 6, 3, 1],
        backgroundColor: 'rgba(75, 192, 192, 0.5)',
        borderColor: 'rgba(75, 192, 192, 1)',
        borderWidth: 1
      }];
    } else if (chartType === 'timeseries') {
      // Generate daily data points for 6 months (approx 180 days)
      // We'll create labels for the 1st, 5th, 10th, 15th, 20th, 25th of each month to avoid too many labels
      const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const year = new Date().getFullYear();
      
      // Start from January
      let currentMonth = 0;
      initialLabels = [];
      
      // Create labels for important days over 6 months
      for (let month = 0; month < 6; month++) {
        const monthIndex = (currentMonth + month) % 12;
        const yearToUse = year + Math.floor((currentMonth + month) / 12);
        
        initialLabels.push(`${months[monthIndex]} 1, ${yearToUse}`);
        initialLabels.push(`${months[monthIndex]} 5, ${yearToUse}`);
        initialLabels.push(`${months[monthIndex]} 10, ${yearToUse}`);
        initialLabels.push(`${months[monthIndex]} 15, ${yearToUse}`);
        initialLabels.push(`${months[monthIndex]} 20, ${yearToUse}`);
        initialLabels.push(`${months[monthIndex]} 25, ${yearToUse}`);
      }
      
      // Create a realistic time series dataset with some trend and seasonality
      const generateTimeSeriesData = (baseValue: number, trend: number, seasonality: number, noise: number) => {
        const data: number[] = [];
        
        for (let i = 0; i < initialLabels.length; i++) {
          // Add trend (linear increase or decrease over time)
          const trendComponent = trend * i;
          
          // Add seasonality (cyclic pattern)
          const seasonalityComponent = Math.sin(i * 0.5) * seasonality;
          
          // Add random noise
          const noiseComponent = (Math.random() - 0.5) * noise;
          
          // Combine components
          const value = Math.max(0, Math.round(baseValue + trendComponent + seasonalityComponent + noiseComponent));
          data.push(value);
        }
        
        return data;
      };
      
      // Create two datasets with different patterns
      initialDatasets = [
        {
          label: 'Daily Visits',
          data: generateTimeSeriesData(50, 0.2, 15, 10),
          backgroundColor: 'rgba(54, 162, 235, 0.5)',
          borderColor: 'rgba(54, 162, 235, 1)',
          tension: 0.4,
          pointRadius: 2,
          pointHoverRadius: 5
        },
        {
          label: 'Conversions',
          data: generateTimeSeriesData(10, 0.1, 5, 5),
          backgroundColor: 'rgba(255, 99, 132, 0.5)',
          borderColor: 'rgba(255, 99, 132, 1)',
          tension: 0.4,
          pointRadius: 2,
          pointHoverRadius: 5
        }
      ];
    } else if (chartType.startsWith('line') || chartType.startsWith('area') || chartType === 'mixed') {
      // Use the default initialLabels for line and area charts
      initialDatasets = [
        {
          label: 'Dataset 1',
          data: initialLabels.map(() => Math.floor(Math.random() * 100)),
          backgroundColor: 'rgba(255, 99, 132, 0.5)',
          borderColor: 'rgba(255, 99, 132, 1)',
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
          lineStyle: 'solid',
          pointStyle: 'circle',
          fill: chartType.startsWith('area') ? true : false
        },
        {
          label: 'Dataset 2',
          data: initialLabels.map(() => Math.floor(Math.random() * 100)),
          backgroundColor: 'rgba(53, 162, 235, 0.5)',
          borderColor: 'rgba(53, 162, 235, 1)',
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
          lineStyle: 'solid',
          pointStyle: 'circle',
          fill: chartType.startsWith('area') ? true : false
        }
      ];
    }

    return {
      title: getDefaultTitle(),
      subtitle: 'Chart Subtitle',
      labels: initialLabels,
      datasets: initialDatasets,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        backgroundColor: '#ffffff',
        borderColor: '#e0e0e0',
        tooltipPointStyle: 'circle',
        legendPointStyle: 'circle',
        scales: {
          yMin: 0,
          yMax: 100,
          xMin: undefined,
          xMax: undefined
        }
      }
    };
  };

  const getDefaultTitle = (): string => {
    return chartType.split('-')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ') + ' Chart';
  };

  const [customization, setCustomization] = useState<ChartCustomization>(() => 
    initialCustomization || getInitialCustomization()
  );
  const [labelsInput, setLabelsInput] = useState<string>(() => 
    (initialCustomization || getInitialCustomization()).labels.join(', ')
  );

  // Reset form when chart type changes or initialCustomization updates
  useEffect(() => {
    const newCustomization = initialCustomization || getInitialCustomization();
    setCustomization(newCustomization);
    setLabelsInput(newCustomization.labels.join(', '));
    if (!initialCustomization) {
      onCustomizationChange(newCustomization);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chartType, initialCustomization]);

  // Handle title change
  const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newCustomization = {
      ...customization,
      title: e.target.value
    };
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Handle subtitle change
  const handleSubtitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newSubtitle = e.target.value;
    setCustomization(prev => ({
      ...prev,
      subtitle: newSubtitle
    }));
    onCustomizationChange({
      ...customization,
      subtitle: newSubtitle
    });
  };

  // Handle labels change
  const handleLabelsChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setLabelsInput(e.target.value);
    const newLabels = e.target.value.split(',').map(label => label.trim());
    
    // Adjust the datasets to match the new number of labels
    let newDatasets = [...customization.datasets];
    
    // Skip data adjustment for certain chart types that don't directly map to labels
    if (!chartType.includes('pie') && chartType !== 'doughnut' && chartType !== 'radar' && 
        chartType !== 'scatter' && chartType !== 'bubble' && chartType !== 'polar-area') {
      
      // For each dataset, adjust its data array to match the new labels
      newDatasets = newDatasets.map(dataset => {
        const currentData = [...dataset.data];
        const newData = [...currentData];
        
        // If we have more labels than data points, add new data points with random values
        if (newLabels.length > currentData.length) {
          for (let i = currentData.length; i < newLabels.length; i++) {
            newData.push(Math.floor(Math.random() * 100));
          }
        }
        
        // If we have fewer labels than data points, remove excess data points
        if (newLabels.length < currentData.length) {
          newData.splice(newLabels.length);
        }
        
        return { ...dataset, data: newData };
      });
    }

    const newCustomization = {
      ...customization,
      labels: newLabels,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Handle dataset change
  const handleDatasetLabelChange = (index: number, value: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[index] = { ...newDatasets[index], label: value };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetValueChange = (datasetIndex: number, valueIndex: number, value: string) => {
    const newValue = parseFloat(value) || 0;
    
    const newDatasets = [...customization.datasets];
    const newData = [...newDatasets[datasetIndex].data];
    newData[valueIndex] = newValue;
    
    newDatasets[datasetIndex] = { ...newDatasets[datasetIndex], data: newData };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetColorChange = (datasetIndex: number, colorType: 'backgroundColor' | 'borderColor', value: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      [colorType]: value 
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Add/remove dataset
  const handleAddDataset = () => {
    const newDataset = {
      label: `Dataset ${customization.datasets.length + 1}`,
      data: customization.labels.map(() => Math.floor(Math.random() * 100)),
      backgroundColor: DEFAULT_COLORS[customization.datasets.length % DEFAULT_COLORS.length],
      borderColor: DEFAULT_BORDER_COLORS[customization.datasets.length % DEFAULT_BORDER_COLORS.length]
    };
    
    const newCustomization = {
      ...customization,
      datasets: [...customization.datasets, newDataset]
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleRemoveDataset = (index: number) => {
    if (customization.datasets.length <= 1) return;
    
    const newDatasets = customization.datasets.filter((_, i) => i !== index);
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Styling options
  const handleBackgroundColorChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newOptions = {
      ...customization.options,
      backgroundColor: e.target.value
    };
    
    const newCustomization = {
      ...customization,
      options: newOptions
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleBorderColorChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newOptions = {
      ...customization.options,
      borderColor: e.target.value
    };
    
    const newCustomization = {
      ...customization,
      options: newOptions
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Add these new handler functions inside the ChartCustomizationForm component
  const handleDatasetLineStyleChange = (datasetIndex: number, lineStyle: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      lineStyle: lineStyle as 'solid' | 'dashed' | 'dotted' 
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetPointStyleChange = (datasetIndex: number, pointStyle: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      pointStyle: pointStyle as 'circle' | 'cross' | 'crossRot' | 'dash' | 'line' | 'rect' | 'rectRounded' | 'rectRot' | 'star' | 'triangle'
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetTensionChange = (datasetIndex: number, tension: string) => {
    const tensionValue = parseFloat(tension);
    if (isNaN(tensionValue) || tensionValue < 0 || tensionValue > 1) return;
    
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      tension: tensionValue
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetFillChange = (datasetIndex: number, fill: boolean) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      fill: fill
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  const handleDatasetPointRadiusChange = (datasetIndex: number, radius: string) => {
    const radiusValue = parseInt(radius);
    if (isNaN(radiusValue) || radiusValue < 0 || radiusValue > 20) return;
    
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex] = { 
      ...newDatasets[datasetIndex], 
      pointRadius: radiusValue
    };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Handle tooltip point style change
  const handleTooltipPointStyleChange = (style: string) => {
    setCustomization(prev => ({
      ...prev,
      options: {
        ...prev.options,
        tooltipPointStyle: style as any
      }
    }));
    onCustomizationChange({
      ...customization,
      options: {
        ...customization.options,
        tooltipPointStyle: style as any
      }
    });
  };

  // Handle legend point style change
  const handleLegendPointStyleChange = (style: string) => {
    setCustomization(prev => ({
      ...prev,
      options: {
        ...prev.options,
        legendPointStyle: style as any
      }
    }));
    onCustomizationChange({
      ...customization,
      options: {
        ...customization.options,
        legendPointStyle: style as any
      }
    });
  };

  // Handle scale min/max changes
  const handleScaleChange = (scale: 'yMin' | 'yMax' | 'xMin' | 'xMax', value: string) => {
    const numValue = value === '' ? undefined : Number(value);
    setCustomization(prev => ({
      ...prev,
      options: {
        ...prev.options,
        scales: {
          ...prev.options.scales,
          [scale]: numValue
        }
      }
    }));
    onCustomizationChange({
      ...customization,
      options: {
        ...customization.options,
        scales: {
          ...customization.options.scales,
          [scale]: numValue
        }
      }
    });
  };

  // Handle point border width change
  const handleDatasetPointBorderWidthChange = (datasetIndex: number, width: string) => {
    const numWidth = parseInt(width) || 0;
    if (numWidth < 0) return;
    
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex].pointBorderWidth = numWidth;
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };
  
  // Handle point background color change
  const handleDatasetPointBgColorChange = (datasetIndex: number, color: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex].pointBackgroundColor = color;
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };
  
  // Handle point border color change
  const handleDatasetPointBorderColorChange = (datasetIndex: number, color: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex].pointBorderColor = color;
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };
  
  // Handle cubicInterpolationMode change
  const handleDatasetCubicModeChange = (datasetIndex: number, mode: string) => {
    const newDatasets = [...customization.datasets];
    newDatasets[datasetIndex].cubicInterpolationMode = mode as 'default' | 'monotone';
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };
  
  // Handle stepped line change
  const handleDatasetSteppedChange = (datasetIndex: number, stepped: string) => {
    const newDatasets = [...customization.datasets];
    if (stepped === 'true') {
      newDatasets[datasetIndex].stepped = true;
    } else if (stepped === 'false') {
      newDatasets[datasetIndex].stepped = false;
    } else {
      newDatasets[datasetIndex].stepped = stepped as 'before' | 'after' | 'middle';
    }
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Render enhanced line styling options for line charts
  const renderLineStyleOptions = (datasetIndex: number) => {
    const dataset = customization.datasets[datasetIndex];
    
    // Only show line styling for appropriate chart types
    const isLineChart = chartType.startsWith('line') || 
                        chartType.startsWith('area') || 
                        chartType === 'mixed' || 
                        chartType === 'timeseries' ||
                        chartType === 'radar';
    
    // Only show point styling for appropriate chart types
    const supportsPointStyles = isLineChart || 
                             chartType === 'scatter' || 
                             chartType === 'bubble';
    
    if (!isLineChart && !supportsPointStyles) {
      return null;
    }
    
    return (
      <Box sx={{ mt: 2 }}>
        {isLineChart && (
          <>
            <Typography variant="subtitle2" color="text.primary" gutterBottom>Line Styling</Typography>
            <Stack spacing={2} sx={{ mb: 2 }}>
              <FormControl fullWidth size="small" sx={textFieldStyle}>
                <InputLabel>Line Style</InputLabel>
                <Select
                  value={dataset.lineStyle || 'solid'}
                  label="Line Style"
                  onChange={(e) => handleDatasetLineStyleChange(datasetIndex, e.target.value)}
                >
                  <MenuItem value="solid">Solid</MenuItem>
                  <MenuItem value="dashed">Dashed</MenuItem>
                  <MenuItem value="dotted">Dotted</MenuItem>
                </Select>
              </FormControl>
              
              <FormControl fullWidth size="small" sx={textFieldStyle}>
                <InputLabel>Cubic Interpolation</InputLabel>
                <Select
                  value={dataset.cubicInterpolationMode || 'default'}
                  label="Cubic Interpolation"
                  onChange={(e) => handleDatasetCubicModeChange(datasetIndex, e.target.value)}
                >
                  <MenuItem value="default">Default</MenuItem>
                  <MenuItem value="monotone">Monotone</MenuItem>
                </Select>
              </FormControl>
              
              {chartType === 'timeseries' ? (
                <FormControl fullWidth size="small" sx={textFieldStyle}>
                  <InputLabel>Stepped Line</InputLabel>
                  <Select
                    value={dataset.stepped === undefined ? 'false' : (
                      typeof dataset.stepped === 'boolean' ? String(dataset.stepped) : dataset.stepped
                    )}
                    label="Stepped Line"
                    onChange={(e) => handleDatasetSteppedChange(datasetIndex, e.target.value)}
                  >
                    <MenuItem value="false">No Steps</MenuItem>
                    <MenuItem value="true">Steps (Default)</MenuItem>
                    <MenuItem value="before">Steps Before</MenuItem>
                    <MenuItem value="after">Steps After</MenuItem>
                    <MenuItem value="middle">Steps Middle</MenuItem>
                  </Select>
                </FormControl>
              ) : (
                <FormControl fullWidth size="small" sx={textFieldStyle}>
                  <InputLabel>Stepped Line</InputLabel>
                  <Select
                    value={dataset.stepped === undefined ? 'false' : (
                      typeof dataset.stepped === 'boolean' ? String(dataset.stepped) : dataset.stepped
                    )}
                    label="Stepped Line"
                    onChange={(e) => handleDatasetSteppedChange(datasetIndex, e.target.value)}
                  >
                    <MenuItem value="false">No Steps</MenuItem>
                    <MenuItem value="true">Steps (Default)</MenuItem>
                    <MenuItem value="before">Steps (Before)</MenuItem>
                    <MenuItem value="after">Steps (After)</MenuItem>
                    <MenuItem value="middle">Steps (Middle)</MenuItem>
                  </Select>
                </FormControl>
              )}
              
              <Box>
                <Typography variant="caption" color="text.secondary" gutterBottom>
                  Curve Tension: {dataset.tension || 0}
                </Typography>
                <Slider
                  size="small"
                  value={dataset.tension || 0}
                  min={0}
                  max={1}
                  step={0.1}
                  onChange={(_, value) => handleDatasetTensionChange(datasetIndex, value.toString())}
                  valueLabelDisplay="auto"
                  sx={{
                    color: 'primary.main',
                    '& .MuiSlider-rail': {
                      color: 'text.disabled',
                    },
                    '& .MuiSlider-track': {
                      color: 'primary.main',
                    },
                    '& .MuiSlider-thumb': {
                      color: 'primary.main',
                    }
                  }}
                />
              </Box>
              
              {(chartType.startsWith('area') || chartType === 'timeseries') && (
                <FormControlLabel
                  control={
                    <Checkbox 
                      checked={!!dataset.fill} 
                      onChange={(e) => handleDatasetFillChange(datasetIndex, e.target.checked)}
                      size="small"
                      sx={{ color: 'text.secondary' }}
                    />
                  }
                  label={<Typography variant="body2" color="text.primary">Fill Area</Typography>}
                />
              )}
            </Stack>
          </>
        )}
        
        {supportsPointStyles && (
          <>
            <Typography variant="subtitle2" color="text.primary" gutterBottom>Point Styling</Typography>
            <Stack spacing={2}>
              <FormControl fullWidth size="small" sx={textFieldStyle}>
                <InputLabel>Point Style</InputLabel>
                <Select
                  value={dataset.pointStyle || 'circle'}
                  label="Point Style"
                  onChange={(e) => handleDatasetPointStyleChange(datasetIndex, e.target.value)}
                >
                  <MenuItem value="circle">Circle</MenuItem>
                  <MenuItem value="cross">Cross</MenuItem>
                  <MenuItem value="crossRot">Rotated Cross</MenuItem>
                  <MenuItem value="dash">Dash</MenuItem>
                  <MenuItem value="line">Line</MenuItem>
                  <MenuItem value="rect">Rectangle</MenuItem>
                  <MenuItem value="rectRounded">Rounded Rectangle</MenuItem>
                  <MenuItem value="rectRot">Rotated Rectangle</MenuItem>
                  <MenuItem value="star">Star</MenuItem>
                  <MenuItem value="triangle">Triangle</MenuItem>
                </Select>
              </FormControl>
              
              <Box>
                <Typography variant="caption" color="text.secondary" gutterBottom>
                  Point Size: {dataset.pointRadius || 3}px
                </Typography>
                <Slider
                  size="small"
                  value={dataset.pointRadius || 3}
                  min={0}
                  max={10}
                  step={1}
                  onChange={(_, value) => handleDatasetPointRadiusChange(datasetIndex, value.toString())}
                  valueLabelDisplay="auto"
                  sx={{
                    color: 'primary.main',
                    '& .MuiSlider-rail': {
                      color: 'text.disabled',
                    },
                    '& .MuiSlider-track': {
                      color: 'primary.main',
                    },
                    '& .MuiSlider-thumb': {
                      color: 'primary.main',
                    }
                  }}
                />
              </Box>
              
              <TextField
                label="Point Border Width"
                type="number"
                size="small"
                value={dataset.pointBorderWidth || 1}
                onChange={(e) => handleDatasetPointBorderWidthChange(datasetIndex, e.target.value)}
                InputProps={{ inputProps: { min: 0 } }}
                sx={textFieldStyle}
              />
              
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  label="Point Background"
                  type="color"
                  size="small"
                  value={dataset.pointBackgroundColor || dataset.backgroundColor || '#ff6384'}
                  onChange={(e) => handleDatasetPointBgColorChange(datasetIndex, e.target.value)}
                  sx={{ width: '50%', ...textFieldStyle }}
                />
                <TextField
                  label="Point Border"
                  type="color"
                  size="small"
                  value={dataset.pointBorderColor || dataset.borderColor || '#ff6384'}
                  onChange={(e) => handleDatasetPointBorderColorChange(datasetIndex, e.target.value)}
                  sx={{ width: '50%', ...textFieldStyle }}
                />
              </Box>
            </Stack>
          </>
        )}
      </Box>
    );
  };

  // Handle adding a data value to a dataset
  const handleAddDataValue = (datasetIndex: number) => {
    const newDatasets = [...customization.datasets];
    const newData = [...newDatasets[datasetIndex].data, 0];
    newDatasets[datasetIndex] = { ...newDatasets[datasetIndex], data: newData };
    
    // If this new data point exceeds our current labels, add a new label
    let newLabels = [...customization.labels];
    if (newData.length > newLabels.length) {
      const newLabelIndex = newLabels.length + 1;
      let newLabel;
      
      // Generate appropriate labels based on chart type
      if (chartType === 'histogram') {
        // For histograms, create a new bin with appropriate range
        const lastBin = newLabels[newLabels.length - 1];
        if (lastBin && lastBin.includes('-')) {
          const parts = lastBin.split('-');
          const upperBound = parseInt(parts[1], 10);
          const increment = upperBound - parseInt(parts[0], 10);
          newLabel = `${upperBound + 1}-${upperBound + increment}`;
        } else {
          newLabel = `Bin ${newLabelIndex}`;
        }
      } else if (chartType === 'timeseries') {
        // For timeseries, try to intelligently extend the date pattern
        if (newLabels.length > 0) {
          const lastLabel = newLabels[newLabels.length - 1];
          // Check if it's our format like "Jan 25, 2023"
          const datePattern = /([A-Za-z]{3})\s+(\d{1,2}),\s+(\d{4})/;
          const match = lastLabel.match(datePattern);
          
          if (match) {
            const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                           'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
            const monthStr = match[1];
            let day = parseInt(match[2]);
            let year = parseInt(match[3]);
            
            // Find month index
            let monthIndex = -1;
            for (let i = 0; i < months.length; i++) {
              if (monthStr === months[i]) {
                monthIndex = i;
                break;
              }
            }
            
            if (monthIndex >= 0) {
              // Figure out the next date point
              // Common intervals are 5 days
              day += 5;
              
              // Handle month rollovers
              if (day > 28) {
                day = 1;
                monthIndex = (monthIndex + 1) % 12;
                if (monthIndex === 0) {
                  year++;
                }
              }
              
              newLabel = `${months[monthIndex]} ${day}, ${year}`;
            } else {
              newLabel = `Date ${newLabelIndex}`;
            }
          } else {
            newLabel = `Date ${newLabelIndex}`;
          }
        } else {
          newLabel = `Date ${newLabelIndex}`;
        }
      } else if (customization.labels.length === 0) {
        newLabel = `Item ${newLabelIndex}`;
      } else if (customization.labels[0].includes('January') || 
                customization.labels[0].includes('February') || 
                customization.labels[0].includes('March')) {
        // Use month naming pattern if first label is a month
        const months = ['January', 'February', 'March', 'April', 'May', 'June', 
                        'July', 'August', 'September', 'October', 'November', 'December'];
        newLabel = months[newLabels.length % 12];
      } else if (!isNaN(Number(customization.labels[0]))) {
        // If labels are numeric, continue the sequence
        const lastNum = Number(customization.labels[customization.labels.length - 1]);
        newLabel = String(lastNum + 1);
      } else {
        // Default label
        newLabel = `Item ${newLabelIndex}`;
      }
      
      newLabels.push(newLabel);
      setLabelsInput(newLabels.join(', '));
    }
    
    const newCustomization = {
      ...customization,
      labels: newLabels,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Handle removing a data value from a dataset
  const handleRemoveDataValue = (datasetIndex: number, valueIndex: number) => {
    const newDatasets = [...customization.datasets];
    const newData = newDatasets[datasetIndex].data.filter((_, i) => i !== valueIndex);
    newDatasets[datasetIndex] = { ...newDatasets[datasetIndex], data: newData };
    
    const newCustomization = {
      ...customization,
      datasets: newDatasets
    };
    
    setCustomization(newCustomization);
    onCustomizationChange(newCustomization);
  };

  // Update the dataset section to include the enhanced line and point options
  const renderDatasetSection = (datasetIndex: number) => {
    const dataset = customization.datasets[datasetIndex];
    return (
      <Paper 
        key={datasetIndex} 
        variant="outlined" 
        sx={{ 
          p: 2, 
          mb: 2,
          backgroundColor: (theme) => theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.02)'
        }}
      >
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
          <Typography variant="subtitle2" color="text.primary">Dataset {datasetIndex + 1}</Typography>
          {customization.datasets.length > 1 && (
            <IconButton
              size="small"
              color="error"
              onClick={() => handleRemoveDataset(datasetIndex)}
            >
              <DeleteIcon fontSize="small" />
            </IconButton>
          )}
        </Box>
        
        <TextField
          label="Label"
          fullWidth
          size="small"
          value={dataset.label}
          onChange={(e) => handleDatasetLabelChange(datasetIndex, e.target.value)}
          sx={{ mb: 2, '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
        />
        
        <Stack spacing={2} direction={{ xs: 'column', sm: 'row' }} sx={{ mb: 2 }}>
          {(chartType === 'pie' || chartType === 'doughnut' || chartType === 'polar-area') ? (
            <Box sx={{ width: '100%' }}>
              <Typography variant="subtitle2" color="text.primary" gutterBottom>Segment Colors</Typography>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
                Colors are assigned to each data segment automatically.
                Edit colors in the individual data values.
              </Typography>
            </Box>
          ) : (
            <>
              <TextField
                label="Background Color"
                type="color"
                size="small"
                value={Array.isArray(dataset.backgroundColor) 
                  ? dataset.backgroundColor[0] || '#ff6384'
                  : dataset.backgroundColor as string || '#ff6384'}
                onChange={(e) => handleDatasetColorChange(datasetIndex, 'backgroundColor', e.target.value)}
                fullWidth
                sx={{ '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
              />
              <TextField
                label="Border Color"
                type="color"
                size="small"
                value={Array.isArray(dataset.borderColor)
                  ? dataset.borderColor[0] || '#ff6384'
                  : dataset.borderColor as string || '#ff6384'}
                onChange={(e) => handleDatasetColorChange(datasetIndex, 'borderColor', e.target.value)}
                fullWidth
                sx={{ '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
              />
            </>
          )}
        </Stack>
        
        <Box sx={{ mb: 2 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
            <Typography variant="subtitle2" color="text.primary">Data Values</Typography>
            {!(chartType === 'bubble' || chartType === 'scatter') && (
              <Button 
                size="small" 
                startIcon={<AddIcon />} 
                onClick={() => handleAddDataValue(datasetIndex)}
              >
                Add Value
              </Button>
            )}
          </Box>
          
          {chartType === 'histogram' && (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
              Each value represents the frequency (count) for the corresponding bin in the histogram.
            </Typography>
          )}

          {chartType === 'timeseries' && (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
              Each value corresponds to a date point in the time series. Format dates as YYYY-MM-DD.
            </Typography>
          )}
          
          {(chartType === 'bubble') && (
            <>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
                For bubble charts, data is in triplets: X position, Y position, and Radius size.
              </Typography>
              <TextField
                label="Data Values (x,y,r triplets)"
                multiline
                rows={4}
                fullWidth
                size="small"
                value={dataset.data.join(', ')}
                onChange={(e) => {
                  const values = e.target.value.split(',').map(v => parseFloat(v.trim()) || 0);
                  while (values.length % 3 !== 0) {
                    values.push(0);
                  }
                  
                  const newDatasets = [...customization.datasets];
                  newDatasets[datasetIndex] = { ...newDatasets[datasetIndex], data: values };
                  
                  const newCustomization = {
                    ...customization,
                    datasets: newDatasets
                  };
                  
                  setCustomization(newCustomization);
                  onCustomizationChange(newCustomization);
                }}
                helperText="Enter as: x1,y1,r1,x2,y2,r2,..."
                sx={{ '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
              />
            </>
          )}
          
          {(chartType === 'scatter') && (
            <>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
                For scatter charts, each data point is an X,Y coordinate.
              </Typography>
              <TextField
                label="Data Values (x,y pairs)"
                multiline
                rows={4}
                fullWidth
                size="small"
                value={dataset.data.join(', ')}
                onChange={(e) => {
                  const values = e.target.value.split(',').map(v => parseFloat(v.trim()) || 0);
                  
                  const newDatasets = [...customization.datasets];
                  newDatasets[datasetIndex] = { ...newDatasets[datasetIndex], data: values };
                  
                  const newCustomization = {
                    ...customization,
                    datasets: newDatasets
                  };
                  
                  setCustomization(newCustomization);
                  onCustomizationChange(newCustomization);
                }}
                helperText="Enter as: x1,y1,x2,y2,x3,y3,..."
                sx={{ '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
              />
            </>
          )}
          
          {!(chartType === 'bubble' || chartType === 'scatter') && (
            <Stack spacing={1}>
              <Box sx={{ 
                display: 'grid', 
                gridTemplateColumns: chartType === 'polar-area' ? 'repeat(2, 1fr)' : '1fr',
                gap: 1 
              }}>
                {dataset.data.map((value, valueIndex) => (
                  <Box key={valueIndex} sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                    {(chartType === 'pie' || chartType === 'doughnut' || chartType === 'polar-area') && (
                      <Box sx={{ width: '60px' }}>
                        <input
                          type="color"
                          value={Array.isArray(dataset.backgroundColor) 
                            ? dataset.backgroundColor[valueIndex] || DEFAULT_COLORS[valueIndex % DEFAULT_COLORS.length]
                            : DEFAULT_COLORS[valueIndex % DEFAULT_COLORS.length]}
                          onChange={(e) => {
                            const newDatasets = [...customization.datasets];
                            const colors = Array.isArray(newDatasets[datasetIndex].backgroundColor)
                              ? [...newDatasets[datasetIndex].backgroundColor as string[]]
                              : customization.labels.map((_, i) => DEFAULT_COLORS[i % DEFAULT_COLORS.length]);
                            
                            colors[valueIndex] = e.target.value;
                            newDatasets[datasetIndex].backgroundColor = colors;
                            
                            const newCustomization = {
                              ...customization,
                              datasets: newDatasets
                            };
                            
                            setCustomization(newCustomization);
                            onCustomizationChange(newCustomization);
                          }}
                          style={{ width: '100%', height: '32px' }}
                        />
                      </Box>
                    )}
                    
                    <TextField
                      label={customization.labels[valueIndex] || `Value ${valueIndex + 1}`}
                      type="number"
                      size="small"
                      value={value}
                      onChange={(e) => handleDatasetValueChange(datasetIndex, valueIndex, e.target.value)}
                      fullWidth
                      sx={{ '& .MuiInputBase-input': { fontSize: '0.875rem' } }}
                    />
                    <IconButton 
                      size="small" 
                      color="error"
                      onClick={() => handleRemoveDataValue(datasetIndex, valueIndex)}
                      disabled={dataset.data.length <= 1}
                    >
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  </Box>
                ))}
              </Box>
            </Stack>
          )}
        </Box>
        
        {renderLineStyleOptions(datasetIndex)}

        {chartType === 'histogram' && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" color="text.primary" gutterBottom>Histogram Options</Typography>
            <TextField
              label="Bar Border Width"
              type="number"
              size="small"
              value={dataset.borderWidth || 1}
              onChange={(e) => {
                const newDatasets = [...customization.datasets];
                newDatasets[datasetIndex] = { 
                  ...newDatasets[datasetIndex], 
                  borderWidth: parseInt(e.target.value) || 1
                };
                
                const newCustomization = {
                  ...customization,
                  datasets: newDatasets
                };
                
                setCustomization(newCustomization);
                onCustomizationChange(newCustomization);
              }}
              InputProps={{ inputProps: { min: 0, max: 10 } }}
              sx={{ ...textFieldStyle, mb: 2, width: '100%' }}
            />
          </Box>
        )}
      </Paper>
    );
  };

  // Helper function to determine if point styles are applicable for the current chart type
  const isPointStyleApplicable = () => {
    return chartType.startsWith('line') || 
           chartType.startsWith('area') || 
           chartType === 'radar' || 
           chartType === 'scatter' || 
           chartType === 'bubble' || 
           chartType === 'timeseries' ||
           chartType === 'mixed';
  };

  // Helper function to determine if the chart has axes
  const hasAxes = () => {
    return chartType !== 'pie' && 
           chartType !== 'doughnut' && 
           chartType !== 'polar-area';
  };

  // Helper function to determine if the chart has an X axis
  const hasXAxis = () => {
    return hasAxes() && 
           chartType !== 'radar' &&
           chartType !== 'bar-vertical';
  };

  // Helper function to determine if styling options are applicable for the current chart type
  const hasStylingOptions = () => {
    // All chart types can have styling options in this app
    // If there were any chart types that shouldn't have styling options, we would list them here
    return true;
  };

  // Render form based on chart type
  return (
    <Box className="chart-customization-form" sx={{ color: 'text.primary' }}>
      <Typography variant="h6" color="text.primary" gutterBottom>
        Customize Chart
      </Typography>
      
      <CollapsibleSection title="Chart Title and Labels" defaultOpen={true}>
        <Stack spacing={2}>
          <TextField
            label="Chart Title"
            fullWidth
            value={customization.title}
            onChange={handleTitleChange}
            margin="dense"
            size="small"
            sx={textFieldStyle}
          />
          
          <TextField
            label="Chart Subtitle"
            fullWidth
            value={customization.subtitle || ''}
            onChange={handleSubtitleChange}
            margin="dense"
            size="small"
            sx={textFieldStyle}
          />
          
          <TextField
            label="Data Labels (comma separated)"
            multiline
            rows={2}
            fullWidth
            value={labelsInput}
            onChange={handleLabelsChange}
            margin="dense"
            size="small"
            helperText="For example: January, February, March"
            FormHelperTextProps={{ sx: { color: 'text.secondary' } }}
            sx={textFieldStyle}
          />
        </Stack>
      </CollapsibleSection>
      
      <CollapsibleSection title="Datasets">
        {customization.datasets.map((dataset, datasetIndex) => (
          renderDatasetSection(datasetIndex)
        ))}
        
        <Button
          variant="contained"
          color="primary"
          fullWidth
          startIcon={<AddIcon />}
          onClick={handleAddDataset}
          sx={{ mt: 1 }}
        >
          Add Dataset
        </Button>
      </CollapsibleSection>
      
      <CollapsibleSection title="Styling Options">
        <Stack spacing={2}>
          <Box>
            <Typography variant="caption" color="text.secondary" component="div" sx={{ mb: 1 }}>
              Background Color:
            </Typography>
            <input
              type="color"
              value={customization.options.backgroundColor || '#ffffff'}
              onChange={handleBackgroundColorChange}
              style={{ width: '100%', height: 40 }}
              disabled={!hasStylingOptions()}
            />
          </Box>
          
          <Box>
            <Typography variant="caption" color="text.secondary" component="div" sx={{ mb: 1 }}>
              Border Color:
            </Typography>
            <input
              type="color"
              value={customization.options.borderColor || '#e0e0e0'}
              onChange={handleBorderColorChange}
              style={{ width: '100%', height: 40 }}
              disabled={!hasStylingOptions()}
            />
          </Box>
          
          {!hasStylingOptions() && (
            <Typography variant="body2" color="text.secondary">
              Styling options are not applicable for this chart type.
            </Typography>
          )}
        </Stack>
      </CollapsibleSection>

      <CollapsibleSection title="Scale Options">
        <Stack spacing={2}>
          {hasAxes() && (
            <>
              <Box sx={{ display: 'flex', gap: 1, mb: 1 }}>
                <TextField
                  label="Y Axis Min"
                  type="number"
                  size="small"
                  value={customization.options.scales?.yMin === undefined ? '' : customization.options.scales?.yMin}
                  onChange={(e) => handleScaleChange('yMin', e.target.value)}
                  sx={textFieldStyle}
                  disabled={!hasAxes()}
                />
                <TextField
                  label="Y Axis Max"
                  type="number"
                  size="small"
                  value={customization.options.scales?.yMax === undefined ? '' : customization.options.scales?.yMax}
                  onChange={(e) => handleScaleChange('yMax', e.target.value)}
                  sx={textFieldStyle}
                  disabled={!hasAxes()}
                />
              </Box>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  label="X Axis Min"
                  type="number"
                  size="small"
                  value={customization.options.scales?.xMin === undefined ? '' : customization.options.scales?.xMin}
                  onChange={(e) => handleScaleChange('xMin', e.target.value)}
                  sx={textFieldStyle}
                  disabled={!hasXAxis()}
                />
                <TextField
                  label="X Axis Max"
                  type="number"
                  size="small"
                  value={customization.options.scales?.xMax === undefined ? '' : customization.options.scales?.xMax}
                  onChange={(e) => handleScaleChange('xMax', e.target.value)}
                  sx={textFieldStyle}
                  disabled={!hasXAxis()}
                />
              </Box>
            </>
          )}
          
          {!hasAxes() && (
            <Typography variant="body2" color="text.secondary">
              Scale options are not applicable for this chart type.
            </Typography>
          )}
        </Stack>
      </CollapsibleSection>

      <CollapsibleSection title="Legend & Tooltip Styles">
        <Stack spacing={2}>
          <FormControl fullWidth size="small" sx={textFieldStyle}>
            <InputLabel id="tooltip-point-style-label">Tooltip Point Style</InputLabel>
            <Select
              labelId="tooltip-point-style-label"
              value={customization.options.tooltipPointStyle || 'circle'}
              label="Tooltip Point Style"
              onChange={(e) => handleTooltipPointStyleChange(e.target.value)}
              disabled={!isPointStyleApplicable()}
            >
              <MenuItem value="circle">Circle</MenuItem>
              <MenuItem value="cross">Cross</MenuItem>
              <MenuItem value="dash">Dash</MenuItem>
              <MenuItem value="rectRounded">Rounded Rectangle</MenuItem>
              <MenuItem value="star">Star</MenuItem>
              <MenuItem value="triangle">Triangle</MenuItem>
            </Select>
          </FormControl>
          
          <FormControl fullWidth size="small" sx={textFieldStyle}>
            <InputLabel id="legend-point-style-label">Legend Point Style</InputLabel>
            <Select
              labelId="legend-point-style-label"
              value={customization.options.legendPointStyle || 'circle'}
              label="Legend Point Style"
              onChange={(e) => handleLegendPointStyleChange(e.target.value)}
              disabled={!isPointStyleApplicable()}
            >
              <MenuItem value="circle">Circle</MenuItem>
              <MenuItem value="cross">Cross</MenuItem>
              <MenuItem value="dash">Dash</MenuItem>
              <MenuItem value="rectRounded">Rounded Rectangle</MenuItem>
              <MenuItem value="star">Star</MenuItem>
              <MenuItem value="triangle">Triangle</MenuItem>
            </Select>
          </FormControl>
            
          {!isPointStyleApplicable() && (
            <Typography variant="caption" color="text.secondary">
              Note: Point style customization has limited effect on this chart type.
            </Typography>
          )}
        </Stack>
      </CollapsibleSection>
    </Box>
  );
};

export default ChartCustomizationForm; 