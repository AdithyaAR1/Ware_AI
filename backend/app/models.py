"""
SQLAlchemy models for the Inventory Management System
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Index
from datetime import datetime
from app.database import Base


class Product(Base):
    """
    Product model representing items in the inventory
    
    Attributes:
        id: Unique identifier for the product
        name: Product name (unique)
        category: Product category
        quantity: Number of units in stock
        price: Unit price of the product
        created_at: Timestamp when the product was created
        updated_at: Timestamp of the last update
    """
    
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    quantity = Column(Integer, default=0, nullable=False)
    price = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Composite index for frequently queried combinations
    __table_args__ = (
        Index('idx_category_quantity', 'category', 'quantity'),
    )
    
    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', quantity={self.quantity}, price={self.price})>"
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "quantity": self.quantity,
            "price": self.price,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }