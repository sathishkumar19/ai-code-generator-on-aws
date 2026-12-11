"""
Code Generation Lambda — Anthropic API (direct, no Bedrock required)
Section 4 of the AWS hands-on series by Shivank Agrawal, Dec 2026.

Flow:  CloudShell curl / Postman  ->  API Gateway (POST /code-generation)
       ->  this Lambda  ->  Anthropic API (Claude)  ->  generated code saved to S3

Required Lambda environment variables:
    ANTHROPIC_API_KEY   Your Anthropic API key  (sk-ant-...)
    S3_BUCKET           Target S3 bucket name

Optional Lambda environment variables:
    CLAUDE_MODEL        Claude model ID  (default: claude-opus-5-5)

Available Claude models (Anthropic API — Dec 2026):
    claude-opus-5-5      Best quality,  $4.00 / $20.00 per 1M tokens  ← default
    claude-sonnet-5-5    Balanced,      $2.00 / $10.00 per 1M tokens
    claude-haiku-5-5     Fastest/cheap, $0.10 /  $0.50 per 1M tokens
"""

import base64
import json
import os
from datetime import datetime

import anthropic
import boto3

# ── Settings (all from Lambda environment variables) ──────────────────────────
MODEL_ID  = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
S3_BUCKET = os.environ["S3_BUCKET"]
# ANTHROPIC_API_KEY is read automatically by the SDK from the environment.
# ─────────────────────────────────────────────────────────────────────────────

# Initialise clients once at module level (reused across warm Lambda invocations)
claude = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY from env
s3     = boto3.client("s3")


def generate_code(message: str, language: str) -> str:
    """Call the Anthropic API to generate code. Returns the code string or '' on failure."""
    prompt = (
        f"Write {language} code for the following instructions: {message}.\n"
        "Reply with only the code. Comments inside the code are fine. No markdown fences."
    )

    try:
        response = claude.messages.create(
            model=MODEL_ID,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )

        # Pull the first text block from the response content list
        code = next(
            (block.text for block in response.content if block.type == "text"), ""
        ).strip()

        # Strip markdown fences if the model added them despite the instruction
        if code.startswith("```"):
            code = code.split("\n", 1)[-1].rsplit("```", 1)[0]

        return code.strip()

    except anthropic.AuthenticationError:
        print("Error: ANTHROPIC_API_KEY is missing or invalid")
        return ""
    except anthropic.RateLimitError as e:
        print(f"Rate limited by Anthropic API: {e}")
        return ""
    except anthropic.BadRequestError as e:
        print(f"Bad request (check model ID or prompt): {e.message}")
        return ""
    except anthropic.APIStatusError as e:
        print(f"Anthropic API error ({e.status_code}): {e.message}")
        return ""
    except Exception as e:
        print(f"Unexpected error generating code: {e}")
        return ""


def save_code_to_s3(code: str, bucket: str, key: str) -> bool:
    """Upload the generated code to S3. Returns True on success."""
    try:
        s3.put_object(Bucket=bucket, Key=key, Body=code)
        print(f"Code saved to s3://{bucket}/{key}")
        return True
    except Exception as e:
        print(f"Error saving to S3: {e}")
        return False


def lambda_handler(event, context):
    # API Gateway puts the JSON body inside event["body"] as a string
    raw_body = event.get("body", "{}")
    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8")

    try:
        request = json.loads(raw_body)
    except json.JSONDecodeError as e:
        return {"statusCode": 400, "body": json.dumps(f"Invalid JSON body: {e}")}

    message  = request.get("message")   # e.g. "implement binary search"
    language = request.get("key")       # e.g. "python"  — field name kept as-is from original

    if not message or not language:
        return {
            "statusCode": 400,
            "body": json.dumps('Request body must contain "message" and "key" fields'),
        }

    print(f"Generating {language} code — model: {MODEL_ID}")
    print(f"Instruction: {message}")

    generated_code = generate_code(message, language)
    if not generated_code:
        return {
            "statusCode": 500,
            "body": json.dumps("Code generation failed — check CloudWatch logs"),
        }

    # Use UTC time to match Lambda's clock (IST = UTC + 5:30)
    s3_key = f"code-output/{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.py"

    if not save_code_to_s3(generated_code, S3_BUCKET, s3_key):
        return {
            "statusCode": 500,
            "body": json.dumps("Saving to S3 failed — check CloudWatch logs"),
        }

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Code generation complete",
            "model":   MODEL_ID,
            "s3_path": f"s3://{S3_BUCKET}/{s3_key}",
        }),
    }
