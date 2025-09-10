#!/bin/bash
# Shell Script to Deploy Talk2Data to Kubernetes using Kompose

# --- Prerequisites ---
# 1. kubectl configured to connect to your AWS EKS cluster (or any Kubernetes cluster)
# 2. kompose installed (https://kompose.io/)
# 3. An Ingress controller installed in your cluster if you want external access via hostname.
# 4. A StorageClass defined in your cluster for PersistentVolumeClaims (like ollama-data).

echo "--- Talk2Data Kubernetes Deployment ---"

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

echo "--- Converting docker-compose.yml to Kubernetes manifests ---"
# Convert compose file to Kubernetes manifests and apply them
# Note: Kompose generates basic manifests. You might need to customize them for production:
# - Add resource requests/limits to Deployments.
# - Configure Ingress for external access to the frontend service.
# - Adjust PersistentVolumeClaim size/StorageClass for ollama-data.
# - Add readiness/liveness probes.
kompose convert -f docker-compose.yml --stdout | kubectl apply -f -

if [ $? -ne 0 ]; then
  echo "ERROR: Failed to apply Kubernetes manifests. Check kubectl output above."
  exit 1
fi

echo "--- Kubernetes resources created/updated ---"

# Wait briefly for resources to potentially start
sleep 10

echo "--- Verifying deployment status ---"

# Check Deployments
echo "Deployments:"
kubectl get deployments -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend

# Check Services
echo "Services:"
kubectl get services -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend

# Check Pods
echo "Pods:"
kubectl get pods -l io.kompose.service=talk2data-backend,io.kompose.service=talk2data-frontend

# Check PersistentVolumeClaim for ollama-data (assuming kompose names it based on the volume)
# Kompose often uses io.kompose.volume-claim=... or similar, but let's check by service label first
echo "PersistentVolumeClaims (check name manually if needed):"
kubectl get pvc -l io.kompose.service=talk2data-backend

echo "--- Deployment complete ---"
echo "Check the status of pods and services using 'kubectl get pods' and 'kubectl get svc'"
echo "If using an Ingress, find its address with 'kubectl get ingress'"
echo "If using LoadBalancer service type for frontend, find its external IP with 'kubectl get svc talk2data-frontend'"

# Script to deploy Talk2Data application to Kubernetes

# Ensure kubectl is installed
if ! command -v kubectl &> /dev/null
then
    echo "kubectl command could not be found. Please install kubectl." >&2
    exit 1
fi

MANIFEST_DIR="$(dirname "$0")/k8s"

if [ ! -d "$MANIFEST_DIR" ]; then
    echo "Kubernetes manifest directory not found: $MANIFEST_DIR" >&2
    exit 1
fi

echo "--- Applying Kubernetes Manifests from $MANIFEST_DIR ---"

# Apply Namespace first
kubectl apply -f "$MANIFEST_DIR/00-namespace.yaml"

# Apply Volumes
kubectl apply -f "$MANIFEST_DIR/01-volumes.yaml"

# Apply Deployments and ConfigMaps
kubectl apply -f "$MANIFEST_DIR/02-backend-deployment.yaml"
kubectl apply -f "$MANIFEST_DIR/04-frontend-deployment.yaml"
kubectl apply -f "$MANIFEST_DIR/06-nginx-deployment.yaml"

# Apply Services
kubectl apply -f "$MANIFEST_DIR/03-backend-service.yaml"
kubectl apply -f "$MANIFEST_DIR/05-frontend-service.yaml"
kubectl apply -f "$MANIFEST_DIR/07-nginx-service.yaml"

if [ $? -ne 0 ]; then
    echo "Error applying manifests." >&2
    exit 1
fi

echo "--- Deployment initiated. Checking status (may take a few moments)... ---"
sleep 5 # Give resources time to start creating

kubectl get all -n talk2data

echo "--- To access the application (LoadBalancer type): ---"
echo "Find the EXTERNAL-IP for the talk2data-nginx-loadbalancer service:"
echo "kubectl get svc -n talk2data talk2data-nginx-loadbalancer"
echo "Then access http://<EXTERNAL-IP>:80"

echo "--- If using NodePort or local K8s cluster: ---"
echo "Find the NodePort: kubectl get svc -n talk2data talk2data-nginx-loadbalancer -o jsonpath='{.spec.ports[0].nodePort}'"
echo "Find a Node IP: kubectl get nodes -o wide"
echo "Then access http://<NODE-IP>:<NODE-PORT>"

echo "--- Or use port-forwarding (good for local testing): ---"
echo "kubectl port-forward svc/talk2data-nginx-loadbalancer -n talk2data 8888:80"
echo "Then access http://localhost:8888"

echo "--- Startup Process Complete ---" 