import { HttpClient } from '@angular/common/http';
import { Component, Input } from '@angular/core';

interface CaseMetadata {
  tumor_size?: number;
  tumor_location?: string;
  cell_type?: string;
  stage?: string;
  lymph_node_involvement?: string;
  metastasis_status?: string;
  age?: number;
  gender?: string;
  cigarettes_per_day?: number;
  family_history?: string;
  alcohol_per_week?: number;
  years_of_smoking?: number;
  lung_cancer_diagnosis?: string;
  case_status?: string;
}

@Component({
  selector: 'app-case-metadata-accordion',
  templateUrl: './case-metadata-accordion.component.html',
  styleUrl: './case-metadata-accordion.component.scss'
})
export class CaseMetadataAccordionComponent {
  @Input() caseId: string = '';
  
  metadata: CaseMetadata | null = null;
  isExpanded = false;
  isLoading = true;

  constructor(private http: HttpClient) {}

  ngOnInit(): void {
    if (this.caseId) {
      this.loadMetadata();
    }
  }

  loadMetadata(): void {
    this.http.get<CaseMetadata>(`http://127.0.0.1:8000/api/case-info/${this.caseId}`)
      .subscribe({
        next: (data) => {
          this.metadata = data;
          this.isLoading = false;
          console.log('✅ Case metadata loaded:', data);
        },
        error: (err) => {
          console.error('❌ Failed to load metadata:', err);
          this.isLoading = false;
        }
      });
  }

  toggleAccordion(): void {
    this.isExpanded = !this.isExpanded;
  }

  get diagnosisClass(): string {
    if (!this.metadata?.lung_cancer_diagnosis) return 'text-gray-500';
    return this.metadata.lung_cancer_diagnosis.toLowerCase() === 'positive' 
      ? 'text-red-600' 
      : 'text-green-600';
  }
}

