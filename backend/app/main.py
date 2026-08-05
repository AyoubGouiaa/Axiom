from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def root():
    return {"message": "Axiom Backend Running"}