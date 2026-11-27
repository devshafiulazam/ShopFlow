# ShopFlow - E-Commerce Management System

A desktop e-commerce management application built with **Python**, **PostgreSQL**, **SQLAlchemy**, **Alembic**, and **Tkinter**.

## Project Structure

```text
ShopFlow/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── Models/
│   │   ├── category.py
│   │   ├── product.py
│   │   ├── customer.py
│   │   ├── employee.py
│   │   ├── order.py
│   │   ├── order_item.py
│   │   └── payment.py
│   ├── crud/
│   │   ├── product.py
│   │   ├── customer.py
│   │   └── order.py
│   └── ui/
│       ├── main_window.py
│       ├── product.py
│       ├── customer.py
│       ├── order.py
│       └── report.py
├── alembic/
├── .env
├── .env.example
├── requirements.txt
├── seed.py
├── main.py
└── README.md