import { Component, ViewChild } from '@angular/core';
import { FileListComponent } from '../file-list/file-list.component';

@Component({
  selector: 'app-home',
  templateUrl: './home.component.html',
  styleUrl: './home.component.scss'
})
export class HomeComponent {
    @ViewChild('fileList') fileList!: FileListComponent;

  isUploading = false;
  uploadProgress = 'Starting upload...';
  currentStep = 1;

  onUploadingStateChange(isUploading: boolean): void {
    this.isUploading = isUploading;
    
    if (isUploading) {
      this.simulateProgress();
    } else {
      this.currentStep = 1;
    }
  }

  onUploadComplete(): void {
    // Refresh file list when upload completes
    if (this.fileList) {
      this.fileList.refreshList();
    }
  }

  private simulateProgress(): void {
    // Step 1: Uploading
    this.currentStep = 1;
    this.uploadProgress = 'Uploading PDF file...';
    
    // Step 2: OCR after 2 seconds
    setTimeout(() => {
      if (this.isUploading) {
        this.currentStep = 2;
        this.uploadProgress = 'Extracting text from document...';
      }
    }, 2000);
    
    // Step 3: Embeddings after 5 seconds
    setTimeout(() => {
      if (this.isUploading) {
        this.currentStep = 3;
        this.uploadProgress = 'Analyzing content and creating embeddings...';
      }
    }, 5000);
  }
}
