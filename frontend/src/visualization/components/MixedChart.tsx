import React, { useState, useEffect, useRef } from 'react';
import {
  Chart as ChartJS,
  LinearScale,
  CategoryScale,
  BarElement,
  PointElement,
  LineElement,
  Legend,
  Tooltip,
  LineController,
  BarController,
  Title,
  SubTitle
} from 'chart.js';
import { Chart } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  LinearScale,
  CategoryScale,
  BarElement,
  PointElement,
  LineElement,
  Legend,
  Tooltip,
  LineController,
  BarController,
  Title,
  SubTitle
);

type MixedChartProps = {
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const MixedChart: React.FC<MixedChartProps> = ({ customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
  
  const chartRef = useRef<HTMLDivElement>(null);
  const [chartData, setChartData] = useState({
    labels: [] as string[],
    datasets: [] as any[],
  });

  useEffect(() => {
    // Convert the customization data to mixed chart format
    // We'll alternate dataset types between 'bar' and 'line'
    const datasets = customization.datasets.map((dataset, index) => {
      // Ensure data length matches labels length
      const data = [...dataset.data];
      while (data.length < customization.labels.length) {
        data.push(Math.floor(Math.random() * 100));
      }
      
      // Alternate between bar and line chart types
      const chartType = index % 2 === 0 ? 'bar' : 'line';
      
      return {
        type: chartType,
        label: dataset.label,
        data: data.slice(0, customization.labels.length),
        backgroundColor: dataset.backgroundColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 0.5)`,
        borderColor: dataset.borderColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 1)`,
        borderWidth: 1,
        // Line chart specific options
        ...(chartType === 'line' ? {
          tension: 0.3,
          pointRadius: 5,
          pointHoverRadius: 7,
          fill: false,
          yAxisID: 'y'
        } : {
          // Bar chart specific options
          yAxisID: 'y1'
        }),
      };
    });

    setChartData({
      labels: customization.labels,
      datasets: datasets,
    });
  }, [customization]);

  // Set up options for the chart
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
          size: 16,
          weight: 'bold' as const
        }
      },
      subtitle: {
        display: !!customization.subtitle,
        text: customization.subtitle || '',
        color: textColor,
        font: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
          size: 14,
          weight: 'normal' as const
        },
        padding: {
          bottom: 10
        }
      },
      tooltip: {
        mode: 'index' as const,
        intersect: false,
        usePointStyle: true,
        pointStyle: customization.options.tooltipPointStyle || 'circle',
        backgroundColor: themeMode === 'dark' ? 'rgba(0, 0, 0, 0.7)' : 'rgba(255, 255, 255, 0.7)',
        titleColor: themeMode === 'dark' ? 'rgba(255, 255, 255, 0.9)' : 'rgba(0, 0, 0, 0.9)',
        bodyColor: themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)',
        borderColor: gridColor,
        borderWidth: 1,
        titleFont: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
          size: 14,
          weight: 'bold' as const
        },
        bodyFont: {
          family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
          size: 13
        }
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: 'Category',
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
            size: 12
          }
        },
        ticks: {
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
          }
        },
        grid: {
          color: gridColor
        }
      },
      y: {
        type: 'linear' as const,
        display: true,
        position: 'left' as const,
        title: {
          display: true,
          text: 'Line Chart Value',
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
            size: 12
          }
        },
        ticks: {
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
          }
        },
        grid: {
          drawOnChartArea: true,
          color: gridColor
        },
      },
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
          text: 'Bar Chart Value',
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif',
            size: 12
          }
        },
        ticks: {
          color: textColor,
          font: {
            family: '"IBM Plex Sans", "Roboto", "Helvetica", "Arial", sans-serif'
          }
        },
      },
    },
  };

  // Apply styling from customization
  const chartStyle = {
    backgroundColor: `${customization.options.backgroundColor} !important`,
    borderRadius: '8px',
    padding: '20px',
    border: `1px solid ${customization.options.borderColor}`,
    color: themeMode === 'dark' ? 'white' : 'black',
    position: 'relative' as const,
    width: '100%',
    height: '100%',
    minHeight: '500px',
    display: 'flex',
    flexDirection: 'column' as const
  };

  return (
    <div className="chart-container-wrapper" style={chartStyle}>
      <div 
        ref={chartRef} 
        style={{
          width: '100%', 
          height: '100%',
          flexGrow: 1,
          minHeight: '500px',
          position: 'relative'
        }}
      >
        <Chart 
          type="bar" 
          options={options} 
          data={chartData}
          style={{ 
            width: '100%', 
            height: '100%',
            position: 'absolute',
            top: 0,
            left: 0
          }}
        />
      </div>
    </div>
  );
};

export default MixedChart; 