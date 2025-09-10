import React, { useEffect, useState } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  SubTitle,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register required Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  SubTitle
);

// Line style options
export type LineStyle = 'solid' | 'dashed' | 'dotted';
export type PointStyle = 'circle' | 'cross' | 'crossRot' | 'dash' | 'line' | 'rect' | 'rectRounded' | 'rectRot' | 'star' | 'triangle';

// Enhanced dataset type for line charts
export interface LineChartDataset {
  label: string;
  data: number[];
  backgroundColor?: string | string[];
  borderColor?: string | string[];
  borderWidth?: number;
  tension?: number;
  pointRadius?: number;
  pointHoverRadius?: number;
  borderDash?: number[];
  pointStyle?: PointStyle;
  fill?: boolean;
  yAxisID?: string;
  pointBorderWidth?: number;
  pointBackgroundColor?: string;
  pointBorderColor?: string;
  pointHitRadius?: number;
  cubicInterpolationMode?: 'default' | 'monotone';
  stepped?: boolean | 'before' | 'after' | 'middle';
  spanGaps?: boolean;
}

type LineChartProps = {
  chartType: 'basic' | 'multi-axis' | 'timeseries';
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const LineChart: React.FC<LineChartProps> = ({ chartType, customization, themeMode = 'light' }) => {
  // Keep local state for the chart data to ensure it's correctly synced with changes
  const [chartData, setChartData] = useState({
    labels: [...customization.labels],
    datasets: getDatasets()
  });

  // Update chart data when customization changes
  useEffect(() => {
    setChartData({
      labels: [...customization.labels],
      datasets: getDatasets()
    });
  }, [customization, chartType]);

  // Get datasets with appropriate configurations
  function getDatasets() {
    return customization.datasets.map((dataset, index) => {
      // Get line style from dataset or default to solid
      const lineStyle = dataset.lineStyle || 'solid';
      const borderDash = lineStyle === 'dashed' ? [5, 5] : lineStyle === 'dotted' ? [2, 2] : [];
      
      // Get point style from dataset or default to circle
      const pointStyle = dataset.pointStyle || 'circle';
      
      // Get line tension (curve) from dataset or default to 0.3
      const tension = typeof dataset.tension === 'number' ? dataset.tension : 0.3;
      
      // Get point radius from dataset or default values
      const pointRadius = typeof dataset.pointRadius === 'number' ? dataset.pointRadius : 3;
      const pointHoverRadius = typeof dataset.pointHoverRadius === 'number' ? dataset.pointHoverRadius : 5;
      
      // Get additional point styling options
      const pointBorderWidth = dataset.pointBorderWidth || 1;
      const pointBackgroundColor = Array.isArray(dataset.backgroundColor) 
        ? dataset.backgroundColor[0] 
        : dataset.pointBackgroundColor || dataset.backgroundColor || 'rgba(255, 99, 132, 0.5)';
      const pointBorderColor = Array.isArray(dataset.borderColor)
        ? dataset.borderColor[0]
        : dataset.pointBorderColor || dataset.borderColor || 'rgba(255, 99, 132, 1)';
      
      // Get cubic interpolation mode
      const cubicInterpolationMode = dataset.cubicInterpolationMode || 'default';
      
      // Get stepped line setting
      const stepped = dataset.stepped !== undefined ? dataset.stepped : false;
      
      // Basic configuration for all datasets
      const baseDataset: LineChartDataset = {
        label: dataset.label,
        data: dataset.data.slice(0, customization.labels.length),
        backgroundColor: dataset.backgroundColor || 'rgba(255, 99, 132, 0.5)',
        borderColor: dataset.borderColor || 'rgba(255, 99, 132, 1)',
        borderWidth: dataset.borderWidth || 1,
        tension: tension,
        pointRadius: pointRadius,
        pointHoverRadius: pointHoverRadius,
        borderDash: borderDash,
        pointStyle: pointStyle as PointStyle,
        fill: dataset.fill || false,
        pointBorderWidth: pointBorderWidth,
        pointBackgroundColor: pointBackgroundColor,
        pointBorderColor: pointBorderColor,
        cubicInterpolationMode: cubicInterpolationMode,
        stepped: stepped
      };
      
      // Special settings for timeseries
      if (chartType === 'timeseries') {
        baseDataset.spanGaps = true; // Allow gaps in time series data
      }
      
      // If it's a multi-axis chart, add axis configuration
      if (chartType === 'multi-axis') {
        return {
          ...baseDataset,
          // Alternate between left and right axis
          yAxisID: index % 2 === 0 ? 'y' : 'y1',
        };
      }
      
      return baseDataset;
    });
  }

  // Define chart options
  const getOptions = () => {
    // Theme-based colors
    const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
    const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
    
    const baseOptions = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top' as const,
          labels: {
            color: textColor,
            pointStyle: customization.options.legendPointStyle || 'circle',
            usePointStyle: true
          }
        },
        title: {
          display: true,
          text: customization.title,
          color: textColor,
          font: {
            size: 16,
            weight: 'bold' as const
          }
        },
        subtitle: {
          display: !!customization.subtitle,
          text: customization.subtitle || '',
          color: textColor,
          font: {
            size: 14,
            weight: 'normal' as const
          },
          padding: {
            bottom: 10
          }
        },
        tooltip: {
          backgroundColor: themeMode === 'dark' ? 'rgba(0, 0, 0, 0.7)' : 'rgba(255, 255, 255, 0.7)',
          titleColor: themeMode === 'dark' ? 'rgba(255, 255, 255, 0.9)' : 'rgba(0, 0, 0, 0.9)',
          bodyColor: themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)',
          borderColor: gridColor,
          borderWidth: 1,
          usePointStyle: true,
          pointStyle: customization.options.tooltipPointStyle || 'circle'
        }
      },
      scales: {
        x: {
          ticks: {
            color: textColor,
            // For timeseries with many datapoints, auto-skip labels to avoid overlap
            autoSkip: chartType === 'timeseries',
            maxRotation: chartType === 'timeseries' ? 45 : 0,
            autoSkipPadding: 10
          },
          grid: {
            color: gridColor
          },
          min: customization.options.scales?.xMin,
          max: customization.options.scales?.xMax,
          title: {
            display: true,
            text: chartType === 'timeseries' ? 'Time' : 'Category',
            color: textColor
          }
        },
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: chartType === 'basic' || chartType === 'timeseries' ? 'Value' : 'Primary Axis',
            color: textColor
          },
          ticks: {
            color: textColor
          },
          grid: {
            color: gridColor
          },
          min: customization.options.scales?.yMin,
          max: customization.options.scales?.yMax
        }
      }
    };
    
    // Add multi-axis configuration only if needed
    if (chartType === 'multi-axis') {
      return {
        ...baseOptions,
        scales: {
          ...baseOptions.scales,
          y1: {
            type: 'linear' as const,
            display: true,
            position: 'right' as const,
            grid: {
              drawOnChartArea: false,
              color: gridColor
            },
            title: {
              display: true,
              text: 'Secondary Axis',
              color: textColor
            },
            ticks: {
              color: textColor
            },
            min: customization.options.scales?.yMin,
            max: customization.options.scales?.yMax
          },
        }
      };
    }
    
    // For timeseries, adjust options for better readability with many points
    if (chartType === 'timeseries') {
      return {
        ...baseOptions,
        elements: {
          point: {
            radius: 2, // Smaller points for dense data
            hoverRadius: 5,
            hitRadius: 10,
          },
          line: {
            tension: 0.4 // Smooth curves
          }
        },
        interaction: {
          mode: 'index' as const,
          intersect: false,
        },
        scales: {
          ...baseOptions.scales,
          y: {
            ...baseOptions.scales.y,
            beginAtZero: true,
            suggestedMax: customization.options.scales?.yMax || undefined,
            ticks: {
              ...baseOptions.scales.y.ticks,
              precision: 0,
              stepSize: Math.ceil((customization.options.scales?.yMax || 100) / 10)
            }
          }
        }
      };
    }
    
    return baseOptions;
  };

  // Apply styling from customization
  const chartStyle = {
    backgroundColor: `${customization.options.backgroundColor} !important`,
    borderRadius: '8px',
    padding: '20px',
    border: `1px solid ${customization.options.borderColor}`,
    color: themeMode === 'dark' ? 'white' : 'black'
  };

  return (
    <div style={chartStyle} className="chart-container-wrapper">
      <Line options={getOptions()} data={chartData} />
    </div>
  );
};

export default LineChart; 