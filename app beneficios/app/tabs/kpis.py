from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
import sqlite3
from core.db import DB_PATH
from core.db import db_exists
from core.utils import human_money

class PageKPIs(QWidget):
    """KPIs rápidos com base nas tabelas principais."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.lbl_colabs = QLabel("Colaboradores ativos: -")
        self.lbl_adesoes = QLabel("Adesões por tipo: -")
        self.lbl_faturas = QLabel("Faturas em aberto: -")
        btn = QPushButton("Atualizar KPIs"); btn.clicked.connect(self.update_kpis)

        v = QVBoxLayout(self)
        v.addWidget(self.lbl_colabs); v.addWidget(self.lbl_adesoes); v.addWidget(self.lbl_faturas)
        v.addSpacing(10); v.addWidget(btn); v.addStretch(1)

    def on_show(self):
        self.update_kpis()

    def update_kpis(self):
        if not db_exists():
            self.lbl_colabs.setText("Colaboradores ativos: (sem banco)")
            self.lbl_adesoes.setText("Adesões por tipo: -")
            self.lbl_faturas.setText("Faturas em aberto: -")
            return
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Colaboradores WHERE IFNULL(Status,'Ativo')='Ativo'")
        colabs = cur.fetchone()[0] or 0
        cur.execute("SELECT Tipo, COUNT(*) FROM BeneficiosAdesoes GROUP BY Tipo")
        ades = cur.fetchall(); ades_s = ", ".join([f"{t}:{q}" for t, q in ades]) if ades else "(sem dados)"
        cur.execute("""
            SELECT Competencia, SUM(ValorCobrado - IFNULL(ValorPago,0))
            FROM FinanceiroFaturas
            WHERE IFNULL(Status,'Em Aberto')='Em Aberto'
            GROUP BY Competencia
            ORDER BY Competencia
        """)
        ftrs = cur.fetchall(); conn.close()
        ftrs_s = ", ".join([f"{c}: {human_money(v)}" for c, v in ftrs]) if ftrs else "(sem dados)"
        self.lbl_colabs.setText(f"Colaboradores ativos: {colabs}")
        self.lbl_adesoes.setText(f"Adesões por tipo: {ades_s}")
        self.lbl_faturas.setText(f"Faturas em aberto: {ftrs_s}")
        self.host.show_status("KPIs atualizados.")