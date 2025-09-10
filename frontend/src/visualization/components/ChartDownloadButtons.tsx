import React from 'react';
import { Box, IconButton, Tooltip } from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';
import { jsPDF } from 'jspdf';
import autoTable from 'jspdf-autotable';
import html2canvas from 'html2canvas';

// Add autoTable to jsPDF 
declare module 'jspdf' {
  interface jsPDF {
    autoTable: (options: any) => jsPDF;
  }
}

type ChartDataItem = number | number[] | { x: number; y: number; r?: number };

interface ChartDownloadButtonsProps {
  chartRef: React.RefObject<HTMLDivElement | null>;
  title: string;
  labels: string[];
  datasets: Array<{
    label: string;
    data: Array<ChartDataItem>;
    type?: string;
  }>;
  themeMode?: 'light' | 'dark';
}

const ChartDownloadButtons: React.FC<ChartDownloadButtonsProps> = ({
  chartRef,
  title,
  labels,
  datasets,
  themeMode = 'light'
}) => {
  // Download chart as an image
  const handleDownloadImage = () => {
    if (chartRef.current) {
      html2canvas(chartRef.current).then(canvas => {
        const url = canvas.toDataURL('image/png');
        const link = document.createElement('a');
        link.download = `${title.replace(/\s+/g, '-').toLowerCase()}-chart.png`;
        link.href = url;
        link.click();
      });
    }
  };

  // Download chart as PDF with table data
  const handleDownloadPDF = () => {
    if (chartRef.current) {
      html2canvas(chartRef.current).then(canvas => {
        const imgData = canvas.toDataURL('image/png');
        const pdf = new jsPDF('landscape', 'mm', 'a4');
        const imgProps = pdf.getImageProperties(imgData);
        const pdfWidth = pdf.internal.pageSize.getWidth();
        const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width;
        
        // Add title
        pdf.setFontSize(18);
        pdf.text(title, 14, 20);
        
        // Add chart image
        pdf.addImage(imgData, 'PNG', 14, 30, pdfWidth - 28, pdfHeight - 40);
        
        // Create data for table
        const tableData = datasets.map(dataset => {
          // Handle both simple arrays and arrays of objects or arrays
          let rowData: (string | number)[] = [dataset.label];
          
          dataset.data.forEach((item, idx) => {
            if (idx < labels.length) {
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
          
          return rowData;
        });
        
        // Add table
        pdf.addPage();
        pdf.setFontSize(16);
        pdf.text('Chart Data', 14, 20);
        
        // Add header row with labels
        const tableHeaders = ['Dataset', ...labels];
        
        // Use autoTable as a separate import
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
        
        pdf.save(`${title.replace(/\s+/g, '-').toLowerCase()}-chart-with-data.pdf`);
      });
    }
  };

  return (
    <Box sx={{ 
      position: 'absolute', 
      top: 10, 
      right: 10, 
      zIndex: 999,
      display: 'flex',
      gap: 1,
      backgroundColor: themeMode === 'dark' ? 'rgba(0,0,0,0.5)' : 'rgba(255,255,255,0.7)',
      borderRadius: '4px',
      padding: '2px',
      boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
    }}>
      <Tooltip title="Download as Image">
        <IconButton 
          size="small" 
          onClick={handleDownloadImage}
          sx={{ 
            color: themeMode === 'dark' ? 'rgba(255,255,255,0.8)' : 'rgba(0,0,0,0.7)',
            padding: '4px'
          }}
        >
          <DownloadIcon fontSize="small" />
        </IconButton>
      </Tooltip>
      <Tooltip title="Download as PDF with data">
        <IconButton 
          size="small" 
          onClick={handleDownloadPDF}
          sx={{ 
            color: themeMode === 'dark' ? 'rgba(255,255,255,0.8)' : 'rgba(0,0,0,0.7)',
            padding: '4px'
          }}
        >
          <PictureAsPdfIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </Box>
  );
};

export default ChartDownloadButtons; 