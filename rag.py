import json
import os 
from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from dotenv import load_dotenv
load_dotenv()
import pandas as pd
diseases = pd.read_csv("disease_mapping.csv")["disease"].tolist()

emb = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

model=ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

def build_db():
    docs=[]
    for files in os.listdir("docs"):
        if files.endswith(".txt"):
            loder=TextLoader("docs/"+files,encoding="utf-8")
            data=loder.load()
            docs.extend(data)

    spliter=RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    chunks=spliter.split_documents(docs)

    db=Chroma.from_documents(
        chunks,
        embedding=emb,
        persist_directory="chroma_db"
    )



def suggest(text):
    db = Chroma(persist_directory="chroma_db", embedding_function=emb)
    hits = db.similarity_search(text, k=4)

    context = ""
    for d in hits:
        context = context + d.page_content + "\n"

    prompt = f"""Context:\n{context}\n\nPatient symptoms: {text}
Do not diagnose. Using only the context, pick the closest one from this list: {diseases}
If nothing fits, use null.
Reply only as JSON: {{"disease": "...", "emergency": true or false}}"""

    return model.invoke(prompt).content


if __name__ == "__main__":
    build_db()
    print(suggest("chest pain and breathlessness"))