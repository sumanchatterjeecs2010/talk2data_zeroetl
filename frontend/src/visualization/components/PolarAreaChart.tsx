import React, { useEffect, useState, useRef } from 'react';
import {
  Chart as ChartJS,
  RadialLinearScale,
  ArcElement,
  Tooltip,
  Legend,
  Title,
  SubTitle,
  ChartData
} from 'chart.js';
import { PolarArea } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  RadialLinearScale,
  ArcElement,
  Tooltip,
  Legend,
  Title,
  SubTitle
);

type PolarAreaChartProps = {
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const PolarAreaChart: React.FC<PolarAreaChartProps> = ({ customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
  
  // Add chart reference
  const chartRef = useRef<HTMLDivElement>(null);
  
  // Initialize chart data
  const [chartData, setChartData] = useState<ChartData<'polarArea', number[], string>>({
    labels: [],
    datasets: []
  });

  // Process data for polar area chart format
  useEffect(() => {
    // For polar area charts, we typically use one dataset with multiple data points
    const dataset = customization.datasets[0];
    
    // Use the provided data points directly without scaling
    const data = dataset.data.slice(0, customization.labels.length);
    
    // Handle color arrays for each segment
    let backgroundColor, borderColor;
    
    if (Array.isArray(dataset.backgroundColor)) {
      backgroundColor = dataset.backgroundColor as string[];
    } else if (dataset.backgroundColor) {
      const baseColor = dataset.backgroundColor as string;
      backgroundColor = customization.labels.map(() => baseColor);
    } else {
      backgroundColor = [
        'rgba(255, 99, 132, 0.5)',
        'rgba(54, 162, 235, 0.5)',
        'rgba(255, 206, 86, 0.5)',
        'rgba(75, 192, 192, 0.5)',
        'rgba(153, 102, 255, 0.5)',
        'rgba(255, 159, 64, 0.5)',
      ];
    }
    
    if (Array.isArray(dataset.borderColor)) {
      borderColor = dataset.borderColor as string[];
    } else if (dataset.borderColor) {
      const baseColor = dataset.borderColor as string;
      borderColor = customization.labels.map(() => baseColor);
    } else {
      borderColor = [
        'rgba(255, 99, 132, 1)',
        'rgba(54, 162, 235, 1)',
        'rgba(255, 206, 86, 1)',
        'rgba(75, 192, 192, 1)',
        'rgba(153, 102, 255, 1)',
        'rgba(255, 159, 64, 1)',
      ];
    }
    
    setChartData({
      labels: customization.labels,
      datasets: [{
        label: dataset.label,
        data: data,
        backgroundColor: backgroundColor.slice(0, customization.labels.length),
        borderColor: borderColor.slice(0, customization.labels.length),
        borderWidth: 1,
      }]
    });
  }, [customization]);

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top' as const,
        labels: {
          color: textColor,
          pointStyle: customization.options.legendPointStyle || 'circle',
          usePointStyle: true,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
          }
        }
      },
      title: {
        display: true,
        text: customization.title,
        color: textColor,
        font: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
          size: 14,
          weight: 'bold' as const
        }
      },
      subtitle: {
        display: !!customization.subtitle,
        text: customization.subtitle || '',
        color: textColor,
        font: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
          size: 12,
          weight: 'normal' as const
        },
        padding: {
          bottom: 8
        }
      },
      tooltip: {
        usePointStyle: true,
        pointStyle: customization.options.tooltipPointStyle || 'circle',
        titleFont: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
        },
        bodyFont: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
        }
      }
    },
    scales: {
      r: {
        pointLabels: {
          display: true,
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
            size: 12,
          },
        },
        grid: {
          color: gridColor
        },
        ticks: {
          color: textColor,
          backdropColor: themeMode === 'dark' ? 'rgba(0, 0, 0, 0.3)' : 'rgba(255, 255, 255, 0.3)',
          stepSize: Math.max(10, Math.ceil((customization.options.scales?.yMax || 100) / 10)),
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
          }
        },
        suggestedMin: customization.options.scales?.yMin || 0,
        suggestedMax: customization.options.scales?.yMax || 100,
      },
    },
  };

  // Apply styling from customization
  const chartContainerStyle = {
    backgroundColor: `${customization.options.backgroundColor} !important`,
    borderRadius: '8px',
    padding: '12px',
    border: `1px solid ${customization.options.borderColor}`,
    color: themeMode === 'dark' ? 'white' : 'black',
    position: 'relative' as const,
    width: '100%',
    height: '100%',
    minHeight: '500px',
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
    justifyContent: 'center'
  };

  const chartStyle = {
    width: '100%',
    height: '100%',
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: '500px',
    position: 'relative' as const
  };

  return (
    <div className="chart-container-wrapper" style={chartContainerStyle}>
      <div ref={chartRef} style={chartStyle}>
        <PolarArea options={options} data={chartData} />
      </div>
    </div>
  );
};

export default PolarAreaChart; 