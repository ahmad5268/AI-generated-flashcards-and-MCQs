# Use Node LTS
# Stage 1: Build
FROM node:20 AS builder

WORKDIR /app
COPY package*.json ./
ARG VITE_BACKEND_URL
ENV VITE_BACKEND_URL=${VITE_BACKEND_URL}

# Clean install with legacy peer deps
RUN npm install --legacy-peer-deps
COPY . .

# Fix Rollup binary issue
RUN npm rebuild @rollup/rollup-linux-x64-gnu --update-binary

RUN npm run build

# Stage 2: Serve
FROM nginx:stable-alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]