IMAGE ?= ghcr.io/sridharbabukodavaluru/agentcore-mcp-server
TAG ?= 0.1.0
NAMESPACE ?= mcp-system

.PHONY: build
build:
	docker build -t $(IMAGE):$(TAG) .

.PHONY: push
push:
	docker push $(IMAGE):$(TAG)

.PHONY: deploy
deploy:
	kubectl apply -k k8s/base

.PHONY: status
status:
	kubectl -n $(NAMESPACE) get pods,deploy,svc,hpa
