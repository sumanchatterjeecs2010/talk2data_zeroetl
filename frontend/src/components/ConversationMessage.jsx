import React, { useState, useEffect, useMemo } from 'react';
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  List,
  ListItem,
  ListItemText,
  Divider,
  Alert,
  Chip,
  useTheme,
  IconButton,
  Tooltip,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import rehypeSanitize from 'rehype-sanitize';
import rehypeHighlight from 'rehype-highlight';
import { Light as SyntaxHighlighter } from 'react-syntax-highlighter';
import mermaid from 'mermaid';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip as ChartTooltip,
  Legend,
  ArcElement,
} from 'chart.js/auto';
import { Prism as SyntaxHighlighterPrism } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
// Import chart components
import BarChart from '../visualization/components/BarChart';
import LineChart from '../visualization/components/LineChart';
import PieChart from '../visualization/components/PieChart';
// Import Material UI icons
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import BarChartIcon from '@mui/icons-material/BarChart';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import Snackbar from '@mui/material/Snackbar';
// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  ChartTooltip,
  Legend,
  ArcElement
);

// Initialize mermaid
mermaid.initialize({
  startOnLoad: true,
  theme: 'default',
  securityLevel: 'loose',
  fontFamily: 'monospace'
});

const ContentBlock = styled(Box)(({ theme }) => ({
  marginBottom: theme.spacing(2),
  '&:last-child': {
    marginBottom: 0,
  },
}));

const MessageHeader = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  marginBottom: theme.spacing(1),
}));

const MessageInfo = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
}));

const MessageTime = styled(Typography)(({ theme }) => ({
  fontSize: '0.75rem',
  color: theme.palette.text.secondary,
  marginLeft: theme.spacing(1),
}));

const MermaidWrapper = styled(Box)(({ theme }) => ({
  background: theme.palette.background.paper,
  padding: theme.spacing(2),
  borderRadius: theme.spacing(1),
  '& svg': {
    maxWidth: '100%',
    height: 'auto'
  }
}));

// Add a constant for standardized chart dimensions at the top of the file
const STANDARD_CHART_DIMENSIONS = {
  width: '800px',
  height: '600px'
};

// Update ChartWrapper for standardized dimensions
const ChartWrapper = styled(Box)(({ theme }) => ({
  background: theme.palette.background.paper,
  padding: theme.spacing(2),
  borderRadius: theme.spacing(1),
  margin: theme.spacing(1, 0),
  width: STANDARD_CHART_DIMENSIONS.width,
  height: STANDARD_CHART_DIMENSIONS.height,
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  '& canvas': {
    width: '100% !important',
    height: '100% !important',
  }
}));

const CodeBlock = styled(Box)(({ theme }) => ({
  backgroundColor: theme.palette.grey[900],
  borderRadius: theme.shape.borderRadius,
  padding: theme.spacing(2),
  margin: theme.spacing(1, 0),
  overflow: 'auto',
  '& pre': {
    margin: 0,
    fontFamily: '"Roboto Mono", monospace',
  },
}));

const StyledTableContainer = styled(TableContainer)(({ theme }) => ({
  margin: theme.spacing(2, 0),
  '& .MuiTableCell-root': {
    fontFamily: '"IBM Plex Sans", sans-serif',
  },
  '& .MuiTableCell-head': {
    backgroundColor: theme.palette.grey[800],
    color: theme.palette.grey[100],
  },
}));

const SourcesContainer = styled(Box)(({ theme }) => ({
  marginTop: theme.spacing(2),
  padding: theme.spacing(1),
  borderTop: `1px dashed ${theme.palette.divider}`,
}));

const SourceChip = styled(Chip)(({ theme }) => ({
  margin: theme.spacing(0.5),
  '& .MuiChip-label': {
    fontSize: '0.75rem',
  },
}));

const OpenIconButton = styled(IconButton)(({ theme }) => ({
  marginLeft: theme.spacing(1),
}));

const ChartIconButton = styled(IconButton)(({ theme }) => ({
  marginLeft: theme.spacing(1),
}));

const getFileNameFromPath = (path) => {
  // Extract just the filename from the full path
  return path.split('\\').pop().split('/').pop();
};

const ConversationMessage = ({ message, isUser }) => {
  const theme = useTheme();

  // Snackbar state for copy feedback
  const [copySnackbar, setCopySnackbar] = useState({ open: false, message: '', severity: 'success' });

  // Debug: Log message content on first render to help diagnose chart issues
  useEffect(() => {
    if (message && message.content && !isUser) {
      if (typeof message.content === 'object' && 
          (message.content.type === 'chart' || message.content.chartType)) {
        console.log('Chart data received:', message.content);
      }
    }
  }, [message, isUser]);

  const renderMermaidDiagram = async (id, code) => {
    try {
      const { svg } = await mermaid.render(id, code);
      document.getElementById(id).innerHTML = svg;
    } catch (error) {
      console.error('Mermaid rendering error:', error);
      document.getElementById(id).innerHTML = 'Failed to render diagram';
    }
  };

  const renderContent = (content) => {
    // Add debug logging to see what content we're receiving
    console.log("renderContent called with:", content);
    console.log("Content type:", typeof content);
    console.log("Is array:", Array.isArray(content));
    
    // If content is a string, render it directly
    if (typeof content === 'string') {
      return (
        <Typography variant="body1" component="div">
          {content}
        </Typography>
      );
    }

    // For backward compatibility, if content is missing type but has value
    if (content && typeof content === 'object' && content.value !== undefined && !content.type) {
      return (
        <Typography variant="body1" component="div">
          {content.value}
        </Typography>
      );
    }

    // If content is an array, render each item
    if (Array.isArray(content)) {
      return content.map((item, index) => (
        <Box key={index} sx={{ mb: 2 }}>
          {renderContent(item)}
        </Box>
      ));
    }

    // If we have a content object with chartType or chartDataSets, force it to be a chart
    if (content && typeof content === 'object' && (content.chartType || content.chartDataSets)) {
      console.log("Found chart data directly in content, converting to chart type");
      content = { type: 'chart', ...content };
    }

    // If we have a content object with a type
    if (content && typeof content === 'object' && content.type) {
      switch (content.type) {
        case 'text':
          return (
            <Typography variant="body1" component="div">
              {content.value}
            </Typography>
          );

        case 'error':
          return (
            <Alert severity="error" sx={{ mt: 1 }}>
              {content.value || 'An error occurred'}
            </Alert>
          );

        case 'markdown':
          return (
            <MarkdownContentWrapper>
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeRaw, rehypeSanitize, rehypeHighlight]}
                components={{
                  code: ({ node, inline, className, children, ...props }) => {
                    const match = /language-(\w+)/.exec(className || '');
                    // Log the raw markdown content before rendering
                    if (typeof content.value === 'string') {
                        console.log("Raw Markdown Input:\n", content.value);
                    }
                    return !inline && match ? (
                      <SyntaxHighlighterPrism
                        style={vscDarkPlus}
                        language={match[1]}
                        PreTag="div"
                        {...props}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighterPrism>
                    ) : (
                      <code className={className} {...props}>
                        {children}
                      </code>
                    );
                  },
                  table: ({ node, ...props }) => (
                    <StyledTableContainer component={Paper}>
                      <Table>
                        {props.children}
                      </Table>
                    </StyledTableContainer>
                  ),
                  thead: ({ node, ...props }) => (
                    <TableHead>
                      {props.children}
                    </TableHead>
                  ),
                  tbody: ({ node, ...props }) => (
                    <TableBody>
                      {props.children}
                    </TableBody>
                  ),
                  tr: ({ node, ...props }) => (
                    <TableRow>
                      {props.children}
                    </TableRow>
                  ),
                  th: ({ node, ...props }) => (
                    <TableCell component="th" scope="row">
                      {props.children}
                    </TableCell>
                  ),
                  td: ({ node, ...props }) => (
                    <TableCell>
                      {props.children}
                    </TableCell>
                  ),
                }}
              >
                {typeof content.value === 'string' ? content.value : JSON.stringify(content.value)}
              </ReactMarkdown>
            </MarkdownContentWrapper>
          );

        case 'code':
          return (
            <SyntaxHighlighter
              language={content.language || 'javascript'}
              PreTag="div"
            >
              {content.value}
            </SyntaxHighlighter>
          );

        case 'mermaid':
          const diagramId = `mermaid-${Math.random().toString(36).substr(2, 9)}`;
          useEffect(() => {
            renderMermaidDiagram(diagramId, content.value);
          }, [content.value]);
          return (
            <MermaidWrapper>
              <div id={diagramId} />
            </MermaidWrapper>
          );

        case 'table':
          // Handle both old format (headers/rows) and new format (columns/rows)
          const headers = content.headers || content.columns || [];
          const rows = content.rows || [];
          
          return (
            <StyledTableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    {headers.map((header, index) => (
                      <TableCell key={index}>{header}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {rows.map((row, rowIndex) => (
                    <TableRow key={rowIndex}>
                      {row.map((cell, cellIndex) => (
                        <TableCell key={cellIndex}>{cell}</TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </StyledTableContainer>
          );

        case 'alert':
          return (
            <Alert severity={content.severity || 'info'} sx={{ mt: 1 }}>
              {content.value || 'An error occurred'}
            </Alert>
          );

        case 'list':
          return (
            <List>
              {content.items.map((item, index) => (
                <ListItem key={index}>
                  <ListItemText primary={item} />
                </ListItem>
              ))}
            </List>
          );

        case 'tags':
          return (
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
              {content.tags.map((tag, index) => (
                <Chip key={index} label={tag} size="small" />
              ))}
            </Box>
          );

        case 'chart':
          try {
            // Wrap log in conditional
            if (import.meta.env.DEV) { 
              console.log("Rendering chart with content:", content);
            }
            
            // Store a reference to the chart data globally for easy access
            window._lastChartData = {
              chartType: content.chartType || 'bar-vertical',
              chartTitle: content.chartTitle || "Chart",
              chartSubTitle: content.chartSubTitle || "",
              chartDataLabels: content.chartDataLabels || [],
              chartDataSets: content.chartDataSets || []
            };
            // Wrap log in conditional
            if (import.meta.env.DEV) { 
              console.log("Stored last chart data for visualization:", window._lastChartData);
            }
            
            // Get the current theme
            const themeMode = theme.palette.mode;
            
            // Simplified chart handling - we just care about chartType, chartDataLabels and chartDataSets
            const chartType = content.chartType || 'bar-vertical';
            const chartTitle = content.chartTitle || "Chart";
            const chartSubTitle = content.chartSubTitle || "";
            const chartLabels = content.chartDataLabels || [];
            const chartDatasets = content.chartDataSets || [];
            
            // Validate required data
            if (!chartLabels.length || !chartDatasets.length) {
              // Wrap error log in conditional
              if (import.meta.env.DEV) { 
                console.error("Invalid chart data - missing labels or datasets:", content);
              }
              return (
                <Alert severity="error" sx={{ mt: 1 }}>
                  Unable to render chart: Missing chart data
                </Alert>
              );
            }

            // Create JSON string for visualization
            const chartJson = JSON.stringify({
              chartType: chartType,
              chartTitle: chartTitle,
              chartSubTitle: chartSubTitle,
              chartDataLabels: chartLabels,
              chartDataSets: chartDatasets
            }, null, 2);

            // Function to launch visualization
            const handleOpenVisualization = () => {
              // Wrap log in conditional
              if (import.meta.env.DEV) { 
                console.log("ConversationMessage: Opening visualization with jsonImport mode");
              }
              
              // Store chart data in localStorage
              localStorage.setItem('visualizationData', chartJson);
              
              // CRITICAL FIX: Directly set the visualizationMode in localStorage BEFORE calling toggleVisualization
              // Wrap log in conditional
              if (import.meta.env.DEV) {
                console.log("ConversationMessage: DIRECT SET localStorage visualizationMode=jsonImport");
              }
              localStorage.setItem('visualizationMode', 'jsonImport');
              
              // Add a small delay to ensure localStorage is set
              setTimeout(() => {
                // If onToggleVisualization exists in props, use it, otherwise open in new window
                if (window.toggleVisualization) {
                  // Wrap log in conditional
                  if (import.meta.env.DEV) {
                    console.log("ConversationMessage: Calling toggleVisualization with jsonImport mode");
                  }
                  window.toggleVisualization(true, 'jsonImport');
                } else {
                  // Open visualization in new window
                  window.open('/visualization?mode=import', '_blank');
                }
              }, 10);
            };
            
            // Create customization object for chart components
            const customization = {
              title: chartTitle,
              subtitle: chartSubTitle,
              labels: chartLabels,
              datasets: chartDatasets.map(ds => ({
                label: ds.datasetLabel || "Dataset",
                data: ds.data || [],
                backgroundColor: ds.backgroundColor || "rgba(75, 192, 192, 0.6)",
                borderColor: ds.borderColor || "rgba(75, 192, 192, 1)",
                borderWidth: ds.borderWidth || 1,
                // Include all other properties
                ...Object.fromEntries(
                  Object.entries(ds).filter(([key]) => 
                    !['datasetLabel', 'data', 'backgroundColor', 'borderColor', 'borderWidth'].includes(key)
                  )
                )
              })),
              options: {
                scales: {
                  yMin: undefined,
                  yMax: undefined,
                  xMin: undefined,
                  xMax: undefined
                },
                backgroundColor: theme.palette.background.paper,
                borderColor: theme.palette.divider,
                responsive: true,
                maintainAspectRatio: false,
              }
            };
            
            // Wrap log in conditional
            if (import.meta.env.DEV) { 
              console.log('Rendering chart with customization:', chartType, customization);
            }
            
            // Determine chart component based on type
            let ChartComponent;
            let chartTypeParam;
            
            if (chartType.startsWith('bar')) {
              ChartComponent = BarChart;
              chartTypeParam = chartType.replace('bar-', '') || 'vertical';
            } else if (chartType.startsWith('line')) {
              ChartComponent = LineChart;
              chartTypeParam = chartType.replace('line-', '') || 'basic';
            } else if (chartType === 'pie' || chartType === 'doughnut') {
              ChartComponent = PieChart;
              chartTypeParam = chartType;
            } else {
              return (
                <Alert severity="warning" sx={{ mt: 1 }}>
                  Unsupported chart type: {chartType}
                </Alert>
              );
            }
            
            return (
              <Box sx={{ 
                width: '100%', 
                display: 'flex', 
                justifyContent: 'center',
                margin: '10px 0'
              }}>
                <Box sx={{
                  width: STANDARD_CHART_DIMENSIONS.width,
                  height: STANDARD_CHART_DIMENSIONS.height,
                  position: 'relative',
                  overflow: 'hidden', // Prevent overflow
                  border: '1px solid',
                  borderColor: theme.palette.divider,
                  borderRadius: '8px'
                }}>
                  <ChartComponent
                    chartType={chartTypeParam}
                    customization={{
                      ...customization,
                      options: {
                        ...customization.options,
                        responsive: true,
                        maintainAspectRatio: true
                      }
                    }}
                    themeMode={themeMode}
                  />
                </Box>
              </Box>
            );
          } catch (error) {
            console.error("Error rendering chart:", error);
            return (
              <Alert severity="error" sx={{ mt: 1 }}>
                Error rendering chart: {error.message}
              </Alert>
            );
          }

        default:
          return (
            <Typography variant="body1" component="div">
              {content.value || JSON.stringify(content)}
            </Typography>
          );
      }
    }

    // Fallback for any other type of content
    return (
      <Typography variant="body1" component="div">
        {JSON.stringify(content)}
      </Typography>
    );
  };

  // Function to clean up markdown text
  const beautifyMarkdown = (text) => {
    if (typeof text !== 'string') return text;
    // 1. Trim leading/trailing whitespace
    let cleanedText = text.trim();
    // 2. Normalize newlines (CRLF to LF)
    cleanedText = cleanedText.replace(/\r\n/g, '\n');
    // 3. Consolidate multiple blank lines into a single blank line
    cleanedText = cleanedText.replace(/\n{3,}/g, '\n\n');
    // Add more beautification rules here if needed (e.g., standardizing list spacing)
    return cleanedText;
  };

  // Extract the actual content for rendering
  const contentToRender = useMemo(() => {
      if (!message) return null;
      
      console.log("Original message received:", message);
      console.log("Message keys:", Object.keys(message));
      console.log("Has attachments field:", 'attachments' in message);
      console.log("Attachments value:", message.attachments);
      console.log("Content value:", message.content);
      console.log("Content type:", typeof message.content);
      console.log("Intent:", message.intent);
      
      // Handle messages with explicit content_type (new format)
      if (message.content_type === 'chart' && message.content) {
          console.log('Detected message with content_type=chart', message);
          return {
              type: 'chart',
              ...message.content
          };
      }
      
      // Handle table content type (DuckDB-only queries)
      if (message.content_type === 'table' && message.content) {
          console.log('Detected message with content_type=table', message);
          return {
              type: 'table',
              columns: message.content.columns || [],
              rows: message.content.rows || [],
              table_names: message.content.table_names || []
          };
      }
      
      // Handle table data in attachments (hybrid queries) - check both attachments and direct table data
      if (message.attachments && Array.isArray(message.attachments)) {
          console.log('Found attachments array:', message.attachments);
          const tableAttachment = message.attachments.find(att => att.type === 'table');
          if (tableAttachment && tableAttachment.data) {
              console.log('Detected table data in attachments', tableAttachment.data);
              console.log('Table attachment type:', tableAttachment.type);
              console.log('Table data keys:', Object.keys(tableAttachment.data));
              
              // For hybrid queries, we need to show both table and text content
              const tableData = {
                  type: 'table',
                  columns: tableAttachment.data.columns || [],
                  rows: tableAttachment.data.rows || [],
                  table_names: tableAttachment.data.table_names || []
              };
              
              // Check if we also have text content (hybrid query)
              if (message.content && typeof message.content === 'object' && message.content.type === 'markdown') {
                  console.log('Detected hybrid query: both table and text content');
                  // Return array with both table and text content
                  return [
                      tableData,
                      { ...message.content, value: beautifyMarkdown(message.content.value) }
                  ];
              } else if (typeof message.content === 'string') {
                  console.log('Detected hybrid query: table data with string content');
                  // Return array with both table and text content
                  return [
                      tableData,
                      { type: 'markdown', value: beautifyMarkdown(message.content) }
                  ];
              } else if (message.content && typeof message.content === 'object' && message.content.value) {
                  console.log('Detected hybrid query: table data with object content');
                  // Return array with both table and text content
                  return [
                      tableData,
                      { type: 'markdown', value: beautifyMarkdown(message.content.value) }
                  ];
              } else if (message.content && typeof message.content === 'object' && message.content.type === 'markdown') {
                  console.log('Detected hybrid query: table data with markdown object content');
                  // Return array with both table and text content
                  return [
                      tableData,
                      { ...message.content, value: beautifyMarkdown(message.content.value) }
                  ];
              }
              
              // If no text content, just return table data
              return tableData;
          }
      }
      
      // Fallback: If we have table_names but no attachments, check if we can reconstruct the table data
      // This handles cases where the backend sends table names but the attachments field is missing
      if (message.table_names && message.table_names.length > 0 && !message.attachments) {
          console.log('Found table_names but no attachments - this suggests a hybrid query with missing table data');
          console.log('Table names found:', message.table_names);
          // For now, we'll still show the text response but log that table data should be present
          console.warn('Table data should be present for this query but attachments field is missing from response');
      }
      
      // Direct table detection - if content has columns and rows
      if (message.content && typeof message.content === 'object' && 
          (message.content.columns || message.content.headers) && 
          (message.content.rows || message.content.data)) {
          console.log('Detected direct table content in message', message.content);
          return {
              type: 'table',
              columns: message.content.columns || message.content.headers || [],
              rows: message.content.rows || message.content.data || [],
              table_names: message.content.table_names || []
          };
      }
      
      // Direct chart detection - if content has chartType or chartDataSets
      if (message.content && typeof message.content === 'object' && 
          (message.content.chartType || message.content.chartDataSets)) {
          console.log('Detected direct chart content in message', message.content);
          return {
              type: 'chart',
              ...message.content
          };
      }
      
      // If content is a string, treat it as markdown and beautify
      if (typeof message.content === 'string') {
          console.log('Detected string content, treating as markdown');
          return { type: 'markdown', value: beautifyMarkdown(message.content) };
      }
      
      // If content is an object
      if (message.content && typeof message.content === 'object') {
          // If it already has a type property
          if (message.content.type) {
              // Beautify if it's markdown
              if (message.content.type === 'markdown') {
                 return { ...message.content, value: beautifyMarkdown(message.content.value) };
              }
              // Return other types as is (chart, error)
              return message.content;
          }
          
          // Special handling for chart responses from the backend
          if (message.content.chartType || 
              message.content.data && message.content.data.datasets ||
              message.content.chartDataSets) {
              // New format with chartDataSets and chartDataLabels
              if (message.content.chartDataSets) {
                return {
                  type: 'chart',
                  chartType: message.content.chartType || 'bar-vertical',
                  chartTitle: message.content.chartTitle || 'Chart',
                  chartSubTitle: message.content.chartSubTitle || '',
                  chartDataLabels: message.content.chartDataLabels || [],
                  chartDataSets: message.content.chartDataSets || []
                };
              }
              // Old format with nested data and options
              return {
                type: 'chart',
                chartType: message.content.chartType || 'bar-vertical',
                data: message.content.data || {},
                options: message.content.options || {}
              };
          }
          
          // Handle nested content structure from backend
          if (message.content.content && typeof message.content.content === 'object') {
              if (message.content.content.type === 'chart') {
                  console.log('Nested chart data detected', message.content.content);
                  return message.content.content;
              }
              // Could potentially beautify nested markdown here too if needed
          }
          
          // For other object contents without a type, convert to text/markdown
          let fallbackValue = '';
          if (message.content.value) {
             fallbackValue = String(message.content.value);
          } else if (message.content.text) {
             fallbackValue = String(message.content.text);
          } else if (message.content.error) {
             // Error type is handled separately or returned as string
             return { type: 'error', value: String(message.content.error) };
          } else {
             // As a last resort, stringify the object and wrap in markdown code block
             console.log('Object content fallback, stringifying and treating as markdown');
             fallbackValue = `\`\`\`json\n${JSON.stringify(message.content, null, 2)}\n\`\`\``;
             // No further beautification needed for code blocks
             return { type: 'markdown', value: fallbackValue };
          }
          // Beautify the extracted string value and treat as markdown
          return { type: 'markdown', value: beautifyMarkdown(fallbackValue) };

      }
      
      // Final fallback if content is some other unexpected type
      console.log('Final fallback, applying beautify and returning as string/markdown');
      return { type: 'markdown', value: beautifyMarkdown(String(message.content || "No content")) };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [message]); // Recalculate only when the message prop changes

  // Wrapper for Markdown content with specific styling for lists/paragraphs
  const MarkdownContentWrapper = styled(Box)(({ theme }) => ({
    // Target direct paragraph children for consistent spacing
    '& > p': {
      marginBottom: theme.spacing(1.5), // Add space below paragraphs
      '&:last-child': {
          marginBottom: 0, // No space after the very last paragraph
      }
    },
    // Target lists for spacing and indentation
    '& ul, & ol': {
      paddingLeft: theme.spacing(3), // Indent lists
      marginBottom: theme.spacing(1.5), // Add space below lists
    },
    // Target direct list item children of top-level lists
    '& > ul > li, & > ol > li': {
        marginBottom: theme.spacing(1), // Add space between top-level list items
    },
    // Target nested lists specifically for further indentation if needed
    '& ul ul, & ul ol, & ol ul, & ol ol': {
        paddingLeft: theme.spacing(3), // Increase indent for nested lists
        marginTop: theme.spacing(0.5), // Add a bit of space above nested lists
        marginBottom: theme.spacing(0.5), // Add space below nested lists
    },
     // Target list items within nested lists
    '& ul ul > li, & ul ol > li, & ol ul > li, & ol ol > li': {
        marginBottom: theme.spacing(0.5), // Smaller space between nested list items
    },
  }));

  // Render the beautified content
  const renderedContent = useMemo(() => renderContent(contentToRender), [contentToRender]);

  if (!message) {
    return null;
  }

  return (
    <Box
      sx={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        marginBottom: theme.spacing(2),
        position: 'relative',
      }}
    >
      <Paper
        elevation={1}
        sx={{
          padding: theme.spacing(2),
          maxWidth: isUser ? '80%' : '95%',
          backgroundColor: isUser ? theme.palette.primary.main : theme.palette.background.paper,
          color: isUser ? theme.palette.primary.contrastText : theme.palette.text.primary,
          borderRadius: theme.spacing(2),
          boxShadow: theme.shadows[1],
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'stretch',
          '& pre': {
            margin: theme.spacing(1, 0),
            padding: theme.spacing(1),
            borderRadius: theme.spacing(1),
            backgroundColor: theme.palette.background.default,
            overflow: 'auto',
          },
          '& code': {
            fontFamily: 'monospace',
            backgroundColor: theme.palette.background.default,
            padding: '2px 4px',
            borderRadius: theme.spacing(0.5),
          },
          '& img': {
            maxWidth: '100%',
            height: 'auto',
            borderRadius: theme.spacing(1),
            margin: theme.spacing(1, 0),
            boxShadow: theme.shadows[1],
          },
        }}
      >
        <MessageHeader>
          <MessageInfo>
            <Typography variant="caption" component="span">
              {isUser ? 'You' : 'Assistant'}
            </Typography>
            {message.model && !isUser && (
              <Chip 
                size="small" 
                label={message.model} 
                sx={{ ml: 1, fontSize: '0.6rem', height: 18 }}
              />
            )}
            <MessageTime>
              {/* Display timestamp from message data if available */}
              {message.timestamp ? new Date(message.timestamp).toLocaleTimeString() : ''}
            </MessageTime>
          </MessageInfo>
          
          {!isUser && (() => {
            // Check if there's chart content
            const content = contentToRender;
            const isChart = content && typeof content === 'object' && 
                            (content.type === 'chart' || content.chartType);
            
            // Return buttons only if we have chart content
            return isChart ? (
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Tooltip title="Copy Chart Data">
                  <IconButton 
                    size="small" 
                    onClick={() => {
                      // Get chart data from cache or process it
                      let chartDataToUse;
                      if (window._lastChartData) {
                        chartDataToUse = window._lastChartData;
                      } else {
                        const processedContent = contentToRender;
                        if (processedContent && typeof processedContent === 'object') {
                          if (processedContent.type === 'chart' || processedContent.chartType) {
                            chartDataToUse = {
                              chartType: processedContent.chartType || 'bar-vertical',
                              chartTitle: processedContent.chartTitle || "Chart",
                              chartSubTitle: processedContent.chartSubTitle || "",
                              chartDataLabels: processedContent.chartDataLabels || [],
                              chartDataSets: processedContent.chartDataSets || []
                            };
                          }
                        }
                      }
                      // If we have data, copy to clipboard
                      if (chartDataToUse) {
                        const jsonString = JSON.stringify(chartDataToUse, null, 2);
                        // Try Clipboard API first
                        if (navigator.clipboard && navigator.clipboard.writeText) {
                          navigator.clipboard.writeText(jsonString)
                            .then(() => {
                              setCopySnackbar({ open: true, message: 'Chart data copied to clipboard!', severity: 'success' });
                            })
                            .catch(err => {
                              // Fallback to textarea method
                              try {
                                const textarea = document.createElement('textarea');
                                textarea.value = jsonString;
                                document.body.appendChild(textarea);
                                textarea.select();
                                document.execCommand('copy');
                                document.body.removeChild(textarea);
                                setCopySnackbar({ open: true, message: 'Chart data copied to clipboard [FB]!', severity: 'success' });
                              } catch (fallbackErr) {
                                setCopySnackbar({ open: true, message: 'Failed to copy chart data.', severity: 'error' });
                              }
                            });
                        } else {
                          // Fallback for older browsers
                          try {
                            const textarea = document.createElement('textarea');
                            textarea.value = jsonString;
                            document.body.appendChild(textarea);
                            textarea.select();
                            document.execCommand('copy');
                            document.body.removeChild(textarea);
                            setCopySnackbar({ open: true, message: 'Chart data copied to clipboard [FB]!', severity: 'success' });
                          } catch (fallbackErr) {
                            setCopySnackbar({ open: true, message: 'Failed to copy chart data.', severity: 'error' });
                          }
                        }
                      } else {
                        setCopySnackbar({ open: true, message: 'No chart data available to copy.', severity: 'error' });
                      }
                    }}
                    sx={{ 
                      p: 0.5,
                      backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.05)',
                      '&:hover': {
                        backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255,255,255,0.2)' : 'rgba(0,0,0,0.1)',
                      }
                    }}
                  >
                    <ContentCopyIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
                
                <Tooltip title="Open in Visualization Tool">
                  <IconButton 
                    size="small" 
                    onClick={() => {
                      // Wrap log in conditional
                      if (import.meta.env.DEV) { 
                        console.log("ConversationMessage: Visualization button clicked with jsonImport mode");
                      }
                      
                      // First try to use the cached chart data
                      let chartDataToUse;
                      if (window._lastChartData) {
                        // Wrap log in conditional
                        if (import.meta.env.DEV) { 
                          console.log("Using cached chart data:", window._lastChartData);
                        }
                        chartDataToUse = window._lastChartData;
                      } else {
                        // Fall back to processing message content
                        // Wrap log in conditional
                        if (import.meta.env.DEV) { 
                          console.log("No cached chart data, processing message content");
                        }
                        const processedContent = contentToRender;
                        // Wrap log in conditional
                        if (import.meta.env.DEV) { 
                          console.log("Processed content:", processedContent);
                        }
                        
                        // Check if the processed content is chart data
                        if (processedContent && typeof processedContent === 'object' && 
                            (processedContent.type === 'chart' || processedContent.chartType)) {
                          chartDataToUse = processedContent;
                        }
                      }
                      
                      // If we have chart data, store and open visualization
                      if (chartDataToUse) {
                        // Format as JSON string with indentation
                        const jsonString = JSON.stringify(chartDataToUse, null, 2);
                        // Wrap log in conditional
                        if (import.meta.env.DEV) { 
                          console.log("ConversationMessage: Storing in localStorage:", jsonString.substring(0, 100) + "...");
                        }
                        
                        // First, store the chart data
                        localStorage.setItem('visualizationData', jsonString);
                        
                        // CRITICAL FIX: Make sure we DIRECTLY SET the visualizationMode to 'jsonImport'
                        // BEFORE calling toggleVisualization
                        // Wrap log in conditional
                        if (import.meta.env.DEV) {
                          console.log("ConversationMessage: DIRECT SET localStorage visualizationMode=jsonImport");
                        }
                        localStorage.setItem('visualizationMode', 'jsonImport');
                        
                        // Then with a small delay, open the visualization dialog
                        setTimeout(() => {
                          // Wrap log in conditional
                          if (import.meta.env.DEV) { 
                            console.log("ConversationMessage: Calling toggleVisualization with jsonImport mode");
                          }
                          if (window.toggleVisualization) {
                            window.toggleVisualization(true, 'jsonImport');
                          }
                        }, 10);
                      } else {
                        // Wrap error log in conditional
                        if (import.meta.env.DEV) { 
                          console.error("Could not prepare chart data for visualization");
                        }
                      }
                    }}
                    sx={{ 
                      p: 0.5,
                      backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.05)',
                      '&:hover': {
                        backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255,255,255,0.2)' : 'rgba(0,0,0,0.1)',
                      }
                    }}
                  >
                    <BarChartIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>
            ) : null;
          })()}
        </MessageHeader>
        <Divider sx={{ mb: 1 }} />
        {renderedContent}
   
        
        {!isUser && message.sources && message.sources.length > 0 && (
          <SourcesContainer>
            <Typography variant="caption" color="textSecondary" sx={{ display: 'block', mb: 0.5 }}>
              Sources:
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
              {[...new Set(message.sources.map(source => getFileNameFromPath(source.source)))].map((uniqueSource, index) => (
                <SourceChip
                  key={index}
                  size="small"
                  label={uniqueSource}
                  variant="outlined"
                  color="primary"
                />
              ))}
            </Box>
          </SourcesContainer>
        )}
        
        {!isUser && message.table_names && message.table_names.length > 0 && (
          <SourcesContainer>
            <Typography variant="caption" color="textSecondary" sx={{ display: 'block', mb: 0.5 }}>
              Tables/Views:
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
              {message.table_names.map((tableName, index) => (
                <SourceChip
                  key={index}
                  size="small"
                  label={tableName}
                  variant="outlined"
                  color="secondary"
                />
              ))}
            </Box>
          </SourcesContainer>
        )}
        {message.error && (
          <Alert severity="error" sx={{ mt: 1 }}>
            {message.error}
          </Alert>
        )}
        {/* Snackbar for copy feedback */}
        <Snackbar
          open={copySnackbar.open}
          autoHideDuration={2000}
          onClose={() => setCopySnackbar({ ...copySnackbar, open: false })}
          message={copySnackbar.message}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
        />
      </Paper>
    </Box>
  );
};

export default ConversationMessage; 