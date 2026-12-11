# Architecture — AWS AI Code Generator

## Overview

AWS AI Code Generator is a serverless application that accepts natural-language instructions
via a REST API, delegates code generation to the Anthropic Claude API, and persists the output
in Amazon S3. A companion static website (hosted in S3 + CloudFront) provides usage documentation.
All infrastructure is managed with Terraform and deployed through GitHub Actions.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Developer Workflow                            │
│                                                                     │
│  git push → main                                                    │
│       │                                                             │
│       ▼                                                             │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                    GitHub Actions CI/CD                       │  │
│  │                                                              │  │
│  │  validate ──► plan ──► apply ──► deploy-html                 │  │
│  │  (fmt+checkov)  (tfplan)  (terraform)   (boto3)              │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────────┐
              ▼               ▼                   ▼
     ┌────────────────┐  ┌──────────┐    ┌──────────────────┐
     │   S3 Bucket    │  │S3 Bucket │    │  CloudFront CDN  │
     │  (State Store) │  │(Website) │◄───│  (HTTPS access)  │
     │  Terraform     │  │HTML docs │    │  PriceClass_100  │
     │  Remote State  │  └──────────┘    └──────────────────┘
     └────────────────┘
```

---

## Code Generation Flow

```
Client (curl / Postman / web)
        │
        │  POST /code-generation
        │  { "message": "implement binary search", "key": "python" }
        ▼
┌──────────────────┐
│   API Gateway    │  REST API — POST /code-generation
│   (HTTP API)     │
└────────┬─────────┘
         │  invokes
         ▼
┌──────────────────┐          ┌────────────────────────┐
│  AWS Lambda      │─────────►│  Anthropic Claude API  │
│  (Python 3.12)   │◄─────────│  claude-opus-5-5       │
│                  │          │  (or sonnet/haiku)     │
└────────┬─────────┘          └────────────────────────┘
         │  puts generated code
         ▼
┌──────────────────┐
│   S3 Bucket      │  s3://aws-ai-code-generator-{account}/
│  (Code Output)   │  code-output/YYYYMMDD_HHMMSS.py
└──────────────────┘
```

---

## AWS Components

| Component | Service | Purpose |
|---|---|---|
| Static website bucket | S3 | Hosts the HTML documentation guide |
| Website CDN | CloudFront | HTTPS delivery, global edge caching |
| Code output bucket | S3 | Stores generated code files |
| Code generation API | API Gateway | REST endpoint — POST /code-generation |
| Code generation runtime | Lambda (Python 3.12) | Calls Anthropic API, saves output to S3 |
| Terraform state | S3 | Remote backend for Terraform state |

---

## Infrastructure as Code (Terraform)

All AWS resources are defined in `iac/` and managed by Terraform.

```
iac/
├── versions.tf       # Required providers + S3 remote backend
├── variables.tf      # Input variables (region, bucket name, env, …)
├── main.tf           # S3 website bucket + CloudFront distribution
├── outputs.tf        # Exported values: bucket name, CF domain, …
├── lambda/
│   ├── lambda_function.py    # Lambda handler (Anthropic → S3)
│   └── requirements.txt      # Lambda-only deps (anthropic)
└── scripts/
    ├── bootstrap.py           # Create Terraform state S3 bucket (once)
    ├── build_lambda.py        # Package lambda/ into dist/lambda.zip
    └── deploy_html.py         # Upload HTML to S3 + CloudFront invalidation
```

### Terraform State

Remote state is stored in a dedicated S3 bucket (`terraform-state-{account-id}`) with:
- Versioning enabled (rollback on accidental writes)
- Public access fully blocked

Run `make bootstrap` **once** before the first pipeline execution to provision this bucket.

---

## CI/CD Pipeline (GitHub Actions)

### deploy.yml — triggered on push to `main`

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────────┐
│ validate │───►│   plan   │───►│  apply   │───►│ deploy-html  │
│          │    │          │    │          │    │              │
│ tf fmt   │    │ tf plan  │    │ tf apply │    │ boto3 upload │
│ tf valid │    │ → tfplan │    │ tfplan   │    │ CF invalidate│
│ checkov  │    │ artifact │    │ artifact │    │              │
└──────────┘    └──────────┘    └──────────┘    └──────────────┘
                                 (main branch,   (main branch,
                                  not PR)         not PR)
```

### destroy.yml — manual trigger only

Requires the string `"destroy"` typed into the confirmation input before
`terraform destroy` runs. Protected by the `production` environment (optional
reviewer gate in GitHub Settings → Environments).

---

## Security Model

| Control | Implementation |
|---|---|
| AWS credentials | GitHub Secrets (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) |
| Anthropic API key | Lambda environment variable (`ANTHROPIC_API_KEY`) |
| Terraform state | Private S3 bucket, versioned, no public access |
| Static website | Public read (by design — docs only, no PII) |
| IaC security scan | Checkov in every CI run (`--soft-fail`) |
| Pre-commit hooks | Secrets detection, Terraform lint, Python bandit |
| Destroy protection | Manual workflow + "destroy" confirmation string |
| Environment gate | GitHub `production` environment (optional reviewers) |

---

## Local Development

### Prerequisites

- Terraform ≥ 1.5
- Python ≥ 3.12
- AWS CLI configured (`aws configure`)
- pre-commit (`pip install pre-commit`)

### Quick start

```bash
# 1. Create the Terraform state bucket (first time only)
make bootstrap

# 2. Install pre-commit hooks
make install-hooks

# 3. Preview infrastructure changes
make plan

# 4. Apply infrastructure
make apply

# 5. Build Lambda package
make build-lambda

# 6. Upload HTML docs to S3
make deploy-html
```

---

## Data Flow Summary

```
Developer writes prompt
        │
        ▼
API Gateway (POST /code-generation)
        │
        ▼
Lambda: parse JSON → build Anthropic prompt
        │
        ▼
Anthropic Claude API (claude-opus-5-5 / sonnet / haiku)
        │  returns generated code
        ▼
Lambda: strip fences → put_object to S3
        │
        ▼
S3 code-output/ (timestamped .py file)
        │
        ▼
HTTP 200 { message, model, s3_path }  ──► Client
```
