import { Component, EventEmitter, Output } from '@angular/core';
import { ApiService } from '../../services/api.service';

@Component({
  selector: 'app-file-upload',
  templateUrl: './file-upload.component.html',
  styleUrl: './file-upload.component.scss'
})
export class FileUploadComponent {
  @Output() uploadComplete = new EventEmitter<void>();
  @Output() uploadingState = new EventEmitter<boolean>();

  selectedFile: File | null = null;
  uploadSuccess = false;
  errorMessage = '';
  isDragging = false;

  constructor(private apiService: ApiService) {}

  onFileSelected(event: any): void {
    const file = event.target.files[0];
    if (file && file.type === 'application/pdf') {
      this.selectedFile = file;
      this.errorMessage = '';
      this.uploadSuccess = false;
    } else {
      this.errorMessage = 'Please select a valid PDF file';
      this.selectedFile = null;
    }
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = true;
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging = false;
    
    const files = event.dataTransfer?.files;
    if (files && files.length > 0) {
      const file = files[0];
      if (file.type === 'application/pdf') {
        this.selectedFile = file;
        this.errorMessage = '';
        this.uploadSuccess = false;
      } else {
        this.errorMessage = 'Please drop a valid PDF file';
        this.selectedFile = null;
      }
    }
  }

  removeFile(): void {
    this.selectedFile = null;
    this.uploadSuccess = false;
    this.errorMessage = '';
  }

  uploadFile(): void {
    if (!this.selectedFile) return;

    this.errorMessage = '';
    this.uploadingState.emit(true);

    this.apiService.uploadDocument(this.selectedFile).subscribe({
      next: (response) => {
        setTimeout(() => {
          this.uploadingState.emit(false);
          this.uploadSuccess = true;
          this.selectedFile = null;
          
          this.uploadComplete.emit();
          
          setTimeout(() => {
            this.uploadSuccess = false;
          }, 3000);
        }, 1000);
      },
      error: (error) => {
        this.uploadingState.emit(false);
        this.errorMessage = error.error?.detail || 'Upload failed. Please try again.';
        console.error('Upload error:', error);
      }
    });
  }

  formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  }
}
