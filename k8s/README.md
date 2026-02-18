# Local Kubernetes Setup for Dagster

Run the dlt + Dagster pipeline on a local Kubernetes cluster using kind and the official Dagster Helm chart.

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) or [minikube](https://minikube.sigs.k8s.io/docs/start/)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- [Helm](https://helm.sh/docs/intro/install/)

## Setup

### 1. Create a local cluster

```bash
kind create cluster --name dagster
```

### 2. Build and load the Docker image

```bash
# From the project root (dlt_dagster_project/)
docker build -f docker/Dockerfile -t dlt-dagster:latest .
kind load docker-image dlt-dagster:latest --name dagster
```

### 3. Create the DuckDB PersistentVolumeClaim

```bash
kubectl apply -f k8s/pvc.yaml
```

### 4. Create the secrets

```bash
kubectl create secret generic dagster-secrets \
  --from-literal=github-token=YOUR_GITHUB_TOKEN
```

### 5. Install the Dagster Helm chart

```bash
helm repo add dagster https://dagster-io.github.io/helm
helm repo update
helm install dagster dagster/dagster -f k8s/values.yaml
```

### 6. Access the Dagster UI

```bash
kubectl port-forward svc/dagster-dagster-webserver 3000:80
```

Open http://localhost:3000 in your browser.

## Verify

1. Open the Dagster UI at http://localhost:3000
2. Navigate to the Assets tab
3. Trigger a materialization of the GitHub ingestion assets
4. Check that the run completes successfully and DuckDB data is written to the PVC

## Teardown

```bash
helm uninstall dagster
kubectl delete -f k8s/pvc.yaml
kubectl delete secret dagster-secrets
kind delete cluster --name dagster
```
