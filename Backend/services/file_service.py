import os
import uuid
from pathlib import Path
from fastapi import UploadFile
from config import get_settings

settings = get_settings()

class FileService:
    """Service for handling file operations"""
    
    @staticmethod
    def create_case_folder(case_id: uuid.UUID) -> Path:
        """
        Create a folder for a case inside media directory
        
        Args:
            case_id: UUID of the case
            
        Returns:
            Path object of the created folder
        """
        case_folder = Path(settings.media_root) / str(case_id)
        case_folder.mkdir(parents=True, exist_ok=True)
        return case_folder
    
    @staticmethod
    async def save_pdf(case_id: uuid.UUID, pdf_file: UploadFile) -> str:
        """
        Save uploaded PDF file to case folder
        
        Args:
            case_id: UUID of the case
            pdf_file: Uploaded PDF file
            
        Returns:
            Absolute path to saved PDF file
        """
        case_folder = FileService.create_case_folder(case_id)
        pdf_path = case_folder / "input.pdf"
        
        # Save the file
        with open(pdf_path, "wb") as buffer:
            content = await pdf_file.read()
            buffer.write(content)
        
        # Return absolute path as string
        return str(pdf_path.absolute())
    
    @staticmethod
    def get_case_folder_path(case_id: uuid.UUID) -> Path:
        """Get the path to a case folder"""
        return Path(settings.media_root) / str(case_id)
