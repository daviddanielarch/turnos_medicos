# Builds the web app and serves it as a static SPA
FROM node:24-alpine AS build
WORKDIR /app

# VITE_* variables are inlined into the bundle at build time.
# Railway passes service variables as build args when they are declared here.
ARG VITE_API_HOST
ARG VITE_AUTH0_CLIENT_ID
ARG VITE_AUTH0_AUDIENCE
ENV VITE_API_HOST=$VITE_API_HOST \
    VITE_AUTH0_CLIENT_ID=$VITE_AUTH0_CLIENT_ID \
    VITE_AUTH0_AUDIENCE=$VITE_AUTH0_AUDIENCE

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
