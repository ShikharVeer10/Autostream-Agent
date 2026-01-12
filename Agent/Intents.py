from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate


INTENT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an intent classification engine.

Classify the user's message into EXACTLY one of the following labels:
- greeting
- product_inquiry
- high_intent_lead

Rules:
- Respond with ONLY the label
- No explanations
- No extra text
"""
    ),
    ("human", "{user_input}")
])


class IntentClassifier:
    def __init__(self):
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0
        )

    def classify(self, user_input: str) -> str:
        chain = INTENT_PROMPT | self.llm
        response = chain.invoke({"user_input": user_input})
        return response.content.strip().lower()
