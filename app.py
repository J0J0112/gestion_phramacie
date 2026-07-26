from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

import database as db


class PharmaStockApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PharmaStock Simple")
        self.geometry("1260x760")
        self.minsize(1100, 680)
        self.configure(bg="#f3f6fb")

        db.init_db()
        db.seed_example_data()

        self.selected_product_id: int | None = None
        self.current_product_options: list[tuple[int, str]] = []

        self._configure_style()
        self._build_layout()
        self.refresh_all()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame", background="#f3f6fb")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f3f6fb", foreground="#233247", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#f3f6fb", foreground="#1f3b5c", font=("Segoe UI", 19, "bold"))
        style.configure("Subtitle.TLabel", background="#f3f6fb", foreground="#4a6178", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#ffffff", foreground="#2a3b52", font=("Segoe UI", 11, "bold"))
        style.configure("MetricTitle.TLabel", background="#ffffff", foreground="#6a7e92", font=("Segoe UI", 9))
        style.configure("MetricValue.TLabel", background="#ffffff", foreground="#223447", font=("Segoe UI", 18, "bold"))
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#d6e6ff")], foreground=[("selected", "#10263f")])
        style.configure("TNotebook", background="#f3f6fb", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(12, 8))

    def _build_layout(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", padx=18, pady=(14, 8))

        ttk.Label(top, text="PharmaStock Simple", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            top,
            text="Gestion de stock pharmacie claire et facile a utiliser.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.tab_dashboard = ttk.Frame(notebook, padding=14)
        self.tab_products = ttk.Frame(notebook, padding=14)
        self.tab_movements = ttk.Frame(notebook, padding=14)
        self.tab_alerts = ttk.Frame(notebook, padding=14)

        notebook.add(self.tab_dashboard, text="Tableau de bord")
        notebook.add(self.tab_products, text="Produits")
        notebook.add(self.tab_movements, text="Mouvements")
        notebook.add(self.tab_alerts, text="Alertes & Aide")

        self._build_dashboard_tab()
        self._build_products_tab()
        self._build_movements_tab()
        self._build_alerts_tab()

    def _build_dashboard_tab(self) -> None:
        metrics = ttk.Frame(self.tab_dashboard)
        metrics.pack(fill="x")

        self.metric_product_count = self._create_metric_card(metrics, "Produits")
        self.metric_total_units = self._create_metric_card(metrics, "Unites en stock")
        self.metric_low_stock = self._create_metric_card(metrics, "Produits en alerte")
        self.metric_total_value = self._create_metric_card(metrics, "Valeur stock (CFA)")

        for card in metrics.winfo_children():
            card.pack(side="left", expand=True, fill="x", padx=(0, 10))
        metrics.winfo_children()[-1].pack_configure(padx=(0, 0))

        content = ttk.Frame(self.tab_dashboard)
        content.pack(fill="both", expand=True, pady=(14, 0))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(1, weight=1)

        cat_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        cat_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(cat_card, text="Stock par categorie", style="Header.TLabel").pack(anchor="w")
        self.category_tree = self._create_tree(
            cat_card,
            columns=("categorie", "quantite"),
            headings=("Categorie", "Unites"),
            col_widths=(260, 120),
        )

        low_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        low_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(low_card, text="Alerte stock bas", style="Header.TLabel").pack(anchor="w")
        self.dashboard_low_tree = self._create_tree(
            low_card,
            columns=("code", "nom", "stock", "stock_min"),
            headings=("Code", "Produit", "Stock", "Stock min"),
            col_widths=(100, 280, 80, 100),
        )

        action_row = ttk.Frame(content)
        action_row.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(action_row, text="Rafraichir tableau de bord", command=self.refresh_dashboard).pack(anchor="e")

    def _build_products_tab(self) -> None:
        top = ttk.Frame(self.tab_products)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Rechercher").pack(side="left")
        self.product_search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.product_search_var, width=36)
        search_entry.pack(side="left", padx=(8, 10))
        search_entry.bind("<KeyRelease>", lambda _event: self.refresh_products_table())

        self.low_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            top,
            text="Afficher seulement stock bas",
            variable=self.low_only_var,
            command=self.refresh_products_table,
        ).pack(side="left")

        main = ttk.Frame(self.tab_products)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        table_card = ttk.Frame(main, style="Card.TFrame", padding=10)
        table_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(table_card, text="Liste des produits", style="Header.TLabel").pack(anchor="w")
        self.product_tree = self._create_tree(
            table_card,
            columns=("id", "code", "nom", "categorie", "stock", "stock_min", "peremption"),
            headings=("ID", "Code", "Produit", "Categorie", "Stock", "Stock min", "Peremption"),
            col_widths=(50, 90, 220, 150, 80, 90, 110),
        )
        self.product_tree.bind("<<TreeviewSelect>>", self._on_product_selected)

        form_card = ttk.Frame(main, style="Card.TFrame", padding=10)
        form_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(form_card, text="Fiche produit", style="Header.TLabel").pack(anchor="w")

        form = ttk.Frame(form_card)
        form.pack(fill="both", expand=True, pady=(10, 0))
        for col in range(2):
            form.columnconfigure(col, weight=1)

        self.form_code = self._labeled_entry(form, "Code produit *", 0, 0)
        self.form_name = self._labeled_entry(form, "Nom produit *", 0, 1)
        self.form_category = self._labeled_entry(form, "Categorie", 1, 0)
        self.form_supplier = self._labeled_entry(form, "Fournisseur", 1, 1)
        self.form_unit = self._labeled_combobox(form, "Unite", 2, 0, ["boite", "flacon", "tube", "sachet", "piece"])
        self.form_purchase = self._labeled_entry(form, "Prix achat (CFA)", 2, 1)
        self.form_sale = self._labeled_entry(form, "Prix vente (CFA)", 3, 0)
        self.form_stock = self._labeled_entry(form, "Stock actuel", 3, 1)
        self.form_min = self._labeled_entry(form, "Stock minimum", 4, 0)
        self.form_expiry = self._labeled_entry(form, "Peremption (AAAA-MM-JJ)", 4, 1)

        button_row = ttk.Frame(form_card)
        button_row.pack(fill="x", pady=(12, 2))
        ttk.Button(button_row, text="Nouveau", command=self._clear_product_form).pack(side="left")
        ttk.Button(button_row, text="Ajouter", command=self._add_product).pack(side="left", padx=8)
        ttk.Button(button_row, text="Modifier", command=self._update_product).pack(side="left")
        ttk.Button(button_row, text="Supprimer", command=self._delete_product).pack(side="left", padx=8)
        ttk.Button(button_row, text="Rafraichir", command=self.refresh_products_table).pack(side="right")

    def _build_movements_tab(self) -> None:
        card = ttk.Frame(self.tab_movements, style="Card.TFrame", padding=10)
        card.pack(fill="x")
        ttk.Label(card, text="Enregistrer un mouvement", style="Header.TLabel").pack(anchor="w")

        form = ttk.Frame(card)
        form.pack(fill="x", pady=(10, 0))
        for col in range(5):
            form.columnconfigure(col, weight=1)

        self.mv_product = self._labeled_combobox(form, "Produit", 0, 0, [])
        self.mv_type = self._labeled_combobox(form, "Type", 0, 1, ["ENTREE", "SORTIE", "AJUSTEMENT"])
        self.mv_qty = self._labeled_entry(form, "Quantite", 0, 2)
        self.mv_reason = self._labeled_entry(form, "Motif", 0, 3)
        self.mv_date = self._labeled_entry(form, "Date (AAAA-MM-JJ)", 0, 4)
        self.mv_date.insert(0, date.today().isoformat())

        action_row = ttk.Frame(card)
        action_row.pack(fill="x", pady=(10, 0))
        ttk.Button(action_row, text="Enregistrer mouvement", command=self._record_movement).pack(side="left")
        ttk.Button(action_row, text="Rafraichir historique", command=self.refresh_movements_history).pack(side="right")

        info = ttk.Label(
            card,
            text="Astuce: AJUSTEMENT remplace le stock par la quantite saisie.",
            style="Subtitle.TLabel",
        )
        info.pack(anchor="w", pady=(8, 0))

        history_card = ttk.Frame(self.tab_movements, style="Card.TFrame", padding=10)
        history_card.pack(fill="both", expand=True, pady=(12, 0))
        ttk.Label(history_card, text="Historique recent", style="Header.TLabel").pack(anchor="w")
        self.mv_tree = self._create_tree(
            history_card,
            columns=("code", "nom", "type", "qte", "motif", "date"),
            headings=("Code", "Produit", "Type", "Quantite", "Motif", "Date"),
            col_widths=(90, 260, 100, 90, 260, 120),
        )

    def _build_alerts_tab(self) -> None:
        content = ttk.Frame(self.tab_alerts)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        low_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        low_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(low_card, text="Produits en stock bas", style="Header.TLabel").pack(anchor="w")
        self.alert_low_tree = self._create_tree(
            low_card,
            columns=("code", "nom", "stock", "stock_min"),
            headings=("Code", "Produit", "Stock", "Stock min"),
            col_widths=(100, 260, 80, 100),
        )

        exp_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        exp_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(exp_card, text="Peremption proche", style="Header.TLabel").pack(anchor="w")

        top = ttk.Frame(exp_card)
        top.pack(fill="x", pady=(8, 8))
        ttk.Label(top, text="Dans").pack(side="left")
        self.exp_days = ttk.Spinbox(top, from_=1, to=365, width=6)
        self.exp_days.set("90")
        self.exp_days.pack(side="left", padx=(6, 6))
        ttk.Label(top, text="jours").pack(side="left")
        ttk.Button(top, text="Verifier", command=self.refresh_alerts).pack(side="right")

        self.alert_exp_tree = self._create_tree(
            exp_card,
            columns=("code", "nom", "date", "stock"),
            headings=("Code", "Produit", "Peremption", "Stock"),
            col_widths=(100, 250, 120, 80),
        )

        guide = ttk.Frame(self.tab_alerts, style="Card.TFrame", padding=12)
        guide.pack(fill="x", pady=(12, 0))
        ttk.Label(guide, text="Guide rapide debutant", style="Header.TLabel").pack(anchor="w")
        guide_text = (
            "1. Ajoutez vos medicaments dans l'onglet Produits.\n"
            "2. Quand vous recevez un produit, faites un mouvement ENTREE.\n"
            "3. A chaque vente, faites un mouvement SORTIE.\n"
            "4. Utilisez AJUSTEMENT apres inventaire.\n"
            "5. Consultez les alertes pour eviter les ruptures."
        )
        ttk.Label(guide, text=guide_text, justify="left").pack(anchor="w", pady=(6, 0))

    def _create_metric_card(self, parent: ttk.Frame, title: str) -> ttk.Frame:
        card = ttk.Frame(parent, style="Card.TFrame", padding=10)
        ttk.Label(card, text=title, style="MetricTitle.TLabel").pack(anchor="w")
        value = ttk.Label(card, text="0", style="MetricValue.TLabel")
        value.pack(anchor="w", pady=(6, 0))
        card.metric_value_label = value  # type: ignore[attr-defined]
        return card

    def _create_tree(
        self,
        parent: ttk.Frame,
        columns: tuple[str, ...],
        headings: tuple[str, ...],
        col_widths: tuple[int, ...],
    ) -> ttk.Treeview:
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True, pady=(10, 0))
        tree = ttk.Treeview(wrapper, columns=columns, show="headings", height=10)
        for idx, col in enumerate(columns):
            tree.heading(col, text=headings[idx])
            tree.column(col, width=col_widths[idx], anchor="w")

        y_scroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=y_scroll.set)

        tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        return tree

    def _labeled_entry(self, parent: ttk.Frame, label: str, row: int, col: int) -> ttk.Entry:
        box = ttk.Frame(parent)
        box.grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 8, 8 if col == 0 else 0), pady=6)
        ttk.Label(box, text=label).pack(anchor="w")
        entry = ttk.Entry(box)
        entry.pack(fill="x", pady=(2, 0))
        return entry

    def _labeled_combobox(
        self,
        parent: ttk.Frame,
        label: str,
        row: int,
        col: int,
        values: list[str],
    ) -> ttk.Combobox:
        box = ttk.Frame(parent)
        box.grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 8, 8 if col == 0 else 0), pady=6)
        ttk.Label(box, text=label).pack(anchor="w")
        combo = ttk.Combobox(box, values=values, state="readonly")
        if values:
            combo.set(values[0])
        combo.pack(fill="x", pady=(2, 0))
        return combo

    def _fill_tree(self, tree: ttk.Treeview, rows: list[tuple]) -> None:
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    def _read_product_form_payload(self) -> dict[str, object]:
        code = self.form_code.get().strip().upper()
        name = self.form_name.get().strip()
        category = self.form_category.get().strip()
        supplier = self.form_supplier.get().strip()
        unit = self.form_unit.get().strip() or "boite"
        expiry = self.form_expiry.get().strip()

        if not code or not name:
            raise ValueError("Code produit et nom produit sont obligatoires.")

        purchase = float(self.form_purchase.get().strip() or 0)
        sale = float(self.form_sale.get().strip() or 0)
        stock = int(self.form_stock.get().strip() or 0)
        min_stock = int(self.form_min.get().strip() or 0)

        if expiry:
            date.fromisoformat(expiry)

        return {
            "code": code,
            "name": name,
            "category": category,
            "supplier": supplier,
            "unit": unit,
            "purchase_price": purchase,
            "sale_price": sale,
            "current_stock": stock,
            "min_stock": min_stock,
            "expiry_date": expiry or None,
        }

    def _clear_product_form(self) -> None:
        self.selected_product_id = None
        fields = [
            self.form_code,
            self.form_name,
            self.form_category,
            self.form_supplier,
            self.form_purchase,
            self.form_sale,
            self.form_stock,
            self.form_min,
            self.form_expiry,
        ]
        for field in fields:
            field.delete(0, tk.END)
        self.form_unit.set("boite")
        self.product_tree.selection_remove(self.product_tree.selection())

    def _on_product_selected(self, _event: tk.Event) -> None:
        selected = self.product_tree.selection()
        if not selected:
            return

        values = self.product_tree.item(selected[0], "values")
        product_id = int(values[0])
        product = db.fetch_product_by_id(product_id)
        if product is None:
            return

        self.selected_product_id = product_id
        self._set_entry(self.form_code, product["code"])
        self._set_entry(self.form_name, product["name"])
        self._set_entry(self.form_category, product["category"] or "")
        self._set_entry(self.form_supplier, product["supplier"] or "")
        self.form_unit.set(product["unit"] or "boite")
        self._set_entry(self.form_purchase, str(product["purchase_price"]))
        self._set_entry(self.form_sale, str(product["sale_price"]))
        self._set_entry(self.form_stock, str(product["current_stock"]))
        self._set_entry(self.form_min, str(product["min_stock"]))
        self._set_entry(self.form_expiry, product["expiry_date"] or "")

    def _set_entry(self, entry: ttk.Entry, value: str) -> None:
        entry.delete(0, tk.END)
        entry.insert(0, value)

    def _add_product(self) -> None:
        try:
            payload = self._read_product_form_payload()
            db.add_product(payload)
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible d'ajouter ce produit.\n{exc}")
            return

        messagebox.showinfo("Succes", "Produit ajoute avec succes.")
        self._clear_product_form()
        self.refresh_all()

    def _update_product(self) -> None:
        if self.selected_product_id is None:
            messagebox.showwarning("Information", "Selectionnez un produit dans la liste avant modification.")
            return
        try:
            payload = self._read_product_form_payload()
            db.update_product(self.selected_product_id, payload)
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible de modifier ce produit.\n{exc}")
            return

        messagebox.showinfo("Succes", "Produit modifie avec succes.")
        self.refresh_all()

    def _delete_product(self) -> None:
        if self.selected_product_id is None:
            messagebox.showwarning("Information", "Selectionnez un produit dans la liste avant suppression.")
            return
        confirm = messagebox.askyesno("Confirmation", "Supprimer ce produit ?")
        if not confirm:
            return
        db.delete_product(self.selected_product_id)
        messagebox.showinfo("Succes", "Produit supprime.")
        self._clear_product_form()
        self.refresh_all()

    def _record_movement(self) -> None:
        if not self.current_product_options:
            messagebox.showwarning("Information", "Aucun produit disponible.")
            return

        label = self.mv_product.get().strip()
        product_map = {display: pid for pid, display in self.current_product_options}
        product_id = product_map.get(label)
        if product_id is None:
            messagebox.showerror("Erreur", "Selectionnez un produit valide.")
            return

        try:
            movement_type = self.mv_type.get().strip().upper()
            quantity = int(self.mv_qty.get().strip())
            reason = self.mv_reason.get().strip()
            movement_date = self.mv_date.get().strip() or date.today().isoformat()
            date.fromisoformat(movement_date)

            new_stock = db.record_movement(
                product_id=product_id,
                movement_type=movement_type,
                quantity=quantity,
                reason=reason,
                movement_date=movement_date,
            )
        except ValueError as exc:
            messagebox.showerror("Erreur", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible d'enregistrer le mouvement.\n{exc}")
            return

        messagebox.showinfo("Succes", f"Mouvement enregistre. Nouveau stock: {new_stock}")
        self.mv_qty.delete(0, tk.END)
        self.mv_reason.delete(0, tk.END)
        self.refresh_all()

    def refresh_dashboard(self) -> None:
        stats = db.fetch_dashboard_stats()
        self.metric_product_count.metric_value_label.config(text=str(int(stats["total_products"])))  # type: ignore[attr-defined]
        self.metric_total_units.metric_value_label.config(text=str(int(stats["total_units"])))  # type: ignore[attr-defined]
        self.metric_low_stock.metric_value_label.config(text=str(int(stats["low_stock_count"])))  # type: ignore[attr-defined]
        self.metric_total_value.metric_value_label.config(text=f"{float(stats['total_value']):,.0f}")  # type: ignore[attr-defined]

        categories = db.fetch_stock_by_category()
        cat_rows = [(row["category"], row["total_units"]) for row in categories]
        self._fill_tree(self.category_tree, cat_rows)

        low = db.fetch_low_stock(limit=20)
        low_rows = [(row["code"], row["name"], row["current_stock"], row["min_stock"]) for row in low]
        self._fill_tree(self.dashboard_low_tree, low_rows)

    def refresh_products_table(self) -> None:
        search = self.product_search_var.get().strip()
        low_only = self.low_only_var.get()
        products = db.fetch_products(search=search, low_stock_only=low_only)
        rows = [
            (
                row["id"],
                row["code"],
                row["name"],
                row["category"] or "",
                row["current_stock"],
                row["min_stock"],
                row["expiry_date"] or "",
            )
            for row in products
        ]
        self._fill_tree(self.product_tree, rows)

    def refresh_product_options(self) -> None:
        options = db.fetch_product_options()
        self.current_product_options = [(row["id"], row["label"]) for row in options]
        labels = [label for _, label in self.current_product_options]
        self.mv_product["values"] = labels
        if labels and self.mv_product.get() not in labels:
            self.mv_product.set(labels[0])

    def refresh_movements_history(self) -> None:
        history = db.fetch_recent_movements(limit=100)
        rows = [
            (
                row["code"],
                row["name"],
                row["movement_type"],
                row["quantity"],
                row["reason"] or "",
                row["movement_date"],
            )
            for row in history
        ]
        self._fill_tree(self.mv_tree, rows)

    def refresh_alerts(self) -> None:
        low = db.fetch_low_stock(limit=60)
        low_rows = [(row["code"], row["name"], row["current_stock"], row["min_stock"]) for row in low]
        self._fill_tree(self.alert_low_tree, low_rows)

        try:
            days = int(self.exp_days.get().strip() or "90")
        except ValueError:
            days = 90
            self.exp_days.set("90")

        expiring = db.fetch_expiring_products(days=days)
        exp_rows = [(row["code"], row["name"], row["expiry_date"], row["current_stock"]) for row in expiring]
        self._fill_tree(self.alert_exp_tree, exp_rows)

    def refresh_all(self) -> None:
        self.refresh_dashboard()
        self.refresh_products_table()
        self.refresh_product_options()
        self.refresh_movements_history()
        self.refresh_alerts()


if __name__ == "__main__":
    app = PharmaStockApp()
    app.mainloop()
