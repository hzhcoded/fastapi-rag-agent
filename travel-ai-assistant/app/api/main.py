from fastapi import FastAPI

app=FastAPI(title="Travel AI Assistant")

@app.get("/ping")
def ping():
    return {"message": "pong"}