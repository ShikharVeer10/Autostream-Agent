from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
import os


class AutoStreamRAG:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.vectorstore = self._build_vectorstore()
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 3})

        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """You are a helpful assistant for AutoStream.
Answer ONLY using the provided context.
If the answer is not in the context, say:
"I don't have that information right now."
"""
            ),
            ("human", "Context:\n{context}\n\nQuestion:\n{question}")
        ])

    def _build_vectorstore(self):
        # Get the directory where this file is located
        current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        kb_path = os.path.join(current_dir, "data", "knowledge_base.md")
        
        loader = TextLoader(kb_path)
        docs = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=400,
            chunk_overlap=50
        )
        chunks = splitter.split_documents(docs)

        return FAISS.from_documents(chunks, self.embeddings)

    def answer(self, question: str) -> str:
        docs = self.retriever.invoke(question)
        context = "\n\n".join(doc.page_content for doc in docs)

        chain = self.prompt | self.llm
        response = chain.invoke({
            "context": context,
            "question": question
        })

        return response.content.strip()

