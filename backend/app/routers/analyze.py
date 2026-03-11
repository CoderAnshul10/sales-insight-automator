from fastapi import APIRouter, UploadFile, File, Form, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from slowapi import Limiter
from slowapi.util import get_remote_address
import logging

from app.services.file_parser import parse_file
from app.services.ai_service import generate_summary
from app.services.email_service import send_summary_email
from app.middleware.security import verify_api_key
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


class AnalyzeResponse(BaseModel):
    status: str
    message: str
    recipient: str
    filename: str
    rows_processed: int
    summary_preview: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "success",
                "message": "Summary generated and delivered successfully.",
                "recipient": "exec@company.com",
                "filename": "sales_q1_2026.csv",
                "rows_processed": 6,
                "summary_preview": "## Executive Summary\nQ1 2026 showed strong Electronics performance...",
            }
        }
    }


class ErrorResponse(BaseModel):
    detail: str


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type or malformed request"},
        401: {"model": ErrorResponse, "description": "Invalid or missing API key"},
        413: {"model": ErrorResponse, "description": "File exceeds size limit"},
        422: {"model": ErrorResponse, "description": "File contains no parseable data"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        502: {"model": ErrorResponse, "description": "Upstream service error (AI or email)"},
    },
    summary="Upload sales data → AI summary → Email delivery",
    description="""
## Sales Insight Analyzer

Upload a `.csv` or `.xlsx` sales file and provide a recipient email address.
The endpoint will:

1. **Parse** the uploaded file and extract statistical summaries.
2. **Generate** a professional executive brief using the configured LLM (Gemini or Groq).
3. **Deliver** the formatted HTML email to the specified recipient.

### Rate Limiting
`10 requests / minute` per IP address.

### Authentication
Include `X-API-Key: <your-key>` header if `API_KEY` is configured on the server.

### Supported Formats
- `.csv` — Comma-separated values
- `.xlsx` / `.xls` — Microsoft Excel

### File Size Limit
Maximum **10 MB** per upload.
""",
)
@limiter.limit(settings.RATE_LIMIT_ANALYZE)
async def analyze_sales(
    request: Request,
    file: UploadFile = File(
        ...,
        description="Sales data file (.csv, .xlsx, or .xls). Max 10 MB.",
    ),
    recipient_email: str = Form(
        ...,
        description="Email address to deliver the AI-generated summary.",
        examples=["executive@company.com"],
    ),
    _: None = Depends(verify_api_key),
):
    logger.info(f"Analyze request | file='{file.filename}' recipient='{recipient_email}'")

    # 1. Parse file
    data = await parse_file(file)

    # 2. Generate AI summary
    summary = await generate_summary(data)

    # 3. Send email
    await send_summary_email(
        recipient=recipient_email,
        summary=summary,
        filename=data["filename"],
    )

    return AnalyzeResponse(
        status="success",
        message="Summary generated and delivered successfully.",
        recipient=recipient_email,
        filename=data["filename"],
        rows_processed=data["rows"],
        summary_preview=summary[:300] + "..." if len(summary) > 300 else summary,
    )
