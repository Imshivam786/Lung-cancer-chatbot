import { CommonModule } from '@angular/common';
import { HttpClientModule } from '@angular/common/http';
import { NgModule } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { BrowserModule } from '@angular/platform-browser';

import { PdfViewerModule } from 'ng2-pdf-viewer';
import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { ChatComponent } from './page/chat/chat.component';
import { CustomPdfViewerComponent } from './page/custom-pdf-viewer/custom-pdf-viewer.component';
import { FileListComponent } from './page/file-list/file-list.component';
import { FileUploadComponent } from './page/file-upload/file-upload.component';
import { HomeComponent } from './page/home/home.component';
import { NavbarComponent } from './page/navbar/navbar.component';
import { CaseMetadataAccordionComponent } from './page/case-metadata-accordion/case-metadata-accordion.component';

@NgModule({
  declarations: [
    AppComponent,
    NavbarComponent,
    HomeComponent,
    ChatComponent,
    CustomPdfViewerComponent,
    FileUploadComponent,
    FileListComponent,
    CaseMetadataAccordionComponent
    ],
  imports: [
    BrowserModule,
    CommonModule,
    AppRoutingModule,
    HttpClientModule,  // Add this
    PdfViewerModule,
    FormsModule  // Add this
  ],
  providers: [],
  bootstrap: [AppComponent]
})
export class AppModule { }
