from datetime import datetime, timedelta
from decimal import Decimal
from app.database import SessionLocal
from app.Models import (
    Category,
    Product,
    Customer,
    Employee,
    Order,
    OrderItem,
    Payment,
)


def run_seed():
    db = SessionLocal()
    try:
        # আগে থেকেই ডাটা থাকলে ডুপ্লিকেট এড়াতে চেক করা হচ্ছে
        if db.query(Category).count() > 0:
            print("Seed data already exists in the database. Skipping duplicate insert.")
            return

        # 1. Categories (5)
        categories_data = [
            Category(name="Laptops", description="Work, study, and ultrabook laptops"),
            Category(name="Monitors", description="IPS, full HD, and office display monitors"),
            Category(name="Accessories", description="Keyboards, mice, and everyday desk gear"),
            Category(name="Audio", description="Headphones and wireless headsets"),
            Category(name="Smartphones", description="Android and mid-range smartphones"),
        ]
        db.add_all(categories_data)
        db.flush()

        cat_map = {c.name: c.id for c in categories_data}

        # 2. Products (10) - Price in BDT
        products_data = [
            Product(
                category_id=cat_map["Laptops"],
                name="Lenovo IdeaPad Slim 3 i5",
                price=Decimal("74500.00"),
                stock_quantity=12,
            ),
            Product(
                category_id=cat_map["Laptops"],
                name="HP Pavilion 15 Ryzen 5",
                price=Decimal("82000.00"),
                stock_quantity=4,
            ),
            Product(
                category_id=cat_map["Monitors"],
                name="Dell 24-inch IPS Monitor",
                price=Decimal("23500.00"),
                stock_quantity=15,
            ),
            Product(
                category_id=cat_map["Monitors"],
                name="Samsung 27-inch FHD Monitor",
                price=Decimal("29800.00"),
                stock_quantity=3,
            ),
            Product(
                category_id=cat_map["Accessories"],
                name="Keychron K2 Mechanical Keyboard",
                price=Decimal("9800.00"),
                stock_quantity=20,
            ),
            Product(
                category_id=cat_map["Accessories"],
                name="Logitech M331 Wireless Mouse",
                price=Decimal("2150.00"),
                stock_quantity=35,
            ),
            Product(
                category_id=cat_map["Accessories"],
                name="Ugreen USB-C Multiport Hub",
                price=Decimal("3400.00"),
                stock_quantity=5,
            ),
            Product(
                category_id=cat_map["Audio"],
                name="Sony WH-CH720N Headphone",
                price=Decimal("12500.00"),
                stock_quantity=14,
            ),
            Product(
                category_id=cat_map["Smartphones"],
                name="Samsung Galaxy A35 5G",
                price=Decimal("42999.00"),
                stock_quantity=9,
            ),
            Product(
                category_id=cat_map["Smartphones"],
                name="Xiaomi Redmi Note 13",
                price=Decimal("25999.00"),
                stock_quantity=2,
            ),
        ]
        db.add_all(products_data)
        db.flush()

        # 3. Customers (8)
        customers_data = [
            Customer(
                name="Tanvir Ahmed",
                phone="01711223344",
                email="tanvir.ahmed@example.com",
                address="Dhanmondi, Dhaka",
            ),
            Customer(
                name="Nusrat Jahan",
                phone="01819887766",
                email="nusrat.jahan@example.com",
                address="Agrabad, Chattogram",
            ),
            Customer(
                name="Mahmudul Hasan",
                phone="01915443322",
                email="mahmud.hasan@example.com",
                address="Zindabazar, Sylhet",
            ),
            Customer(
                name="Farhana Yasmin",
                phone="01612998877",
                email="farhana.yasmin@example.com",
                address="Boalia, Rajshahi",
            ),
            Customer(
                name="Tariqul Islam",
                phone="01517665544",
                email="tariqul.islam@example.com",
                address="Kandirpar, Cumilla",
            ),
            Customer(
                name="Sadia Afrin",
                phone="01755331199",
                email="sadia.afrin@example.com",
                address="Uttara, Dhaka",
            ),
            Customer(
                name="Rashedul Karim",
                phone="01844226688",
                email="rashed.karim@example.com",
                address="Mirpur, Dhaka",
            ),
            Customer(
                name="Mehedi Hasan",
                phone="01988112233",
                email="mehedi.hasan@example.com",
                address="Sonadanga, Khulna",
            ),
        ]
        db.add_all(customers_data)
        db.flush()

        # 4. Employees (5) - With Self Join (manager_id)
        manager_sales = Employee(
            name="Kamrul Islam",
            role="Sales Manager",
            salary=Decimal("65000.00"),
            manager_id=None,
        )
        manager_ops = Employee(
            name="Sharmin Akter",
            role="Operations Lead",
            salary=Decimal("58000.00"),
            manager_id=None,
        )
        db.add_all([manager_sales, manager_ops])
        db.flush()

        emp_1 = Employee(
            name="Arifur Rahman",
            role="Sales Executive",
            salary=Decimal("32000.00"),
            manager_id=manager_sales.id,
        )
        emp_2 = Employee(
            name="Mim Akter",
            role="Sales Executive",
            salary=Decimal("31000.00"),
            manager_id=manager_sales.id,
        )
        emp_3 = Employee(
            name="Sabbir Hossain",
            role="Support & Order Coordinator",
            salary=Decimal("28000.00"),
            manager_id=manager_ops.id,
        )
        employees_data = [manager_sales, manager_ops, emp_1, emp_2, emp_3]
        db.add_all(employees_data)
        db.flush()

        # 5. Orders (10) + OrderItems + Payments
        # প্রতিটি আইটেম: (customer_idx, employee_idx, days_ago, items_list, method, status)
        # items_list: [(product_idx, qty), ...]
        orders_spec = [
            (0, 2, 14, [(0, 1), (5, 1)], "bKash", "PAID"),
            (1, 3, 12, [(8, 1)], "Card", "PAID"),
            (2, 2, 10, [(2, 1), (4, 1)], "Nagad", "PAID"),
            (3, 3, 9, [(7, 1)], "Cash", "PAID"),
            (4, 4, 7, [(9, 1), (5, 2)], "bKash", "PAID"),
            (5, 2, 6, [(1, 1)], "Card", "PARTIAL"),
            (6, 3, 4, [(4, 2), (6, 1)], "Nagad", "PAID"),
            (7, 4, 3, [(3, 1)], "Cash", "PENDING"),
            (0, 2, 2, [(7, 1), (5, 1)], "bKash", "PAID"),
            (2, 3, 1, [(8, 1), (6, 1)], "Card", "PAID"),
        ]

        for cust_idx, emp_idx, days_ago, items_spec, pay_method, pay_status in orders_spec:
            customer = customers_data[cust_idx]
            employee = employees_data[emp_idx]
            order_dt = datetime.utcnow() - timedelta(days=days_ago)

            order = Order(
                customer_id=customer.id,
                employee_id=employee.id,
                order_date=order_dt,
                total_amount=Decimal("0.00"),
                status="CONFIRMED",
            )
            db.add(order)
            db.flush()

            order_total = Decimal("0.00")
            for prod_idx, qty in items_spec:
                product = products_data[prod_idx]
                unit_price = product.price
                subtotal = unit_price * qty
                order_total += subtotal

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
                db.add(order_item)

            order.total_amount = order_total

            paid_amount = (
                order_total
                if pay_status == "PAID"
                else (order_total * Decimal("0.50")).quantize(Decimal("0.01"))
                if pay_status == "PARTIAL"
                else Decimal("0.00")
            )

            payment = Payment(
                order_id=order.id,
                amount=paid_amount,
                payment_method=pay_method,
                payment_status=pay_status,
                payment_date=order_dt,
            )
            db.add(payment)

        db.commit()
        print("Seed data inserted successfully: 5 categories, 10 products, 8 customers, 5 employees, 10 orders.")
    except Exception as exc:
        db.rollback()
        print(f"Error while seeding data. Rolled back changes: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()