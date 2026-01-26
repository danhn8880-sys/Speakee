# ============================================
# Speakee Frontend - Multi-stage Build
# Unified Dockerfile for dev and prod
# ============================================

# Stage 1: Build Vite app
FROM node:20-alpine AS build
WORKDIR /app

# Build arguments for Vite (build-time variables)
ARG VITE_PRODUCTION=true
ARG VITE_BASE_URL_PRODUCTION=/api/v1
ARG VITE_BASE_URL_DEV=/api/v1
ARG VITE_WEBSOCKET_URL_PRODUCTION=/api/v1
ARG VITE_WEBSOCKET_URL_DEV=/api/v1
ARG VITE_GOOGLE_CLIENT_ID

# Set environment variables for Vite build
ENV VITE_PRODUCTION=${VITE_PRODUCTION}
ENV VITE_BASE_URL_PRODUCTION=${VITE_BASE_URL_PRODUCTION}
ENV VITE_BASE_URL_DEV=${VITE_BASE_URL_DEV}
ENV VITE_WEBSOCKET_URL_PRODUCTION=${VITE_WEBSOCKET_URL_PRODUCTION}
ENV VITE_WEBSOCKET_URL_DEV=${VITE_WEBSOCKET_URL_DEV}
ENV VITE_GOOGLE_CLIENT_ID=${VITE_GOOGLE_CLIENT_ID}

COPY package*.json ./
RUN npm ci --no-audit --no-fund --include=optional
COPY . .

# Install platform-specific rollup package for Alpine Linux (musl)
RUN npm install @rollup/rollup-linux-x64-musl --save-optional || true
RUN npm run build

# Stage 2: Serve static files via Nginx
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html

# Copy template for envsubst
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template

# Default backend - overridden by environment
ARG API_BACKEND=api:8000
ENV API_BACKEND=${API_BACKEND}

# Use nginx's built-in envsubst support via docker-entrypoint.d
ENV NGINX_ENVSUBST_TEMPLATE_SUFFIX=.template
ENV NGINX_ENVSUBST_OUTPUT_DIR=/etc/nginx/conf.d

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
