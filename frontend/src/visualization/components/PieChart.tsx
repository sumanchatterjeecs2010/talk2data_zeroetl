import React, { useEffect, useState } from 'react';
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  Title,
  SubTitle
} from 'chart.js';
import { Pie, Doughnut } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register required Chart.js components
ChartJS.register(
  ArcElement,
  Tooltip,
  Legend,
  Title,
  SubTitle
);

type PieChartProps = {
  chartType: 'pie' | 'doughnut';
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const PieChart: React.FC<PieChartProps> = ({ chartType, customization, themeMode = 'light' }) => {
  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  
  // Configure dataset colors to match labels
  const getDataset = () => {
    const dataset = customization.datasets[0]; // Pie charts typically have one dataset
    
    // Use the provided data points or generate random ones
    const data = [...dataset.data];
    
    // Make sure we have enough data points to match the labels
    while (data.length < customization.labels.length) {
      data.push(Math.floor(Math.random() * 100));
    }
    
    // For pie charts, we might have an array of background colors
    // or a single color that gets applied to all segments
    let backgroundColor;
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
    
    // Same approach for border colors
    let borderColor;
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

    // Make sure we only use colors for the labels we have
    // and that data length matches labels length
    const filteredData = dataset.data.slice(0, customization.labels.length);
    
    return {
      label: dataset.label,
      data: filteredData,
      backgroundColor: backgroundColor.slice(0, customization.labels.length),
      borderColor: borderColor.slice(0, customization.labels.length),
      borderWidth: 1,
    };
  };
  
  // Keep local state for the chart data to ensure it's correctly synced with label changes
  const [chartData, setChartData] = useState({
    labels: [...customization.labels],
    datasets: [getDataset()]
  });

  // Update chart data when customization changes
  useEffect(() => {
    setChartData({
      labels: [...customization.labels],
      datasets: [getDataset()]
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
      {chartType === 'pie' ? 
        <Pie data={chartData} options={options} /> : 
        <Doughnut data={chartData} options={options} />}
    </div>
  );
};

export default PieChart; 