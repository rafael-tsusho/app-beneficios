import os, sqlite3
from typing import Optional
from PySide6.QtSql import QSqlDatabase, QSqlTableModel
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

HERE = os.path.abspath(os.path.dirname(__file__))
BASE_DIR = os.path.abspath(os.path.join(HERE, os.pardir))
DB_PATH = os.path.join(BASE_DIR, "beneficios.db")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

def ensure_dirs():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

def db_exists() -> bool:
    return os.path.exists(DB_PATH)

# ---- Conexão QtSql (para QSqlTableModel) ----
def get_db() -> QSqlDatabase:
    cn = "qt_sql_beneficios"
    if QSqlDatabase.contains(cn):
        db = QSqlDatabase.database(cn)
        if db.isOpen():
            return db
    db = QSqlDatabase.addDatabase("QSQLITE", cn)
    db.setDatabaseName(DB_PATH)
    if db_exists():
        if not db.open():
            QMessageBox.warning(None, "Banco", "Não foi possível abrir o banco SQLite.")
    return db

# ---- Conexão sqlite3 (para INSERTs/consultas pontuais) ----
def sql_conn():
    if not db_exists():
        raise FileNotFoundError("Banco não encontrado. Rode o setup_inicial.py.")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def create_table_model(parent, table: str, sort_field: Optional[str] = None,
                       sort_order: Qt.SortOrder = Qt.DescendingOrder,
                       filter_sql: Optional[str] = None) -> QSqlTableModel:
    db = get_db()
    model = QSqlTableModel(parent, db)
    model.setTable(table)
    model.setEditStrategy(QSqlTableModel.OnManualSubmit)
    if filter_sql:
        model.setFilter(filter_sql)
    if sort_field:
        idx = model.fieldIndex(sort_field)
        if idx >= 0:
            model.setSort(idx, sort_order)
    model.select()
    return model