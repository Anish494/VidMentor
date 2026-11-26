from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings

llm = ChatGoogleGenerativeAI(
    model=settings.chat_model,
    google_api_key=settings.google_api_key,
)

response = llm.invoke("In one sentence, what is a vector database?")

print(type(response))
print(response.text)
print(response.usage_metadata)