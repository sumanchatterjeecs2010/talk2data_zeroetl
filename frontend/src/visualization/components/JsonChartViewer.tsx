import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Container,
  Typography,
  TextField,
  Button,
  Paper,
  Alert,
  Snackbar,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  IconButton,
  Tooltip,
  useTheme,
  Stack,
  FormHelperText,
  FormControlLabel,
  Checkbox,
  Slider,
  Accordion,
  AccordionSummary,
  AccordionDetails
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';
import VisibilityIcon from '@mui/icons-material/Visibility';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';
import DeleteIcon from '@mui/icons-material/Delete';
import AddIcon from '@mui/icons-material/Add';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import BarChart from './BarChart';
import LineChart from './LineChart';
import PieChart from './PieChart';
import RadarChart from './RadarChart';
import ScatterChart from './ScatterChart';
import BubbleChart from './BubbleChart';
import PolarAreaChart from './PolarAreaChart';
import AreaChart from './AreaChart';
import MixedChart from './MixedChart';
import ChartCustomizationForm, { ChartCustomization, ChartType, ChartDataset } from './ChartCustomizationForm';
import html2canvas from 'html2canvas';
import { jsPDF } from 'jspdf';
import autoTable from 'jspdf-autotable';

// Add autoTable to jsPDF 
declare module 'jspdf' {
  interface jsPDF {
    autoTable: (options: any) => jsPDF;
  }
}

// Initial labels for various chart types
const INITIAL_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"];
const PIE_INITIAL_LABELS = ["Red", "Blue", "Yellow", "Green", "Purple", "Orange"];
const RADAR_INITIAL_LABELS = ["Speed", "Power", "Technique", "Accuracy", "Stamina", "Teamwork"];

// Default colors for charts
const DEFAULT_COLORS = [
  "rgba(255, 99, 132, 0.6)",
  "rgba(54, 162, 235, 0.6)",
  "rgba(255, 206, 86, 0.6)",
  "rgba(75, 192, 192, 0.6)",
  "rgba(153, 102, 255, 0.6)",
  "rgba(255, 159, 64, 0.6)"
];

const DEFAULT_BORDER_COLORS = [
  "rgba(255, 99, 132, 1)",
  "rgba(54, 162, 235, 1)",
  "rgba(255, 206, 86, 1)",
  "rgba(75, 192, 192, 1)",
  "rgba(153, 102, 255, 1)",
  "rgba(255, 159, 64, 1)"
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

// Create a more flexible JsonChartDataset type
interface JsonChartDataset {
  datasetLabel: string;
  backgroundColor?: string | string[];
  borderColor?: string | string[];
  data: number[] | Array<number[]> | Array<{x: number, y: number, r?: number}>;
  [key: string]: any; // For any additional dataset properties
}

// Define the expected JSON structure
interface JsonChartData {
  chartType: ChartType;
  chartTitle: string;
  chartSubTitle?: string;
  chartDataLabels: string[];
  chartDataSets: JsonChartDataset[];
  [key: string]: any; // For any additional chart properties
}

// Convert JsonChartDataset to ChartDataset
function convertToChartDataset(jsonDataset: JsonChartDataset): ChartDataset {
  // Handle the data conversion based on data type
  let convertedData: any[] = [];
  
  if (Array.isArray(jsonDataset.data)) {
    // Handle array data
    if (jsonDataset.data.length > 0) {
      const firstItem = jsonDataset.data[0];
      
      if (typeof firstItem === 'number') {
        // Simple number array - use as is
        convertedData = jsonDataset.data as number[];
      } else if (Array.isArray(firstItem)) {
        // Array of arrays (for floating bar charts) - use as is
        convertedData = jsonDataset.data as number[][];
      } else if (typeof firstItem === 'object' && firstItem !== null) {
        // Array of objects (for scatter/bubble charts)
        // For charts like scatter/bubble, we preserve the objects since they have x,y coordinates
        convertedData = jsonDataset.data as Array<{x: number, y: number, r?: number}>;
      }
    }
  }
  
  return {
    label: jsonDataset.datasetLabel,
    data: convertedData,
    backgroundColor: jsonDataset.backgroundColor,
    borderColor: jsonDataset.borderColor,
    ...Object.fromEntries(
      Object.entries(jsonDataset).filter(([key]) => 
        !['datasetLabel', 'data', 'backgroundColor', 'borderColor'].includes(key)
      )
    )
  };
}

type JsonChartViewerProps = {
  themeMode: 'light' | 'dark';
};

const JsonChartViewer: React.FC<JsonChartViewerProps> = ({ themeMode }) => {
  const theme = useTheme();
  const [jsonInput, setJsonInput] = useState<string>('');
  const [chartData, setChartData] = useState<ChartCustomization | null>(null);
  const [chartType, setChartType] = useState<ChartType | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showAlert, setShowAlert] = useState<boolean>(false);
  const [alertMessage, setAlertMessage] = useState<string>('');
  const [alertSeverity, setAlertSeverity] = useState<'success' | 'error'>('success');
  const [sampleOption, setSampleOption] = useState<string>('');
  const [shouldRenderChart, setShouldRenderChart] = useState<boolean>(false);
  const [showCustomization, setShowCustomization] = useState<boolean>(false);
  const chartContainerRef = useRef<HTMLDivElement>(null);

  // Check for visualization data in localStorage on component mount
  useEffect(() => {
    // Check URL parameters for import mode
    const urlParams = new URLSearchParams(window.location.search);
    const importMode = urlParams.get('mode') === 'import';
    
    if (importMode) {
      // Get chart data from localStorage
      const storedData = localStorage.getItem('visualizationData');
      if (storedData) {
        // Set the data in the input field
        setJsonInput(storedData);
        
        try {
          // Parse and process the data
          const parsedData = JSON.parse(storedData);
          if (parsedData.chartType && parsedData.chartDataLabels && parsedData.chartDataSets) {
            // Remove visualization data from localStorage to avoid loading it again
            localStorage.removeItem('visualizationData');
            
            // Set a timeout to process the data (to ensure UI has rendered)
            setTimeout(() => {
              parseJson();
              // Show success message
              showSuccessAlert('Chart data loaded from conversation');
            }, 500);
          }
        } catch (err) {
          console.error('Error parsing stored chart data:', err);
          showErrorAlert('Failed to load chart data');
        }
      }
    }
  }, []);

  const parseJson = () => {
    try {
      setError(null);
      if (!jsonInput.trim()) {
        setError("Please enter JSON data");
        return;
      }

      const parsedData: JsonChartData = JSON.parse(jsonInput);
      
      // Validate the parsed data
      if (!parsedData.chartType) {
        setError("Missing chart type");
        return;
      }
      
      if (!parsedData.chartDataLabels) {
        setError("Missing chart data labels");
        return;
      }
      
      if (!parsedData.chartDataSets || !Array.isArray(parsedData.chartDataSets)) {
        setError("Missing or invalid chart datasets");
        return;
      }
      
      // Convert the parsed data to chart configuration
      setChartType(parsedData.chartType as ChartType);
      
      // Convert JsonChartDataset to ChartDataset
      const convertedDatasets = parsedData.chartDataSets.map(convertToChartDataset);
      
      setChartData({
        title: parsedData.chartTitle || "Chart Title",
        subtitle: parsedData.chartSubTitle,
        labels: parsedData.chartDataLabels,
        datasets: convertedDatasets,
        options: {
          backgroundColor: parsedData.backgroundColor,
          borderColor: parsedData.borderColor,
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            yMin: 0,
            yMax: parsedData.chartType === 'bubble' || parsedData.chartType === 'scatter' 
              ? undefined // Let Chart.js auto-scale for bubble and scatter charts
              : Math.max(...parsedData.chartDataSets.flatMap(ds => {
                  // Handle different data formats
                  if (Array.isArray(ds.data) && ds.data.length > 0) {
                    const firstItem = ds.data[0];
                    if (typeof firstItem === 'object' && firstItem !== null) {
                      // For bubble/scatter charts with {x,y,r} format
                      return ds.data.map((item: any) => item.y || 0);
                    } else if (typeof firstItem === 'number') {
                      // For regular charts with number arrays
                      return ds.data as number[];
                    }
                  }
                  return [0];
                })) * 1.1
          }
        }
      });

      // Set flag to render the chart
      setShouldRenderChart(true);
      showSuccessAlert('Chart data parsed successfully!');
    } catch (error) {
      console.error("Error parsing JSON:", error);
      setError("Invalid JSON format");
      showErrorAlert('Error parsing JSON: ' + (error instanceof Error ? error.message : 'Invalid format'));
    }
  };

  // Helper function to generate random colors with different opacities
  const getRandomColor = (opacity: number) => {
    const r = Math.floor(Math.random() * 256);
    const g = Math.floor(Math.random() * 256);
    const b = Math.floor(Math.random() * 256);
    return `rgba(${r}, ${g}, ${b}, ${opacity})`;
  };

  // Success and error alerts
  const showSuccessAlert = (message: string) => {
    setAlertMessage(message);
    setAlertSeverity('success');
    setShowAlert(true);
  };

  const showErrorAlert = (message: string) => {
    setAlertMessage(message);
    setAlertSeverity('error');
    setShowAlert(true);
  };

  const handleAlertClose = () => {
    setShowAlert(false);
  };

  // Load sample data
  const handleSampleChange = (event: React.ChangeEvent<{ value: unknown }>) => {
    const value = event.target.value as string;
    setSampleOption(value);
    
    if (value === 'bar') {
      loadBarChartSample();
    } else if (value === 'bar-horizontal') {
      loadHorizontalBarChartSample();
    } else if (value === 'bar-stacked') {
      loadStackedBarChartSample();
    } else if (value === 'bar-floating') {
      loadFloatingBarChartSample();
    } else if (value === 'line') {
      loadLineChartSample();
    } else if (value === 'line-multi') {
      loadMultiAxisLineChartSample();
    } else if (value === 'area') {
      loadAreaChartSample();
    } else if (value === 'area-stacked') {
      loadStackedAreaChartSample();
    } else if (value === 'pie') {
      loadPieChartSample();
    } else if (value === 'doughnut') {
      loadDoughnutChartSample();
    } else if (value === 'radar') {
      loadRadarChartSample();
    } else if (value === 'polar') {
      loadPolarAreaChartSample();
    } else if (value === 'scatter') {
      loadScatterChartSample();
    } else if (value === 'bubble') {
      loadBubbleChartSample();
    } else if (value === 'mixed') {
      loadMixedChartSample();
    } else if (value === 'timeseries') {
      loadTimeseriesSample();
    } else if (value === 'histogram') {
      loadHistogramSample();
    }
  };

  const loadSampleAndParse = (sampleData: JsonChartData) => {
    const jsonString = JSON.stringify(sampleData, null, 2);
    setJsonInput(jsonString);
    
    // Parse the data immediately but don't render the chart
    try {
      // Store the chart type
      setChartType(sampleData.chartType);
      
      // Convert the parsed data to our ChartCustomization format
      const customization: ChartCustomization = {
        title: sampleData.chartTitle,
        subtitle: sampleData.chartSubTitle || '',
        labels: sampleData.chartDataLabels,
        datasets: sampleData.chartDataSets.map(ds => {
          let convertedData: any;
          
          // Handle the data conversion based on its type
          if (Array.isArray(ds.data)) {
            if (ds.data.length > 0) {
              const firstItem = ds.data[0];
              
              if (typeof firstItem === 'number') {
                // Simple number array
                convertedData = ds.data;
              } else if (Array.isArray(firstItem)) {
                // Array of arrays (for floating bar charts)
                convertedData = ds.data;
              } else if (typeof firstItem === 'object' && firstItem !== null) {
                // For scatter/bubble charts, preserve the objects
                convertedData = ds.data;
              } else {
                convertedData = [];
              }
            } else {
              convertedData = [];
            }
          } else {
            convertedData = [];
          }
          
          return {
            label: ds.datasetLabel,
            data: convertedData,
            backgroundColor: ds.backgroundColor || getRandomColor(0.5),
            borderColor: ds.borderColor || getRandomColor(1),
            // Forward any additional properties
            ...Object.fromEntries(
              Object.entries(ds).filter(([key]) => 
                !['datasetLabel', 'data', 'backgroundColor', 'borderColor'].includes(key)
              )
            )
          };
        }),
        options: {
          responsive: true,
          maintainAspectRatio: false,
          backgroundColor: sampleData.backgroundColor || '#ffffff',
          borderColor: sampleData.borderColor || '#e0e0e0',
          scales: {
            yMin: 0,
            yMax: sampleData.chartType === 'bubble' || sampleData.chartType === 'scatter' 
              ? undefined // Let Chart.js auto-scale for bubble and scatter charts
              : 100 // Set a reasonable default for other chart types
          }
        }
      };
      
      // Set the chart data but don't render it yet
      setChartData(customization);
      // Reset render flag
      setShouldRenderChart(false);
      setError(null);
      showSuccessAlert('Sample data loaded. Press "Visualize Data" to generate the chart.');
    } catch (err) {
      console.error('Error loading sample:', err);
      setError(err instanceof Error ? err.message : 'Invalid sample data format');
      showErrorAlert('Error loading sample: ' + (err instanceof Error ? err.message : 'Invalid format'));
    }
  };

  const loadBarChartSample = () => {
    const sampleData = {
      chartType: "bar-vertical" as ChartType,
      chartTitle: "Bar Vertical Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: INITIAL_LABELS,
      chartDataSets: [
        {
          datasetLabel: "Dataset 1",
          backgroundColor: DEFAULT_COLORS[0],
          borderColor: DEFAULT_BORDER_COLORS[0],
          data: INITIAL_LABELS.map(() => Math.floor(Math.random() * 100))
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadLineChartSample = () => {
    const sampleData = {
      chartType: "line-basic" as ChartType,
      chartTitle: "Line Basic Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: INITIAL_LABELS,
      chartDataSets: [
        {
          datasetLabel: "Dataset 1",
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)",
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
          lineStyle: "solid",
          pointStyle: "circle",
          fill: false,
          data: INITIAL_LABELS.map(() => Math.floor(Math.random() * 100))
        },
        {
          datasetLabel: "Dataset 2",
          backgroundColor: "rgba(53, 162, 235, 0.5)",
          borderColor: "rgba(53, 162, 235, 1)",
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
          lineStyle: "solid",
          pointStyle: "circle",
          fill: false,
          data: INITIAL_LABELS.map(() => Math.floor(Math.random() * 100))
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadPieChartSample = () => {
    const sampleData = {
      chartType: "pie" as ChartType,
      chartTitle: "Pie Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: PIE_INITIAL_LABELS,
      chartDataSets: [
        {
          datasetLabel: "Dataset 1",
          backgroundColor: DEFAULT_COLORS as string[],
          borderColor: DEFAULT_BORDER_COLORS as string[],
          data: [12, 19, 3, 5, 2, 3]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadTimeseriesSample = () => {
    // Generate daily data points for 6 months
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const year = new Date().getFullYear();
    let currentMonth = 0;
    const labels: string[] = [];
    
    // Create labels for important days over 6 months
    for (let month = 0; month < 6; month++) {
      const monthIndex = (currentMonth + month) % 12;
      const yearToUse = year + Math.floor((currentMonth + month) / 12);
      
      labels.push(`${months[monthIndex]} 1, ${yearToUse}`);
      labels.push(`${months[monthIndex]} 5, ${yearToUse}`);
      labels.push(`${months[monthIndex]} 10, ${yearToUse}`);
      labels.push(`${months[monthIndex]} 15, ${yearToUse}`);
      labels.push(`${months[monthIndex]} 20, ${yearToUse}`);
      labels.push(`${months[monthIndex]} 25, ${yearToUse}`);
    }
    
    // Create a realistic time series dataset with some trend and seasonality
    const generateTimeSeriesData = (baseValue: number, trend: number, seasonality: number, noise: number) => {
      const data: number[] = [];
      for (let i = 0; i < labels.length; i++) {
        const trendComponent = trend * i;
        const seasonalityComponent = Math.sin(i * 0.5) * seasonality;
        const noiseComponent = (Math.random() - 0.5) * noise;
        const value = Math.max(0, Math.round(baseValue + trendComponent + seasonalityComponent + noiseComponent));
        data.push(value);
      }
      return data;
    };

    const sampleData = {
      chartType: "timeseries" as ChartType,
      chartTitle: "Time Series Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: labels,
      chartDataSets: [
        {
          datasetLabel: "Daily Visits",
          data: generateTimeSeriesData(50, 0.2, 15, 10),
          backgroundColor: "rgba(54, 162, 235, 0.5)",
          borderColor: "rgba(54, 162, 235, 1)",
          tension: 0.4,
          pointRadius: 2,
          pointHoverRadius: 5
        },
        {
          datasetLabel: "Conversions",
          data: generateTimeSeriesData(10, 0.1, 5, 5),
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)",
          tension: 0.4,
          pointRadius: 2,
          pointHoverRadius: 5
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadHistogramSample = () => {
    const sampleData = {
      chartType: "histogram" as ChartType,
      chartTitle: "Histogram Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: ['0-10', '11-20', '21-30', '31-40', '41-50', '51-60', '61-70', '71-80', '81-90', '91-100'],
      chartDataSets: [
        {
          datasetLabel: "Frequency",
          data: [8, 12, 19, 27, 23, 17, 14, 6, 3, 1],
          backgroundColor: "rgba(75, 192, 192, 0.5)",
          borderColor: "rgba(75, 192, 192, 1)",
          borderWidth: 1
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadHorizontalBarChartSample = () => {
    const sampleData = {
      chartType: "bar-horizontal" as ChartType,
      chartTitle: "Revenue by Country",
      chartSubTitle: "Annual Revenue in Millions USD",
      chartDataLabels: ["USA", "China", "Germany", "Japan", "UK", "France"],
      chartDataSets: [
        {
          datasetLabel: "2022 Revenue",
          backgroundColor: "rgba(54, 162, 235, 0.6)",
          borderColor: "rgba(54, 162, 235, 1)",
          data: [420, 380, 240, 220, 190, 170]
        },
        {
          datasetLabel: "2023 Revenue",
          backgroundColor: "rgba(75, 192, 192, 0.6)",
          borderColor: "rgba(75, 192, 192, 1)",
          data: [450, 410, 260, 230, 200, 180]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadStackedBarChartSample = () => {
    const sampleData = {
      chartType: "bar-stacked" as ChartType,
      chartTitle: "Project Task Distribution",
      chartSubTitle: "Hours spent by phase and team",
      chartDataLabels: ["Planning", "Design", "Development", "Testing", "Deployment"],
      chartDataSets: [
        {
          datasetLabel: "Frontend Team",
          backgroundColor: "rgba(255, 99, 132, 0.6)",
          borderColor: "rgba(255, 99, 132, 1)",
          data: [20, 40, 120, 50, 15]
        },
        {
          datasetLabel: "Backend Team",
          backgroundColor: "rgba(54, 162, 235, 0.6)",
          borderColor: "rgba(54, 162, 235, 1)",
          data: [25, 30, 100, 40, 30]
        },
        {
          datasetLabel: "DevOps Team",
          backgroundColor: "rgba(75, 192, 192, 0.6)",
          borderColor: "rgba(75, 192, 192, 1)",
          data: [10, 5, 30, 60, 80]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadFloatingBarChartSample = () => {
    const sampleData = {
      chartType: "bar-floating" as ChartType,
      chartTitle: "Project Timeline",
      chartSubTitle: "Expected vs Actual Completion (Weeks)",
      chartDataLabels: ["Research", "Planning", "Development", "Testing", "Deployment"],
      chartDataSets: [
        {
          datasetLabel: "Expected Range",
          backgroundColor: "rgba(54, 162, 235, 0.5)",
          borderColor: "rgba(54, 162, 235, 1)",
          data: [[1, 3], [3, 6], [5, 9], [8, 12], [11, 14]]
        },
        {
          datasetLabel: "Actual Time",
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)",
          data: [[2, 4], [4, 7], [6, 11], [10, 14], [13, 16]]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadMultiAxisLineChartSample = () => {
    const sampleData = {
      chartType: "line-multi-axis" as ChartType,
      chartTitle: "Temperature vs Precipitation",
      chartSubTitle: "Monthly averages",
      chartDataLabels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      chartDataSets: [
        {
          datasetLabel: "Temperature (°C)",
          backgroundColor: "rgba(255, 99, 132, 0.2)",
          borderColor: "rgba(255, 99, 132, 1)",
          tension: 0.3,
          yAxisID: "y",
          data: [5, 7, 12, 16, 20, 24, 28, 27, 22, 16, 10, 6]
        },
        {
          datasetLabel: "Precipitation (mm)",
          backgroundColor: "rgba(54, 162, 235, 0.2)",
          borderColor: "rgba(54, 162, 235, 1)",
          tension: 0.3,
          yAxisID: "y1",
          data: [80, 70, 60, 50, 40, 20, 10, 15, 30, 50, 60, 70]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadAreaChartSample = () => {
    const sampleData = {
      chartType: "area-basic" as ChartType,
      chartTitle: "Website Traffic",
      chartSubTitle: "Monthly visitors (thousands)",
      chartDataLabels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      chartDataSets: [
        {
          datasetLabel: "2023 Traffic",
          backgroundColor: "rgba(54, 162, 235, 0.4)",
          borderColor: "rgba(54, 162, 235, 1)",
          tension: 0.3,
          fill: true,
          data: [45, 53, 60, 75, 82, 90, 95, 110, 115, 120, 130, 145]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadStackedAreaChartSample = () => {
    const sampleData = {
      chartType: "area-stacked" as ChartType,
      chartTitle: "Energy Consumption by Source",
      chartSubTitle: "Quarterly consumption (MWh)",
      chartDataLabels: ["Q1-2022", "Q2-2022", "Q3-2022", "Q4-2022", "Q1-2023", "Q2-2023", "Q3-2023", "Q4-2023"],
      chartDataSets: [
        {
          datasetLabel: "Fossil Fuels",
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)",
          tension: 0.3,
          fill: true,
          data: [80, 75, 70, 78, 76, 72, 68, 65]
        },
        {
          datasetLabel: "Nuclear",
          backgroundColor: "rgba(75, 192, 192, 0.5)",
          borderColor: "rgba(75, 192, 192, 1)",
          tension: 0.3,
          fill: true,
          data: [40, 42, 41, 43, 44, 45, 44, 43]
        },
        {
          datasetLabel: "Renewables",
          backgroundColor: "rgba(54, 162, 235, 0.5)",
          borderColor: "rgba(54, 162, 235, 1)",
          tension: 0.3,
          fill: true,
          data: [25, 30, 35, 32, 38, 45, 55, 60]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadDoughnutChartSample = () => {
    const sampleData = {
      chartType: "doughnut" as ChartType,
      chartTitle: "Market Share Distribution",
      chartSubTitle: "Q4 2023 - Technology Sector",
      chartDataLabels: ["Company A", "Company B", "Company C", "Company D", "Others"],
      chartDataSets: [
        {
          datasetLabel: "Market Share %",
          backgroundColor: [
            "rgba(255, 99, 132, 0.6)",
            "rgba(54, 162, 235, 0.6)",
            "rgba(255, 206, 86, 0.6)",
            "rgba(75, 192, 192, 0.6)",
            "rgba(153, 102, 255, 0.6)"
          ],
          borderColor: [
            "rgba(255, 99, 132, 1)",
            "rgba(54, 162, 235, 1)",
            "rgba(255, 206, 86, 1)",
            "rgba(75, 192, 192, 1)",
            "rgba(153, 102, 255, 1)"
          ],
          data: [35, 25, 20, 12, 8]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadRadarChartSample = () => {
    const sampleData = {
      chartType: "radar" as ChartType,
      chartTitle: "Radar Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: RADAR_INITIAL_LABELS,
      chartDataSets: [
        {
          datasetLabel: "Player 1",
          data: [65, 59, 90, 81, 56, 55],
          backgroundColor: "rgba(255, 99, 132, 0.2)",
          borderColor: "rgba(255, 99, 132, 1)"
        },
        {
          datasetLabel: "Player 2",
          data: [28, 48, 40, 19, 96, 27],
          backgroundColor: "rgba(53, 162, 235, 0.2)",
          borderColor: "rgba(53, 162, 235, 1)"
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadPolarAreaChartSample = () => {
    const sampleData = {
      chartType: "polar-area" as ChartType,
      chartTitle: "Department Budget Allocation",
      chartSubTitle: "Annual budget in thousands",
      chartDataLabels: ["R&D", "Marketing", "Operations", "HR", "IT", "Finance"],
      chartDataSets: [
        {
          datasetLabel: "Budget Allocation",
          backgroundColor: [
            "rgba(255, 99, 132, 0.5)",
            "rgba(54, 162, 235, 0.5)",
            "rgba(255, 206, 86, 0.5)",
            "rgba(75, 192, 192, 0.5)",
            "rgba(153, 102, 255, 0.5)",
            "rgba(255, 159, 64, 0.5)"
          ],
          borderColor: [
            "rgba(255, 99, 132, 1)",
            "rgba(54, 162, 235, 1)",
            "rgba(255, 206, 86, 1)",
            "rgba(75, 192, 192, 1)",
            "rgba(153, 102, 255, 1)",
            "rgba(255, 159, 64, 1)"
          ],
          data: [350, 280, 320, 180, 250, 210]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadScatterChartSample = () => {
    const sampleData = {
      chartType: "scatter" as ChartType,
      chartTitle: "Scatter Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: [],
      chartDataSets: [
        {
          datasetLabel: "Group A",
          data: Array.from({ length: 20 }, () => Math.floor(Math.random() * 100)),
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)"
        },
        {
          datasetLabel: "Group B",
          data: Array.from({ length: 20 }, () => Math.floor(Math.random() * 100)),
          backgroundColor: "rgba(53, 162, 235, 0.5)",
          borderColor: "rgba(53, 162, 235, 1)"
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadBubbleChartSample = () => {
    const sampleData = {
      chartType: "bubble" as ChartType,
      chartTitle: "Bubble Chart",
      chartSubTitle: "Chart Subtitle",
      chartDataLabels: [],
      chartDataSets: [
        {
          datasetLabel: "Group A",
          data: [25, 30, 15, 40, 60, 10, 55, 45, 8, 75, 40, 12, 60, 54, 18],
          backgroundColor: "rgba(255, 99, 132, 0.5)",
          borderColor: "rgba(255, 99, 132, 1)"
        },
        {
          datasetLabel: "Group B",
          data: [60, 20, 8, 30, 70, 12, 45, 25, 20, 15, 50, 5, 35, 80, 10],
          backgroundColor: "rgba(53, 162, 235, 0.5)",
          borderColor: "rgba(53, 162, 235, 1)"
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  const loadMixedChartSample = () => {
    const sampleData = {
      chartType: "mixed" as ChartType,
      chartTitle: "Sales Performance vs Targets",
      chartSubTitle: "Monthly comparison with profit margin",
      chartDataLabels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
      chartDataSets: [
        {
          datasetLabel: "Actual Sales",
          type: "bar", // This dataset will be bars
          backgroundColor: "rgba(54, 162, 235, 0.5)",
          borderColor: "rgba(54, 162, 235, 1)",
          data: [120, 115, 130, 145, 160, 180]
        },
        {
          datasetLabel: "Target Sales",
          type: "line", // This dataset will be a line
          borderColor: "rgba(255, 99, 132, 1)",
          borderWidth: 2,
          fill: false,
          tension: 0.4,
          data: [110, 120, 130, 140, 150, 160]
        },
        {
          datasetLabel: "Profit Margin %",
          type: "line", // This dataset will be a line
          borderColor: "rgba(75, 192, 192, 1)",
          borderWidth: 2,
          fill: false,
          tension: 0.4,
          pointStyle: "rectRot",
          pointRadius: 6,
          yAxisID: "y1", // Using secondary Y axis
          data: [20, 22, 25, 24, 26, 28]
        }
      ]
    };
    loadSampleAndParse(sampleData);
  };

  // Download chart as an image
  const handleDownloadImage = () => {
    if (chartContainerRef.current) {
      const chartElement = chartContainerRef.current.querySelector('.chart-container-wrapper');
      if (chartElement) {
        html2canvas(chartElement as HTMLElement).then(canvas => {
          const url = canvas.toDataURL('image/png');
          const link = document.createElement('a');
          link.download = `${chartData?.title || 'chart'}-${chartType}.png`.toLowerCase().replace(/\s+/g, '-');
          link.href = url;
          link.click();
        });
      }
    }
  };

  // Download chart as PDF with table data
  const handleDownloadPDF = () => {
    if (chartContainerRef.current && chartData) {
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
          pdf.text(chartData.title || chartType || 'Chart', 14, 20);
          
          // Add chart image
          pdf.addImage(imgData, 'PNG', 14, 30, pdfWidth - 28, pdfHeight - 40);
          
          // Create data for table
          const tableData = chartData.datasets.map(dataset => {
            // Handle both simple arrays and arrays of objects or arrays
            let rowData: (string | number)[] = [dataset.label];
            
            if (Array.isArray(dataset.data)) {
              dataset.data.forEach((item: any, idx: number) => {
                if (idx < chartData.labels.length) {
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
            }
            
            return rowData;
          });
          
          // Add table
          pdf.addPage();
          pdf.setFontSize(16);
          pdf.text('Chart Data', 14, 20);
          
          // Add header row with labels
          const tableHeaders = ['Dataset', ...chartData.labels];
          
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
          
          pdf.save(`${chartData.title || chartType || 'chart'}-with-data.pdf`.toLowerCase().replace(/\s+/g, '-'));
        });
      }
    }
  };

  const renderChart = () => {
    if (!chartData || !chartType || !shouldRenderChart) return null;
    
    // Common chart props
    const chartProps = {
      customization: chartData,
      themeMode: themeMode
    };

    // Return the chart component based on the chart type
    switch (chartType) {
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
        return null;
    }
  };

  const handleCustomizationChange = (newCustomization: ChartCustomization) => {
    setChartData(newCustomization);
    setShouldRenderChart(true);
  };

  return (
    <Container maxWidth={false} sx={{ py: 4, height: '100%', px: { xs: 2, md: 4 } }}>
      <Box sx={{ display: 'flex', flexDirection: { xs: 'column', md: 'row' }, height: '100%', gap: 3 }}>
        {/* Left side - JSON input */}
        <Box sx={{ 
          width: { xs: '100%', md: '25%' }, 
          height: { xs: 'auto', md: '100%' },
          minHeight: { xs: '300px', md: 'auto' },
          display: 'flex', 
          flexDirection: 'column',
          mb: { xs: 3, md: 0 }
        }}>
          <Paper 
            elevation={3} 
            sx={{ 
              p: 3, 
              height: '100%', 
              display: 'flex', 
              flexDirection: 'column',
              bgcolor: 'background.paper'
            }}
          >
            <Typography variant="h5" gutterBottom color="text.primary">
              Import Chart from JSON
            </Typography>
            
            <Typography variant="body2" paragraph color="text.secondary">
              Paste your JSON chart data below or select a sample.
            </Typography>
            
            <FormControl fullWidth sx={{ mb: 2 }}>
              <InputLabel id="sample-select-label">Load Sample</InputLabel>
              <Select
                labelId="sample-select-label"
                value={sampleOption}
                label="Load Sample"
                onChange={handleSampleChange as any}
                size="small"
              >
                <MenuItem value=""><em>Select a sample</em></MenuItem>
                
                <MenuItem value="" disabled style={{ opacity: 0.6 }}>
                  --- Bar Charts ---
                </MenuItem>
                <MenuItem value="bar">Vertical Bar Chart</MenuItem>
                <MenuItem value="bar-horizontal">Horizontal Bar Chart</MenuItem>
                <MenuItem value="bar-stacked">Stacked Bar Chart</MenuItem>
                <MenuItem value="bar-floating">Floating Bar Chart</MenuItem>
                <MenuItem value="histogram">Histogram</MenuItem>
                
                <MenuItem value="" disabled style={{ opacity: 0.6 }}>
                  --- Line Charts ---
                </MenuItem>
                <MenuItem value="line">Line Chart</MenuItem>
                <MenuItem value="line-multi">Multi-Axis Line Chart</MenuItem>
                <MenuItem value="timeseries">Time Series</MenuItem>
                
                <MenuItem value="" disabled style={{ opacity: 0.6 }}>
                  --- Area Charts ---
                </MenuItem>
                <MenuItem value="area">Area Chart</MenuItem>
                <MenuItem value="area-stacked">Stacked Area Chart</MenuItem>
                
                <MenuItem value="" disabled style={{ opacity: 0.6 }}>
                  --- Pie Charts ---
                </MenuItem>
                <MenuItem value="pie">Pie Chart</MenuItem>
                <MenuItem value="doughnut">Doughnut Chart</MenuItem>
                <MenuItem value="polar">Polar Area Chart</MenuItem>
                
                <MenuItem value="" disabled style={{ opacity: 0.6 }}>
                  --- Other Charts ---
                </MenuItem>
                <MenuItem value="radar">Radar Chart</MenuItem>
                <MenuItem value="scatter">Scatter Chart</MenuItem>
                <MenuItem value="bubble">Bubble Chart</MenuItem>
                <MenuItem value="mixed">Mixed Chart</MenuItem>
              </Select>
            </FormControl>
            
            <TextField
              label="JSON Data"
              multiline
              rows={20}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              variant="outlined"
              fullWidth
              error={!!error}
              helperText={error || ''}
              sx={{ 
                mb: 2,
                flex: 1,
                '& .MuiInputBase-root': {
                  fontFamily: 'monospace',
                  fontSize: '0.875rem'
                }
              }}
            />
            
            <Button 
              variant="contained" 
              color="primary" 
              onClick={parseJson}
              fullWidth
              sx={{ mt: 'auto' }}
            >
              Visualize Data
            </Button>
          </Paper>
        </Box>
        
        {/* Middle section - Chart visualization */}
        <Box sx={{ 
          width: { xs: '100%', md: showCustomization ? '50%' : '75%' }, 
          height: { xs: 'auto', md: '100%' },
          minHeight: { xs: '400px', md: 'auto' },
          display: 'flex', 
          flexDirection: 'column',
          transition: 'width 0.3s ease-in-out'
        }}>
          <Paper 
            elevation={3} 
            sx={{ 
              p: 3, 
              height: '100%', 
              display: 'flex', 
              flexDirection: 'column',
              bgcolor: 'background.paper'
            }}
          >
            {chartData && shouldRenderChart ? (
              <>
                <Box sx={{ 
                  display: 'flex', 
                  justifyContent: 'space-between', 
                  alignItems: 'center', 
                  mb: 1.5
                }}>
                  <Box>
                    <Typography variant="h6" gutterBottom color="text.primary" sx={{ mb: 0 }}>
                      {chartData.title}
                    </Typography>
                    {chartData.subtitle && (
                      <Typography variant="body2" color="text.secondary">
                        {chartData.subtitle}
                      </Typography>
                    )}
                  </Box>
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Tooltip title="Download as Image">
                      <IconButton
                        size="small"
                        onClick={handleDownloadImage}
                        color="primary"
                      >
                        <DownloadIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Download as PDF with data">
                      <IconButton
                        size="small"
                        onClick={handleDownloadPDF}
                        color="primary"
                      >
                        <PictureAsPdfIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title={showCustomization ? "Hide Customization" : "Show Customization"}>
                      <IconButton
                        size="small"
                        onClick={() => setShowCustomization(!showCustomization)}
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
                    position: 'relative', 
                    mt: 2,
                    height: 'calc(100% - 64px)',
                    minHeight: '400px'
                  }}
                  ref={chartContainerRef}
                >
                  <div className="chart-container-wrapper" style={{ width: '100%', height: '100%' }}>
                    {renderChart()}
                  </div>
                </Box>
              </>
            ) : (
              <Box 
                sx={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'center', 
                  height: '100%',
                  color: 'text.secondary',
                  flexDirection: 'column',
                  gap: 2
                }}
              >
                {chartData ? (
                  <>
                    <Typography variant="h6">
                      Chart Data Ready
                    </Typography>
                    <Typography variant="body2" sx={{ maxWidth: '70%', textAlign: 'center' }}>
                      Your chart data has been processed. Press the "Visualize Data" button to generate the chart.
                    </Typography>
                    <Button 
                      variant="contained" 
                      color="primary" 
                      onClick={() => setShouldRenderChart(true)}
                      sx={{ mt: 2 }}
                    >
                      Visualize Data
                    </Button>
                  </>
                ) : (
                  <>
                    <Typography variant="h6">
                      No chart data available
                    </Typography>
                    <Typography variant="body2" sx={{ maxWidth: '70%', textAlign: 'center' }}>
                      Import your JSON data using the form on the left or select a sample to get started.
                    </Typography>
                  </>
                )}
              </Box>
            )}
          </Paper>
        </Box>

        {/* Right side - Customization options */}
        <Box sx={{ 
          width: { xs: '100%', md: '25%' }, 
          height: { xs: 'auto', md: '100%' },
          minHeight: { xs: '300px', md: 'auto' },
          flexDirection: 'column',
          mb: { xs: 3, md: 0 },
          display: (chartData && chartType && showCustomization) ? 'flex' : 'none'
        }}>
          <Paper 
            elevation={3} 
            sx={{ 
              p: 3, 
              height: '100%', 
              display: 'flex', 
              flexDirection: 'column',
              bgcolor: 'background.paper',
              overflowY: 'auto'
            }}
          >

            
            {chartData && chartType && (
              <ChartCustomizationForm
                chartType={chartType}
                onCustomizationChange={handleCustomizationChange}
                initialCustomization={chartData}
              />
            )}
          </Paper>
        </Box>
      </Box>
      
      <Snackbar open={showAlert} autoHideDuration={6000} onClose={handleAlertClose}>
        <Alert onClose={handleAlertClose} severity={alertSeverity} sx={{ width: '100%' }}>
          {alertMessage}
        </Alert>
      </Snackbar>
    </Container>
  );
};

export default JsonChartViewer;