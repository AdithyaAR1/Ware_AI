"""
CRUD operations for database models
"""
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Product
from app import schemas


def create_product(db: Session, product: schemas.ProductCreate) -> Product:
    """
    Create a new product in the database
    
    Args:
        db: Database session
        product: Product creation schema
        
    Returns:
        Created Product instance
    """
    db_product = Product(
        name=product.name,
        category=product.category,
        quantity=product.quantity,
        price=product.price
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def get_product(db: Session, product_id: int) -> Product:
    """
    Retrieve a product by ID
    
    Args:
        db: Database session
        product_id: Product ID
        
    Returns:
        Product instance or None if not found
    """
    return db.query(Product).filter(Product.id == product_id).first()


def get_product_by_name(db: Session, name: str) -> Product:
    """
    Retrieve a product by name
    
    Args:
        db: Database session
        name: Product name
        
    Returns:
        Product instance or None if not found
    """
    return db.query(Product).filter(Product.name == name).first()


def get_products(db: Session, skip: int = 0, limit: int = 10) -> list[Product]:
    """
    Retrieve all products with pagination
    
    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        List of Product instances
    """
    return db.query(Product).offset(skip).limit(limit).all()


def get_products_by_category(db: Session, category: str, skip: int = 0, limit: int = 10) -> list[Product]:
    """
    Retrieve products filtered by category
    
    Args:
        db: Database session
        category: Product category
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        List of Product instances
    """
    return db.query(Product).filter(
        Product.category.ilike(f"%{category}%")
    ).offset(skip).limit(limit).all()


def update_product(db: Session, product_id: int, product_update: schemas.ProductUpdate) -> Product:
    """
    Update a product
    
    Args:
        db: Database session
        product_id: Product ID to update
        product_update: Product update schema
        
    Returns:
        Updated Product instance
    """
    db_product = db.query(Product).filter(Product.id == product_id).first()
    
    if db_product:
        update_data = product_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_product, field, value)
        db.commit()
        db.refresh(db_product)
    
    return db_product


def delete_product(db: Session, product_id: int) -> bool:
    """
    Delete a product
    
    Args:
        db: Database session
        product_id: Product ID to delete
        
    Returns:
        True if successful, False otherwise
    """
    db_product = db.query(Product).filter(Product.id == product_id).first()
    
    if db_product:
        db.delete(db_product)
        db.commit()
        return True
    
    return False


def get_low_stock_items(db: Session, threshold: int = 10) -> list[Product]:
    """
    Retrieve products with stock below threshold
    
    Args:
        db: Database session
        threshold: Quantity threshold
        
    Returns:
        List of Product instances with low stock
    """
    return db.query(Product).filter(Product.quantity < threshold).all()


def get_statistics(db: Session) -> schemas.InventoryStatistics:
    """
    Get inventory statistics
    
    Args:
        db: Database session
        
    Returns:
        InventoryStatistics schema with computed values
    """
    total_products = db.query(func.count(Product.id)).scalar() or 0
    total_quantity = db.query(func.sum(Product.quantity)).scalar() or 0
    total_value = db.query(func.sum(Product.quantity * Product.price)).scalar() or 0
    
    average_price = 0.0
    if total_products > 0:
        average_price = db.query(func.avg(Product.price)).scalar() or 0.0
    
    categories_count = db.query(func.count(func.distinct(Product.category))).scalar() or 0
    low_stock_count = db.query(func.count(Product.id)).filter(Product.quantity < 10).scalar() or 0
    
    return schemas.InventoryStatistics(
        total_products=total_products,
        total_quantity=int(total_quantity),
        total_value=float(total_value),
        average_price=float(average_price),
        categories_count=categories_count,
        low_stock_count=low_stock_count
    )


def bulk_create_products(db: Session, products: list[schemas.ProductCreate]) -> list[Product]:
    """
    Create multiple products at once
    
    Args:
        db: Database session
        products: List of product creation schemas
        
    Returns:
        List of created Product instances
    """
    db_products = [
        Product(
            name=product.name,
            category=product.category,
            quantity=product.quantity,
            price=product.price
        )
        for product in products
    ]
    db.add_all(db_products)
    db.commit()
    
    for product in db_products:
        db.refresh(product)
    
    return db_products


def get_all_products(db: Session) -> list[Product]:
    """
    Retrieve all products without pagination
    
    Args:
        db: Database session
        
    Returns:
        List of all Product instances
    """
    return db.query(Product).all()