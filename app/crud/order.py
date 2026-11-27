from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from app.Models import Customer, Employee, Product, Order, OrderItem, Payment


def list_customers_for_order(db: Session):
    """অর্ডার ফর্মের জন্য কাস্টমার তালিকা ফেরত দেয়।"""
    return db.query(Customer).order_by(Customer.name.asc()).all()


def list_employees_for_order(db: Session):
    """অর্ডার হ্যান্ডেল করার জন্য এমপ্লয়ি তালিকা ফেরত দেয়।"""
    return db.query(Employee).order_by(Employee.name.asc()).all()


def list_products_for_order(db: Session):
    """অর্ডার ফর্মের জন্য প্রোডাক্ট তালিকা ফেরত দেয়।"""
    return db.query(Product).order_by(Product.name.asc()).all()


def get_orders_summary(db: Session):
    """সব অর্ডারের সারসংক্ষেপ (কাস্টমার, এমপ্লয়ি, মোট টাকা ও পেমেন্ট স্ট্যাটাসসহ) ফেরত দেয়।"""
    rows = (
        db.query(
            Order.id,
            Order.order_date,
            Customer.name.label("customer_name"),
            Employee.name.label("employee_name"),
            Order.total_amount,
            Order.status,
            Payment.payment_method,
            Payment.payment_status,
            Payment.amount.label("paid_amount"),
        )
        .join(Customer, Order.customer_id == Customer.id)
        .outerjoin(Employee, Order.employee_id == Employee.id)
        .outerjoin(Payment, Payment.order_id == Order.id)
        .order_by(Order.id.desc())
        .all()
    )
    return rows


def get_order_items_by_order(db: Session, order_id: int):
    """নির্দিষ্ট একটি অর্ডারের সব আইটেম ফেরত দেয়।"""
    return (
        db.query(
            OrderItem.id,
            Product.name.label("product_name"),
            OrderItem.quantity,
            OrderItem.unit_price,
            OrderItem.subtotal,
        )
        .join(Product, OrderItem.product_id == Product.id)
        .filter(OrderItem.order_id == order_id)
        .order_by(OrderItem.id.asc())
        .all()
    )


def create_order_with_transaction(
    db: Session,
    customer_id: int,
    employee_id: Optional[int],
    cart_items: list[dict],
    payment_method: str = "Cash",
    payment_status: str = "PENDING",
    paid_amount: Optional[Decimal] = None,
) -> Order:
    """
    একটি সম্পূর্ণ ট্রানজেকশনের মাধ্যমে অর্ডার তৈরি করে:
    Create Order -> Create Order Items -> Update Product Stock -> Save Payment -> Commit
    মাঝপথে কোনো সমস্যা বা স্টক ঘাটতি হলে পুরো ট্রানজেকশন Rollback হবে।
    """
    if not cart_items:
        raise ValueError("Please add at least one product to the order.")

    valid_methods = {"Cash", "bKash", "Nagad", "Card"}
    if payment_method not in valid_methods:
        raise ValueError("Invalid payment method.")

    valid_statuses = {"PAID", "PARTIAL", "PENDING"}
    if payment_status not in valid_statuses:
        raise ValueError("Invalid payment status.")

    try:
        # কাস্টমার ও এমপ্লয়ি যাচাই
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise ValueError("Selected customer does not exist.")

        if employee_id is not None:
            employee = db.query(Employee).filter(Employee.id == employee_id).first()
            if not employee:
                raise ValueError("Selected employee does not exist.")

        # ১. Create Order (প্রাথমিকভাবে মোট টাকা ০ ধরে)
        new_order = Order(
            customer_id=customer_id,
            employee_id=employee_id,
            order_date=datetime.utcnow(),
            total_amount=Decimal("0.00"),
            status="CONFIRMED",
        )
        db.add(new_order)
        db.flush()  # new_order.id জেনারেট করার জন্য flush (এখনও commit নয়)

        total_amount = Decimal("0.00")

        # ২. Create Order Items + ৩. Update Product Stock
        for item in cart_items:
            product_id = int(item["product_id"])
            quantity = int(item["quantity"])

            if quantity <= 0:
                raise ValueError("Quantity must be at least 1.")

            # স্টক আপডেটের সময় Row Lock নেওয়া হচ্ছে যাতে একইসাথে দুইজন ভুল স্টক না কমায়
            product = (
                db.query(Product)
                .filter(Product.id == product_id)
                .with_for_update()
                .first()
            )
            if not product:
                raise ValueError(f"Product ID {product_id} not found.")

            if product.stock_quantity < quantity:
                raise ValueError(
                    f"Insufficient stock for '{product.name}'. "
                    f"Available: {product.stock_quantity}, Requested: {quantity}"
                )

            unit_price = product.price
            subtotal = unit_price * quantity
            total_amount += subtotal

            order_item = OrderItem(
                order_id=new_order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=subtotal,
            )
            db.add(order_item)

            # প্রোডাক্টের স্টক কমানো হলো
            product.stock_quantity -= quantity

        new_order.total_amount = total_amount

        # ৪. Save Payment
        if paid_amount is None:
            if payment_status == "PAID":
                final_paid = total_amount
            elif payment_status == "PENDING":
                final_paid = Decimal("0.00")
            else:
                raise ValueError("Please enter paid amount for PARTIAL payment.")
        else:
            if paid_amount < Decimal("0"):
                raise ValueError("Paid amount cannot be negative.")
            final_paid = paid_amount

        payment = Payment(
            order_id=new_order.id,
            amount=final_paid,
            payment_method=payment_method,
            payment_status=payment_status,
            payment_date=datetime.utcnow(),
        )
        db.add(payment)

        # ৫. সব ধাপ সফল হলে Commit
        db.commit()
        db.refresh(new_order)
        return new_order

    except Exception:
        # কোনো ত্রুটি হলে সব পরিবর্তন বাতিল (Rollback)
        db.rollback()
        raise


def save_payment_for_order(
    db: Session,
    order_id: int,
    amount: Decimal,
    payment_method: str,
    payment_status: str,
) -> Payment:
    """নির্দিষ্ট অর্ডারের পেমেন্ট তৈরি বা আপডেট করে।"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise ValueError("Selected order does not exist.")

    if amount < Decimal("0"):
        raise ValueError("Payment amount cannot be negative.")

    valid_methods = {"Cash", "bKash", "Nagad", "Card"}
    if payment_method not in valid_methods:
        raise ValueError("Invalid payment method.")

    valid_statuses = {"PAID", "PARTIAL", "PENDING"}
    if payment_status not in valid_statuses:
        raise ValueError("Invalid payment status.")

    payment = db.query(Payment).filter(Payment.order_id == order_id).first()
    if payment:
        payment.amount = amount
        payment.payment_method = payment_method
        payment.payment_status = payment_status
        payment.payment_date = datetime.utcnow()
    else:
        payment = Payment(
            order_id=order_id,
            amount=amount,
            payment_method=payment_method,
            payment_status=payment_status,
            payment_date=datetime.utcnow(),
        )
        db.add(payment)

    db.commit()
    db.refresh(payment)
    return payment