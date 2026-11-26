from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings


def generate_answer(system_prompt: str, user_prompt: str) -> str:
    """One call to the chat model. Returns plain text."""
    llm = ChatGoogleGenerativeAI(
        model=settings.chat_model,
        google_api_key=settings.google_api_key,
        max_retries=3,
    )
    response = llm.invoke([("system", system_prompt), ("human", user_prompt)])
    return response.text