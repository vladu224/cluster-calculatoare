from fastapi import FastAPI

app = FastAPI(title="Cluster Service", root_path="/api/cluster")


@app.get("/health")
def health():
    return {"status": "ok", "service": "cluster"}