from decimal import Decimal
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.Models import Category, Product, OrderItem


def list_categories(db: Session):
    """সব ক্যাটাগরি নামের ক্রমানুসারে ফেরত দেয়।"""
    return db.query(Category).order_by(Category.name.asc()).all()


def create_product(db: Session, category_id: int, name: str, price: Decimal, stock_quantity: int) -> Product:
    """নতুন প্রোডাক্ট তৈরি করে।"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise ValueError("Selected category does not exist.")

    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Product name is required.")
    if price <= Decimal("0"):
        raise ValueError("Price must be greater than 0.")
    if stock_quantity < 0:
        raise ValueError("Stock quantity cannot be negative.")

    product = Product(
        category_id=category_id,
        name=clean_name,
        price=price,
        stock_quantity=stock_quantity,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_products(db: Session, search_term: str = ""):
    """প্রোডাক্ট ও তার ক্যাটাগরির নামসহ তালিকা ফেরত দেয় (সার্চ সাপোর্টসহ)।"""
    query = (
        db.query(
            Product.id,
            Product.name,
            Category.name.label("category_name"),
            Product.category_id,
            Product.price,
            Product.stock_quantity,
        )
        .join(Category, Product.category_id == Category.id)
    )

    term = search_term.strip()
    if term:
        pattern = f"%{term}%"
        query = query.filter(
            (Product.name.ilike(pattern)) | (Category.name.ilike(pattern))
        )

    return query.order_by(Product.id.asc()).all()


def get_product_by_id(db: Session, product_id: int):
    """আইডি অনুযায়ী একটি প্রোডাক্ট ফেরত দেয়।"""
    return db.query(Product).filter(Product.id == product_id).first()


def update_product(
    db: Session,
    product_id: int,
    category_id: int,
    name: str,
    price: Decimal,
    stock_quantity: int,
) -> Product:
    """বিদ্যমান প্রোডাক্টের তথ্য আপডেট করে।"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise ValueError("Product not found.")

    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise ValueError("Selected category does not exist.")

    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Product name is required.")
    if price <= Decimal("0"):
        raise ValueError("Price must be greater than 0.")
    if stock_quantity < 0:
        raise ValueError("Stock quantity cannot be negative.")

    product.category_id = category_id
    product.name = clean_name
    product.price = price
    product.stock_quantity = stock_quantity

    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: int):
    """প্রোডাক্ট ডিলিট করে (কোনো অর্ডারে ব্যবহৃত হয়ে থাকলে বাধা দেয়)।"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise ValueError("Product not found.")

    used_count = db.query(func.count(OrderItem.id)).filter(OrderItem.product_id == product_id).scalar() or 0
    if used_count > 0:
        raise ValueError("Cannot delete this product because it is already part of existing orders.")

    db.delete(product)
    db.commit()