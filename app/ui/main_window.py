from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import ttk, messagebox
from sqlalchemy import func
from sqlalchemy.orm import aliased

from app.database import SessionLocal
from app.Models import Product, Customer, Employee, Order, Payment
from app.crud.order import get_orders_summary
from app.ui.product import ProductFrame
from app.ui.customer import CustomerFrame
from app.ui.order import OrderFrame, PaymentFrame
from app.ui.report import ReportFrame


class DashboardFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.stat_vars = {
            "products": tk.StringVar(value="0"),
            "customers": tk.StringVar(value="0"),
            "orders": tk.StringVar(value="0"),
            "sales": tk.StringVar(value="0.00 BDT"),
        }
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="ShopFlow Executive Dashboard", font=("Segoe UI", 17, "bold")).pack(
            anchor="w", pady=(0, 12)
        )

        cards_frame = ttk.Frame(self)
        cards_frame.pack(fill="x", pady=(0, 15))

        specs = [
            ("Total Products", "products"),
            ("Total Customers", "customers"),
            ("Total Orders", "orders"),
            ("Total Sales (Paid/Confirmed)", "sales"),
        ]
        for idx, (title, key) in enumerate(specs):
            card = ttk.LabelFrame(cards_frame, text=title, padding=14)
            card.grid(row=0, column=idx, sticky="nsew", padx=6)
            cards_frame.columnconfigure(idx, weight=1)
            ttk.Label(
                card,
                textvariable=self.stat_vars[key],
                font=("Segoe UI", 15, "bold"),
                foreground="#0d47a1",
            ).pack(anchor="w")

        recent_frame = ttk.LabelFrame(self, text="Recent Orders Overview", padding=10)
        recent_frame.pack(fill="both", expand=True)

        cols = ("id", "date", "customer", "total", "payment")
        self.tree = ttk.Treeview(recent_frame, columns=cols, show="headings", height=12)
        self.tree.heading("id", text="Order #")
        self.tree.heading("date", text="Order Date")
        self.tree.heading("customer", text="Customer")
        self.tree.heading("total", text="Total (BDT)")
        self.tree.heading("payment", text="Payment Status")

        self.tree.column("id", width=80, anchor="center")
        self.tree.column("date", width=150, anchor="center")
        self.tree.column("customer", width=220, anchor="w")
        self.tree.column("total", width=140, anchor="e")
        self.tree.column("payment", width=130, anchor="center")
        self.tree.pack(fill="both", expand=True)

    def refresh_data(self):
        db = SessionLocal()
        try:
            total_products = db.query(func.count(Product.id)).scalar() or 0
            total_customers = db.query(func.count(Customer.id)).scalar() or 0
            total_orders = db.query(func.count(Order.id)).scalar() or 0
            total_sales = db.query(func.coalesce(func.sum(Order.total_amount), 0)).scalar() or Decimal("0.00")

            self.stat_vars["products"].set(str(total_products))
            self.stat_vars["customers"].set(str(total_customers))
            self.stat_vars["orders"].set(str(total_orders))
            self.stat_vars["sales"].set(f"{total_sales:,.2f} BDT")

            for item in self.tree.get_children():
                self.tree.delete(item)

            for r in get_orders_summary(db)[:10]:
                date_str = r.order_date.strftime("%Y-%m-%d %H:%M") if r.order_date else ""
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        r.id,
                        date_str,
                        r.customer_name,
                        f"{r.total_amount:,.2f}",
                        r.payment_status or "PENDING",
                    ),
                )
        finally:
            db.close()


class EmployeeFrame(ttk.Frame):
    """Employees মেনু পেজ (Employee + Manager Self Join সহ)।"""

    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.managers_map = {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="Employee Management (with Manager Self Join)", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        form_frame = ttk.LabelFrame(self, text="Add New Employee", padding=12)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.name_var, width=28).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Role:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.role_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.role_var, width=26).grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(form_frame, text="Salary (BDT):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.salary_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.salary_var, width=28).grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Reporting Manager:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.manager_var = tk.StringVar(value="None (Top Manager)")
        self.manager_combo = ttk.Combobox(
            form_frame, textvariable=self.manager_var, state="readonly", width=24
        )
        self.manager_combo.grid(row=1, column=3, padx=5, pady=5)

        ttk.Button(form_frame, text="Add Employee", command=self.add_employee).grid(
            row=2, column=0, columnspan=4, sticky="w", padx=5, pady=(8, 2)
        )

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "name", "role", "salary", "manager")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=14)
        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="Employee Name")
        self.tree.heading("role", text="Role")
        self.tree.heading("salary", text="Salary (BDT)")
        self.tree.heading("manager", text="Reports To (Self Join)")

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("name", width=190, anchor="w")
        self.tree.column("role", width=180, anchor="w")
        self.tree.column("salary", width=130, anchor="e")
        self.tree.column("manager", width=200, anchor="w")
        self.tree.pack(fill="both", expand=True)

    def refresh_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        db = SessionLocal()
        try:
            Manager = aliased(Employee)
            rows = (
                db.query(
                    Employee.id,
                    Employee.name,
                    Employee.role,
                    Employee.salary,
                    Manager.name.label("manager_name"),
                )
                .outerjoin(Manager, Employee.manager_id == Manager.id)
                .order_by(Employee.id.asc())
                .all()
            )

            self.managers_map = {"None (Top Manager)": None}
            for r in rows:
                self.managers_map[f"{r.name} ({r.role})"] = r.id
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        r.id,
                        r.name,
                        r.role,
                        f"{r.salary:,.2f}",
                        r.manager_name or "— (Department Head)",
                    ),
                )

            self.manager_combo["values"] = list(self.managers_map.keys())
            self.manager_var.set("None (Top Manager)")
        finally:
            db.close()

    def add_employee(self):
        name = self.name_var.get().strip()
        role = self.role_var.get().strip()
        if not name or not role:
            messagebox.showerror("Validation Error", "Employee name and role are required.")
            return

        try:
            salary = Decimal(self.salary_var.get().strip())
            if salary <= 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            messagebox.showerror("Validation Error", "Please enter a valid positive salary.")
            return

        manager_id = self.managers_map.get(self.manager_var.get())

        db = SessionLocal()
        try:
            emp = Employee(name=name, role=role, salary=salary, manager_id=manager_id)
            db.add(emp)
            db.commit()
            messagebox.showinfo("Success", "Employee added successfully.")
            self.name_var.set("")
            self.role_var.set("")
            self.salary_var.set("")
            self.refresh_data()
        except Exception as exc:
            db.rollback()
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()


class ShopFlowApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ShopFlow - E-Commerce Management System")
        self.geometry("1120x700")
        self.minsize(980, 620)

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.pages = {}
        self._build_layout()
        self.show_page("Dashboard")

    def _build_layout(self):
        # Left Sidebar Menu
        sidebar = tk.Frame(self, bg="#1e293b", width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="ShopFlow",
            bg="#1e293b",
            fg="#38bdf8",
            font=("Segoe UI", 18, "bold"),
        ).pack(pady=(20, 2))

        tk.Label(
            sidebar,
            text="E-Commerce Manager",
            bg="#1e293b",
            fg="#cbd5e1",
            font=("Segoe UI", 9),
        ).pack(pady=(0, 20))

        menu_items = [
            "Dashboard",
            "Products",
            "Customers",
            "Employees",
            "Orders",
            "Payments",
            "Reports",
        ]

        for name in menu_items:
            btn = tk.Button(
                sidebar,
                text=f"  {name}",
                anchor="w",
                bg="#1e293b",
                fg="#f8fafc",
                activebackground="#334155",
                activeforeground="#ffffff",
                bd=0,
                padx=16,
                pady=10,
                font=("Segoe UI", 11),
                cursor="hand2",
                command=lambda n=name: self.show_page(n),
            )
            btn.pack(fill="x", pady=1)

        # Main Content Container
        self.content_area = ttk.Frame(self)
        self.content_area.pack(side="right", fill="both", expand=True)

        self.pages["Dashboard"] = DashboardFrame(self.content_area)
        self.pages["Products"] = ProductFrame(self.content_area)
        self.pages["Customers"] = CustomerFrame(self.content_area)
        self.pages["Employees"] = EmployeeFrame(self.content_area)
        self.pages["Orders"] = OrderFrame(self.content_area)
        self.pages["Payments"] = PaymentFrame(self.content_area)
        self.pages["Reports"] = ReportFrame(self.content_area)

    def show_page(self, page_name: str):
        for page in self.pages.values():
            page.pack_forget()

        target = self.pages[page_name]
        if hasattr(target, "refresh_data"):
            target.refresh_data()
        target.pack(fill="both", expand=True)