"""
A tiny chat API that talks to any OpenAI-compatible endpoint.

The whole point of this app: it has NO idea whether the model behind it is
Docker Model Runner on a laptop or a vLLM container in a Kubernetes cluster.
It only knows an OpenAI-shaped base URL. That URL is configuration, not code —
so the same app moves from local to production by changing one env var.
"""

import os
from fastapi import FastAPI
from pydantic import BaseModel
from openai import OpenAI

# Resolution order for the endpoint:
#   1. OPENAI_BASE_URL  (what we set explicitly, local or in-cluster)
#   2. LLM_URL          (what Docker Compose injects from the `models:` block)
#   3. localhost default (Docker Model Runner's host endpoint)
BASE_URL = (
    os.environ.get("OPENAI_BASE_URL")
    or os.environ.get("LLM_URL")
    or "http://localhost:12434/engines/v1"
)

MODEL = (
    os.environ.get("OPENAI_MODEL")
    or os.environ.get("LLM_MODEL")
    or "ai/llama3.2:1B-Q8_0"
)

# Model Runner ignores the key, but the OpenAI SDK insists on a non-empty value.
API_KEY = os.environ.get("OPENAI_API_KEY", "dmr")

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

app = FastAPI(title="LLM Like a Container")


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def root():
    # Surfaces exactly which runtime this instance is wired to — handy when the
    # same image is running both locally and in the cluster and you want proof
    # of which model endpoint it resolved.
    return {"status": "ok", "model": MODEL, "base_url": BASE_URL}


@app.get("/healthz")
def healthz():
    return {"status": "healthy"}


@app.post("/chat")
def chat(req: ChatRequest):
    completion = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": req.message}],
    )
    return {
        "model": MODEL,
        "base_url": BASE_URL,
        "reply": completion.choices[0].message.content,
    }
