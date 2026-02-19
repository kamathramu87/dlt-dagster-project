KIND := $(HOME)/bin/kind
K9S := $(HOME)/bin/k9s
HELM := $(HOME)/bin/helm

IMAGE := dlt-dagster
TAG := $(shell git rev-parse --short HEAD)
CLUSTER := dagster
CONTEXT := kind-$(CLUSTER)
NAMESPACE := default
DEPLOYMENT := dagster-dagster-user-deployments-dlt-dagster
CONTAINER := dagster-user-deployments

.PHONY: help build load deploy port-forward port-forward-stop k9s cluster helm-repo setup install upgrade uninstall status \
       csi-driver vault vault-configure

.DEFAULT_GOAL := help

help: ## Show this help
	@echo "Usage: make <target>"
	@echo ""
	@echo "Cluster bootstrap:"
	@echo "  cluster            Create kind cluster"
	@echo "  helm-repo          Add and update Dagster Helm repo"
	@echo "  setup              Full bootstrap: cluster + Vault + CSI driver + PVC (needs GITHUB_TOKEN)"
	@echo "  csi-driver         Install Secrets Store CSI Driver"
	@echo "  vault              Install HashiCorp Vault (dev mode)"
	@echo "  vault-configure    Configure Vault K8s auth and seed initial secret"
	@echo ""
	@echo "Helm install / upgrade:"
	@echo "  install            Build, load image, and Helm install Dagster"
	@echo "  upgrade            Build, load image, and Helm upgrade Dagster"
	@echo "  uninstall          Helm uninstall Dagster"
	@echo ""
	@echo "Build and deploy:"
	@echo "  build              Build Docker image"
	@echo "  load               Build and load image into kind"
	@echo "  deploy             Build, load, and rolling-update user deployment"
	@echo ""
	@echo "Utilities:"
	@echo "  port-forward       Port-forward Dagster UI to http://localhost:3000"
	@echo "  port-forward-stop  Stop the port-forward"
	@echo "  status             Show pod status"
	@echo "  k9s                Open k9s terminal UI"

## --- Cluster bootstrap ---

cluster: ## Create kind cluster
	$(KIND) create cluster --name $(CLUSTER)

helm-repo: ## Add and update Dagster Helm repo
	$(HELM) repo add dagster https://dagster-io.github.io/helm
	$(HELM) repo update

csi-driver: ## Install Secrets Store CSI Driver
	$(HELM) repo add secrets-store-csi-driver https://kubernetes-sigs.github.io/secrets-store-csi-driver/charts
	$(HELM) repo update
	$(HELM) install csi-secrets-store secrets-store-csi-driver/secrets-store-csi-driver \
		--set syncSecret.enabled=true \
		--set enableSecretRotation=true \
		--set rotationPollInterval=30s \
		--kube-context $(CONTEXT)

vault: ## Install HashiCorp Vault (dev mode)
	$(HELM) repo add hashicorp https://helm.releases.hashicorp.com
	$(HELM) repo update
	$(HELM) install vault hashicorp/vault \
		--set "server.dev.enabled=true" \
		--set "injector.enabled=false" \
		--set "csi.enabled=true" \
		--kube-context $(CONTEXT)
	@echo "Waiting for Vault pod to be ready..."
	kubectl wait --for=condition=ready pod/vault-0 --timeout=120s --context $(CONTEXT)

vault-configure: ## Configure Vault K8s auth and seed initial secret
	@echo "Enabling KV secrets engine..."
	kubectl exec vault-0 --context $(CONTEXT) -- vault secrets enable -path=secret kv-v2 || true
	@echo "Writing initial GITHUB_TOKEN secret..."
	kubectl exec vault-0 --context $(CONTEXT) -- vault kv put secret/dagster/github-token \
		GITHUB_TOKEN=$${GITHUB_TOKEN:?Set GITHUB_TOKEN env var}
	@echo "Enabling Kubernetes auth..."
	kubectl exec vault-0 --context $(CONTEXT) -- vault auth enable kubernetes || true
	kubectl exec vault-0 --context $(CONTEXT) -- sh -c ' \
		vault write auth/kubernetes/config \
			kubernetes_host="https://$$KUBERNETES_PORT_443_TCP_ADDR:443"'
	@echo "Creating Vault policy for dagster..."
	printf 'path "secret/data/dagster/*" {\n  capabilities = ["read"]\n}\n' | \
		kubectl exec -i vault-0 --context $(CONTEXT) -- vault policy write dagster -
	@echo "Creating Vault role for dagster service account..."
	kubectl exec vault-0 --context $(CONTEXT) -- vault write auth/kubernetes/role/dagster \
		bound_service_account_names="dagster,dagster-dagster-user-deployments-user-deployments,default" \
		bound_service_account_namespaces=$(NAMESPACE) \
		policies=dagster \
		ttl=1h

setup: cluster helm-repo csi-driver vault vault-configure ## Full bootstrap: cluster + Vault + CSI driver + PVC
	kubectl apply -f k8s/pvc.yaml --context $(CONTEXT)
	kubectl apply -f k8s/secret-provider-class.yaml --context $(CONTEXT)

## --- Helm install / upgrade ---

install: build load ## Build, load image, and Helm install Dagster
	$(HELM) install dagster dagster/dagster -f k8s/values.yaml --kube-context $(CONTEXT)

upgrade: build load ## Build, load image, and Helm upgrade Dagster
	$(HELM) upgrade dagster dagster/dagster -f k8s/values.yaml --kube-context $(CONTEXT)

uninstall: ## Helm uninstall Dagster
	$(HELM) uninstall dagster --kube-context $(CONTEXT)

## --- Build and deploy ---

build: ## Build Docker image
	docker build -f docker/Dockerfile -t $(IMAGE):$(TAG) .

load: build ## Build and load image into kind
	$(KIND) load docker-image $(IMAGE):$(TAG) --name $(CLUSTER)

deploy: load ## Build, load, and rolling-update user deployment
	kubectl set image deployment/$(DEPLOYMENT) $(CONTAINER)=$(IMAGE):$(TAG) --context $(CONTEXT)
	kubectl rollout status deployment $(DEPLOYMENT) --context $(CONTEXT)

## --- Utilities ---

port-forward: ## Port-forward Dagster UI to http://localhost:3000
	@echo "Dagster UI: http://localhost:3000"
	@echo "Run 'make port-forward-stop' to stop."
	@kubectl port-forward svc/dagster-dagster-webserver 3000:80 --context $(CONTEXT) >/dev/null 2>&1 &
	@open http://localhost:3000 || true

port-forward-stop: ## Stop the port-forward
	@lsof -ti :3000 | xargs kill 2>/dev/null && echo "Port-forward stopped." || echo "No port-forward running on 3000."

status: ## Show pod status
	kubectl get pods --context $(CONTEXT)

k9s: ## Open k9s terminal UI
	$(K9S) --context $(CONTEXT)
