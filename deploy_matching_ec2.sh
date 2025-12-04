#!/bin/bash
set -e

# Configuration
PROJECT_DIR="/home/minhqnguyen_2026/App/deLink/deLink_matching_service"  # Change this!
EC2_SERVER="deLink_cloud_server_1"
REMOTE_DIR="/home/ec2-user/deLink_matching_service"

echo "=== Deploying Matching Service to EC2 ==="

# Step 1: Create archive (excludes unnecessary files)
echo "Step 1: Creating archive..."
cd $PROJECT_DIR
tar -czf /tmp/matching-service.tar.gz \
    --exclude='.git' \
    --exclude='.env' \
    --exclude='deploy_to_ec2.sh' \
    .

echo "✓ Archive created: $(du -h /tmp/matching-service.tar.gz | cut -f1)"

# Step 2: Upload to EC2
echo "Step 2: Uploading to EC2..."
scp /tmp/matching-service.tar.gz $EC2_SERVER:/tmp/

# Step 3: Extract on EC2
echo "Step 3: Extracting on EC2..."
ssh $EC2_SERVER "mkdir -p $REMOTE_DIR && tar -xzf /tmp/matching-service.tar.gz -C $REMOTE_DIR && rm /tmp/matching-service.tar.gz && echo '✓ Files extracted to $REMOTE_DIR'"

# Step 4: Clean up local archive
rm /tmp/matching-service.tar.gz

echo ""
echo "=== Upload Complete! ==="
echo ""