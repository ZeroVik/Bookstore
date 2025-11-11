from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database import get_db
from app.models.book import Book
from app.schemas.book_schema import BookUpdate, BookOut
from app.auth_utils import admin_required

router = APIRouter(prefix="/books", tags=["Books"])

@router.patch("/{book_id}", dependencies=[Depends(admin_required)], response_model=BookOut)
async def update_book(book_id: int, payload: BookUpdate, db: AsyncSession = Depends(get_db)):
    book = await db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(book, k, v)

    await db.commit()
    await db.refresh(book)
    return book

@router.delete("/{book_id}", dependencies=[Depends(admin_required)])
async def delete_book(book_id: int, db: AsyncSession = Depends(get_db)):
    book = await db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    await db.delete(book)
    await db.commit()
    return {"message": "Book deleted"}

@router.get("/{book_id}", response_model=BookOut)
async def get_book(book_id: int, db: AsyncSession = Depends(get_db)):
    book = await db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
