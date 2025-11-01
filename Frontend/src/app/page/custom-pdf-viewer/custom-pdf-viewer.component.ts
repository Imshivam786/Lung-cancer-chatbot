import { Component, ElementRef, Input, OnChanges, OnInit, SimpleChanges, ViewChild } from '@angular/core';

interface BoundingBox {
  left: number | null;
  top: number | null;
  width: number | null;
  height: number | null;
  page_width?: number;
  page_height?: number;
}

@Component({
  selector: 'app-custom-pdf-viewer',
  templateUrl: './custom-pdf-viewer.component.html',
  styleUrls: ['./custom-pdf-viewer.component.scss']
})
export class CustomPdfViewerComponent implements OnInit, OnChanges {
  @Input() pdfUrl: string = '';
  @Input() highlightPage: number | null = null;
  @Input() highlightBoxes: BoundingBox[] = [];
  
  @ViewChild('pdfViewer', { static: false }) pdfViewer?: any;
  @ViewChild('svgBox', { static: false }) svgBox?: ElementRef;

  currentPage = 1;
  totalPages = 0;
  currentZoom = 1.0;
  showPdfLoader = true;
  pdfLoadError = false;
  
  currentSvg = {
    width: 0,
    height: 0
  };
  
  // Ratio-based bboxes (0-1 range)
  ratioBBoxes: any[] = [];

  constructor() {}

  ngOnInit(): void {}

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['highlightPage'] && this.highlightPage) {
      this.currentPage = this.highlightPage;
    }
    
    if (changes['highlightBoxes']) {
      this.convertToRatioBBoxes();
    }
  }

  /**
   * Convert absolute pixel coordinates to ratio (0-1)
   */
  convertToRatioBBoxes(): void {
    this.ratioBBoxes = [];
    
    if (!this.highlightBoxes || this.highlightBoxes.length === 0) {
      return;
    }

    this.highlightBoxes.forEach(box => {
      if (box.left === null || box.top === null || box.width === null || box.height === null) {
        return;
      }

      const pageWidth = box.page_width || 2550;
      const pageHeight = box.page_height || 3300;
      
      // Convert to ratio (0-1)
      this.ratioBBoxes.push({
        left: box.left / pageWidth,
        top: box.top / pageHeight,
        width: box.width / pageWidth,
        height: box.height / pageHeight
      });
    });

    console.log('✅ Converted to ratio bboxes:', this.ratioBBoxes);
  }

  /**
   * Called after each page is rendered
   */
  pageRendered(event: any): void {
    if (event.pageNumber !== this.currentPage) {
      return;
    }

    const viewport = event.source.viewport;
    this.currentSvg.width = Math.round(viewport.width);
    this.currentSvg.height = Math.round(viewport.height);
    
    console.log('📐 Page rendered:', {
      page: this.currentPage,
      svgWidth: this.currentSvg.width,
      svgHeight: this.currentSvg.height
    });
  }

  /**
   * Called after PDF is fully loaded
   */
  afterLoadComplete(pdf: any): void {
    this.showPdfLoader = false;
    this.totalPages = pdf.numPages;
    console.log('✅ PDF loaded:', this.totalPages, 'pages');
  }

  /**
   * Navigate to previous page
   */
  onPagePrev(): void {
    if (this.currentPage > 1) {
      this.currentPage--;
    }
  }

  /**
   * Navigate to next page
   */
  onPageNext(): void {
    if (this.currentPage < this.totalPages) {
      this.currentPage++;
    }
  }

  /**
   * Zoom in
   */
  onZoomPlus(e: Event): void {
    e.preventDefault();
    this.currentZoom += 0.1;
  }

  /**
   * Zoom out
   */
  onZoomMinus(e: Event): void {
    e.preventDefault();
    if (this.currentZoom > 0.5) {
      this.currentZoom -= 0.1;
    }
  }

  /**
   * Reset zoom to fit width
   */
  resetZoom(): void {
    this.currentZoom = 1.0;
  }

  /**
   * Handle PDF loading errors
   */
  onPdfError(error: any): void {
    console.error('❌ PDF error:', error);
    this.showPdfLoader = false;
    this.pdfLoadError = true;
  }
}
