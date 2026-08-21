import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

model = os.getenv("OLLAMA_MODEL")
url = os.getenv("OLLAMA_BASE_URL")

def get_llm(base_url: str | None = None):
    llm = ChatOllama(
        model=model,
        temperature=0,
        base_url=base_url or url,
    )
    return llm
