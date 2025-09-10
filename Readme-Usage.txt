# Talk2Data Usage Guide

## MainPanel Component Structure

```
MainPanel
├── ChatContainer (styled Box)
│   ├── MessagesContainer (styled Box)
│   │   ├── ConversationMessage components
│   │   └── CircularProgress (loading state)
│   └── InputContainer (styled Box)
│       ├── TextField (message input)
│       └── IconButton (send button)
```

## Component Details

### a) ChatContainer
- **Purpose**: Main wrapper component for the entire chat interface
- **Layout**: Full height with flex column layout
- **Styling**: Background color and padding

### b) MessagesContainer
- **Purpose**: Scrollable container for all conversation messages
- **Layout**: Takes remaining space (flex: 1)
- **Features**: Auto-scroll to bottom, message history

### c) InputContainer
- **Purpose**: Message input area with send functionality
- **Layout**: Fixed height at bottom
- **Features**: Text input, send button, character count

## Response Handling Flow

### Message Processing
Each message is rendered through the `ConversationMessage` component which handles different content types:

```javascript
const handleSend = async () => {
  // 1. Create user message
  const userMessage = {
    role: 'user',
    content: { type: 'text', value: input }
  };
  
  // 2. Add user message to chat
  setMessages(prev => [...prev, userMessage]);
  setInput('');
  setIsLoading(true);

  try {
    // 3. Send to backend API
    const response = await apiService.sendMessage(input);
    
    // 4. Add assistant response to chat
    setMessages(prev => [...prev, response]);
  } catch (error) {
    // 5. Handle errors
    setMessages(prev => [...prev, {
      role: 'assistant',
      content: { 
        type: 'alert',
        severity: 'error',
        value: 'Sorry, there was an error processing your request.'
      }
    }]);
  } finally {
    setIsLoading(false);
  }
};
```

## Supported Content Types

### Text Content
```javascript
{
  type: 'text', 
  value: 'Hello! This is plain text content.'
}
```

### Markdown Content
```javascript
{
  type: 'markdown', 
  value: '# Title\n\n**Bold text** and *italic text*.\n\n- List item 1\n- List item 2'
}
```

### Code Blocks
```javascript
{
  type: 'code', 
  value: 'function example() {\n  console.log("Hello World");\n}',
  language: 'javascript'
}
```

### Mermaid Diagrams
```javascript
{
  type: 'mermaid', 
  value: 'graph TD\nA[Start] --> B[Process]\nB --> C[End]'
}
```

### Tables
```javascript
{
  type: 'table',
  headers: ['Name', 'Value', 'Status'],
  rows: [
    ['Item 1', '100', 'Active'],
    ['Item 2', '200', 'Inactive']
  ]
}
```

### Charts
```javascript
{
  type: 'chart',
  chartType: 'line', // 'line' | 'bar' | 'pie' | 'doughnut'
  data: {
    labels: ['Jan', 'Feb', 'Mar'],
    datasets: [{
      label: 'Sales',
      data: [65, 59, 80],
      borderColor: 'rgb(75, 192, 192)',
      backgroundColor: 'rgba(75, 192, 192, 0.2)'
    }]
  },
  options: {
    responsive: true,
    plugins: {
      title: {
        display: true,
        text: 'Monthly Sales'
      }
    }
  }
}
```

### Alerts
```javascript
{
  type: 'alert',
  severity: 'info', // 'info' | 'warning' | 'error' | 'success'
  value: 'Important information for the user'
}
```

### Lists
```javascript
{
  type: 'list',
  items: ['Item 1', 'Item 2', 'Item 3']
}
```

### Tags
```javascript
{
  type: 'tags',
  tags: ['Tag 1', 'Tag 2', 'Tag 3']
}
```

## Complete Response Example

```javascript
{
  role: 'assistant',
  content: [
    // Text content
    { type: 'text', value: 'Here\'s your analysis:' },
    
    // Markdown content
    { 
      type: 'markdown', 
      value: '# Analysis Results\n\nBased on your data, here are the key findings...'
    },
    
    // Chart
    {
      type: 'chart',
      chartType: 'line',
      data: {
        labels: ['Jan', 'Feb', 'Mar'],
        datasets: [{
          label: 'Revenue',
          data: [65, 59, 80],
          borderColor: 'rgb(75, 192, 192)'
        }]
      }
    },
    
    // Table
    {
      type: 'table',
      headers: ['Metric', 'Value', 'Change'],
      rows: [
        ['Revenue', '$1.2M', '+15%'],
        ['Users', '1,500', '+8%']
      ]
    },
    
    // Alert
    {
      type: 'alert',
      severity: 'info',
      value: 'Data updated as of today'
    }
  ]
}
```

## Chart Features

### Supported Chart Types
- **Line charts**: Time series data
- **Bar charts**: Categorical comparisons
- **Pie charts**: Proportions and percentages
- **Doughnut charts**: Alternative to pie charts

### Chart Styling
- **Responsive design**: Adapts to container size
- **Theme integration**: Uses app's color scheme
- **Interactive tooltips**: Hover for details
- **Legend support**: Multiple datasets
- **Customizable options**: Full Chart.js configuration

### Chart Example
```javascript
{
  type: 'chart',
  chartType: 'line',
  data: {
    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May'],
    datasets: [{
      label: 'Sales',
      data: [65, 59, 80, 81, 56],
      borderColor: 'rgb(75, 192, 192)',
      backgroundColor: 'rgba(75, 192, 192, 0.2)',
      tension: 0.1
    }]
  },
  options: {
    responsive: true,
    plugins: {
      title: {
        display: true,
        text: 'Monthly Sales Trend'
      },
      legend: {
        display: true
      }
    },
    scales: {
      y: {
        beginAtZero: true
      }
    }
  }
}
```

## Error Handling

### Network Errors
```javascript
catch (error) {
  setMessages(prev => [...prev, {
    role: 'assistant',
    content: { 
      type: 'alert',
      severity: 'error',
      value: 'Network error: Unable to connect to the server.'
    }
  }]);
}
```

### API Errors
```javascript
catch (error) {
  const errorMessage = error.response?.data?.detail || 'An unexpected error occurred';
  setMessages(prev => [...prev, {
    role: 'assistant',
    content: { 
      type: 'alert',
      severity: 'error',
      value: `Error: ${errorMessage}`
    }
  }]);
}
```

## Performance Considerations

### Message Rendering
- **Virtual scrolling**: For large message histories
- **Lazy loading**: For heavy content types
- **Memoization**: Prevent unnecessary re-renders

### Chart Optimization
- **Debounced updates**: Prevent excessive chart redraws
- **Data limits**: Cap dataset sizes for performance
- **Progressive loading**: Load charts as needed

