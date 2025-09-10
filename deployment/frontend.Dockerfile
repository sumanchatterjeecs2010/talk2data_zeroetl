# Stage 1: Build the React application
FROM node:20-alpine as build

WORKDIR /app/frontend

# Copy package.json and package-lock.json (or yarn.lock)
COPY ./frontend/package.json ./frontend/package-lock.json* ./

# Install dependencies
RUN npm ci --loglevel warn # Use ci for cleaner installs

# Copy the rest of the frontend application code
COPY ./frontend .

# Build the application
RUN npm run build

# Stage 2: Serve the application using a lightweight server (e.g., Nginx)
FROM nginx:stable-alpine

# Copy the built assets from the build stage
COPY --from=build /app/frontend/dist /usr/share/nginx/html

# Copy custom Nginx configuration if needed (optional, can use default)
# COPY deployment/nginx-frontend.conf /etc/nginx/conf.d/default.conf

# Expose port 80 (Nginx default)
EXPOSE 80

# Start Nginx server
CMD ["nginx", "-g", "daemon off;"] 