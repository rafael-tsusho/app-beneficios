import os, csv, sqlite3
from datetime import date
from calendar import monthrange
from typing import Tuple
from PySide6.QtWidgets import QFileDialog, QMessageBox
from .db import OUTPUT_DIR, DB_PATH

def month_bounds(competencia: str) -> Tuple[date, date]:
    y, m = [int(x) for x in competencia.split("-")]
    last = monthrange(y, m)[1]
    return date(y, m, 1), date(y, m, last)

def competencia_from_qdate(qdate) -> str:
    return f"{qdate.year():04d}-{qdate.month():02d}"

def human_money(v) -> str:
    try:
        return f"R$ {float(v or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return str(v)

def limpa_cpf(cpf: str) -> str:
    return "".join(ch for ch in str(cpf or "") if ch.isdigit())

def limpa_cnpj(cnpj: str) -> str:
    return "".join(ch for ch in str(cnpj or "") if ch.isdigit())

def export_model_to_csv(parent, model, default_name: str):
    path, _ = QFileDialog.getSaveFileName(
        parent, "Salvar CSV", os.path.join(OUTPUT_DIR, default_name), "CSV (*.csv)"
    )
    if not path:
        return
    try:
        sql = f"SELECT * FROM {model.tableName()}"
        if model.filter():
            sql += " WHERE " + model.filter()
        sql += " ORDER BY 1"  # ordem simples pelo 1º campo
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute(sql); rows = cur.fetchall(); headers = [d[0] for d in cur.description]
        conn.close()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(headers); w.writerows(rows)
        QMessageBox.information(parent, "Exportar CSV", f"CSV exportado: {path}")
    except Exception as e:
        QMessageBox.critical(parent, "Exportar CSV", f"Erro: {e}")