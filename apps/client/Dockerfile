FROM node:22-alpine

WORKDIR /app

ENV NODE_ENV=development

# Install deps first (cached layer unless package.json changes)
COPY package.json package-lock.json* ./
RUN npm install

# App code (mounted as a volume in dev via docker-compose.override.yml)
COPY . .

EXPOSE 3000

# Dev default: Next's own dev server with fast refresh.
# A separate prod stage (multi-stage build with `npm run build` +
# `output: standalone`) gets added when we do production hardening.
CMD ["npm", "run", "dev"]
