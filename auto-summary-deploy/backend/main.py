import asyncio
import logging
import os
from typing import Dict, Any
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import services
from backend.services.content_analyzer import ContentAnalyzer
from backend.services.summary_generator import SummaryGenerator
from backend.services.mindmap_generator import MindmapGenerator
from backend.services.pdf_processor import PDFProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(
    title="Research AI Backend",
    description="AI-powered research paper analysis with multi-language support",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
content_analyzer = ContentAnalyzer()
summary_generator = SummaryGenerator()
mindmap_generator = MindmapGenerator()
pdf_processor = PDFProcessor()

# Pydantic models
class TextAnalysisRequest(BaseModel):
    text: str
    language: str = "auto"

class SummaryRequest(BaseModel):
    text: str
    options: Dict[str, Any] = {}

class ProcessingStatus(BaseModel):
    status: str
    progress: float
    message: str
    result: Dict[str, Any] = {}

# Global storage for processing status (in production, use Redis or database)
processing_status = {}

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Research AI Backend API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": [
            "/health",
            "/analyze-text",
            "/generate-summary", 
            "/generate-mindmap",
            "/process-pdf",
            "/full-analysis"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "services": {
            "content_analyzer": "ready",
            "summary_generator": "ready", 
            "mindmap_generator": "ready",
            "pdf_processor": "ready"
        },
        "environment": {
            "vllm_url": os.getenv("VLLM_URL", "not_set"),
            "pathumma_key": "configured" if os.getenv("PATHUMMA_API_KEY") else "not_set"
        }
    }

@app.post("/analyze-text")
async def analyze_text(request: TextAnalysisRequest):
    """Analyze text content"""
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        analysis_result = content_analyzer.analyze_content(request.text)
        
        if "error" in analysis_result:
            raise HTTPException(status_code=500, detail=analysis_result["error"])
        
        return {
            "success": True,
            "analysis": analysis_result,
            "text_length": len(request.text),
            "processing_time": analysis_result.get("processing_time", 0)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/generate-summary")
async def generate_summary(request: SummaryRequest):
    """Generate summary from text"""
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        # First analyze the content
        analysis_data = content_analyzer.analyze_content(request.text)
        
        # Generate summary
        summary_result = await summary_generator.generate_summary(request.text, analysis_data)
        
        if "error" in summary_result:
            raise HTTPException(status_code=500, detail=summary_result["error"])
        
        return {
            "success": True,
            "summary": summary_result,
            "analysis": analysis_data,
            "options_used": request.options
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summary generation failed: {str(e)}")

@app.post("/generate-mindmap")
async def generate_mindmap(summary_data: Dict[str, Any], analysis_data: Dict[str, Any]):
    """Generate mindmap from summary data"""
    try:
        mindmap_result = mindmap_generator.generate_mindmap(summary_data, analysis_data)
        
        if "error" in mindmap_result:
            raise HTTPException(status_code=500, detail=mindmap_result["error"])
        
        return {
            "success": True,
            "mindmap": mindmap_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mindmap generation failed: {str(e)}")

@app.post("/process-pdf")
async def process_pdf(file: UploadFile = File(...)):
    """Process uploaded PDF file"""
    try:
        # Validate file
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        # Read file data
        file_data = await file.read()
        
        if len(file_data) > 50 * 1024 * 1024:  # 50MB limit
            raise HTTPException(status_code=400, detail="File too large (max 50MB)")
        
        # Validate PDF
        validation_result = pdf_processor.validate_pdf(file_data)
        if not validation_result["valid"]:
            raise HTTPException(status_code=400, detail=validation_result["error"])
        
        # Process PDF
        processing_result = pdf_processor.extract_text_from_pdf(file_data)
        
        if "error" in processing_result:
            raise HTTPException(status_code=500, detail=processing_result["error"])
        
        return {
            "success": True,
            "filename": file.filename,
            "extraction": processing_result,
            "validation": validation_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF processing failed: {str(e)}")

@app.post("/full-analysis")
async def full_analysis(background_tasks: BackgroundTasks, request: TextAnalysisRequest):
    """Complete analysis pipeline: analyze → summarize → mindmap"""
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        task_id = f"analysis_{hash(request.text[:100])}"
        
        # Initialize status
        processing_status[task_id] = ProcessingStatus(
            status="started",
            progress=0.0,
            message="Starting analysis..."
        )
        
        # Run background analysis
        background_tasks.add_task(run_full_analysis, task_id, request.text)
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "Analysis started",
            "status_url": f"/analysis-status/{task_id}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis start failed: {str(e)}")

@app.get("/analysis-status/{task_id}")
async def get_analysis_status(task_id: str):
    """Get analysis status"""
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    status = processing_status[task_id]
    return {
        "task_id": task_id,
        "status": status.status,
        "progress": status.progress,
        "message": status.message,
        "result": status.result if status.status == "completed" else {}
    }

async def run_full_analysis(task_id: str, text: str):
    """Run complete analysis pipeline in background"""
    try:
        # Step 1: Content Analysis
        processing_status[task_id] = ProcessingStatus(
            status="analyzing",
            progress=0.2,
            message="Analyzing content..."
        )
        
        analysis_data = content_analyzer.analyze_content(text)
        
        # Step 2: Summary Generation
        processing_status[task_id] = ProcessingStatus(
            status="summarizing",
            progress=0.5,
            message="Generating summary..."
        )
        
        summary_data = await summary_generator.generate_summary(text, analysis_data)
        
        # Step 3: Mindmap Generation
        processing_status[task_id] = ProcessingStatus(
            status="mapping",
            progress=0.8,
            message="Creating mindmap..."
        )
        
        mindmap_data = mindmap_generator.generate_mindmap(summary_data, analysis_data)
        
        # Complete
        processing_status[task_id] = ProcessingStatus(
            status="completed",
            progress=1.0,
            message="Analysis complete",
            result={
                "analysis": analysis_data,
                "summary": summary_data,
                "mindmap": mindmap_data,
                "text_info": {
                    "length": len(text),
                    "language": analysis_data.get("language", "unknown")
                }
            }
        )
        
    except Exception as e:
        processing_status[task_id] = ProcessingStatus(
            status="failed",
            progress=0.0,
            message=f"Analysis failed: {str(e)}",
            result={"error": str(e)}
        )

@app.post("/pdf-full-analysis")
async def pdf_full_analysis(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Complete PDF analysis pipeline"""
    try:
        # Validate file
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        file_data = await file.read()
        task_id = f"pdf_{hash(file.filename + str(len(file_data)))}"
        
        # Initialize status
        processing_status[task_id] = ProcessingStatus(
            status="started",
            progress=0.0,
            message="Processing PDF..."
        )
        
        # Run background analysis
        background_tasks.add_task(run_pdf_analysis, task_id, file_data, file.filename)
        
        return {
            "success": True,
            "task_id": task_id,
            "filename": file.filename,
            "message": "PDF analysis started",
            "status_url": f"/analysis-status/{task_id}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF analysis start failed: {str(e)}")

async def run_pdf_analysis(task_id: str, file_data: bytes, filename: str):
    """Run complete PDF analysis pipeline"""
    try:
        # Step 1: PDF Processing
        processing_status[task_id] = ProcessingStatus(
            status="extracting",
            progress=0.1,
            message="Extracting text from PDF..."
        )
        
        pdf_result = pdf_processor.extract_text_from_pdf(file_data)
        
        if "error" in pdf_result:
            raise Exception(pdf_result["error"])
        
        text = pdf_result["text"]
        
        # Step 2: Content Analysis
        processing_status[task_id] = ProcessingStatus(
            status="analyzing",
            progress=0.3,
            message="Analyzing content..."
        )
        
        analysis_data = content_analyzer.analyze_content(text)
        
        # Step 3: Summary Generation
        processing_status[task_id] = ProcessingStatus(
            status="summarizing",
            progress=0.6,
            message="Generating summary..."
        )
        
        summary_data = await summary_generator.generate_summary(text, analysis_data)
        
        # Step 4: Mindmap Generation
        processing_status[task_id] = ProcessingStatus(
            status="mapping",
            progress=0.9,
            message="Creating mindmap..."
        )
        
        mindmap_data = mindmap_generator.generate_mindmap(summary_data, analysis_data)
        
        # Complete
        processing_status[task_id] = ProcessingStatus(
            status="completed",
            progress=1.0,
            message="PDF analysis complete",
            result={
                "filename": filename,
                "pdf_info": pdf_result,
                "analysis": analysis_data,
                "summary": summary_data,
                "mindmap": mindmap_data
            }
        )
        
    except Exception as e:
        processing_status[task_id] = ProcessingStatus(
            status="failed",
            progress=0.0,
            message=f"PDF analysis failed: {str(e)}",
            result={"error": str(e)}
        )

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
