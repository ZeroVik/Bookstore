from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.product import Product
import httpx, json, re

router = APIRouter(prefix="/ai", tags=["AI"])
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3:latest"


def inject_markdown_links(text: str, products: list[Product]) -> str:
    """Replace product names in AI output with Markdown links."""
    for p in products:
        name = p.name.strip()
        # ✅ Correct path for your frontend
        link = f"[{name}](http://localhost:5173/products/{p.id})"
        pattern = re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE)
        text = pattern.sub(link, text)
    return text


def clean_spaces(text: str) -> str:
    """Normalize spaces and punctuation."""
    text = re.sub(r"\s+([.,!?])", r"\1", text)
    text = re.sub(r"([.,!?])([A-Za-z])", r"\1 \2", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


@router.post("/recommend/stream")
async def recommend_product_stream(request: dict, db: AsyncSession = Depends(get_db)):
    query = request.get("query", "").strip().lower()
    result = await db.execute(select(Product).options(selectinload(Product.category)))
    products = result.scalars().all()

    if not products:
        async def empty_gen():
            yield "data: No products found in the database.\n\n"
        return StreamingResponse(empty_gen(), media_type="text/event-stream")

    product_list = []
    for p in products:
        cat = p.category.name if p.category else "Uncategorized"
        product_list.append(f"{p.name} (Type: {p.type}, Category: {cat})")

    prompt = (
        f"You are Booktopia's AI shopping assistant.\n\n"
        f"Available products:\n{chr(10).join(product_list)}\n\n"
        f"User query: '{query}'\n\n"
        f"Rules:\n"
        f"- Recommend only items from the list.\n"
        f"- Never invent names.\n"
        f"- Use natural, friendly language (2–3 sentences).\n"
        f"- If nothing matches, say: 'Sorry, I couldn't find anything right now.'\n"
        f"- Do NOT add unnecessary punctuation between tokens.\n"
    )

    async def event_stream():
        full_text = ""
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST", OLLAMA_URL,
                json={"model": MODEL, "prompt": prompt, "stream": True},
            ) as response:
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        chunk = data.get("response", "")
                        if not chunk:
                            continue
                        full_text += chunk
                        cleaned = clean_spaces(full_text)
                        marked = inject_markdown_links(cleaned, products)
                        yield f"data: {marked}\n\n"
                    except Exception:
                        continue
        yield "data: [END]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
