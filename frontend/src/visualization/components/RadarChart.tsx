import React, { useState, useEffect } from 'react';
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
  Title,
  SubTitle,
  ChartData
} from 'chart.js';
import { Radar } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
  Title,
  SubTitle
);

type RadarChartProps = {
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const RadarChart: React.FC<RadarChartProps> = ({ customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
  
  // Initialize the chart data
  const [chartData, setChartData] = useState<ChartData<'radar', number[], string>>({
    labels: [],
    datasets: []
  });

  // Process the data for radar chart format
  useEffect(() => {
    // Create processed datasets
    const datasets = customization.datasets.map((dataset, index) => {
      // Ensure data length matches labels length
      const data = [...dataset.data];
      while (data.length < customization.labels.length) {
        data.push(Math.floor(Math.random() * 100));
      }
      
      // Calculate colors if not provided
      const bgColor = dataset.backgroundColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 0.2)`;
      const borderColor = dataset.borderColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 1)`;
      
      return {
        label: dataset.label,
        data: data.slice(0, customization.labels.length),
        backgroundColor: bgColor,
        borderColor: borderColor,
        borderWidth: 1,
        pointBackgroundColor: dataset.pointBackgroundColor || borderColor,
        pointBorderColor: dataset.pointBorderColor || borderColor,
        pointHoverBackgroundColor: dataset.pointHoverBackgroundColor || borderColor,
        pointHoverBorderColor: dataset.pointHoverBorderColor || borderColor,
        pointBorderWidth: dataset.pointBorderWidth || 1,
        pointRadius: dataset.pointRadius || 3,
        pointHoverRadius: dataset.pointHoverRadius || 5,
        pointStyle: dataset.pointStyle || 'circle',
      };
    });
    
    setChartData({
      labels: customization.labels,
      datasets: datasets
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
        usePointStyle: true,
        pointStyle: customization.options.tooltipPointStyle || 'circle'
      }
    },
    scales: {
      r: {
        angleLines: {
          display: true,
          color: gridColor
        },
        grid: {
          color: gridColor
        },
        pointLabels: {
          color: textColor,
          font: {
            size: 12
          }
        },
        ticks: {
          color: textColor,
          backdropColor: themeMode === 'dark' ? 'rgba(0, 0, 0, 0.3)' : 'rgba(255, 255, 255, 0.3)',
          stepSize: 20
        },
        suggestedMin: customization.options.scales?.yMin || 0,
        suggestedMax: customization.options.scales?.yMax || 100
      }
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
      <Radar data={chartData} options={options} />
    </div>
  );
};

export default RadarChart; 