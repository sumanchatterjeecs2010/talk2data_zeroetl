#!/bin/bash
# Shell Script to Remove Talk2Data Kubernetes Deployment using Kompose

# --- Prerequisites ---
# 1. kubectl configured to connect to your AWS EKS cluster (or any Kubernetes cluster)
# 2. kompose installed (https://kompose.io/)

echo "--- Talk2Data Kubernetes Deployment Removal ---"

# Check for kubectl
if ! command -v kubectl &> /dev/null
then
    echo "ERROR: kubectl command could not be found. Please install and configure kubectl."
    exit 1
fi
echo "[+] kubectl found."

# Check for kompose
if ! command -v kompose &> /dev/null
then
    echo "ERROR: kompose command could not be found. Please install kompose (https://kompose.io/)."
    exit 1
fi
echo "[+] kompose found."

# Check for docker-compose.yml
if [ ! -f "docker-compose.yml" ]; then
    echo "ERROR: docker-compose.yml not found in the current directory."
    exit 1
fi
echo "[+] docker-compose.yml found."

echo "--- Converting docker-compose.yml to Kubernetes manifests for deletion ---"
# Convert compose file to Kubernetes manifests and delete the corresponding resources
# This deletes Deployments, Services, and potentially the PersistentVolumeClaim
# Note: Deleting the PVC might delete the underlying PV depending on the reclaim policy.
kompose convert -f docker-compose.yml --stdout | kubectl delete -f -

if [ $? -ne 0 ]; then
  echo "WARNING: Some resources might not have been deleted cleanly. Check with 'kubectl get all'."
fi

echo "--- Kubernetes resources deletion initiated ---"
echo "Verify resources are terminated:"
kubectl get deployments -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend
kubectl get services -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend
kubectl get pods -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend
kubectl get pvc -l io.kompose.service=talk2data-backend # Check PVC associated with backend service

echo "--- Talk2Data Kubernetes Deployment Removed ---"

# Allow some time for resources to terminate gracefully
sleep 5

# Optionally delete the namespace (WARNING: Deletes EVERYTHING in the namespace)
echo "--- Deleting Namespace: talk2data ---"
echo "WARNING: This will delete all resources within the namespace!"
read -p "Proceed with deleting namespace talk2data? (y/N) " -n 1 -r
echo # move to a new line
if [[ $REPLY =~ ^[Yy]$ ]]
then
    kubectl delete namespace talk2data
    if [ $? -ne 0 ]; then
        echo "Error deleting namespace talk2data." >&2
        exit 1
    fi
    echo "Namespace talk2data deleted."
else
    echo "Namespace deletion skipped."
fi

# Optionally delete PersistentVolumes (if using hostPath or manual PVs)
# Be CAREFUL with this, as it can lead to data loss if reclaim policy is not Retain

echo "--- Persistent Volumes may still exist if their reclaim policy is 'Retain' ---"
echo "You may need to manually delete PVs associated with this deployment:"
echo "kubectl get pv -n talk2data"

echo "--- Stop Process Complete ---" 