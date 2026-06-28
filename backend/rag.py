import os

from openai import OpenAI
from pinecone import Pinecone

EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o"
NAMESPACE = "try2"
TOP_K = 5

SYSTEM_PROMPT = (
    "You are a helpful teaching assistant. Answer the student's question using only "
    "the provided source excerpts from the learning material. "
    "Cite sources inline using [Page X] notation. "
    "If the answer is not in the provided material, say so clearly rather than guessing."
)


def answer(question: str) -> tuple[str, list[dict]]:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    index = pc.Index(os.environ["PINECONE_INDEX"])

    # Embed the question (dimensions must match the Pinecone index: 512)
    emb_resp = client.embeddings.create(model=EMBED_MODEL, input=question, dimensions=512)
    q_embedding = emb_resp.data[0].embedding

    # Retrieve relevant chunks from Pinecone
    results = index.query(
        vector=q_embedding,
        top_k=TOP_K,
        namespace=NAMESPACE,
        include_metadata=True,
    )

    matches = results.matches
    if not matches:
        return "I couldn't find relevant information in the learning material to answer your question.", []

    # Build context block
    context_parts = []
    sources = []
    for m in matches:
        meta = m.metadata
        context_parts.append(f"[Page {meta['page']}] {meta['text']}")
        sources.append({
            "source": meta.get("source", ""),
            "page": meta.get("page", 0),
            "score": round(m.score, 3),
        })

    context = "\n\n---\n\n".join(context_parts)
    user_message = f"Material excerpts:\n\n{context}\n\nStudent question: {question}"

    # Generate answer
    chat_resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,
        max_tokens=600,
    )

    answer_text = chat_resp.choices[0].message.content.strip()
    return answer_text, sources
