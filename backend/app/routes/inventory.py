"""
FastAPI inventory routes and endpoints for product management
Complete production-ready inventory API with full CRUD operations
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Path, status
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app import crud, schemas
from app.database import get_db

# Configure logging
logger = logging.getLogger(__name__)

# Create router for inventory endpoints
router = APIRouter(
    prefix="/api/v1/products",
    tags=["Inventory"],
    responses={404: {"description": "Item not found"}}
)


# ============================================================================
# GET ENDPOINTS
# ============================================================================

@router.get(
    "",
    response_model=List[schemas.ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="List all products",
    description="Retrieve all products with optional filtering and pagination"
)
async def get_products(
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(10, ge=1, le=100, description="Maximum items to return"),
    category: Optional[str] = Query(
        None,
        description="Filter products by category (case-insensitive)"
    ),
    min_price: Optional[float] = Query(
        None,
        ge=0,
        description="Filter products with minimum price"
    ),
    max_price: Optional[float] = Query(
        None,
        ge=0,
        description="Filter products with maximum price"
    ),
    db: Session = Depends(get_db)
) -> List[schemas.ProductResponse]:
    """
    Retrieve a list of products with optional filtering and pagination.
    
    **Query Parameters:**
    - `skip`: Number of items to skip (default: 0)
    - `limit`: Maximum number of items to return (default: 10, max: 100)
    - `category`: Filter by product category
    - `min_price`: Filter by minimum price
    - `max_price`: Filter by maximum price
    
    **Response:**
    Returns a list of Product objects with the following fields:
    - `id`: Product unique identifier
    - `name`: Product name
    - `category`: Product category
    - `quantity`: Quantity in stock
    - `price`: Product price
    - `created_at`: Creation timestamp
    - `updated_at`: Last update timestamp
    
    **Examples:**
    - `GET /api/v1/products` - Get first 10 products
    - `GET /api/v1/products?skip=0&limit=20` - Get first 20 products
    - `GET /api/v1/products?category=Electronics` - Filter by category
    - `GET /api/v1/products?min_price=50&max_price=500` - Filter by price range
    """
    logger.info(
        f"Fetching products: skip={skip}, limit={limit}, "
        f"category={category}, min_price={min_price}, max_price={max_price}"
    )
    
    try:
        # Apply category filter
        if category:
            products = crud.get_products_by_category(db, category, skip, limit)
        else:
            products = crud.get_products(db, skip, limit)
        
        # Apply price range filter
        if min_price is not None or max_price is not None:
            products = [
                p for p in products
                if (min_price is None or p.price >= min_price) and
                   (max_price is None or p.price <= max_price)
            ]
        
        logger.info(f"Retrieved {len(products)} products successfully")
        return products
    
    except Exception as e:
        logger.error(f"Error retrieving products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving products"
        )


@router.get(
    "/category/{category_name}",
    response_model=List[schemas.ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="Get products by category",
    description="Retrieve all products in a specific category"
)
async def get_products_by_category(
    category_name: str = Path(..., min_length=1, description="Category name"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
) -> List[schemas.ProductResponse]:
    """
    Retrieve all products in a specific category with pagination.
    
    **Path Parameters:**
    - `category_name`: The category to filter by
    
    **Query Parameters:**
    - `skip`: Number of items to skip
    - `limit`: Maximum items to return
    
    **Example:**
    `GET /api/v1/products/category/Electronics?skip=0&limit=20`
    """
    logger.info(f"Fetching products for category: {category_name}")
    
    try:
        products = crud.get_products_by_category(db, category_name, skip, limit)
        logger.info(f"Retrieved {len(products)} products in category '{category_name}'")
        return products
    
    except Exception as e:
        logger.error(f"Error retrieving products by category: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving products by category"
        )


@router.get(
    "/low-stock/{threshold}",
    response_model=List[schemas.ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="Get low stock products",
    description="Retrieve products with stock below a specified threshold"
)
async def get_low_stock_products(
    threshold: int = Path(..., ge=0, description="Stock threshold"),
    db: Session = Depends(get_db)
) -> List[schemas.ProductResponse]:
    """
    Retrieve products with stock quantity below the specified threshold.
    
    **Path Parameters:**
    - `threshold`: The minimum stock level (products below this are returned)
    
    **Response:**
    Returns a list of products with quantity < threshold, sorted by ID.
    
    **Example:**
    `GET /api/v1/products/low-stock/10` - Returns products with stock < 10
    """
    logger.info(f"Fetching low stock items with threshold: {threshold}")
    
    try:
        products = crud.get_low_stock_items(db, threshold)
        logger.info(f"Found {len(products)} low stock items")
        return products
    
    except Exception as e:
        logger.error(f"Error retrieving low stock items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving low stock items"
        )


@router.get(
    "/statistics/inventory",
    response_model=schemas.InventoryStatistics,
    status_code=status.HTTP_200_OK,
    summary="Get inventory statistics",
    description="Retrieve comprehensive inventory analytics and statistics"
)
async def get_inventory_statistics(
    db: Session = Depends(get_db)
) -> schemas.InventoryStatistics:
    """
    Get comprehensive inventory statistics including totals, averages, and alerts.
    
    **Response Fields:**
    - `total_products`: Total number of products in inventory
    - `total_quantity`: Total units across all products
    - `total_value`: Total inventory value (quantity × price)
    - `average_price`: Average product price
    - `categories_count`: Number of unique product categories
    - `low_stock_count`: Number of products with quantity < 10
    
    **Example:**
    `GET /api/v1/products/statistics/inventory`
    
    **Response Example:**
    ```json
    {
        "total_products": 50,
        "total_quantity": 5000,
        "total_value": 125000.50,
        "average_price": 250.10,
        "categories_count": 8,
        "low_stock_count": 3
    }
    ```
    """
    logger.info("Fetching inventory statistics")
    
    try:
        stats = crud.get_statistics(db)
        logger.info("Statistics retrieved successfully")
        return stats
    
    except Exception as e:
        logger.error(f"Error retrieving statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving statistics"
        )

@router.get(
    "/{product_id}",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="Get product by ID",
    description="Retrieve a specific product by its ID"
)
async def get_product_by_id(
    product_id: int = Path(..., gt=0, description="Product ID"),
    db: Session = Depends(get_db)
) -> schemas.ProductResponse:
    """
    Retrieve a specific product by its ID.
    
    **Path Parameters:**
    - `product_id`: The unique product identifier (must be > 0)
    
    **Response:**
    Returns the Product object with all fields including timestamps.
    
    **Possible Errors:**
    - `404 Not Found`: Product with the given ID doesn't exist
    
    **Example:**
    `GET /api/v1/products/1`
    """
    logger.info(f"Fetching product with ID: {product_id}")
    
    try:
        db_product = crud.get_product(db, product_id)
        
        if not db_product:
            logger.warning(f"Product not found with ID: {product_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found"
            )
        
        logger.info(f"Product retrieved successfully: {db_product.name}")
        return db_product
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving product {product_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving product"
        )

# ============================================================================
# POST ENDPOINTS
# ============================================================================

@router.post(
    "",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
    description="Create a new product in the inventory"
)
async def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db)
) -> schemas.ProductResponse:
    """
    Create a new product in the inventory.
    
    **Request Body:**
    - `name`: Product name (required, unique)
    - `category`: Product category (required)
    - `quantity`: Quantity in stock (required, >= 0)
    - `price`: Unit price (required, >= 0)
    
    **Response:**
    Returns the created Product object with ID and timestamps.
    
    **Possible Errors:**
    - `400 Bad Request`: Product name already exists or invalid data
    - `422 Unprocessable Entity`: Invalid request body
    
    **Example Request:**
    ```json
    {
        "name": "Wireless Mouse",
        "category": "Accessories",
        "quantity": 100,
        "price": 29.99
    }
    ```
    
    **Example Response:**
    ```json
    {
        "id": 1,
        "name": "Wireless Mouse",
        "category": "Accessories",
        "quantity": 100,
        "price": 29.99,
        "created_at": "2024-01-15T10:30:00",
        "updated_at": "2024-01-15T10:30:00"
    }
    ```
    """
    logger.info(f"Creating new product: {product.name}")
    
    try:
        # Check if product already exists
        existing_product = crud.get_product_by_name(db, product.name)
        if existing_product:
            logger.warning(f"Product already exists: {product.name}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with name '{product.name}' already exists"
            )
        
        # Create the product
        db_product = crud.create_product(db=db, product=product)
        logger.info(f"Product created successfully with ID: {db_product.id}")
        return db_product
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating product: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating product"
        )


@router.post(
    "/bulk/create",
    response_model=List[schemas.ProductResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create multiple products",
    description="Create multiple products in a single request"
)
async def create_bulk_products(
    products: schemas.BulkProductCreate,
    db: Session = Depends(get_db)
) -> List[schemas.ProductResponse]:
    """
    Create multiple products in a single request.
    
    **Request Body:**
    ```json
    {
        "products": [
            {
                "name": "Product 1",
                "category": "Category A",
                "quantity": 50,
                "price": 99.99
            },
            {
                "name": "Product 2",
                "category": "Category B",
                "quantity": 30,
                "price": 149.99
            }
        ]
    }
    ```
    
    **Response:**
    Returns a list of created Product objects.
    
    **Notes:**
    - All products must have unique names
    - If any product already exists, the entire operation fails
    """
    logger.info(f"Creating {len(products.products)} products in bulk")
    
    try:
        # Check for duplicate names in request
        names = [p.name for p in products.products]
        if len(names) != len(set(names)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate product names in bulk request"
            )
        
        # Check if any product already exists
        for product in products.products:
            existing = crud.get_product_by_name(db, product.name)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Product '{product.name}' already exists"
                )
        
        # Create all products
        created_products = crud.bulk_create_products(db, products.products)
        logger.info(f"Successfully created {len(created_products)} products")
        return created_products
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating bulk products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating bulk products"
        )


@router.post(
    "/bulk/update-quantity",
    response_model=List[schemas.ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="Update multiple product quantities",
    description="Update quantities for multiple products in a single request"
)
async def bulk_update_quantities(
    updates: schemas.BulkQuantityUpdate,
    db: Session = Depends(get_db)
) -> List[schemas.ProductResponse]:
    """
    Update quantities for multiple products in a single request.
    
    **Request Body:**
    ```json
    {
        "updates": [
            {"product_id": 1, "quantity": 50},
            {"product_id": 2, "quantity": 100},
            {"product_id": 5, "quantity": 25}
        ]
    }
    ```
    
    **Response:**
    Returns list of updated Product objects.
    
    **Possible Errors:**
    - `404 Not Found`: One or more product IDs don't exist
    """
    logger.info(f"Bulk updating quantities for {len(updates.updates)} products")
    
    try:
        results = []
        
        for update in updates.updates:
            db_product = crud.get_product(db, update.product_id)
            
            if not db_product:
                logger.warning(f"Product not found with ID: {update.product_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product with ID {update.product_id} not found"
                )
            
            product_update = schemas.ProductUpdate(quantity=update.quantity)
            updated_product = crud.update_product(db, update.product_id, product_update)
            results.append(updated_product)
        
        logger.info(f"Successfully updated {len(results)} product quantities")
        return results
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating quantities: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating quantities"
        )


# ============================================================================
# PUT ENDPOINTS
# ============================================================================

@router.put(
    "/{product_id}",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a product",
    description="Update an existing product's details"
)
async def update_product(
    product_id: int,
    product_update: schemas.ProductUpdate,
    db: Session = Depends(get_db)
) -> schemas.ProductResponse:
    """
    Update an existing product. Only provided fields will be updated.
    
    **Path Parameters:**
    - `product_id`: The ID of the product to update (must be > 0)
    
    **Request Body (all fields optional):**
    ```json
    {
        "name": "Updated Product Name",
        "category": "Updated Category",
        "quantity": 75,
        "price": 199.99
    }
    ```
    
    **Response:**
    Returns the updated Product object.
    
    **Possible Errors:**
    - `404 Not Found`: Product not found
    - `400 Bad Request`: New product name already exists
    
    **Examples:**
    - Update only quantity: `{"quantity": 50}`
    - Update only price: `{"price": 149.99}`
    - Update all fields: `{"name": "...", "category": "...", "quantity": 100, "price": 199.99}`
    """
    logger.info(f"Updating product with ID: {product_id}")
    
    try:
        db_product = crud.get_product(db, product_id)
        
        if not db_product:
            logger.warning(f"Product not found with ID: {product_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found"
            )
        
        # Check if new name already exists (if name is being updated)
        if product_update.name and product_update.name != db_product.name:
            existing_product = crud.get_product_by_name(db, product_update.name)
            if existing_product:
                logger.warning(f"Product name already exists: {product_update.name}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Product with name '{product_update.name}' already exists"
                )
        
        updated_product = crud.update_product(db, product_id, product_update)
        logger.info(f"Product {product_id} updated successfully")
        return updated_product
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product {product_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating product"
        )


@router.put(
    "/{product_id}/quantity",
    response_model=schemas.ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="Update product quantity",
    description="Update the quantity of a specific product"
)
async def update_product_quantity(
    product_id: int,
    quantity_update: schemas.QuantityUpdate,
    db: Session = Depends(get_db)
) -> schemas.ProductResponse:
    """
    Update the quantity of a specific product.
    
    **Path Parameters:**
    - `product_id`: The ID of the product
    
    **Request Body:**
    ```json
    {
        "product_id": 1,
        "quantity": 150
    }
    ```
    
    **Response:**
    Returns the updated Product object.
    
    **Possible Errors:**
    - `404 Not Found`: Product not found
    - `422 Unprocessable Entity`: Invalid quantity value
    """
    logger.info(f"Updating quantity for product {product_id} to {quantity_update.quantity}")
    
    try:
        db_product = crud.get_product(db, product_id)
        
        if not db_product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found"
            )
        
        product_update = schemas.ProductUpdate(quantity=quantity_update.quantity)
        updated_product = crud.update_product(db, product_id, product_update)
        
        logger.info(f"Quantity updated for product {product_id}")
        return updated_product
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product quantity: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating product quantity"
        )


# ============================================================================
# DELETE ENDPOINTS
# ============================================================================

@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a product",
    description="Delete a product from the inventory"
)
async def delete_product(
    product_id: int,
    db: Session = Depends(get_db)
) -> None:
    """
    Delete a product from the inventory.
    
    **Path Parameters:**
    - `product_id`: The ID of the product to delete (must be > 0)
    
    **Response:**
    Returns HTTP 204 No Content on successful deletion.
    
    **Possible Errors:**
    - `404 Not Found`: Product not found
    
    **Notes:**
    - This is a permanent operation
    - All product data will be deleted
    
    **Example:**
    `DELETE /api/v1/products/5`
    """
    logger.info(f"Deleting product with ID: {product_id}")
    
    try:
        db_product = crud.get_product(db, product_id)
        
        if not db_product:
            logger.warning(f"Product not found with ID: {product_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found"
            )
        
        product_name = db_product.name
        crud.delete_product(db, product_id)
        logger.info(f"Product '{product_name}' deleted successfully")
        return None
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product {product_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting product"
        )


@router.delete(
    "/category/{category_name}",
    status_code=status.HTTP_200_OK,
    summary="Delete all products in a category",
    description="Delete all products belonging to a specific category"
)
async def delete_category_products(
    category_name: str,
    db: Session = Depends(get_db)
) -> dict:
    """
    Delete all products in a specific category.
    
    **Path Parameters:**
    - `category_name`: The category name
    
    **Response:**
    Returns a dictionary with the count of deleted products.
    ```json
    {
        "deleted_count": 5,
        "message": "Deleted 5 products from category 'Electronics'"
    }
    ```
    
    **Example:**
    `DELETE /api/v1/products/category/Accessories`
    """
    logger.info(f"Deleting all products in category: {category_name}")
    
    try:
        products = crud.get_products_by_category(db, category_name, skip=0, limit=10000)
        deleted_count = 0
        
        for product in products:
            crud.delete_product(db, product.id)
            deleted_count += 1
        
        logger.info(f"Deleted {deleted_count} products from category '{category_name}'")
        return {
            "deleted_count": deleted_count,
            "message": f"Deleted {deleted_count} products from category '{category_name}'"
        }
    
    except Exception as e:
        logger.error(f"Error deleting category products: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error deleting category products"
        )