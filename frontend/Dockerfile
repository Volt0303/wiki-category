FROM node:22

# Create working directory
WORKDIR /app

# Persist necessary packages in image
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

# Copy package.json only (for cache efficiency)
COPY package*.json ./

# Install global tools
RUN npm install -g vercel

# Open necessary ports
EXPOSE 3000

# devcontainer support
CMD ["sleep", "infinity"]
