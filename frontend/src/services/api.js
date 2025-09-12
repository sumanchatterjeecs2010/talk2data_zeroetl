import axios from 'axios';
import { v4 as uuidv4 } from 'uuid';

// Base URL for API requests - using import.meta.env for Vite instead of process.env
// Defaulting to a relative path ('/') so API requests go to the same origin the UI is served from.
// This is generally better for deployment and works with proxies like ngrok.
const API_BASE_URL = import.meta.env.VITE_API_URL || '/';

// Generate a unique ID for each browser session
const generateSessionId = () => {
  // Check if session ID already exists in localStorage
  let sessionId = localStorage.getItem('talk2data_session_id');
  if (!sessionId) {
    // Create a new session ID
    sessionId = uuidv4();
    localStorage.setItem('talk2data_session_id', sessionId);
  }
  return sessionId;
};

// Generic request ID generator
const generateRequestId = () => {
  return uuidv4().replace(/-/g, '').substring(0, 8);
};

// Create axios instance with default configuration
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000, // 60 seconds timeout
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  }
});

// Add request interceptor to inject session and request IDs
api.interceptors.request.use((config) => {
  // Generate or reuse session ID
  const sessionId = generateSessionId();
  
  // Generate a unique request ID for this request
  const requestId = generateRequestId();
  
  // Store the request ID for later reference
  config.requestId = requestId;
  
  // Add headers for tracing and authentication
  config.headers['x-session-id'] = sessionId;
  config.headers['x-request-id'] = requestId;
  config.headers['request-id'] = requestId; // For backend OpenTelemetry
  config.headers['X-User-ID'] = sessionId; // For backend authentication
  
  // Include timestamp for performance tracking
  config.metadata = { 
    startTime: new Date().getTime(),
    requestId: requestId
  };
  
  return config;
}, (error) => {
  return Promise.reject(error);
});

// Add response interceptor for timing and logging
api.interceptors.response.use((response) => {
  // Calculate request duration
  const endTime = new Date().getTime();
  const duration = endTime - response.config.metadata.startTime;
  
  // Log performance data to console in development
  if (import.meta.env.DEV) {
    console.log(`Request ${response.config.url} completed in ${duration}ms`);
    console.log(`Request ID: ${response.config.requestId}`);
  }
  
  // Add request ID to response for frontend reference
  response.requestId = response.config.requestId;
  
  return response;
}, (error) => {
  // Handle errors but still include timing information
  if (error.config && error.config.metadata) {
    const endTime = new Date().getTime();
    const duration = endTime - error.config.metadata.startTime;
    
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) { 
      console.error(`Request ${error.config.url} failed after ${duration}ms`);
      console.error(`Request ID: ${error.config.requestId}`);
    }
    
    // Add request ID to error object
    error.requestId = error.config.requestId;
  }
  
  return Promise.reject(error);
});

// API functions for various endpoints
export const sendMessage = async (messages, userId, provider = "openai", model = "gpt-4o", useRAG = true, useMCP = false, useKG = false) => {
  try {
    // console.log('Sending message to API', { messages, userId, provider, model, useRAG });
    const response = await api.post('/api/enhanced-chat', {
      messages,
      user_id: userId,
      provider,
      model,
      use_context: useRAG,
      use_mcp: useMCP,
      use_kg: useKG
    });
    
    // Log the request ID for debugging - wrap in conditional
    if (import.meta.env.DEV) { 
      console.log(`Message sent successfully, request ID: ${response.requestId}`);
    }
    
    // Log the full response payload
    if (import.meta.env.DEV) { // Log only in development
      console.log('Full response payload from /api/enhanced-chat:', response.data);
    }

    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) {
      console.error('Error sending message:', error);
      // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const saveConversation = async (title, messages, userId) => {
  try {
    const response = await api.post('/api/chat-history', {
      title,
      messages,
      user_id: userId
    });
    // Wrap log in conditional check
    if (import.meta.env.DEV) { 
      console.log(`Saved conversation successfully, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) {
      console.error('Error saving conversation:', error);
       // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const getConversations = async (userId) => {
  try {
    const response = await api.get(`/api/chat-history/${userId}`);
    // Wrap log in conditional check
    if (import.meta.env.DEV) {
      console.log(`Fetched conversations successfully, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) { 
      console.error('Error getting conversations:', error);
       // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const updateConversation = async (userId, title, messages) => {
  try {
    const response = await api.put(`/api/chat-history/${userId}/${title}`, {
      title,
      messages,
      user_id: userId
    });
    // Wrap log in conditional check
    if (import.meta.env.DEV) { 
      console.log(`Updated conversation successfully, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) {
      console.error('Error updating conversation:', error);
       // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const generateChartData = async (userId, query, dataMessages, provider = "openai", model = "gpt-4o") => {
  try {
    const response = await api.post('/api/generate-chartdata', {
      user_id: userId,
      query,
      data_messages: dataMessages,
      provider,
      model
    });
    
    console.log(`Chart data generated successfully, request ID: ${response.requestId}`);
    
    return response.data;
  } catch (error) {
    console.error('Error generating chart data:', error);
    
    if (error.requestId) {
      console.error(`Failed chart request ID: ${error.requestId}`);
    }
    
    throw error;
  }
};

export const refreshRAG = async () => {
  try {
    const response = await api.post('/api/refresh-rag');
    // Wrap log in conditional check
    if (import.meta.env.DEV) { 
      console.log(`RAG refresh successful, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) { 
      console.error('Error refreshing RAG:', error);
      // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const fetchModels = async () => {
  try {
    const response = await api.get('/api/models');
    // Wrap log in conditional check
    if (import.meta.env.DEV) { 
      console.log(`Fetched models successfully, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) { 
      console.error('Error fetching models:', error);
      // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const clearDatastore = async () => {
  try {
    const response = await api.delete('/api/clear-datastore');
    // Wrap log in conditional check
    if (import.meta.env.DEV) { 
      console.log(`Cleared datastore successfully, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    // Wrap error logs in conditional check
    if (import.meta.env.DEV) {
      console.error('Error clearing datastore:', error);
       // Include request ID in error for better troubleshooting
      if (error.requestId) {
        console.error(`Failed request ID: ${error.requestId}`);
      }
    }
    throw error;
  }
};

export const uploadStructured = async (formData) => {
  try {
    const response = await api.post('/api/upload-structured', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    if (import.meta.env.DEV) {
      console.log(`Structured upload successful, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    if (import.meta.env.DEV) {
      console.error('Error uploading structured data:', error);
      if (error.requestId) console.error(`Failed request ID: ${error.requestId}`);
    }
    throw error;
  }
};

export const uploadZeroETL = async (file, businessContext = '', provider = 'openai', model = 'gpt-4o') => {
  try {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('business_context', businessContext);
    formData.append('provider', provider);
    formData.append('model', model);
    
    const response = await api.post('/api/upload-csv-zeroetl', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    if (import.meta.env.DEV) {
      console.log(`ZeroETL upload successful, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    if (import.meta.env.DEV) {
      console.error('Error uploading ZeroETL data:', error);
      if (error.requestId) console.error(`Failed request ID: ${error.requestId}`);
    }
    throw error;
  }
};

export const getDuckDBCatalog = async () => {
  try {
    const response = await api.get('/api/duckdb-catalog');
    if (import.meta.env.DEV) {
      console.log(`Fetched DuckDB catalog, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    if (import.meta.env.DEV) {
      console.error('Error fetching DuckDB catalog:', error);
      if (error.requestId) console.error(`Failed request ID: ${error.requestId}`);
    }
    throw error;
  }
};

export const deleteStructuredFile = async (filename) => {
  try {
    const response = await api.delete(`/api/delete-structured-file?filename=${encodeURIComponent(filename)}`);
    if (import.meta.env.DEV) {
      console.log(`Structured file deleted, request ID: ${response.requestId}`);
    }
    return response.data;
  } catch (error) {
    if (import.meta.env.DEV) {
      console.error('Error deleting structured file:', error);
      if (error.requestId) console.error(`Failed request ID: ${error.requestId}`);
    }
    throw error;
  }
};

export default api; 