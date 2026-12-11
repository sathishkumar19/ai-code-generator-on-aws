.PHONY: help init validate fmt plan apply destroy build-lambda bootstrap install-hooks

TF_DIR     := iac
AWS_REGION := us-east-1

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ── Terraform ─────────────────────────────────────────────────────────────────

init: ## Initialise Terraform (run once after clone or backend change)
	cd $(TF_DIR) && terraform init

fmt: ## Auto-format all Terraform files
	cd $(TF_DIR) && terraform fmt -recursive

validate: init ## Run terraform fmt check + validate + checkov
	cd $(TF_DIR) && terraform fmt -check -recursive
	cd $(TF_DIR) && terraform validate
	checkov -d $(TF_DIR) --framework terraform --soft-fail

plan: init ## Generate and display an execution plan
	cd $(TF_DIR) && terraform plan -out=tfplan

apply: init ## Apply the saved plan (or prompt for approval if no plan file)
	@if [ -f $(TF_DIR)/tfplan ]; then \
		cd $(TF_DIR) && terraform apply tfplan; \
	else \
		cd $(TF_DIR) && terraform apply; \
	fi

destroy: init ## Destroy all managed infrastructure (prompts for confirmation)
	cd $(TF_DIR) && terraform destroy

# ── Application ───────────────────────────────────────────────────────────────

bootstrap: ## Create the S3 bucket for Terraform remote state (run once)
	python iac/scripts/bootstrap.py

build-lambda: ## Build the Lambda deployment zip into iac/dist/lambda.zip
	python iac/scripts/build_lambda.py

deploy-html: ## Upload the HTML guide to S3 and invalidate CloudFront cache
	python iac/scripts/deploy_html.py

# ── Dev tooling ───────────────────────────────────────────────────────────────

install-hooks: ## Install pre-commit hooks into the local git repo
	pre-commit install

lint: ## Run all pre-commit hooks against all files
	pre-commit run --all-files
