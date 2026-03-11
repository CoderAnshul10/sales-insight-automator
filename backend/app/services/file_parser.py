import io
import pandas as pd
from fastapi import UploadFile, HTTPException
from app.config import settings
import logging

logger = logging.getLogger(__name__)


async def parse_file(file: UploadFile) -> dict:
    """
    Parse a CSV or Excel file and return structured data summary.
    Raises HTTPException on invalid file type, size, or parse errors.
    """
    # ── Extension check ───────────────────────────────────────────────────────
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )

    # ── Size check ────────────────────────────────────────────────────────────
    contents = await file.read()
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE_MB} MB.",
        )

    # ── Parse ─────────────────────────────────────────────────────────────────
    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        logger.error(f"File parse error: {e}")
        raise HTTPException(status_code=422, detail=f"Could not parse file: {str(e)}")

    if df.empty:
        raise HTTPException(status_code=422, detail="Uploaded file contains no data.")

    # ── Build summary payload ─────────────────────────────────────────────────
    summary = _build_summary(df, filename)
    logger.info(f"Parsed '{filename}': {df.shape[0]} rows × {df.shape[1]} cols")
    return summary


def _build_summary(df: pd.DataFrame, filename: str) -> dict:
    """Extract structured statistics to feed into the AI prompt."""
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    agg_stats = {}
    for col in numeric_cols:
        agg_stats[col] = {
            "sum": round(float(df[col].sum()), 2),
            "mean": round(float(df[col].mean()), 2),
            "min": round(float(df[col].min()), 2),
            "max": round(float(df[col].max()), 2),
        }

    cat_distributions = {}
    for col in categorical_cols[:5]:  # cap to first 5 categorical cols
        cat_distributions[col] = df[col].value_counts().head(10).to_dict()

    # Attempt to find date columns for time-series context
    date_range = None
    for col in df.columns:
        if "date" in col.lower() or "time" in col.lower():
            try:
                dates = pd.to_datetime(df[col], errors="coerce").dropna()
                if not dates.empty:
                    date_range = {
                        "start": str(dates.min().date()),
                        "end": str(dates.max().date()),
                        "column": col,
                    }
                    break
            except Exception:
                pass

    return {
        "filename": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "date_range": date_range,
        "numeric_stats": agg_stats,
        "categorical_distributions": cat_distributions,
        "sample_rows": df.head(5).to_dict(orient="records"),
        "null_counts": df.isnull().sum().to_dict(),
    }
