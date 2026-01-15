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
    
    # Create buckets if they don't exist
    mc mb myminio/scenario-images --ignore-existing || true
    mc mb myminio/audio-files --ignore-existing || true
    
    # Set public download policy for scenario-images
    mc anonymous set download myminio/scenario-images || true
    
    # Set public download policy for audio-files bucket (all audio)
    mc anonymous set download myminio/audio-files || true
    
    echo "✅ Buckets created and policies set!"
else
    echo "⚠️ mc not found, skipping bucket setup"
fi

# Wait for MinIO process (keep container running)
wait $MINIO_PID
