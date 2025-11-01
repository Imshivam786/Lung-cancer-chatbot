from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from connection import get_db
from models import CaseInfo
from sqlalchemy.future import select

router = APIRouter(prefix="/api/case-info", tags=["Case Info"])

@router.get("/{case_id}")
async def get_case_info(case_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CaseInfo).where(CaseInfo.case_id == case_id))
    case = result.scalars().first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case
