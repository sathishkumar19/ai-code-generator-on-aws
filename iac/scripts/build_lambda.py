"""
Build the Lambda deployment zip inside the Python virtual environment.

Usage:
    source .venv/bin/activate
    python scripts/build_lambda.py

Output: dist/lambda.zip  (ready to upload to AWS Lambda)
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT      = Path(__file__).resolve().parent.parent
LAMBDA_DIR = ROOT / "lambda"
BUILD_DIR  = ROOT / "dist" / "lambda_build"
ZIP_PATH   = ROOT / "dist" / "lambda"   # .zip added by shutil.make_archive


def run(cmd: list[str], cwd: Path = None) -> None:
    result = subprocess.run(cmd, cwd=cwd, check=True)
    if result.returncode != 0:
        sys.exit(result.returncode)


def build() -> None:
    # 1. Clean and recreate the build directory
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)

    # 2. Install Lambda dependencies into the build directory
    print(f"Installing dependencies from {LAMBDA_DIR / 'requirements.txt'} ...")
    run([
        sys.executable, "-m", "pip", "install",
        "-r", str(LAMBDA_DIR / "requirements.txt"),
        "-t", str(BUILD_DIR),
        "--quiet",
    ])

    # 3. Copy the Lambda function handler
    shutil.copy(LAMBDA_DIR / "lambda_function.py", BUILD_DIR / "lambda_function.py")

    # 4. Create the zip archive
    zip_path = shutil.make_archive(str(ZIP_PATH), "zip", BUILD_DIR)
    size_mb = Path(zip_path).stat().st_size / 1_048_576
    print(f"\n✅ Lambda package ready: {zip_path}  ({size_mb:.1f} MB)")
    print("   Upload via:")
    print(f"   aws lambda update-function-code --function-name <your-function> --zip-file fileb://{zip_path}")


if __name__ == "__main__":
    build()
