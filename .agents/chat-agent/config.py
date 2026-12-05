import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

load_dotenv()

CHROMA_DIR = "./chroma_db"

def get_embeddings() -> OpenAIEmbeddings:
    account_id = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    return OpenAIEmbeddings(
        model="@cf/baai/bge-m3",
        api_key=os.environ["CLOUDFLARE_API_TOKEN"],
        base_url=f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1",
        check_embedding_ctx_length=False, 
    )

def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="@cf/google/gemma-4-26b-a4b-it",
        api_key=os.environ["CLOUDFLARE_API_TOKEN"],
        base_url=f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}/ai/v1",
        temperature=0,
        max_retries=2,
    )