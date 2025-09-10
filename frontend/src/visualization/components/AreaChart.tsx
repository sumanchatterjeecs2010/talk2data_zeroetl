import React, { useState, useEffect } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Filler,
  Legend,
  SubTitle,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { ChartCustomization } from './ChartCustomizationForm';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler, // This is important for area charts
  SubTitle
);

type AreaChartProps = {
  chartType: 'basic' | 'stacked';
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

const AreaChart: React.FC<AreaChartProps> = ({ chartType, customization, themeMode = 'light' }) => {
  const [chartData, setChartData] = useState({
    labels: [] as string[],
    datasets: [] as any[],
  });

  // Theme-based colors
  const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
  const gridColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';

  useEffect(() => {
    // Convert the customization data to area chart format
    // The key difference for area charts is setting fill: true
    const datasets = customization.datasets.map((dataset, index) => {
      // Ensure data length matches labels length
      const data = [...dataset.data];
      while (data.length < customization.labels.length) {
        data.push(Math.floor(Math.random() * 100));
      }
      
      // Get line style from dataset or default to solid
      const lineStyle = dataset.lineStyle || 'solid';
      const borderDash = lineStyle === 'dashed' ? [5, 5] : lineStyle === 'dotted' ? [2, 2] : [];
      
      // Get point style from dataset or default to circle
      const pointStyle = dataset.pointStyle || 'circle';
      
      // Get line tension (curve) from dataset or default to 0.4
      const tension = typeof dataset.tension === 'number' ? dataset.tension : 0.4;
      
      // Get point radius from dataset or default values
      const pointRadius = typeof dataset.pointRadius === 'number' ? dataset.pointRadius : 3;
      const pointHoverRadius = typeof dataset.pointHoverRadius === 'number' ? dataset.pointHoverRadius : 5;
      
      return {
        label: dataset.label,
        data: data.slice(0, customization.labels.length),
        borderColor: dataset.borderColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 1)`,
        backgroundColor: dataset.backgroundColor || `rgba(${index * 50 % 255}, ${255 - index * 50 % 255}, ${150 + index * 20 % 100}, 0.5)`,
        fill: dataset.fill !== undefined ? dataset.fill : true,
        tension: tension,
        borderDash: borderDash,
        pointStyle: pointStyle,
        pointRadius: pointRadius,
        pointHoverRadius: pointHoverRadius,
        // For stacked area charts
        ...(chartType === 'stacked' ? { stack: 'stack1' } : {}),
      };
    });

    setChartData({
      labels: customization.labels,
      datasets: datasets,
    });
  }, [customization, chartType]);

  // Set up options for the chart
  const options = {
    responsive: true,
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
      y: {
        stacked: chartType === 'stacked',
        beginAtZero: true,
        title: {
          display: true,
          text: 'Value',
          color: textColor
        },
        ticks: {
          color: textColor,
          precision: 0,
          stepSize: Math.ceil((customization.options.scales?.yMax || 100) / 10)
        },
        grid: {
          color: gridColor
        },
        min: customization.options.scales?.yMin,
        suggestedMax: customization.options.scales?.yMax || undefined
      },
      x: {
        stacked: chartType === 'stacked',
        title: {
          display: true,
          text: 'Category',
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
    },
    elements: {
      line: {
        tension: 0.4, // Add curve to the line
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
      <Line options={options} data={chartData} />
    </div>
  );
};

export default AreaChart; 