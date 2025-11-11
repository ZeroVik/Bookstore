from fastapi import FastAPI
from app.routes import users, books, ai, uploads, categories, admin_users, cart_routes
from app.database import Base, engine
from app.routes import admin_products
from fastapi.middleware.cors import CORSMiddleware
from app.routes import products
from fastapi.staticfiles import StaticFiles
import os



app = FastAPI(title="Bookstore Backend")
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Serve uploaded files (public/)
if not os.path.exists("public/uploads/books"):
    os.makedirs("public/uploads/books")
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "uploads")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

app.include_router(users.router)
app.include_router(books.router)
app.include_router(ai.router)
app.include_router(users.router)
app.include_router(books.router)
app.include_router(ai.router)
app.include_router(uploads.router)
app.include_router(categories.router)
app.include_router(admin_users.router)
app.include_router(admin_products.router)


app.include_router(products.router)
app.include_router(cart_routes.router)


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

