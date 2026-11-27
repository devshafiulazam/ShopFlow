from decimal import Decimal
import tkinter as tk
from tkinter import ttk, messagebox
from sqlalchemy import func, text
from sqlalchemy.orm import aliased

from app.database import SessionLocal
from app.Models import Category, Product, Customer, Employee, Order, OrderItem


class ReportFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self.summary_vars = {
            "total_products": tk.StringVar(value="0"),
            "total_customers": tk.StringVar(value="0"),
            "total_orders": tk.StringVar(value="0"),
            "total_sales": tk.StringVar(value="0.00 BDT"),
        }
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Reports & Practical SQL JOINs", font=("Segoe UI", 16, "bold")).pack(
            side="left"
        )
        ttk.Button(header, text="Refresh All", command=self.refresh_data).pack(side="right")

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.reports_tab = ttk.Frame(notebook, padding=10)
        self.joins_tab = ttk.Frame(notebook, padding=10)

        notebook.add(self.reports_tab, text="Business Reports")
        notebook.add(self.joins_tab, text="JOIN Practice (INNER / LEFT / FULL / CROSS / SELF)")

        self._build_reports_tab()
        self._build_joins_tab()

    # ==========================================================
    # TAB 1: BUSINESS REPORTS (Aggregate Functions + GROUP BY)
    # ==========================================================
    def _build_reports_tab(self):
        kpi_frame = ttk.Frame(self.reports_tab)
        kpi_frame.pack(fill="x", pady=(0, 10))

        kpis = [
            ("Total Products", "total_products"),
            ("Total Customers", "total_customers"),
            ("Total Orders", "total_orders"),
            ("Total Sales (BDT)", "total_sales"),
        ]
        for idx, (label_text, key) in enumerate(kpis):
            box = ttk.LabelFrame(kpi_frame, text=label_text, padding=10)
            box.grid(row=0, column=idx, sticky="nsew", padx=4)
            kpi_frame.columnconfigure(idx, weight=1)
            ttk.Label(
                box,
                textvariable=self.summary_vars[key],
                font=("Segoe UI", 13, "bold"),
                foreground="#0d47a1",
            ).pack(anchor="w")

        # Sub-report selector
        ctrl_frame = ttk.Frame(self.reports_tab)
        ctrl_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(ctrl_frame, text="Select Report:").pack(side="left", padx=(0, 6))
        self.report_choice_var = tk.StringVar(value="Customer Order History")
        report_choices = [
            "Customer Order History",
            "Top Selling Products",
            "Low Stock Products (<= 5)",
        ]
        report_combo = ttk.Combobox(
            ctrl_frame,
            textvariable=self.report_choice_var,
            values=report_choices,
            state="readonly",
            width=32,
        )
        report_combo.pack(side="left", padx=4)
        report_combo.bind("<<ComboboxSelected>>", lambda _e: self.load_selected_report())
        ttk.Button(ctrl_frame, text="Run Report", command=self.load_selected_report).pack(side="left", padx=4)

        table_wrap = ttk.Frame(self.reports_tab)
        table_wrap.pack(fill="both", expand=True)

        self.report_tree = ttk.Treeview(table_wrap, show="headings", height=14)
        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=scrollbar.set)
        self.report_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _configure_report_columns(self, cols_spec):
        """cols_spec: [(col_id, heading, width, anchor), ...]"""
        self.report_tree.delete(*self.report_tree.get_children())
        col_ids = [c[0] for c in cols_spec]
        self.report_tree["columns"] = col_ids
        for col_id, heading, width, anchor in cols_spec:
            self.report_tree.heading(col_id, text=heading)
            self.report_tree.column(col_id, width=width, anchor=anchor)

    def load_kpis(self, db):
        total_products = db.query(func.count(Product.id)).scalar() or 0
        total_customers = db.query(func.count(Customer.id)).scalar() or 0
        total_orders = db.query(func.count(Order.id)).scalar() or 0
        total_sales = db.query(func.coalesce(func.sum(Order.total_amount), 0)).scalar() or Decimal("0.00")

        self.summary_vars["total_products"].set(str(total_products))
        self.summary_vars["total_customers"].set(str(total_customers))
        self.summary_vars["total_orders"].set(str(total_orders))
        self.summary_vars["total_sales"].set(f"{total_sales:,.2f} BDT")

    def load_selected_report(self):
        choice = self.report_choice_var.get()
        db = SessionLocal()
        try:
            if choice == "Customer Order History":
                self._configure_report_columns(
                    [
                        ("customer_id", "Cust ID", 70, "center"),
                        ("customer_name", "Customer Name", 200, "w"),
                        ("phone", "Phone", 130, "w"),
                        ("order_count", "Orders", 90, "center"),
                        ("total_spent", "Total Spent (BDT)", 160, "e"),
                    ]
                )
                rows = (
                    db.query(
                        Customer.id,
                        Customer.name,
                        Customer.phone,
                        func.count(Order.id).label("order_count"),
                        func.coalesce(func.sum(Order.total_amount), 0).label("total_spent"),
                    )
                    .outerjoin(Order, Customer.id == Order.customer_id)
                    .group_by(Customer.id, Customer.name, Customer.phone)
                    .order_by(func.coalesce(func.sum(Order.total_amount), 0).desc())
                    .all()
                )
                for r in rows:
                    self.report_tree.insert(
                        "",
                        "end",
                        values=(r.id, r.name, r.phone, r.order_count, f"{r.total_spent:,.2f}"),
                    )

            elif choice == "Top Selling Products":
                self._configure_report_columns(
                    [
                        ("product_id", "Prod ID", 75, "center"),
                        ("product_name", "Product Name", 250, "w"),
                        ("category_name", "Category", 140, "w"),
                        ("units_sold", "Units Sold", 100, "center"),
                        ("revenue", "Revenue (BDT)", 160, "e"),
                    ]
                )
                rows = (
                    db.query(
                        Product.id,
                        Product.name,
                        Category.name.label("category_name"),
                        func.coalesce(func.sum(OrderItem.quantity), 0).label("units_sold"),
                        func.coalesce(func.sum(OrderItem.subtotal), 0).label("revenue"),
                    )
                    .join(Category, Product.category_id == Category.id)
                    .outerjoin(OrderItem, Product.id == OrderItem.product_id)
                    .group_by(Product.id, Product.name, Category.name)
                    .order_by(func.coalesce(func.sum(OrderItem.quantity), 0).desc())
                    .all()
                )
                for r in rows:
                    self.report_tree.insert(
                        "",
                        "end",
                        values=(
                            r.id,
                            r.name,
                            r.category_name,
                            int(r.units_sold),
                            f"{r.revenue:,.2f}",
                        ),
                    )

            elif choice == "Low Stock Products (<= 5)":
                self._configure_report_columns(
                    [
                        ("product_id", "Prod ID", 75, "center"),
                        ("product_name", "Product Name", 260, "w"),
                        ("category_name", "Category", 150, "w"),
                        ("price", "Price (BDT)", 130, "e"),
                        ("stock", "Stock Left", 100, "center"),
                    ]
                )
                rows = (
                    db.query(
                        Product.id,
                        Product.name,
                        Category.name.label("category_name"),
                        Product.price,
                        Product.stock_quantity,
                    )
                    .join(Category, Product.category_id == Category.id)
                    .filter(Product.stock_quantity <= 5)
                    .order_by(Product.stock_quantity.asc(), Product.id.asc())
                    .all()
                )
                for r in rows:
                    self.report_tree.insert(
                        "",
                        "end",
                        values=(
                            r.id,
                            r.name,
                            r.category_name,
                            f"{r.price:,.2f}",
                            r.stock_quantity,
                        ),
                    )
        finally:
            db.close()

    # ==========================================================
    # TAB 2: PRACTICAL SQL JOINS
    # ==========================================================
    def _build_joins_tab(self):
        top_bar = ttk.Frame(self.joins_tab)
        top_bar.pack(fill="x", pady=(0, 6))

        ttk.Label(top_bar, text="Choose JOIN Type:").pack(side="left", padx=(0, 6))
        self.join_var = tk.StringVar(value="INNER JOIN: Order -> Order Items -> Products")
        join_options = [
            "INNER JOIN: Order -> Order Items -> Products",
            "INNER JOIN: Customer -> Orders",
            "LEFT JOIN: Customer -> Orders",
            "FULL OUTER JOIN: Categories & Products",
            "CROSS JOIN: Categories x Payment Methods",
            "SELF JOIN: Employee -> Manager",
        ]
        join_combo = ttk.Combobox(
            top_bar,
            textvariable=self.join_var,
            values=join_options,
            state="readonly",
            width=45,
        )
        join_combo.pack(side="left", padx=4)
        join_combo.bind("<<ComboboxSelected>>", lambda _e: self.run_join_query())
        ttk.Button(top_bar, text="Execute JOIN", command=self.run_join_query).pack(side="left", padx=4)

        # Explanation & SQL preview box
        info_frame = ttk.LabelFrame(self.joins_tab, text="JOIN Concept & Equivalent SQL", padding=8)
        info_frame.pack(fill="x", pady=(0, 8))

        self.join_desc_var = tk.StringVar()
        ttk.Label(info_frame, textvariable=self.join_desc_var, foreground="#1b5e20", wraplength=850).pack(
            anchor="w"
        )

        self.sql_text = tk.Text(info_frame, height=3, font=("Consolas", 9), bg="#f8fafc", relief="flat")
        self.sql_text.pack(fill="x", pady=(4, 0))

        # Results Table
        res_frame = ttk.Frame(self.joins_tab)
        res_frame.pack(fill="both", expand=True)

        self.join_tree = ttk.Treeview(res_frame, show="headings", height=12)
        sb = ttk.Scrollbar(res_frame, orient="vertical", command=self.join_tree.yview)
        self.join_tree.configure(yscrollcommand=sb.set)
        self.join_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _set_join_sql_preview(self, description: str, sql_query: str):
        self.join_desc_var.set(description)
        self.sql_text.delete("1.0", "end")
        self.sql_text.insert("1.0", sql_query.strip())

    def _configure_join_columns(self, cols_spec):
        self.join_tree.delete(*self.join_tree.get_children())
        self.join_tree["columns"] = [c[0] for c in cols_spec]
        for col_id, heading, width, anchor in cols_spec:
            self.join_tree.heading(col_id, text=heading)
            self.join_tree.column(col_id, width=width, anchor=anchor)

    def run_join_query(self):
        selected = self.join_var.get()
        db = SessionLocal()
        try:
            if selected == "INNER JOIN: Order -> Order Items -> Products":
                self._set_join_sql_preview(
                    "INNER JOIN শুধুমাত্র সেসব রেকর্ড ফেরত দেয় যেখানে Orders, Order_items ও Products টেবিলের মিল রয়েছে।",
                    """
                    SELECT o.id AS order_id, p.name AS product_name, oi.quantity, oi.unit_price, oi.subtotal
                    FROM orders o
                    INNER JOIN order_items oi ON o.id = oi.order_id
                    INNER JOIN products p ON oi.product_id = p.id;
                    """,
                )
                self._configure_join_columns(
                    [
                        ("order_id", "Order #", 80, "center"),
                        ("product_name", "Product", 250, "w"),
                        ("qty", "Qty", 75, "center"),
                        ("unit_price", "Unit Price", 120, "e"),
                        ("subtotal", "Subtotal (BDT)", 140, "e"),
                    ]
                )
                rows = (
                    db.query(
                        Order.id.label("order_id"),
                        Product.name.label("product_name"),
                        OrderItem.quantity,
                        OrderItem.unit_price,
                        OrderItem.subtotal,
                    )
                    .join(OrderItem, Order.id == OrderItem.order_id)
                    .join(Product, OrderItem.product_id == Product.id)
                    .order_by(Order.id.desc(), OrderItem.id.asc())
                    .all()
                )
                for r in rows:
                    self.join_tree.insert(
                        "",
                        "end",
                        values=(
                            r.order_id,
                            r.product_name,
                            r.quantity,
                            f"{r.unit_price:,.2f}",
                            f"{r.subtotal:,.2f}",
                        ),
                    )

            elif selected == "INNER JOIN: Customer -> Orders":
                self._set_join_sql_preview(
                    "INNER JOIN দেখায় কোন কাস্টমারের অন্তত একটি অর্ডার রয়েছে এবং প্রতিটি অর্ডারের পরিমাণ কত।",
                    """
                    SELECT c.name AS customer_name, c.phone, o.id AS order_id, o.total_amount
                    FROM customers c
                    INNER JOIN orders o ON c.id = o.customer_id;
                    """,
                )
                self._configure_join_columns(
                    [
                        ("customer", "Customer Name", 200, "w"),
                        ("phone", "Phone", 130, "w"),
                        ("order_id", "Order #", 85, "center"),
                        ("total", "Order Total (BDT)", 150, "e"),
                    ]
                )
                rows = (
                    db.query(
                        Customer.name.label("customer_name"),
                        Customer.phone,
                        Order.id.label("order_id"),
                        Order.total_amount,
                    )
                    .join(Order, Customer.id == Order.customer_id)
                    .order_by(Order.id.desc())
                    .all()
                )
                for r in rows:
                    self.join_tree.insert(
                        "",
                        "end",
                        values=(r.customer_name, r.phone, r.order_id, f"{r.total_amount:,.2f}"),
                    )

            elif selected == "LEFT JOIN: Customer -> Orders":
                self._set_join_sql_preview(
                    "LEFT JOIN বামের (Customers) সব কাস্টমারকে দেখায়—অর্ডার না থাকলেও (Order # = None) কাস্টমার বাদ পড়ে না।",
                    """
                    SELECT c.name AS customer_name, c.phone, o.id AS order_id, o.total_amount
                    FROM customers c
                    LEFT JOIN orders o ON c.id = o.customer_id;
                    """,
                )
                self._configure_join_columns(
                    [
                        ("customer", "Customer Name", 200, "w"),
                        ("phone", "Phone", 130, "w"),
                        ("order_id", "Order #", 95, "center"),
                        ("total", "Order Total (BDT)", 150, "e"),
                    ]
                )
                rows = (
                    db.query(
                        Customer.name.label("customer_name"),
                        Customer.phone,
                        Order.id.label("order_id"),
                        Order.total_amount,
                    )
                    .outerjoin(Order, Customer.id == Order.customer_id)
                    .order_by(Customer.id.asc(), Order.id.asc())
                    .all()
                )
                for r in rows:
                    self.join_tree.insert(
                        "",
                        "end",
                        values=(
                            r.customer_name,
                            r.phone,
                            r.order_id if r.order_id is not None else "No Order",
                            f"{r.total_amount:,.2f}" if r.total_amount is not None else "0.00",
                        ),
                    )

            elif selected == "FULL OUTER JOIN: Categories & Products":
                self._set_join_sql_preview(
                    "FULL OUTER JOIN উভয় টেবিলের (Categories এবং Products) সব রেকর্ড রাখে, ম্যাচ না করলে NULL দেখায়।",
                    """
                    SELECT c.name AS category_name, p.name AS product_name, p.price
                    FROM categories c
                    FULL OUTER JOIN products p ON c.id = p.category_id;
                    """,
                )
                self._configure_join_columns(
                    [
                        ("category", "Category Name", 180, "w"),
                        ("product", "Product Name", 270, "w"),
                        ("price", "Price (BDT)", 140, "e"),
                    ]
                )
                sql = text(
                    """
                    SELECT c.name AS category_name, p.name AS product_name, p.price
                    FROM categories c
                    FULL OUTER JOIN products p ON c.id = p.category_id
                    ORDER BY c.name NULLS LAST, p.name NULLS LAST
                    """
                )
                rows = db.execute(sql).fetchall()
                for r in rows:
                    self.join_tree.insert(
                        "",
                        "end",
                        values=(
                            r.category_name or "— (Unassigned)",
                            r.product_name or "— (No Product)",
                            f"{r.price:,.2f}" if r.price is not None else "—",
                        ),
                    )

            elif selected == "CROSS JOIN: Categories x Payment Methods":
                self._set_join_sql_preview(
                    "CROSS JOIN প্রথম টেবিলের প্রতিটি সারির সাথে দ্বিতীয় টেবিলের প্রতিটি সারির সম্ভাব্য কার্টেসিয়ান কম্বিনেশন তৈরি করে।",
                    """
                    SELECT c.name AS category_name, pm.method_name
                    FROM categories c
                    CROSS JOIN (VALUES ('Cash'), ('bKash'), ('Nagad'), ('Card')) AS pm(method_name);
                    """,
                )
                self._configure_join_columns(
                    [
                        ("category", "Category", 220, "w"),
                        ("method", "Payment Method", 180, "w"),
                    ]
                )
                sql = text(
                    """
                    SELECT c.name AS category_name, pm.method_name
                    FROM categories c
                    CROSS JOIN (VALUES ('Cash'), ('bKash'), ('Nagad'), ('Card')) AS pm(method_name)
                    ORDER BY c.name, pm.method_name
                    """
                )
                rows = db.execute(sql).fetchall()
                for r in rows:
                    self.join_tree.insert("", "end", values=(r.category_name, r.method_name))

            elif selected == "SELF JOIN: Employee -> Manager":
                self._set_join_sql_preview(
                    "SELF JOIN একই employees টেবিলকে দুবার alias করে manager_id-এর মাধ্যমে কর্মী ও তার ম্যানেজারের সম্পর্ক দেখায়।",
                    """
                    SELECT e.name AS employee_name, e.role, m.name AS manager_name
                    FROM employees e
                    LEFT JOIN employees m ON e.manager_id = m.id;
                    """,
                )
                self._configure_join_columns(
                    [
                        ("employee", "Employee Name", 200, "w"),
                        ("role", "Role", 190, "w"),
                        ("manager", "Manager Name (Self Join)", 210, "w"),
                    ]
                )
                Manager = aliased(Employee)
                rows = (
                    db.query(
                        Employee.name.label("employee_name"),
                        Employee.role,
                        Manager.name.label("manager_name"),
                    )
                    .outerjoin(Manager, Employee.manager_id == Manager.id)
                    .order_by(Employee.id.asc())
                    .all()
                )
                for r in rows:
                    self.join_tree.insert(
                        "",
                        "end",
                        values=(r.employee_name, r.role, r.manager_name or "— (Top Manager)"),
                    )
        except Exception as exc:
            messagebox.showerror("Query Error", str(exc))
        finally:
            db.close()

    def refresh_data(self):
        db = SessionLocal()
        try:
            self.load_kpis(db)
        finally:
            db.close()
        self.load_selected_report()
        self.run_join_query()