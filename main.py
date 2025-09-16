from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# in-memory store (replace with Redis/DB for persistence)
db_config = {}

class DBConfig(BaseModel):
    dbname: str
    user: str
    password: str
    host: str = "localhost"
    port: int = 5432

@app.post("/set_connection")
def set_connection(config: DBConfig):
    global db_config
    db_config = config
    return {"status": "ok", "db": config.dbname}

@app.get("/get_connection")
def get_connection():
    if not db_config:
        return {"error": "No connection configured"}
    return db_config
