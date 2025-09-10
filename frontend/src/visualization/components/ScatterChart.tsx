import React, { useEffect, useState } from 'react';
import {
  Chart as ChartJS,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  Title,
  SubTitle,
  ChartData
} from 'chart.js';
import { Scatter } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  Title,
  SubTitle
);

type ScatterChartProps = {
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const ScatterChart: React.FC<ScatterChartProps> = ({ customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
  
  // Initialize chart data
  const [chartData, setChartData] = useState<ChartData<'scatter', {x: number, y: number}[], unknown>>({
    datasets: []
  });

  // Process data for scatter chart format
  useEffect(() => {
    const datasets = customization.datasets.map((dataset, index) => {
      // For scatter plots, we need to convert the data to {x, y} format
      // We assume data is provided as [x1, y1, x2, y2, ...] flat array
      const pairs = [];
      for (let i = 0; i < dataset.data.length; i += 2) {
        if (i + 1 < dataset.data.length) {
          pairs.push({
            x: dataset.data[i],
            y: dataset.data[i + 1]
          });
        }
      }
      
      return {
        label: dataset.label,
        data: pairs,
        backgroundColor: dataset.backgroundColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 0.5)`,
        borderColor: dataset.borderColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 1)`,
        borderWidth: 1,
        pointRadius: dataset.pointRadius || 5,
        pointHoverRadius: dataset.pointHoverRadius || 7,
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
        text: customization.title || 'Scatter Chart',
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
          text: 'X Value',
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
          text: 'Y Value',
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
    }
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
      <Scatter options={options} data={chartData} />
    </div>
  );
};

export default ScatterChart; 