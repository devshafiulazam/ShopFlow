from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import ttk, messagebox
from app.database import SessionLocal
from app.crud.order import (
    list_customers_for_order,
    list_employees_for_order,
    list_products_for_order,
    create_order_with_transaction,
    get_orders_summary,
    get_order_items_by_order,
    save_payment_for_order,
)


class OrderFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.customers_map = {}
        self.employees_map = {}
        self.products_map = {}
        self.cart = []  # [{"product_id": int, "name": str, "price": Decimal, "quantity": int, "subtotal": Decimal}]

        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="Order Management (Multi-Product Cart & Transaction)", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", pady=(0, 8)
        )

        # Top Section: Order Header + Add Product to Cart
        top_frame = ttk.LabelFrame(self, text="Create New Order", padding=10)
        top_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(top_frame, text="Customer:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.customer_var = tk.StringVar()
        self.customer_combo = ttk.Combobox(top_frame, textvariable=self.customer_var, state="readonly", width=28)
        self.customer_combo.grid(row=0, column=1, sticky="w", padx=5, pady=4)

        ttk.Label(top_frame, text="Handled By (Employee):").grid(row=0, column=2, sticky="w", padx=5, pady=4)
        self.employee_var = tk.StringVar()
        self.employee_combo = ttk.Combobox(top_frame, textvariable=self.employee_var, state="readonly", width=26)
        self.employee_combo.grid(row=0, column=3, sticky="w", padx=5, pady=4)

        ttk.Label(top_frame, text="Select Product:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        self.product_var = tk.StringVar()
        self.product_combo = ttk.Combobox(top_frame, textvariable=self.product_var, state="readonly", width=36)
        self.product_combo.grid(row=1, column=1, sticky="w", padx=5, pady=4)
        self.product_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_live_subtotal())

        ttk.Label(top_frame, text="Quantity:").grid(row=1, column=2, sticky="w", padx=5, pady=4)
        qty_box = ttk.Frame(top_frame)
        qty_box.grid(row=1, column=3, sticky="w", padx=5, pady=4)

        self.qty_var = tk.StringVar(value="1")
        qty_entry = ttk.Entry(qty_box, textvariable=self.qty_var, width=8)
        qty_entry.pack(side="left")
        qty_entry.bind("<KeyRelease>", lambda _e: self._update_live_subtotal())

        self.line_subtotal_var = tk.StringVar(value="Subtotal: 0.00 BDT")
        ttk.Label(qty_box, textvariable=self.line_subtotal_var, foreground="#1b5e20", font=("Segoe UI", 9, "bold")).pack(
            side="left", padx=(10, 0)
        )

        cart_btn_row = ttk.Frame(top_frame)
        cart_btn_row.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 2))
        ttk.Button(cart_btn_row, text="+ Add Product to Cart", command=self.add_to_cart).pack(side="left", padx=4)
        ttk.Button(cart_btn_row, text="Remove Selected Item", command=self.remove_cart_item).pack(side="left", padx=4)
        ttk.Button(cart_btn_row, text="Clear Cart", command=self.clear_cart).pack(side="left", padx=4)

        # Cart Table
        cart_frame = ttk.LabelFrame(self, text="Current Order Cart", padding=8)
        cart_frame.pack(fill="x", pady=(0, 8))

        cart_cols = ("product_id", "name", "unit_price", "quantity", "subtotal")
        self.cart_tree = ttk.Treeview(cart_frame, columns=cart_cols, show="headings", height=5)
        self.cart_tree.heading("product_id", text="ID")
        self.cart_tree.heading("name", text="Product")
        self.cart_tree.heading("unit_price", text="Unit Price (BDT)")
        self.cart_tree.heading("quantity", text="Qty")
        self.cart_tree.heading("subtotal", text="Subtotal (BDT)")

        self.cart_tree.column("product_id", width=50, anchor="center")
        self.cart_tree.column("name", width=270, anchor="w")
        self.cart_tree.column("unit_price", width=130, anchor="e")
        self.cart_tree.column("quantity", width=70, anchor="center")
        self.cart_tree.column("subtotal", width=140, anchor="e")
        self.cart_tree.pack(fill="x")

        # Checkout Bar (Total + Initial Payment + Save Order)
        checkout_frame = ttk.Frame(cart_frame)
        checkout_frame.pack(fill="x", pady=(8, 2))

        self.grand_total_var = tk.StringVar(value="Grand Total: 0.00 BDT")
        ttk.Label(checkout_frame, textvariable=self.grand_total_var, font=("Segoe UI", 12, "bold"), foreground="#0d47a1").pack(
            side="left", padx=(0, 15)
        )

        ttk.Label(checkout_frame, text="Method:").pack(side="left", padx=4)
        self.pay_method_var = tk.StringVar(value="Cash")
        ttk.Combobox(
            checkout_frame,
            textvariable=self.pay_method_var,
            values=["Cash", "bKash", "Nagad", "Card"],
            state="readonly",
            width=10,
        ).pack(side="left", padx=4)

        ttk.Label(checkout_frame, text="Payment Status:").pack(side="left", padx=4)
        self.pay_status_var = tk.StringVar(value="PAID")
        ttk.Combobox(
            checkout_frame,
            textvariable=self.pay_status_var,
            values=["PAID", "PARTIAL", "PENDING"],
            state="readonly",
            width=10,
        ).pack(side="left", padx=4)

        ttk.Label(checkout_frame, text="Paid (optional):").pack(side="left", padx=4)
        self.paid_amount_var = tk.StringVar()
        ttk.Entry(checkout_frame, textvariable=self.paid_amount_var, width=12).pack(side="left", padx=4)

        ttk.Button(checkout_frame, text="Save Order (Commit Transaction)", command=self.save_order).pack(
            side="right", padx=4
        )

        # Recent Orders Table
        history_frame = ttk.LabelFrame(self, text="Recent Orders (Click an order to inspect items)", padding=8)
        history_frame.pack(fill="both", expand=True)

        order_cols = ("id", "date", "customer", "employee", "total", "pay_method", "pay_status")
        self.orders_tree = ttk.Treeview(history_frame, columns=order_cols, show="headings", height=7)
        self.orders_tree.heading("id", text="Order #")
        self.orders_tree.heading("date", text="Date")
        self.orders_tree.heading("customer", text="Customer")
        self.orders_tree.heading("employee", text="Employee")
        self.orders_tree.heading("total", text="Total (BDT)")
        self.orders_tree.heading("pay_method", text="Method")
        self.orders_tree.heading("pay_status", text="Payment")

        self.orders_tree.column("id", width=65, anchor="center")
        self.orders_tree.column("date", width=115, anchor="center")
        self.orders_tree.column("customer", width=160, anchor="w")
        self.orders_tree.column("employee", width=140, anchor="w")
        self.orders_tree.column("total", width=120, anchor="e")
        self.orders_tree.column("pay_method", width=85, anchor="center")
        self.orders_tree.column("pay_status", width=95, anchor="center")

        self.orders_tree.pack(fill="both", expand=True)
        self.orders_tree.bind("<Double-1>", self.show_order_items_popup)

    def refresh_data(self):
        db = SessionLocal()
        try:
            customers = list_customers_for_order(db)
            self.customers_map = {f"{c.name} ({c.phone})": c.id for c in customers}
            cust_keys = list(self.customers_map.keys())
            self.customer_combo["values"] = cust_keys
            if cust_keys and self.customer_var.get() not in self.customers_map:
                self.customer_var.set(cust_keys[0])

            employees = list_employees_for_order(db)
            self.employees_map = {f"{e.name} - {e.role}": e.id for e in employees}
            emp_keys = list(self.employees_map.keys())
            self.employee_combo["values"] = emp_keys
            if emp_keys and self.employee_var.get() not in self.employees_map:
                self.employee_var.set(emp_keys[0])

            products = list_products_for_order(db)
            self.products_map = {
                f"{p.name} | {p.price:,.2f} BDT (Stock: {p.stock_quantity})": p for p in products
            }
            prod_keys = list(self.products_map.keys())
            self.product_combo["values"] = prod_keys
            if prod_keys:
                self.product_var.set(prod_keys[0])
                self._update_live_subtotal()

            self._load_orders_table(db)
        finally:
            db.close()

    def _load_orders_table(self, db):
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)

        for row in get_orders_summary(db):
            date_str = row.order_date.strftime("%Y-%m-%d %H:%M") if row.order_date else ""
            self.orders_tree.insert(
                "",
                "end",
                values=(
                    row.id,
                    date_str,
                    row.customer_name,
                    row.employee_name or "N/A",
                    f"{row.total_amount:,.2f}",
                    row.payment_method or "N/A",
                    row.payment_status or "PENDING",
                ),
            )

    def _update_live_subtotal(self):
        prod = self.products_map.get(self.product_var.get())
        if not prod:
            self.line_subtotal_var.set("Subtotal: 0.00 BDT")
            return
        try:
            qty = int(self.qty_var.get().strip())
            if qty <= 0:
                raise ValueError
            sub = prod.price * qty
            self.line_subtotal_var.set(f"Subtotal: {sub:,.2f} BDT")
        except ValueError:
            self.line_subtotal_var.set("Subtotal: Invalid Qty")

    def add_to_cart(self):
        prod = self.products_map.get(self.product_var.get())
        if not prod:
            messagebox.showwarning("Select Product", "Please select a product first.")
            return

        try:
            qty = int(self.qty_var.get().strip())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Please enter a positive integer quantity.")
            return

        # কার্টে আগে থেকেই এই প্রোডাক্ট থাকলে পরিমাণ যোগ করে দেখা হচ্ছে
        existing = next((item for item in self.cart if item["product_id"] == prod.id), None)
        new_total_qty = qty + (existing["quantity"] if existing else 0)

        if new_total_qty > prod.stock_quantity:
            messagebox.showerror(
                "Stock Limit",
                f"Available stock for '{prod.name}' is {prod.stock_quantity}.",
            )
            return

        if existing:
            existing["quantity"] = new_total_qty
            existing["subtotal"] = prod.price * new_total_qty
        else:
            self.cart.append(
                {
                    "product_id": prod.id,
                    "name": prod.name,
                    "price": prod.price,
                    "quantity": qty,
                    "subtotal": prod.price * qty,
                }
            )

        self._render_cart()

    def remove_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected:
            return
        prod_id = int(self.cart_tree.item(selected[0], "values")[0])
        self.cart = [item for item in self.cart if item["product_id"] != prod_id]
        self._render_cart()

    def clear_cart(self):
        self.cart.clear()
        self._render_cart()

    def _render_cart(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)

        grand_total = Decimal("0.00")
        for item in self.cart:
            grand_total += item["subtotal"]
            self.cart_tree.insert(
                "",
                "end",
                values=(
                    item["product_id"],
                    item["name"],
                    f"{item['price']:,.2f}",
                    item["quantity"],
                    f"{item['subtotal']:,.2f}",
                ),
            )

        self.grand_total_var.set(f"Grand Total: {grand_total:,.2f} BDT")

    def save_order(self):
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Please add at least one product to the cart.")
            return

        customer_id = self.customers_map.get(self.customer_var.get())
        if not customer_id:
            messagebox.showwarning("Select Customer", "Please select a customer.")
            return

        employee_id = self.employees_map.get(self.employee_var.get())

        paid_raw = self.paid_amount_var.get().strip()
        paid_amount = None
        if paid_raw:
            try:
                paid_amount = Decimal(paid_raw)
            except InvalidOperation:
                messagebox.showerror("Invalid Amount", "Paid amount must be a valid number.")
                return

        db = SessionLocal()
        try:
            order = create_order_with_transaction(
                db=db,
                customer_id=customer_id,
                employee_id=employee_id,
                cart_items=self.cart,
                payment_method=self.pay_method_var.get(),
                payment_status=self.pay_status_var.get(),
                paid_amount=paid_amount,
            )
            messagebox.showinfo(
                "Order Saved",
                f"Order #{order.id} created successfully!\n"
                f"Total: {order.total_amount:,.2f} BDT\n"
                "Product stock has been updated.",
            )
            self.clear_cart()
            self.paid_amount_var.set("")
            self.refresh_data()
        except Exception as exc:
            messagebox.showerror("Transaction Rolled Back", str(exc))
        finally:
            db.close()

    def show_order_items_popup(self, _event):
        selected = self.orders_tree.selection()
        if not selected:
            return
        order_id = int(self.orders_tree.item(selected[0], "values")[0])

        db = SessionLocal()
        try:
            items = get_order_items_by_order(db, order_id)
            lines = [
                f"- {i.product_name} | Qty: {i.quantity} x {i.unit_price:,.2f} = {i.subtotal:,.2f} BDT"
                for i in items
            ]
            messagebox.showinfo(
                f"Order #{order_id} Items",
                "\n".join(lines) if lines else "No items found.",
            )
        finally:
            db.close()


class PaymentFrame(ttk.Frame):
    """Payments মেনু পেজ: Order সিলেক্ট করে Amount, Method এবং Status সংরক্ষণ ও আপডেট করে।"""

    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.orders_map = {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="Payment Management", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        form_frame = ttk.LabelFrame(self, text="Record / Update Order Payment", padding=12)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Select Order:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.order_var = tk.StringVar()
        self.order_combo = ttk.Combobox(form_frame, textvariable=self.order_var, state="readonly", width=42)
        self.order_combo.grid(row=0, column=1, columnspan=3, sticky="w", padx=5, pady=5)
        self.order_combo.bind("<<ComboboxSelected>>", self.on_order_selected)

        ttk.Label(form_frame, text="Amount (BDT):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.amount_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.amount_var, width=20).grid(
            row=1, column=1, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Payment Method:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.method_var = tk.StringVar(value="bKash")
        ttk.Combobox(
            form_frame,
            textvariable=self.method_var,
            values=["Cash", "bKash", "Nagad", "Card"],
            state="readonly",
            width=15,
        ).grid(row=1, column=3, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Payment Status:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.status_var = tk.StringVar(value="PAID")
        ttk.Combobox(
            form_frame,
            textvariable=self.status_var,
            values=["PAID", "PARTIAL", "PENDING"],
            state="readonly",
            width=18,
        ).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        ttk.Button(form_frame, text="Save Payment", command=self.save_payment).grid(
            row=2, column=3, sticky="e", padx=5, pady=5
        )

        # Payments Table
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        cols = ("order_id", "customer", "order_total", "paid_amount", "method", "status")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=14)
        self.tree.heading("order_id", text="Order #")
        self.tree.heading("customer", text="Customer")
        self.tree.heading("order_total", text="Order Total (BDT)")
        self.tree.heading("paid_amount", text="Paid Amount (BDT)")
        self.tree.heading("method", text="Method")
        self.tree.heading("status", text="Status")

        self.tree.column("order_id", width=75, anchor="center")
        self.tree.column("customer", width=190, anchor="w")
        self.tree.column("order_total", width=140, anchor="e")
        self.tree.column("paid_amount", width=140, anchor="e")
        self.tree.column("method", width=110, anchor="center")
        self.tree.column("status", width=110, anchor="center")

        self.tree.pack(fill="both", expand=True)

    def refresh_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        db = SessionLocal()
        try:
            rows = get_orders_summary(db)
            self.orders_map = {}
            for r in rows:
                label = f"Order #{r.id} - {r.customer_name} (Total: {r.total_amount:,.2f} BDT)"
                self.orders_map[label] = r
                paid_val = r.paid_amount if r.paid_amount is not None else Decimal("0.00")
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        r.id,
                        r.customer_name,
                        f"{r.total_amount:,.2f}",
                        f"{paid_val:,.2f}",
                        r.payment_method or "N/A",
                        r.payment_status or "PENDING",
                    ),
                )

            keys = list(self.orders_map.keys())
            self.order_combo["values"] = keys
            if keys:
                self.order_var.set(keys[0])
                self.on_order_selected(None)
        finally:
            db.close()

    def on_order_selected(self, _event):
        row = self.orders_map.get(self.order_var.get())
        if not row:
            return
        self.amount_var.set(str(row.total_amount))
        if row.payment_method:
            self.method_var.set(row.payment_method)
        if row.payment_status:
            self.status_var.set(row.payment_status)

    def save_payment(self):
        row = self.orders_map.get(self.order_var.get())
        if not row:
            messagebox.showwarning("Select Order", "Please select an order first.")
            return

        try:
            amount = Decimal(self.amount_var.get().strip())
        except InvalidOperation:
            messagebox.showerror("Invalid Amount", "Please enter a valid payment amount.")
            return

        db = SessionLocal()
        try:
            save_payment_for_order(
                db=db,
                order_id=row.id,
                amount=amount,
                payment_method=self.method_var.get(),
                payment_status=self.status_var.get(),
            )
            messagebox.showinfo("Saved", f"Payment saved for Order #{row.id}.")
            self.refresh_data()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()