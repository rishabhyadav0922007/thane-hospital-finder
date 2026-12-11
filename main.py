from fastapi import FastAPI
from rag import suggest
from search import search
import json


app=FastAPI()


@app.get("/suggest")
def d_suggest(symptoms:str):
    out = suggest(symptoms).replace("```json", "").replace("```", "")
    result = json.loads(out)
    result["disclaimer"] = "Ye medical salah nahi hai. Emergency me 108 par call karein."
    return result





@app.get("/search")
def search_api(disease:str,lat:float,log:float):
    return search(disease,lat,log)


@app.get("/find")
def find(symptoms:str,lat:float,log:float):
    result = d_suggest(symptoms)
    disease = result.get("disease")
    if disease:
        result["hospital"] = search(disease, lat, log)
    else:
        result["hospital"] = "Could not match the symptoms"
    return result