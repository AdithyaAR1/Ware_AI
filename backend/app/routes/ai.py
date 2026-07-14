"""
FastAPI AI routes for intelligent inventory analysis
Integrates Ollama service with FastAPI for AI-powered inventory queries
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Optional, Dict, List
from datetime import datetime
import logging
import time

from app import crud
from app.database import get_db
from app.models import Product
# FIX: import path corrected to match the services sub-package
from app.services.ollama_services import OllamaService, OllamaInventoryAssistant
from pydantic import BaseModel, Field

# Configure logging
logger = logging.getLogger(__name__)

# Initialize Ollama service (single shared instance for this module)
ollama_service = OllamaService(
    base_url="http://localhost:11434",
    model="qwen2.5-coder:7b"
)

# Create router for AI endpoints
router = APIRouter(
    prefix="/api/v1/ai",
    tags=["AI"],
    responses={500: {"description": "Internal server error"}}
)


# ============================================================================
# REQUEST/RESPONSE SCHEMAS
# ============================================================================

class AIQueryRequest(BaseModel):
    """Schema for AI query request"""
    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User's question or request about inventory"
    )
    include_products: bool = Field(
        default=False,
        description="Include detailed product list in context"
    )
    include_low_stock: bool = Field(
        default=True,
        description="Highlight low stock items in context"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Model temperature (0.0-1.0)"
    )
    max_tokens: int = Field(
        default=256,
        ge=50,
        le=2000,
        description="Maximum tokens in response"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What products need urgent reordering?",
                "include_products": True,
                "include_low_stock": True,
                "temperature": 0.7,
                "max_tokens": 256
            }
        }


class AIQueryResponse(BaseModel):
    """Schema for AI query response"""
    success: bool = Field(..., description="Whether the query was successful")
    query: str = Field(..., description="Original user query")
    response: str = Field(..., description="AI-generated response")
    inventory_context: Dict = Field(..., description="Inventory data used for context")
    model: str = Field(..., description="Model used for generation")
    processing_time: float = Field(..., description="Processing time in seconds")
    timestamp: datetime = Field(..., description="Response timestamp")


class AnalysisRequest(BaseModel):
    """Schema for inventory analysis request"""
    analysis_type: str = Field(
        default="general",
        description="Type: general, health, optimization, forecast, categories, pricing"
    )


class AnalysisResponse(BaseModel):
    """Schema for inventory analysis response"""
    success: bool
    analysis_type: str
    analysis: str
    timestamp: datetime


class RecommendationsResponse(BaseModel):
    """Schema for recommendations response"""
    success: bool
    recommendations: Dict[str, List[str]]
    timestamp: datetime


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def build_inventory_context(
    db: Session,
    include_products: bool = False,
    include_low_stock: bool = True
) -> Dict:
    """Build comprehensive inventory context from database."""
    logger.info("Building inventory context...")

    try:
        stats = crud.get_statistics(db)

        context = {
            "timestamp": datetime.utcnow().isoformat(),
            "summary": {
                "total_products": stats.total_products,
                "total_quantity": stats.total_quantity,
                "total_inventory_value": stats.total_value,
                "average_price": stats.average_price,
                "categories_count": stats.categories_count,
                "low_stock_count": stats.low_stock_count,
            }
        }

        if include_low_stock:
            low_stock_products = crud.get_low_stock_items(db, threshold=10)
            context["low_stock_items"] = [
                {
                    "id": p.id,
                    "name": p.name,
                    "category": p.category,
                    "quantity": p.quantity,
                    "price": p.price,
                    "total_value": p.quantity * p.price,
                }
                for p in low_stock_products
            ]

        if include_products:
            all_products = crud.get_all_products(db)
            context["all_products"] = [
                {
                    "id": p.id,
                    "name": p.name,
                    "category": p.category,
                    "quantity": p.quantity,
                    "price": p.price,
                    "total_value": p.quantity * p.price,
                }
                for p in all_products
            ]

        categories = db.query(Product.category).distinct().all()
        context["categories"] = []
        for (category,) in categories:
            products = db.query(Product).filter(Product.category == category).all()
            category_total = sum(p.quantity * p.price for p in products)
            context["categories"].append({
                "name": category,
                "product_count": len(products),
                "total_quantity": sum(p.quantity for p in products),
                "total_value": category_total,
                "average_price": category_total / len(products) if products else 0,
            })

        logger.info("Inventory context built successfully")
        return context

    except Exception as e:
        logger.error(f"Error building inventory context: {str(e)}")
        raise


# ============================================================================
# AI ENDPOINTS
# ============================================================================

@router.post(
    "/query",
    response_model=AIQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Query AI for inventory insights",
)
async def ai_query(
    request: AIQueryRequest,
    db: Session = Depends(get_db)
) -> AIQueryResponse:
    """Send a question about inventory and get an AI-powered response."""
    logger.info(f"AI query received: {request.query[:60]}")
    start_time = time.time()

    try:
        if not ollama_service.check_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is unavailable. Ensure Ollama is running."
            )

        inventory_context = build_inventory_context(
            db,
            include_products=request.include_products,
            include_low_stock=request.include_low_stock,
        )

        ai_response = ollama_service.generate_response(
            prompt=request.query,
            inventory_data=inventory_context.get("summary", {}),
            temperature=request.temperature,
            num_predict=request.max_tokens,
        )

        processing_time = time.time() - start_time
        logger.info(f"AI query processed in {processing_time:.2f}s")

        return AIQueryResponse(
            success=True,
            query=request.query,
            response=ai_response,
            inventory_context=inventory_context,
            model=ollama_service.model,
            processing_time=processing_time,
            timestamp=datetime.utcnow(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing AI query: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing AI query: {str(e)}"
        )


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze inventory",
)
async def analyze_inventory(
    request: AnalysisRequest,
    db: Session = Depends(get_db)
) -> AnalysisResponse:
    """Run a specific type of AI analysis on the current inventory."""
    logger.info(f"Running analysis: {request.analysis_type}")

    try:
        if not ollama_service.check_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is unavailable"
            )

        inventory_context = build_inventory_context(db)
        analysis = ollama_service.analyze_inventory(
            inventory_context.get("summary", {}),
            request.analysis_type,
        )

        return AnalysisResponse(
            success=True,
            analysis_type=request.analysis_type,
            analysis=analysis,
            timestamp=datetime.utcnow(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running analysis: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error running analysis: {str(e)}"
        )


@router.post(
    "/recommendations",
    response_model=RecommendationsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get AI recommendations",
)
async def get_recommendations(
    db: Session = Depends(get_db)
) -> RecommendationsResponse:
    """Generate actionable inventory recommendations."""
    logger.info("Generating AI recommendations")

    try:
        if not ollama_service.check_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is unavailable"
            )

        inventory_context = build_inventory_context(db)
        recommendations = ollama_service.generate_recommendations(
            inventory_context.get("summary", {})
        )

        return RecommendationsResponse(
            success=True,
            recommendations=recommendations,
            timestamp=datetime.utcnow(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating recommendations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating recommendations: {str(e)}"
        )


@router.post(
    "/predict",
    status_code=status.HTTP_200_OK,
    summary="Predict stock issues",
)
async def predict_stock_issues(
    days_ahead: int = Query(30, ge=1, le=90, description="Days to forecast"),
    db: Session = Depends(get_db)
) -> Dict:
    """Predict potential stock issues over the coming days."""
    logger.info(f"Predicting stock issues for next {days_ahead} days")

    try:
        if not ollama_service.check_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is unavailable"
            )

        inventory_context = build_inventory_context(db)
        prediction = ollama_service.predict_stock_issues(
            inventory_context.get("summary", {}),
            days_ahead=days_ahead,
        )

        return {
            "success": True,
            "forecast_days": days_ahead,
            "prediction": prediction,
            "timestamp": datetime.utcnow(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error making prediction: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error making prediction: {str(e)}"
        )


@router.post(
    "/report",
    status_code=status.HTTP_200_OK,
    summary="Generate AI report",
)
async def generate_report(
    report_type: str = Query(
        "executive_summary",
        description="Type: executive_summary | detailed | action_plan"
    ),
    db: Session = Depends(get_db)
) -> Dict:
    """Generate a formal inventory management report."""
    logger.info(f"Generating {report_type} report")

    valid_types = ["executive_summary", "detailed", "action_plan"]
    if report_type not in valid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid report_type. Must be one of: {', '.join(valid_types)}"
        )

    try:
        if not ollama_service.check_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is unavailable"
            )

        inventory_context = build_inventory_context(db)
        report = ollama_service.generate_report(
            inventory_context.get("summary", {}),
            report_type=report_type,
        )

        return {
            "success": True,
            "report_type": report_type,
            "report": report,
            "timestamp": datetime.utcnow(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating report: {str(e)}"
        )


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Check AI service health",
)
async def check_ai_health() -> Dict:
    """Check whether the Ollama AI service is reachable."""
    available = ollama_service.check_connection()
    return {
        "service": "ollama",
        "model": ollama_service.model,
        "status": "healthy" if available else "unavailable",
        "available": available,
        "endpoint": ollama_service.api_endpoint,
        "timestamp": datetime.utcnow(),
    }


@router.get(
    "/model-info",
    status_code=status.HTTP_200_OK,
    summary="Get AI model information",
)
async def get_model_info() -> Dict:
    """Get information about the current Ollama model."""
    model_info = ollama_service.get_model_info()
    return {
        "success": True,
        "model": model_info,
        "timestamp": datetime.utcnow(),
    }
