#!/bin/bash
echo "=== Stopping Docker ==="
sudo systemctl stop docker

echo "=== Creating HDD directory ==="
sudo mkdir -p /home/nguyenhuynh/hdd/docker

echo "=== Moving Docker data to HDD ==="
if [ -d "/var/lib/docker" ] && [ ! -L "/var/lib/docker" ]; then
    echo "Moving /var/lib/docker to HDD..."
    sudo rsync -aP /var/lib/docker/ /home/nguyenhuynh/hdd/docker/
    sudo rm -rf /var/lib/docker
fi

echo "=== Creating symlink ==="
sudo ln -sf /home/nguyenhuynh/hdd/docker /var/lib/docker

echo "=== Starting Docker ==="


echo "=== Verification ==="
echo "Docker Root Dir:"
docker info | grep "Docker Root Dir"

echo -e "\nSymlink check:"
ls -la /var/lib/docker

echo -e "\nDisk space:"
df -h / | grep -E "Filesystem|/$"
df -h /home/nguyenhuynh/hdd | grep -E "Filesystem|hdd"

echo -e "\n=== Cleaning build cache ==="
docker builder prune -af

echo -e "\n✅ Ready to build!"