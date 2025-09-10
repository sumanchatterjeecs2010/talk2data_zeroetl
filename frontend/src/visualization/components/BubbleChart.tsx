import React, { useEffect, useState } from 'react';
import {
  Chart as ChartJS,
  LinearScale,
  PointElement,
  Tooltip,
  Legend,
  Title,
  SubTitle,
  ChartData
} from 'chart.js';
import { Bubble } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  LinearScale,
  PointElement,
  Tooltip,
  Legend,
  Title,
  SubTitle
);

type BubbleChartProps = {
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const BubbleChart: React.FC<BubbleChartProps> = ({ customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
  
  // Initialize chart data
  const [chartData, setChartData] = useState<ChartData<'bubble', {x: number, y: number, r: number}[], unknown>>({
    datasets: []
  });

  // Process data for bubble chart format
  useEffect(() => {
    const datasets = customization.datasets.map((dataset, index) => {
      // For bubble charts, the data should be in {x, y, r} format
      let bubbleData: Array<{x: number, y: number, r: number}> = [];
      
      if (dataset.data.length > 0) {
        const firstItem = dataset.data[0];
        
        if (typeof firstItem === 'object' && firstItem !== null && 'x' in firstItem && 'y' in firstItem) {
          // Data is already in {x, y, r} format
          // Safely cast the data by mapping each item
          bubbleData = dataset.data.map(item => {
            const obj = item as any;
            return {
              x: obj.x,
              y: obj.y,
              r: obj.r || 5 // Default radius if not provided
            };
          });
        } else {
          // Data is in [x1, y1, r1, x2, y2, r2, ...] format
          const numericData = dataset.data as number[];
          for (let i = 0; i < numericData.length; i += 3) {
            if (i + 2 < numericData.length) {
              bubbleData.push({
                x: numericData[i],
                y: numericData[i + 1],
                r: numericData[i + 2]
              });
            }
          }
        }
      }
      
      return {
        label: dataset.label,
        data: bubbleData,
        backgroundColor: dataset.backgroundColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 0.5)`,
        borderColor: dataset.borderColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 1)`,
        borderWidth: 1,
        pointStyle: dataset.pointStyle || 'circle',
      };
    });
    
    setChartData({
      datasets
    });
  }, [customization]);

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    aspectRatio: 1,
    layout: {
      padding: {
        top: 20,
        right: 20,
        bottom: 20,
        left: 20
      }
    },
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
        text: customization.title || 'Bubble Chart',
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
        usePointStyle: true,
        pointStyle: customization.options.tooltipPointStyle || 'circle'
      }
    },
    scales: {
      x: {
        beginAtZero: true,
        title: {
          display: true,
          text: 'X Position',
          color: textColor
        },
        ticks: {
          color: textColor
        },
        grid: {
          color: gridColor
        },
        min: customization.options.scales?.xMin,
        max: customization.options.scales?.xMax
      },
      y: {
        beginAtZero: true,
        title: {
          display: true,
          text: 'Y Position',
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
      },
    },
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
    <div className="chart-container-wrapper" style={chartStyle}>
      <Bubble options={options} data={chartData} />
    </div>
  );
};

export default BubbleChart; 