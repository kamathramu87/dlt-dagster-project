IMAGE := dlt-dagster
TAG := $(shell git rev-parse --short HEAD)
CLUSTER := dagster
CONTEXT := kind-$(CLUSTER)
DEPLOYMENT := dagster-dagster-user-deployments-dlt-dagster

.PHONY: build load deploy port-forward k9s

build:
	docker build -f docker/Dockerfile -t $(IMAGE):$(TAG) .

load: build
	kind load docker-image $(IMAGE):$(TAG) --name $(CLUSTER)

deploy: load
	kubectl set image deployment/$(DEPLOYMENT) dlt-dagster=$(IMAGE):$(TAG) --context $(CONTEXT)
	kubectl rollout status deployment $(DEPLOYMENT) --context $(CONTEXT)

port-forward:
	kubectl port-forward svc/dagster-dagster-webserver 3000:80 --context $(CONTEXT)

k9s:
	k9s --context $(CONTEXT)
