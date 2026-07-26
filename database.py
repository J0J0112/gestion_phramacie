from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path("data/pharmacie_stock.db")


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT,
                supplier TEXT,
                unit TEXT NOT NULL DEFAULT 'boite',
                purchase_price REAL NOT NULL DEFAULT 0,
                sale_price REAL NOT NULL DEFAULT 0,
                current_stock INTEGER NOT NULL DEFAULT 0,
                min_stock INTEGER NOT NULL DEFAULT 0,
                expiry_date TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS stock_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                movement_type TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                reason TEXT,
                movement_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(product_id) REFERENCES products(id)
            )
            """
        )
        conn.commit()


def seed_example_data() -> None:
    with closing(get_connection()) as conn:
        existing = conn.execute("SELECT COUNT(*) AS total FROM products").fetchone()
        if existing and existing["total"] > 0:
            return

        samples = [
            (
                "PARA500",
                "Paracetamol 500mg",
                "Douleur",
                "SantePlus",
                "boite",
                800,
                1200,
                80,
                20,
                "2027-12-31",
            ),
            (
                "VITC1000",
                "Vitamine C 1000mg",
                "Supplement",
                "BioLab",
                "boite",
                1500,
                2400,
                50,
                15,
                "2028-03-15",
            ),
            (
                "AMOX500",
                "Amoxicilline 500mg",
                "Antibiotique",
                "PharmaMed",
                "boite",
                3500,
                5000,
                10,
                12,
                "2026-10-10",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO products (
                code, name, category, supplier, unit, purchase_price, sale_price,
                current_stock, min_stock, expiry_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            samples,
        )
        conn.commit()


def fetch_dashboard_stats() -> sqlite3.Row:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                COUNT(*) AS total_products,
                COALESCE(SUM(current_stock), 0) AS total_units,
                COALESCE(SUM(current_stock * purchase_price), 0) AS total_value,
                COALESCE(SUM(CASE WHEN current_stock <= min_stock THEN 1 ELSE 0 END), 0) AS low_stock_count
            FROM products
            """
        ).fetchone()


def fetch_stock_by_category() -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                CASE WHEN category IS NULL OR TRIM(category) = '' THEN 'Sans categorie' ELSE category END AS category,
                SUM(current_stock) AS total_units
            FROM products
            GROUP BY category
            ORDER BY total_units DESC
            """
        ).fetchall()


def fetch_products(search: str = "", low_stock_only: bool = False) -> list[sqlite3.Row]:
    query = """
        SELECT
            id,
            code,
            name,
            category,
            supplier,
            unit,
            purchase_price,
            sale_price,
            current_stock,
            min_stock,
            expiry_date
        FROM products
        WHERE 1=1
    """
    params: list[object] = []

    if search.strip():
        query += " AND (code LIKE ? OR name LIKE ? OR category LIKE ?)"
        token = f"%{search.strip()}%"
        params.extend([token, token, token])

    if low_stock_only:
        query += " AND current_stock <= min_stock"

    query += " ORDER BY name ASC"

    with closing(get_connection()) as conn:
        return conn.execute(query, params).fetchall()


def fetch_product_by_id(product_id: int) -> sqlite3.Row | None:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                id,
                code,
                name,
                category,
                supplier,
                unit,
                purchase_price,
                sale_price,
                current_stock,
                min_stock,
                expiry_date
            FROM products
            WHERE id = ?
            """,
            (product_id,),
        ).fetchone()


def fetch_product_options() -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                id,
                code || ' - ' || name AS label
            FROM products
            ORDER BY name ASC
            """
        ).fetchall()


def add_product(payload: dict[str, object]) -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            """
            INSERT INTO products (
                code, name, category, supplier, unit, purchase_price, sale_price,
                current_stock, min_stock, expiry_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["code"],
                payload["name"],
                payload.get("category", ""),
                payload.get("supplier", ""),
                payload.get("unit", "boite"),
                payload.get("purchase_price", 0),
                payload.get("sale_price", 0),
                payload.get("current_stock", 0),
                payload.get("min_stock", 0),
                payload.get("expiry_date"),
            ),
        )
        conn.commit()


def update_product(product_id: int, payload: dict[str, object]) -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            """
            UPDATE products
            SET
                code = ?,
                name = ?,
                category = ?,
                supplier = ?,
                unit = ?,
                purchase_price = ?,
                sale_price = ?,
                current_stock = ?,
                min_stock = ?,
                expiry_date = ?
            WHERE id = ?
            """,
            (
                payload["code"],
                payload["name"],
                payload.get("category", ""),
                payload.get("supplier", ""),
                payload.get("unit", "boite"),
                payload.get("purchase_price", 0),
                payload.get("sale_price", 0),
                payload.get("current_stock", 0),
                payload.get("min_stock", 0),
                payload.get("expiry_date"),
                product_id,
            ),
        )
        conn.commit()


def delete_product(product_id: int) -> None:
    with closing(get_connection()) as conn:
        conn.execute("DELETE FROM stock_movements WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()


def fetch_low_stock(limit: int = 25) -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                code,
                name,
                current_stock,
                min_stock
            FROM products
            WHERE current_stock <= min_stock
            ORDER BY (min_stock - current_stock) DESC, name ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def fetch_expiring_products(days: int = 90) -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                code,
                name,
                expiry_date,
                current_stock
            FROM products
            WHERE expiry_date IS NOT NULL
              AND TRIM(expiry_date) != ''
              AND DATE(expiry_date) <= DATE('now', ?)
            ORDER BY DATE(expiry_date) ASC
            """,
            (f"+{days} days",),
        ).fetchall()


def fetch_recent_movements(limit: int = 50) -> list[sqlite3.Row]:
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                sm.id,
                p.code,
                p.name,
                sm.movement_type,
                sm.quantity,
                sm.reason,
                sm.movement_date
            FROM stock_movements sm
            JOIN products p ON p.id = sm.product_id
            ORDER BY sm.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def record_movement(
    product_id: int,
    movement_type: str,
    quantity: int,
    reason: str,
    movement_date: str,
) -> int:
    movement_type = movement_type.upper().strip()
    if quantity <= 0:
        raise ValueError("La quantite doit etre superieure a 0.")

    with closing(get_connection()) as conn:
        row = conn.execute(
            "SELECT current_stock FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()

        if row is None:
            raise ValueError("Produit introuvable.")

        current_stock = int(row["current_stock"])

        if movement_type == "ENTREE":
            new_stock = current_stock + quantity
        elif movement_type == "SORTIE":
            if quantity > current_stock:
                raise ValueError("Stock insuffisant pour cette sortie.")
            new_stock = current_stock - quantity
        elif movement_type == "AJUSTEMENT":
            new_stock = quantity
        else:
            raise ValueError("Type de mouvement invalide.")

        conn.execute(
            "UPDATE products SET current_stock = ? WHERE id = ?",
            (new_stock, product_id),
        )
        conn.execute(
            """
            INSERT INTO stock_movements (
                product_id, movement_type, quantity, reason, movement_date
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (product_id, movement_type, quantity, reason.strip(), movement_date),
        )
        conn.commit()

    return new_stock
