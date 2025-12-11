#!/bin/bash

# Script to fix logs directory permissions
# This ensures both Docker containers and local development can write to logs

LOGS_DIR="./logs"

echo "🔧 Fixing logs directory permissions..."

# Remove existing logs directory if it exists
if [ -d "$LOGS_DIR" ]; then
    echo "📁 Removing existing logs directory..."
    sudo rm -rf "$LOGS_DIR"
fi

# Create logs directory with proper permissions
echo "📁 Creating logs directory..."
mkdir -p "$LOGS_DIR"

# Set permissions to allow both user and Docker to write
echo "🔐 Setting permissions (777)..."
chmod 777 "$LOGS_DIR"

echo "✅ Logs directory is ready!"
echo "📝 Path: $(pwd)/$LOGS_DIR"
