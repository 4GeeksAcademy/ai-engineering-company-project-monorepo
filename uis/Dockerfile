FROM node:22-alpine

WORKDIR /app

# Install each Next.js application from its own lockfile so their dependency
# trees remain isolated, even though they share this development container.
COPY website/package.json website/package-lock.json ./website/
RUN cd website && npm ci

COPY backoffice/package.json backoffice/package-lock.json ./backoffice/
RUN cd backoffice && npm ci

COPY website ./website
COPY backoffice ./backoffice
COPY start.sh ./start.sh
RUN chmod +x /app/start.sh

ENV HOSTNAME=0.0.0.0

EXPOSE 3000 3001

CMD ["/bin/sh", "/app/start.sh"]