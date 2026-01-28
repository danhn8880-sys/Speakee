# Stage 1: Build Vite app
FROM node:20-alpine AS build
WORKDIR /app

# Build arguments for Vite (build-time variables)
ARG VITE_PRODUCTION
ENV VITE_PRODUCTION=${VITE_PRODUCTION}

COPY package*.json ./
RUN npm ci --no-audit --no-fund --include=optional
COPY . .
# Cài đặt trực tiếp package thiếu cho Alpine Linux (musl)
RUN npm install @rollup/rollup-linux-x64-musl --save-optional || true
RUN npm run build

# Stage 2: Serve static files via Nginx
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Copy template for envsubst
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template

# Default backend for production
ENV API_BACKEND=api:8000

# Use nginx's built-in envsubst support via docker-entrypoint.d
# The nginx:alpine image automatically processes /etc/nginx/templates/*.template files
# and outputs to /etc/nginx/conf.d/ with envsubst
# We need to specify which vars to substitute (to avoid replacing nginx vars like $uri)
ENV NGINX_ENVSUBST_TEMPLATE_SUFFIX=.template
ENV NGINX_ENVSUBST_OUTPUT_DIR=/etc/nginx/conf.d

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
