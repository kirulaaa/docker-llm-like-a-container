# LLM Like a Container

A runnable companion to the article *"Run an LLM Like a Container: Local to Production on EKS with Docker Model Runner."*

One small app. It talks to an OpenAI-compatible endpoint and doesn't care what's behind it — Docker Model Runner on your laptop, or a vLLM container in a Kubernetes cluster. **Same code, same API, different runtime. Docker on both ends.** Moving from local to production is a single environment variable.

## What's in here

```
.
├── app/                  # FastAPI app (multi-stage, non-root Dockerfile)
│   ├── main.py           #   reads an OpenAI base URL from env — that's the seam
│   ├── requirements.txt
│   └── Dockerfile
├── compose.yaml          # local: app + model, one `docker compose up`
└── k8s/                  # production: vLLM model server + the same app
    ├── vllm-deployment.yaml
    ├── vllm-service.yaml
    └── app-deployment.yaml
```

## Prerequisites

- Docker Desktop with Model Runner enabled:
  ```bash
  docker desktop enable model-runner
  docker model status        # should say "running"
  ```

## Run it locally

Pull the model once, then bring up the stack:

```bash
docker model pull ai/llama3.2:1B-Q8_0
docker compose up --build
```

Compose starts a model runner for `llm` and injects its endpoint into the app.
Then hit it:

```bash
# See which runtime this instance resolved to
curl http://localhost:8000/

# Ask the model something
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "One-line git command to undo the last commit but keep the changes."}'
```

You can also talk straight to Model Runner's OpenAI-compatible endpoint, no app in the middle:

```bash
curl http://localhost:12434/engines/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "ai/llama3.2:1B-Q8_0",
       "messages": [{"role": "user", "content": "Hello"}]}'
```

## The local → production mapping

The application is written against the OpenAI API. Both runtimes honour that
contract, so they're interchangeable. The only thing that changes is where the
app points:

| | Runtime | `OPENAI_BASE_URL` |
|---|---|---|
| **Local** | Docker Model Runner | `http://localhost:12434/engines/v1` |
| **Production (EKS)** | vLLM container on a GPU node | `http://llm-server.default.svc.cluster.local/v1` |

That's the whole diff. No code change, no SDK swap.

## Deploy to a cluster

```bash
# 1. Build and push the app image to your registry (e.g. ECR)
docker build -t <your-registry>/chat-api:latest ./app
docker push <your-registry>/chat-api:latest

# 2. Edit k8s/app-deployment.yaml to use that image, then apply
kubectl apply -f k8s/vllm-deployment.yaml
kubectl apply -f k8s/vllm-service.yaml
kubectl apply -f k8s/app-deployment.yaml
```

Adjust the `nodeSelector` in `vllm-deployment.yaml` to match your GPU node group.

## A note on the model

`ai/llama3.2:1B-Q8_0` is deliberately tiny (~1.2 GiB, 1.24B params). It's here
to prove the *plumbing* — pull, run, API, wiring — not to give production-quality
answers. A model this small will get things wrong. That's expected: swap in a
larger model (locally or the vLLM `--model` in the cluster) when answer quality
matters. The architecture doesn't change; only the model does.

## License

MIT — see [LICENSE](LICENSE).
