import { Component } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService, CaseResponse } from '../../services/api.service';

@Component({
  selector: 'app-file-list',
  templateUrl: './file-list.component.html',
  styleUrl: './file-list.component.scss'
})
export class FileListComponent {
  cases: CaseResponse[] = [];
  isLoading = false;
  currentPage = 1;
  pageSize = 10;
  totalCases = 0;
  totalPages = 0;
  Math = Math; // Make Math available in template

  constructor(
    private apiService: ApiService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.loadCases();
  }

  loadCases(): void {
    this.isLoading = true;
    this.apiService.getFileList(this.currentPage, this.pageSize).subscribe({
      next: (response) => {
        this.cases = response.cases;
        this.totalCases = response.total;
        this.totalPages = response.total_pages;
        this.isLoading = false;
      },
      error: (error) => {
        console.error('Error loading cases:', error);
        this.isLoading = false;
      }
    });
  }

  refreshList(): void {
    this.loadCases();
  }

  previousPage(): void {
    if (this.currentPage > 1) {
      this.currentPage--;
      this.loadCases();
    }
  }

  nextPage(): void {
    if (this.currentPage < this.totalPages) {
      this.currentPage++;
      this.loadCases();
    }
  }

  openChat(caseId: string): void {
    // Navigate to chat component with case ID
    this.router.navigate(['/chat', caseId]);
  }

  formatDate(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }
}
