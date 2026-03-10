import os
import json
import git
import shutil
import tempfile
import boto3
from flask import Flask, request, render_template

app = Flask(__name__)

# Bedrock client
bedrock = boto3.client(
    service_name="bedrock-runtime",
    region_name="us-east-1"
)

MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"


def read_repo(repo_url):

    temp_dir = tempfile.mkdtemp()
    repo_name = repo_url.split("/")[-1]
    repo_path = os.path.join(temp_dir, repo_name)

    git.Repo.clone_from(repo_url, repo_path)

    content = ""

    for root, dirs, files in os.walk(repo_path):

        for file in files:

            if file.endswith(".py") or file.endswith(".md") or file.endswith(".js"):

                try:
                    with open(os.path.join(root, file), "r", encoding="utf-8", errors="ignore") as f:
                        content += f.read()[:2000]

                except:
                    pass

        if len(content) > 12000:
            break

    shutil.rmtree(temp_dir)

    return content[:12000]


def ask_claude(code):

    prompt = f"""
Explain this GitHub repository in simple terms.

Provide:

1. Project summary
2. Tech stack
3. Main components
4. How to run locally
5. Deployment suggestions

Repository content:
{code}
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 800,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    response = bedrock.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps(body)
    )

    response_body = json.loads(response["body"].read())

    return response_body["content"][0]["text"]


@app.route("/", methods=["GET", "POST"])
def home():

    result = None

    if request.method == "POST":

        repo_url = request.form["repo_url"]

        repo_content = read_repo(repo_url)

        result = ask_claude(repo_content)

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
