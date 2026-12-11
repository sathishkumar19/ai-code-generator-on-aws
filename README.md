# AWS AI Code Generator

A serverless application that accepts natural-language instructions via a REST API, generates code
using the Anthropic Claude API, and stores the output in Amazon S3. A companion static website
(S3 + CloudFront) serves usage documentation. All infrastructure is provisioned and managed with
Terraform through a GitHub Actions CI/CD pipeline.

---

## Architecture

```
Client ──► API Gateway ──► Lambda (Python) ──► Anthropic Claude ──► S3 (code output)
                                                   ▲
GitHub Actions ──► Terraform ──► S3 + CloudFront ──┘ (static docs)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for a full diagram, component table, and
data-flow walkthrough.

---

## Project Structure

```
aws-ai-code-generator/
├── .github/
│   └── workflows/
│       ├── deploy.yml       # validate → plan → apply → deploy-html
│       └── destroy.yml      # manual teardown with confirmation gate
├── docs/
│   ├── ARCHITECTURE.md      # Full architecture documentation
│   └── section4_code_generation_guide (1).html
├── iac/
│   ├── main.tf              # S3 website bucket + CloudFront distribution
│   ├── variables.tf         # Input variables
│   ├── outputs.tf           # Exported values (bucket name, CF URL, …)
│   ├── versions.tf          # Terraform + provider versions + S3 backend
│   ├── lambda/
│   │   ├── lambda_function.py   # Code generation handler (Anthropic → S3)
│   │   └── requirements.txt     # Lambda runtime dependencies
│   └── scripts/
│       ├── bootstrap.py         # Create Terraform state bucket (once)
│       ├── build_lambda.py      # Package lambda/ → dist/lambda.zip
│       └── deploy_html.py       # Upload HTML to S3 + CloudFront invalidation
├── .pre-commit-config.yaml  # Pre-commit hooks (tf fmt, black, bandit, …)
├── .gitignore
├── Makefile                 # Developer convenience targets
└── requirements.txt         # CI / local dev Python dependencies
```

---

## Prerequisites

| Tool | Minimum version | Purpose |
|---|---|---|
| Terraform | 1.5 | Infrastructure provisioning |
| Python | 3.12 | Scripts, CI jobs |
| AWS CLI | 1.33 | Local AWS access |
| pre-commit | 3.x | Git hook runner |

---

## Quick Start

### 1. Clone and set up the Python environment

```bash
git clone <repo-url>
cd aws-ai-code-generator
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure AWS credentials

```bash
aws configure          # or export AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY
```

### 3. Bootstrap the Terraform state bucket (first time only)

```bash
make bootstrap
```

### 4. Install pre-commit hooks

```bash
make install-hooks
```

### 5. Plan and apply infrastructure

```bash
make plan    # review what Terraform will create
make apply   # provision S3 + CloudFront
```

### 6. Build the Lambda package

```bash
make build-lambda       # creates iac/dist/lambda.zip
```

Then upload it to your Lambda function:

```bash
aws lambda update-function-code \
  --function-name <your-function-name> \
  --zip-file fileb://iac/dist/lambda.zip
```

### 7. Deploy the HTML documentation

```bash
export S3_BUCKET_NAME=aws-ai-code-generator-<account-id>
export CF_DISTRIBUTION_ID=<cloudfront-id>
make deploy-html
```

---

## GitHub Actions Setup

### Required Secrets

Add these in **Settings → Secrets and variables → Actions**:

| Secret | Description |
|---|---|
| `AWS_ACCESS_KEY_ID` | IAM user access key |
| `AWS_SECRET_ACCESS_KEY` | IAM user secret key |

### Required Environment

Create a `production` environment in **Settings → Environments**. Add required reviewers to gate
the Apply and Destroy jobs.

### Pipeline Triggers

| Workflow | Trigger | Jobs |
|---|---|---|
| `deploy.yml` | Push to `main`, pull request, manual | validate → plan → apply → deploy-html |
| `destroy.yml` | Manual only (type `"destroy"` to confirm) | destroy |

---

## Makefile Targets

```
make help            List all targets
make init            Initialise Terraform
make fmt             Auto-format Terraform files
make validate        fmt-check + validate + checkov
make plan            Generate execution plan (saves tfplan)
make apply           Apply saved plan (or prompt interactively)
make destroy         Destroy all managed infrastructure
make bootstrap       Create Terraform remote-state S3 bucket
make build-lambda    Package Lambda function → iac/dist/lambda.zip
make deploy-html     Upload HTML docs to S3 + invalidate CloudFront
make install-hooks   Install pre-commit hooks
make lint            Run all pre-commit hooks against all files
```

---

## Lambda Environment Variables

Set these on the Lambda function in the AWS Console or via the AWS CLI:

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Anthropic API key (`sk-ant-…`) |
| `S3_BUCKET` | Yes | — | Bucket name for code output |
| `CLAUDE_MODEL` | No | `claude-opus-5-5` | Claude model ID |

---

## API Usage

```bash
curl -X POST https://<api-gateway-id>.execute-api.us-east-1.amazonaws.com/code-generation \
  -H "Content-Type: application/json" \
  -d '{"message": "implement binary search", "key": "python"}'
```

**Response:**

```json
{
  "message": "Code generation complete",
  "model": "claude-opus-5-5",
  "s3_path": "s3://aws-ai-code-generator-<account>/code-output/20261210_143022.py"
}
```

---

## Teardown

To destroy all infrastructure:

1. Go to **Actions → Destroy Infrastructure → Run workflow**
2. Type `destroy` in the confirmation input
3. Click **Run workflow**

Or locally:

```bash
make destroy
```

---

## License

This project is part of the Scaler Agentic AI On-site Bootcamp.
