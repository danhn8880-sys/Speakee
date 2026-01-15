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
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
