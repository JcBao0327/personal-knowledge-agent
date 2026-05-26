from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Personal Knowledge Agent backend is running"}