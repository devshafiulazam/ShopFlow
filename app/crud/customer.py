from sqlalchemy import func
from sqlalchemy.orm import Session
from app.Models import Customer, Order


def create_customer(
    db: Session,
    name: str,
    phone: str,
    email: str = "",
    address: str = "",
) -> Customer:
    """নতুন কাস্টমার তৈরি করে।"""
    clean_name = name.strip()
    clean_phone = phone.strip()
    clean_email = email.strip() or None
    clean_address = address.strip() or None

    if not clean_name:
        raise ValueError("Customer name is required.")
    if not clean_phone:
        raise ValueError("Phone number is required.")

    existing_phone = db.query(Customer).filter(Customer.phone == clean_phone).first()
    if existing_phone:
        raise ValueError("A customer with this phone number already exists.")

    customer = Customer(
        name=clean_name,
        phone=clean_phone,
        email=clean_email,
        address=clean_address,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def get_customers(db: Session, search_term: str = ""):
    """কাস্টমার তালিকা ফেরত দেয় (নাম, ফোন, ইমেইল বা ঠিকানা দিয়ে সার্চ করা যায়)।"""
    query = db.query(Customer)

    term = search_term.strip()
    if term:
        pattern = f"%{term}%"
        query = query.filter(
            (Customer.name.ilike(pattern))
            | (Customer.phone.ilike(pattern))
            | (Customer.email.ilike(pattern))
            | (Customer.address.ilike(pattern))
        )

    return query.order_by(Customer.id.asc()).all()


def get_customer_by_id(db: Session, customer_id: int):
    """আইডি অনুযায়ী কাস্টমার ফেরত দেয়।"""
    return db.query(Customer).filter(Customer.id == customer_id).first()


def update_customer(
    db: Session,
    customer_id: int,
    name: str,
    phone: str,
    email: str = "",
    address: str = "",
) -> Customer:
    """কাস্টমারের তথ্য আপডেট করে।"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError("Customer not found.")

    clean_name = name.strip()
    clean_phone = phone.strip()
    clean_email = email.strip() or None
    clean_address = address.strip() or None

    if not clean_name:
        raise ValueError("Customer name is required.")
    if not clean_phone:
        raise ValueError("Phone number is required.")

    duplicate_phone = (
        db.query(Customer)
        .filter(Customer.phone == clean_phone, Customer.id != customer_id)
        .first()
    )
    if duplicate_phone:
        raise ValueError("Another customer already uses this phone number.")

    customer.name = clean_name
    customer.phone = clean_phone
    customer.email = clean_email
    customer.address = clean_address

    db.commit()
    db.refresh(customer)
    return customer


def delete_customer(db: Session, customer_id: int):
    """কাস্টমার ডিলিট করে (কোনো অর্ডার থাকলে ডিলিট করতে দেয় না)।"""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError("Customer not found.")

    order_count = db.query(func.count(Order.id)).filter(Order.customer_id == customer_id).scalar() or 0
    if order_count > 0:
        raise ValueError("Cannot delete this customer because they have existing orders.")

    db.delete(customer)
    db.commit()