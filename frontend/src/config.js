// API Configuration
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Log the API URL being used (only in development)
if (import.meta.env.DEV) {
    console.log('Using API URL:', API_BASE_URL);
}

// Other configuration constants can be added here
export const APP_NAME = 'Talk2Data';
export const APP_VERSION = '1.0.0'; 