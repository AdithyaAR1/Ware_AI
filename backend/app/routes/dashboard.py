"""
FastAPI dashboard endpoints for inventory analytics and statistics
Production-ready dashboard API with comprehensive metrics and analytics
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, Dict, List
import logging
from pydantic import BaseModel

from app import crud, schemas
from app.database import get_db
from app.models import Product
from sqlalchemy import func

# Configure logging
logger = logging.getLogger(__name__)

# Create router for dashboard endpoints
router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
    responses={500: {"description": "Internal server error"}}
)


# ============================================================================
# DASHBOARD SCHEMAS
# ============================================================================

class DashboardStats(BaseModel):
    """Dashboard statistics schema"""
    total_products: int
    total_units: int
    low_stock_count: int
    timestamp: datetime
    
    class Config:
        from_attributes = True


class DetailedDashboardStats(BaseModel):
    """Detailed dashboard statistics with additional metrics"""
    total_products: int
    total_units: int
    total_inventory_value: float
    average_price: float
    average_quantity: float
    low_stock_count: int
    out_of_stock_count: int
    categories_count: int
    highest_price_product: Optional[Dict]
    lowest_price_product: Optional[Dict]
    highest_stock_product: Optional[Dict]
    lowest_stock_product: Optional[Dict]
    timestamp: datetime
    
    class Config:
        from_attributes = True


class CategoryStats(BaseModel):
    """Category statistics schema"""
    category: str
    product_count: int
    total_quantity: int
    total_value: float
    average_price: float


class PriceRangeStats(BaseModel):
    """Price range statistics schema"""
    range_name: str
    min_price: float
    max_price: float
    product_count: int
    total_quantity: int
    total_value: float


class InventoryHealth(BaseModel):
    """Inventory health status"""
    status: str
    health_score: float
    critical_items: int
    warning_items: int
    healthy_items: int
    recommendations: List[str]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def calculate_health_score(db: Session) -> tuple:
    """Calculate inventory health score"""
    total_products = db.query(func.count(Product.id)).scalar() or 0
    out_of_stock = db.query(func.count(Product.id)).filter(Product.quantity == 0).scalar() or 0
    low_stock = db.query(func.count(Product.id)).filter(
         (Product.quantity > 0) , (Product.quantity < 10)
    ).scalar() or 0
    
    if total_products == 0:
        return "unknown", 0, 0, 0, 0
    
    healthy_items = total_products - out_of_stock - low_stock
    
    # Calculate health score (0-100)
    out_of_stock_penalty = (out_of_stock / total_products) * 50
    low_stock_penalty = (low_stock / total_products) * 30
    health_score = max(0, 100 - out_of_stock_penalty - low_stock_penalty)
    
    # Determine status
    if health_score >= 80:
        status = "excellent"
    elif health_score >= 60:
        status = "good"
    elif health_score >= 40:
        status = "warning"
    else:
        status = "critical"
    
    return status, health_score, out_of_stock, low_stock, healthy_items


def format_product(product):
    """Format product info for response"""
    if product:
        return {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "price": product.price,
            "quantity": product.quantity
        }
    return None


# ============================================================================
# MAIN DASHBOARD ENDPOINTS
# ============================================================================

@router.get(
    "/stats",
    response_model=DashboardStats,
    status_code=status.HTTP_200_OK,
    summary="Get dashboard statistics",
    description="Retrieve key inventory statistics for the dashboard"
)
async def get_dashboard_stats(
    db: Session = Depends(get_db)
) -> DashboardStats:
    """
    Get main dashboard statistics including total products, units, and low stock count.
    
    **Low stock** is defined as quantity < 10.
    
    **Response Fields:**
    - `total_products`: Total number of products in inventory
    - `total_units`: Total quantity of all products combined
    - `low_stock_count`: Number of products with quantity < 10
    - `timestamp`: API response timestamp
    
    **Example Response:**
    ```json
    {
        "total_products": 45,
        "total_units": 3250,
        "low_stock_count": 7,
        "timestamp": "2024-01-15T14:30:00"
    }
    ```
    
    **Use Cases:**
    - Display on dashboard home page
    - Quick overview of inventory status
    - Mobile app dashboard
    
    **Example:**
    `GET /api/v1/dashboard/stats`
    """
    logger.info("Fetching dashboard statistics")
    
    try:
        # Get total products count
        total_products = db.query(func.count(Product.id)).scalar() or 0
        
        # Get total units (sum of quantities)
        total_units = db.query(func.sum(Product.quantity)).scalar() or 0
        
        # Get low stock count (quantity < 10)
        low_stock_count = (
    db.query(func.count(Product.id))
    .filter(
        Product.quantity > 0,
        Product.quantity < 10
    )
    .scalar() or 0
)
        
        logger.info(
            f"Dashboard stats retrieved: "
            f"products={total_products}, units={total_units}, low_stock={low_stock_count}"
        )
        
        return DashboardStats(
            total_products=total_products,
            total_units=int(total_units),
            low_stock_count=low_stock_count,
            timestamp=datetime.utcnow()
        )
    
    except Exception as e:
        logger.error(f"Error retrieving dashboard stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving dashboard statistics"
        )


@router.get(
    "/stats/detailed",
    response_model=DetailedDashboardStats,
    status_code=status.HTTP_200_OK,
    summary="Get detailed dashboard statistics",
    description="Retrieve comprehensive inventory analytics with advanced metrics"
)
async def get_detailed_dashboard_stats(
    db: Session = Depends(get_db)
) -> DetailedDashboardStats:
    """
    Get detailed dashboard statistics including inventory value, averages, and top/bottom products.
    
    **Response Fields:**
    - `total_products`: Total number of products
    - `total_units`: Total quantity across all products
    - `total_inventory_value`: Total value (quantity × price sum)
    - `average_price`: Average product price
    - `average_quantity`: Average quantity per product
    - `low_stock_count`: Products with quantity < 10
    - `out_of_stock_count`: Products with quantity = 0
    - `categories_count`: Number of unique categories
    - `highest_price_product`: Product with highest price
    - `lowest_price_product`: Product with lowest price
    - `highest_stock_product`: Product with most stock
    - `lowest_stock_product`: Product with least stock
    - `timestamp`: Response timestamp
    """
    logger.info("Fetching detailed dashboard statistics")
    
    try:
        # Basic counts
        total_products = db.query(func.count(Product.id)).scalar() or 0
        total_units = db.query(func.sum(Product.quantity)).scalar() or 0
        total_inventory_value = db.query(func.sum(Product.quantity * Product.price)).scalar() or 0
        
        # Averages
        average_price = db.query(func.avg(Product.price)).scalar() or 0.0
        average_quantity = db.query(func.avg(Product.quantity)).scalar() or 0.0 if total_products > 0 else 0.0
        
        # Stock status counts
        out_of_stock_count = db.query(func.count(Product.id)).filter(Product.quantity == 0).scalar() or 0
        low_stock_count = (
    db.query(func.count(Product.id))
    .filter(
        Product.quantity > 0,
        Product.quantity < 10
    )
    .scalar() or 0
)
        out_of_stock_count = db.query(func.count(Product.id)).filter(Product.quantity == 0).scalar() or 0
        
        # Categories
        categories_count = db.query(func.count(func.distinct(Product.category))).scalar() or 0
        
        # Get extreme products
        highest_price = db.query(Product).order_by(Product.price.desc()).first()
        lowest_price = db.query(Product).order_by(Product.price.asc()).first()
        highest_stock = db.query(Product).order_by(Product.quantity.desc()).first()
        lowest_stock = db.query(Product).order_by(Product.quantity.asc()).first()
        
        logger.info("Detailed statistics retrieved successfully")
        
        return DetailedDashboardStats(
            total_products=total_products,
            total_units=int(total_units),
            total_inventory_value=float(total_inventory_value),
            average_price=float(average_price),
            average_quantity=float(average_quantity),
            low_stock_count=low_stock_count,
            out_of_stock_count=out_of_stock_count,
            categories_count=categories_count,
            highest_price_product=format_product(highest_price),
            lowest_price_product=format_product(lowest_price),
            highest_stock_product=format_product(highest_stock),
            lowest_stock_product=format_product(lowest_stock),
            timestamp=datetime.utcnow()
        )
    
    except Exception as e:
        logger.error(f"Error retrieving detailed dashboard stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving detailed statistics"
        )


@router.get(
    "/stats/by-category",
    response_model=List[CategoryStats],
    status_code=status.HTTP_200_OK,
    summary="Get statistics by category",
    description="Retrieve inventory statistics grouped by product category"
)
async def get_category_statistics(
    db: Session = Depends(get_db)
) -> List[CategoryStats]:
    """
    Get inventory statistics broken down by product category.
    
    **Use Cases:**
    - Category-based reporting
    - Category performance analysis
    - Resource allocation planning
    """
    logger.info("Fetching statistics by category")
    
    try:
        categories = db.query(func.distinct(Product.category)).all()
        results = []
        
        for (category,) in categories:
            products = db.query(Product).filter(Product.category == category).all()
            
            product_count = len(products)
            total_quantity = sum(p.quantity for p in products)
            total_value = sum(p.quantity * p.price for p in products)
            average_price = (
    sum(p.price for p in products) / product_count
    if product_count > 0 else 0
)
            
            results.append(CategoryStats(
                category=category,
                product_count=product_count,
                total_quantity=total_quantity,
                total_value=float(total_value),
                average_price=float(average_price)
            ))
        
        logger.info(f"Retrieved statistics for {len(results)} categories")
        return results
    
    except Exception as e:
        logger.error(f"Error retrieving category statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving category statistics"
        )


@router.get(
    "/stats/price-ranges",
    response_model=List[PriceRangeStats],
    status_code=status.HTTP_200_OK,
    summary="Get statistics by price range",
    description="Retrieve inventory statistics grouped by price ranges"
)
async def get_price_range_statistics(
    db: Session = Depends(get_db)
) -> List[PriceRangeStats]:
    """
    Get inventory statistics grouped into price ranges.
    
    Price ranges:
    - Budget: $0 - $50
    - Mid-range: $50 - $200
    - Premium: $200 - $1000
    - Luxury: $1000+
    """
    logger.info("Fetching statistics by price range")
    
    try:
        price_ranges = [
            ("Budget", 0, 50),
            ("Mid-range", 50, 200),
            ("Premium", 200, 1000),
            ("Luxury", 1000, float('inf'))
        ]
        
        results = []
        for range_name, min_price, max_price in price_ranges:
            if max_price == float('inf'):
                products = db.query(Product).filter(Product.price >= min_price).all()
            else:
                products = db.query(Product).filter(
                    (Product.price >= min_price) & (Product.price < max_price)
                ).all()
            
            product_count = len(products)
            total_quantity = sum(p.quantity for p in products)
            total_value = sum(p.quantity * p.price for p in products)
            
            results.append(PriceRangeStats(
                range_name=range_name,
                min_price=float(min_price),
                max_price=float(max_price) if max_price != float('inf') else 999999,
                product_count=product_count,
                total_quantity=total_quantity,
                total_value=float(total_value)
            ))
        
        logger.info(f"Retrieved statistics for {len(results)} price ranges")
        return results
    
    except Exception as e:
        logger.error(f"Error retrieving price range statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving price range statistics"
        )


@router.get(
    "/health",
    response_model=InventoryHealth,
    status_code=status.HTTP_200_OK,
    summary="Get inventory health status",
    description="Retrieve overall inventory health assessment with recommendations"
)
async def get_inventory_health(
    db: Session = Depends(get_db)
) -> InventoryHealth:
    """
    Get overall inventory health status with score and recommendations.
    
    Health Score Calculation:
    - Out of stock items: -50 points (per item)
    - Low stock items: -30 points (per item)
    - Maximum score: 100
    
    Health Status:
    - Excellent: 80-100
    - Good: 60-79
    - Warning: 40-59
    - Critical: 0-39
    """
    logger.info("Fetching inventory health status")
    
    try:
        status_str, health_score, critical_items, warning_items, healthy_items = calculate_health_score(db)
        
        # Generate recommendations
        recommendations = []
        
        if critical_items > 0:
            recommendations.append(f"⚠️ {critical_items} product(s) out of stock - urgent reorder needed")
        
        if warning_items > 0:
            recommendations.append(f"📦 {warning_items} product(s) with low stock - consider reordering")
        
        if health_score >= 80:
            recommendations.append("✅ Excellent inventory health - maintain current levels")
        elif health_score >= 60:
            recommendations.append("✓ Good inventory health - monitor stock levels regularly")
        elif health_score >= 40:
            recommendations.append("⚡ Warning - implement inventory management improvements")
        else:
            recommendations.append("🔴 Critical - immediate action required for inventory management")
        
        logger.info(f"Inventory health retrieved: status={status_str}, score={health_score}")
        
        return InventoryHealth(
            status=status_str,
            health_score=float(health_score),
            critical_items=critical_items,
            warning_items=warning_items,
            healthy_items=healthy_items,
            recommendations=recommendations
        )
    
    except Exception as e:
        logger.error(f"Error retrieving inventory health: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving inventory health"
        )


@router.get(
    "/summary",
    status_code=status.HTTP_200_OK,
    summary="Get dashboard summary",
    description="Get complete dashboard summary with all key metrics"
)
async def get_dashboard_summary(
    db: Session = Depends(get_db)
) -> Dict:
    """
    Get a complete dashboard summary combining all key metrics into a single response.
    
    **Response Includes:**
    - Basic stats (products, units, low stock)
    - Inventory value and averages
    - Category breakdown
    - Health status
    - Key alerts
    """
    logger.info("Fetching complete dashboard summary")
    
    try:
        # Get basic stats
        total_products = db.query(func.count(Product.id)).scalar() or 0
        total_units = db.query(func.sum(Product.quantity)).scalar() or 0
        total_value = db.query(func.sum(Product.quantity * Product.price)).scalar() or 0
        low_stock_count = (
    db.query(func.count(Product.id))
    .filter(
        Product.quantity > 0,
        Product.quantity < 10
    )
    .scalar() or 0
)
        out_of_stock_count = db.query(func.count(Product.id)).filter(Product.quantity == 0).scalar() or 0
        
        # Get health status
        status_str, health_score, critical, warning, healthy = calculate_health_score(db)
        
        # Get category count
        categories_count = db.query(func.count(func.distinct(Product.category))).scalar() or 0
        
        logger.info("Dashboard summary retrieved successfully")
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "stats": {
                "total_products": total_products,
                "total_units": int(total_units),
                "total_inventory_value": float(total_value),
                "categories_count": categories_count,
                "out_of_stock_count": out_of_stock_count,
                "low_stock_count": low_stock_count
            },
            "health": {
                "status": status_str,
                "score": float(health_score),
                "critical_items": critical,
                "warning_items": warning,
                "healthy_items": healthy
            }
        }
    
    except Exception as e:
        logger.error(f"Error retrieving dashboard summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving dashboard summary"
        )