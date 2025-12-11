#!/bin/sh
set -e

# Start MinIO server in background
minio server /data --console-address ":9001" &
MINIO_PID=$!

# Wait for MinIO to be ready
echo "Waiting for MinIO to start..."
sleep 5

# Check if MinIO is ready
until curl -sf http://localhost:9000/minio/health/live > /dev/null 2>&1; do
    echo "Waiting for MinIO..."
    sleep 2
done

echo "MinIO is ready. Setting up buckets..."

# Install mc if not exists (minio/minio image has it)
if command -v mc > /dev/null 2>&1; then
    # Set up mc alias
    mc alias set myminio http://localhost:9000 ${MINIO_ROOT_USER:-minioadmin} ${MINIO_ROOT_PASSWORD:-minioadmin}
    
    # Set public download policy for scenario-images
    mc anonymous set download myminio/scenario-images
    
    # Set public download policy for pronunciation audio files
    mc anonymous set download myminio/audio-files/pronunciation
    
    echo "✅ Buckets created and policies set!"
else
    echo "⚠️ mc not found, skipping bucket setup"
fi

# Wait for MinIO process (keep container running)
wait $MINIO_PID
