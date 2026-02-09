"""
Database models for storing orders, products, and customers
Example using SQLAlchemy (optional)
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///orders.db')

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Order(Base):
    __tablename__ = 'orders'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    username = Column(String)
    customer_name = Column(String)
    customer_email = Column(String)
    customer_phone = Column(String)
    items = Column(JSON)  # List of items in order
    total_amount = Column(Float)
    delivery_method = Column(String)
    payment_method = Column(String)
    pickup_time = Column(String, nullable=True)
    comment = Column(String, nullable=True)
    status = Column(String, default='pending')  # pending, confirmed, completed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Product(Base):
    __tablename__ = 'products'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String, nullable=True)
    price = Column(Float)
    category = Column(String, index=True)
    image_url = Column(String, nullable=True)
    specs = Column(JSON, nullable=True)
    is_available = Column(Integer, default=1)  # 1 = available, 0 = not available
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Helper functions
def save_order(order_data: dict) -> Order:
    """Save order to database"""
    db = SessionLocal()
    try:
        order = Order(
            user_id=order_data.get('user_id'),
            username=order_data.get('username'),
            customer_name=order_data['customer']['name'],
            customer_email=order_data['customer']['email'],
            customer_phone=order_data['customer']['phone'],
            items=order_data['items'],
            total_amount=order_data['total'],
            delivery_method=order_data['delivery'],
            payment_method=order_data['payment'],
            pickup_time=order_data.get('pickupTime'),
            comment=order_data['customer'].get('comment'),
            status='pending'
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    finally:
        db.close()

def get_all_products() -> list:
    """Get all available products from database"""
    db = SessionLocal()
    try:
        products = db.query(Product).filter(Product.is_available == 1).all()
        return products
    finally:
        db.close()

def update_order_status(order_id: int, status: str) -> bool:
    """Update order status"""
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        if order:
            order.status = status
            db.commit()
            return True
        return False
    finally:
        db.close()
