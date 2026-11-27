import tkinter as tk
from tkinter import ttk, messagebox
from app.database import SessionLocal
from app.crud.customer import (
    create_customer,
    get_customers,
    update_customer,
    delete_customer,
)


class CustomerFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.selected_customer_id = None

        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        ttk.Label(self, text="Customer Management", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        # Form Card
        form_frame = ttk.LabelFrame(self, text="Customer Information", padding=12)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Full Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.name_var, width=30).grid(
            row=0, column=1, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Phone:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.phone_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.phone_var, width=28).grid(
            row=0, column=3, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Email:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.email_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.email_var, width=30).grid(
            row=1, column=1, sticky="w", padx=5, pady=5
        )

        ttk.Label(form_frame, text="Address:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.address_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.address_var, width=28).grid(
            row=1, column=3, sticky="w", padx=5, pady=5
        )

        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 2))

        ttk.Button(btn_frame, text="Add Customer", command=self.add_customer).pack(side="left", padx=4)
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

        ttk.Label(search_frame, text="Search (Name / Phone / City):").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=35)
        search_entry.pack(side="left", padx=(0, 6))
        search_entry.bind("<Return>", lambda _e: self.load_customers())

        ttk.Button(search_frame, text="Search", command=self.load_customers).pack(side="left", padx=3)
        ttk.Button(search_frame, text="Show All", command=self.reset_search).pack(side="left", padx=3)

        # Table
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "phone", "email", "address")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)
        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="Customer Name")
        self.tree.heading("phone", text="Phone")
        self.tree.heading("email", text="Email")
        self.tree.heading("address", text="Address")

        self.tree.column("id", width=55, anchor="center")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("phone", width=130, anchor="w")
        self.tree.column("email", width=190, anchor="w")
        self.tree.column("address", width=190, anchor="w")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def refresh_data(self):
        self.load_customers()

    def load_customers(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        db = SessionLocal()
        try:
            customers = get_customers(db, self.search_var.get())
            for c in customers:
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        c.id,
                        c.name,
                        c.phone,
                        c.email or "",
                        c.address or "",
                    ),
                )
        finally:
            db.close()

    def reset_search(self):
        self.search_var.set("")
        self.load_customers()

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_customer_id = int(values[0])
        self.name_var.set(values[1])
        self.phone_var.set(values[2])
        self.email_var.set(values[3])
        self.address_var.set(values[4])

    def add_customer(self):
        db = SessionLocal()
        try:
            create_customer(
                db,
                self.name_var.get(),
                self.phone_var.get(),
                self.email_var.get(),
                self.address_var.get(),
            )
            messagebox.showinfo("Success", "Customer added successfully.")
            self.clear_form()
            self.load_customers()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()

    def update_selected(self):
        if not self.selected_customer_id:
            messagebox.showwarning("Select Customer", "Please select a customer from the table first.")
            return

        db = SessionLocal()
        try:
            update_customer(
                db,
                self.selected_customer_id,
                self.name_var.get(),
                self.phone_var.get(),
                self.email_var.get(),
                self.address_var.get(),
            )
            messagebox.showinfo("Success", "Customer updated successfully.")
            self.clear_form()
            self.load_customers()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
        finally:
            db.close()

    def delete_selected(self):
        if not self.selected_customer_id:
            messagebox.showwarning("Select Customer", "Please select a customer to delete.")
            return

        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this customer?"):
            return

        db = SessionLocal()
        try:
            delete_customer(db, self.selected_customer_id)
            messagebox.showinfo("Deleted", "Customer deleted successfully.")
            self.clear_form()
            self.load_customers()
        except Exception as exc:
            messagebox.showerror("Cannot Delete", str(exc))
        finally:
            db.close()

    def clear_form(self):
        self.selected_customer_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        for item in self.tree.selection():
            self.tree.selection_remove(item)