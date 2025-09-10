import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  SubTitle,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { ChartCustomization, ChartDataset } from './ChartCustomizationForm';

// Register required Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  SubTitle
);

type BarChartProps = {
  chartType: 'vertical' | 'horizontal' | 'stacked' | 'floating' | 'histogram';
  customization: ChartCustomization;
  themeMode?: 'light' | 'dark';
};

// Type for floating bar data
interface FloatingBarData {
  x: string;
  [key: string]: any;
}

// Extended dataset type specifically for Bar chart
interface BarChartDataset {
  label: string;
  data: number[] | Array<number[]>;
  backgroundColor?: string | string[];
  borderColor?: string | string[];
  borderWidth?: number;
  barPercentage?: number;
  categoryPercentage?: number;
}

const BarChart: React.FC<BarChartProps> = ({ chartType, customization, themeMode = 'light' }) => {
  // Get datasets based on chart type
  const getDatasets = () => {
    // If customization data is provided, use it
    return customization.datasets.map(dataset => {
      const baseDataset: BarChartDataset = {
        label: dataset.label,
        data: [...dataset.data], // make a copy to prevent mutation
        backgroundColor: dataset.backgroundColor || 'rgba(255, 99, 132, 0.5)',
        borderColor: dataset.borderColor || 'rgba(255, 99, 132, 1)',
        borderWidth: dataset.borderWidth || 1
      };

      // For floating bars, we need to transform the data
      if (chartType === 'floating') {
        // For floating bars, convert single values to [0, value] arrays if needed
        const floatingData = dataset.data.map(value => [0, value]);
        baseDataset.data = floatingData;
      }
      
      // For histogram, set specific bar properties
      if (chartType === 'histogram') {
        baseDataset.barPercentage = 1.0;
        baseDataset.categoryPercentage = 0.9;
      }

      return baseDataset;
    });
  };

  function getOptions() {
    const isHorizontal = chartType === 'horizontal';
    
    // Theme-based colors
    const textColor = themeMode === 'dark' ? 'rgba(255, 255, 255, 0.7)' : 'rgba(0, 0, 0, 0.7)';
    
    // Base options for all chart types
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
          usePointStyle: true,
          pointStyle: customization.options.tooltipPointStyle || 'circle'
        }
      },
      scales: {
        x: {
          stacked: chartType === 'stacked',
          title: {
            display: true,
            text: isHorizontal ? 'Value' : (chartType === 'histogram' ? 'Bins' : 'Category'),
          },
          min: chartType !== 'horizontal' ? customization.options.scales?.xMin : undefined,
          max: chartType !== 'horizontal' ? customization.options.scales?.xMax : undefined
        },
        y: {
          stacked: chartType === 'stacked',
          beginAtZero: chartType !== 'floating',
          title: {
            display: true,
            text: isHorizontal ? 'Category' : (chartType === 'histogram' ? 'Frequency' : 'Value'),
          },
          min: chartType === 'horizontal' ? customization.options.scales?.xMin : customization.options.scales?.yMin,
          max: chartType === 'horizontal' ? customization.options.scales?.xMax : customization.options.scales?.yMax
        }
      },
      indexAxis: isHorizontal ? 'y' as const : 'x' as const,
    };

    return baseOptions;
  }

  const options = getOptions();

  const data = {
    labels: customization.labels,
    datasets: getDatasets(),
  };
  
  // Apply background styling - include !important to ensure style is applied
  const chartStyle = {
    backgroundColor: `${customization.options.backgroundColor} !important`,
    borderRadius: '8px',
    padding: '20px',
    border: `1px solid ${customization.options.borderColor}`,
    color: themeMode === 'dark' ? 'white' : 'black'
  };

  return (
    <div style={chartStyle} className="chart-container-wrapper">
      <Bar options={options} data={data as any} />
    </div>
  );
};

export default BarChart; 