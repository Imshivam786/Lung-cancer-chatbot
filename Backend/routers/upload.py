from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, text, select
from pydantic import BaseModel
from typing import List
import uuid
from datetime import datetime

from connection import get_db
from models import CaseInfo
from services import FileService, OCRService, EmbeddingService

router = APIRouter(
    prefix="/api",
    tags=["upload"]
)

# Response model for case list
class CaseResponse(BaseModel):
    case_id: str
    status: str
    uploaded_at: str

class CaseListResponse(BaseModel):
    cases: List[CaseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

@router.post("/upload_doc")
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload medical report PDF, perform OCR, and generate vector embeddings
    
    Args:
        file: PDF file to upload (max 10 pages recommended)
        db: Database session
        
    Returns:
        Success message with case_id
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Validate file is not empty
    if file.size == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded")
    
    try:
        # Generate new case ID
        case_id = uuid.uuid4()
        
        # Step 1: Save PDF file
        print(f"Saving PDF for case {case_id}...")
        pdf_path = await FileService.save_pdf(case_id, file)
        
        # Step 2: Perform OCR and save results
        print("Performing OCR...")
        ocr_service = OCRService()
        ocr_csv_path = await ocr_service.process_pdf_and_save_ocr(case_id, pdf_path)
        
        # Step 3: Create case record in database
        print("Creating case record...")
        stmt = insert(CaseInfo).values(
            case_id=case_id,
            case_status="processing",
            pdf_path=pdf_path,
            ocr_csv_path=ocr_csv_path,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        await db.execute(stmt)
        await db.commit()
        
        # Step 4: Generate and store embeddings
        print("Generating embeddings...")
        embedding_service = EmbeddingService()
        await embedding_service.process_and_store_embeddings(
            case_id, 
            ocr_csv_path,
            db
        )
        
        # Update case status to completed
        print("Updating case status...")
        update_stmt = text("""
            UPDATE case_info 
            SET case_status = 'completed', 
                processed_at = :processed_at 
            WHERE case_id = :case_id
        """)
        await db.execute(update_stmt, {
            'case_id': str(case_id),
            'processed_at': datetime.utcnow()
        })
        await db.commit()
        
        print(f"✅ Processing complete for case {case_id}")
        
        return {
            "message": "Document uploaded and processed successfully",
            "case_id": str(case_id),
            "status": "completed"
        }
        
    except Exception as e:
        await db.rollback()
        if case_id:
            try:
                update_stmt = text("""
                    UPDATE case_info 
                    SET case_status = 'failed',
                        updated_at = :updated_at
                    WHERE case_id = :case_id
                """)
                await db.execute(update_stmt, {
                    'case_id': str(case_id),
                    'updated_at': datetime.utcnow()
                })
                await db.commit()
                print(f"⚠️ Case {case_id} marked as failed")
            except Exception as update_error:
                print(f"❌ Could not update case status: {str(update_error)}")
                await db.rollback()
    
        raise HTTPException(status_code=500, detail=f"Error processing file")

@router.get("/file-list", response_model=CaseListResponse)
async def get_file_list(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get paginated list of uploaded cases
    
    Args:
        page: Page number (starts from 1)
        page_size: Number of items per page (max 100)
        db: Database session
        
    Returns:
        Paginated list of cases with total count
    """
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Get total count
        count_query = text("SELECT COUNT(*) FROM case_info")
        count_result = await db.execute(count_query)
        total = count_result.scalar()
        
        # Get paginated cases
        query = text("""
            SELECT case_id, case_status, created_at
            FROM case_info
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        
        result = await db.execute(query, {
            'limit': page_size,
            'offset': offset
        })
        
        cases = []
        for row in result:
            cases.append(CaseResponse(
                case_id=str(row.case_id),
                status=row.case_status,
                uploaded_at=row.created_at.isoformat()
            ))
        
        # Calculate total pages
        total_pages = (total + page_size - 1) // page_size
        
        return CaseListResponse(
            cases=cases,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
        
    except Exception as e:
        print(f"❌ Error fetching file list: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching cases: {str(e)}")

