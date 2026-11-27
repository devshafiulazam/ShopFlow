from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import ttk, messagebox
from app.database import SessionLocal
from app.crud.product import (
    list_categories,
    create_product,
    get_products,
    update_product,
    delete_product,
)


class ProductFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.selected_product_id = None
        self.categories_map = {}

        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="Product Management", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        # Form Card
        form_frame = ttk.LabelFrame(self, text="Product Details", padding=12)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Product Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.name_var, width=32).grid(
            row=0, column=1, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Category:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(
            form_frame, textvariable=self.category_var, state="readonly", width=25
        )
        self.category_combo.grid(row=0, column=3, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Price (BDT):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.price_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.price_var, width=32).grid(
            row=1, column=1, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Stock Quantity:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.stock_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.stock_var, width=28).grid(
            row=1, column=3, sticky="w", padx=5, pady=5
        )

        # Action Buttons
        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 2))

        ttk.Button(btn_frame, text="Add Product", command=self.add_product).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="Update Selected", command=self.update_selected).pack(
            side="left", padx=4
        )
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_selected).pack(
            side="left", padx=4
        )
        ttk.Button(btn_frame, text="Clear Form", command=self.clear_form).pack(side="left", padx=4)

        # Search Bar
        search_frame = ttk.Frame(self)
        search_frame.pack(fill="x", pady=(5, 8))

        ttk.Label(search_frame, text="Search (Name / Category):").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=35)
        search_entry.pack(side="left", padx=(0, 6))
        search_entry.bind("<Return>", lambda _e: self.load_products())

        ttk.Button(search_frame, text="Search", command=self.load_products).pack(side="left", padx=3)
        ttk.Button(search_frame, text="Show All", command=self.reset_search).pack(side="left", padx=3)

        # Table (Treeview)
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "category", "price", "stock")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)
        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="Product Name")
        self.tree.heading("category", text="Category")
        self.tree.heading("price", text="Price (BDT)")
        self.tree.heading("stock", text="Stock")

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("name", width=270, anchor="w")
        self.tree.column("category", width=150, anchor="w")
        self.tree.column("price", width=130, anchor="e")
        self.tree.column("stock", width=90, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def refresh_data(self):
        self.load_categories()
        self.load_products()

    def load_categories(self):
        db = SessionLocal()
        try:
            categories = list_categories(db)
            self.categories_map = {c.name: c.id for c in categories}
            names = list(self.categories_map.keys())
            self.category_combo["values"] = names
            if names and not self.category_var.get():
                self.category_var.set(names[0])
        finally:
            db.close()

    def load_products(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        db = SessionLocal()
        try:
            rows = get_products(db, self.search_var.get())
            for r in rows:
                self.tree.insert(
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

    def reset_search(self):
        self.search_var.set("")
        self.load_products()

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_product_id = int(values[0])
        self.name_var.set(values[1])
        self.category_var.set(values[2])
        self.price_var.set(str(values[3]).replace(",", ""))
        self.stock_var.set(str(values[4]))

    def _parse_inputs(self):
        cat_name = self.category_var.get().strip()
        if cat_name not in self.categories_map:
            raise ValueError("Please select a valid category.")
        category_id = self.categories_map[cat_name]

        try:
            price = Decimal(self.price_var.get().strip())
        except (InvalidOperation, ValueError):
            raise ValueError("Please enter a valid numeric price.")

        try:
            stock = int(self.stock_var.get().strip())
        except ValueError:
            raise ValueError("Stock quantity must be a whole number.")

        return category_id, self.name_var.get(), price, stock

    def add_product(self):
        db = SessionLocal()
        try:
            cat_id, name, price, stock = self._parse_inputs()
            create_product(db, cat_id, name, price, stock)
            messagebox.showinfo("Success", "Product added successfully.")
            self.clear_form()
            self.load_products()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()

    def update_selected(self):
        if not self.selected_product_id:
            messagebox.showwarning("Select Product", "Please select a product from the table first.")
            return

        db = SessionLocal()
        try:
            cat_id, name, price, stock = self._parse_inputs()
            update_product(db, self.selected_product_id, cat_id, name, price, stock)
            messagebox.showinfo("Success", "Product updated successfully.")
            self.clear_form()
            self.load_products()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()

    def delete_selected(self):
        if not self.selected_product_id:
            messagebox.showwarning("Select Product", "Please select a product to delete.")
            return

        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this product?"):
            return

        db = SessionLocal()
        try:
            delete_product(db, self.selected_product_id)
            messagebox.showinfo("Deleted", "Product deleted successfully.")
            self.clear_form()
            self.load_products()
        except Exception as exc:
            messagebox.showerror("Cannot Delete", str(exc))
        finally:
            db.close()

    def clear_form(self):
        self.selected_product_id = None
        self.name_var.set("")
        self.price_var.set("")
        self.stock_var.set("")
        for item in self.tree.selection():
            self.tree.selection_remove(item)