FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# The address of the server part, fixed when the image is built.
ARG BACKEND_URL=http://backend:8000
# The public address (https://your-domain), used for search engines and link previews.
ARG SITE_URL=http://localhost:3000
ARG SAME_AS=
ENV BACKEND_URL=$BACKEND_URL NEXT_PUBLIC_SITE_URL=$SITE_URL NEXT_PUBLIC_SAME_AS=$SAME_AS NEXT_STANDALONE=1 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000 NEXT_TELEMETRY_DISABLED=1
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
