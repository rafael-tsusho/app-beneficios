# -*- coding: utf-8 -*-
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QGroupBox, QGridLayout,
    QTableWidget, QTableWidgetItem, QHBoxLayout, QPushButton, QComboBox
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView
import sqlite3
import tempfile
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from core.db import DB_PATH


class PageDashboard(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host

        self._tmp_chart_file = None
        self._last_fig_status = None
        self._last_fig_evolucao = None
        self._has_chart_data = False

        main = QVBoxLayout(self)

        # ------------ Barra de ações / Filtros ------------
        top = QHBoxLayout()
        top.addWidget(QLabel("Competência:"))
        self.cb_comp = QComboBox()
        self.cb_comp.addItem("(Todas)")
        self.cb_comp.currentIndexChanged.connect(self._refresh_all)
        top.addWidget(self.cb_comp)

        top.addWidget(QLabel("Seguradora:"))
        self.cb_forn = QComboBox()
        self.cb_forn.addItem("(Todos)")
        self.cb_forn.currentIndexChanged.connect(self._refresh_all)
        top.addWidget(self.cb_forn)

        top.addStretch(1)

        self.btn_refresh = QPushButton("Atualizar")
        self.btn_refresh.clicked.connect(self._refresh_all)
        top.addWidget(self.btn_refresh)

        self.btn_export_png = QPushButton("Exportar Gráfico (PNG)")
        self.btn_export_png.clicked.connect(self._export_chart_png)
        top.addWidget(self.btn_export_png)

        self.btn_export_html = QPushButton("Exportar Gráfico (HTML)")
        self.btn_export_html.clicked.connect(self._export_chart_html)
        top.addWidget(self.btn_export_html)

        self.btn_export_pdf = QPushButton("Exportar Dashboard (PDF)")
        self.btn_export_pdf.clicked.connect(self._export_dashboard_pdf)
        top.addWidget(self.btn_export_pdf)

        main.addLayout(top)

        # ------------------------- KPIs -------------------------
        gb_kpi = QGroupBox("Indicadores Financeiros")
        grid = QGridLayout(gb_kpi)

        self.lbl_total_faturas = QLabel("0")
        self.lbl_total_cobrado = QLabel("R$ 0,00")
        self.lbl_total_pago = QLabel("R$ 0,00")
        self.lbl_percent_quitado = QLabel("0%")
        self.lbl_saldo = QLabel("R$ 0,00")

        for lbl in (
            self.lbl_total_faturas, self.lbl_total_cobrado,
            self.lbl_total_pago, self.lbl_percent_quitado, self.lbl_saldo
        ):
            self._style_kpi(lbl)

        grid.addWidget(QLabel("Total de Faturas:"), 0, 0); grid.addWidget(self.lbl_total_faturas, 0, 1)
        grid.addWidget(QLabel("Total Cobrado:"),    1, 0); grid.addWidget(self.lbl_total_cobrado, 1, 1)
        grid.addWidget(QLabel("Total Pago:"),       2, 0); grid.addWidget(self.lbl_total_pago, 2, 1)
        grid.addWidget(QLabel("% Quitado:"),        3, 0); grid.addWidget(self.lbl_percent_quitado, 3, 1)
        grid.addWidget(QLabel("Saldo:"),            4, 0); grid.addWidget(self.lbl_saldo, 4, 1)

        # ----------------- Gráfico por Status ------------------
        gb_chart = QGroupBox("Distribuição por Status")
        chart_layout = QVBoxLayout(gb_chart)
        self.chart_view = QWebEngineView()
        chart_layout.addWidget(self.chart_view)

        # ----------------- Gráfico Evolução Mensal ------------
        gb_evolucao = QGroupBox("Evolução Mensal (Cobrado x Pago)")
        evolucao_layout = QVBoxLayout(gb_evolucao)
        self.evolucao_view = QWebEngineView()
        evolucao_layout.addWidget(self.evolucao_view)

        # -------------------- Últimas Faturas ------------------
        gb_last = QGroupBox("Últimas Faturas")
        last_layout = QVBoxLayout(gb_last)
        self.tbl_last = QTableWidget(0, 3)
        self.tbl_last.setHorizontalHeaderLabels(["Seguradora", "Competência", "Status"])
        self.tbl_last.horizontalHeader().setStretchLastSection(True)
        last_layout.addWidget(self.tbl_last)

        # Montagem
        main.addWidget(gb_kpi)
        main.addWidget(gb_chart)
        main.addWidget(gb_evolucao)
        main.addWidget(gb_last)

    def on_show(self):
        self._load_competencias()
        self._load_Seguradora()
        self._refresh_all()

    def _load_competencias(self):
        self.cb_comp.blockSignals(True)
        self.cb_comp.clear()
        self.cb_comp.addItem("(Todas)")
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT DISTINCT Competencia FROM FinanceiroFaturas ORDER BY Competencia DESC")
        for (comp,) in cur.fetchall():
            self.cb_comp.addItem(comp)
        conn.close()
        self.cb_comp.blockSignals(False)

    def _load_Seguradora(self):
        self.cb_forn.blockSignals(True)
        self.cb_forn.clear()
        self.cb_forn.addItem("(Todos)")
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT FornID, Nome FROM Seguradora ORDER BY Nome")
        for fid, nome in cur.fetchall():
            self.cb_forn.addItem(nome, fid)
        conn.close()
        self.cb_forn.blockSignals(False)

    def _refresh_all(self):
        self._load_kpis()
        self._load_chart_status()
        self._load_chart_evolucao()
        self._load_last_faturas()
        self.host.show_status("Dashboard atualizado.")

    def _current_comp(self):
        txt = self.cb_comp.currentText()
        return txt if txt != "(Todas)" else None

    def _current_forn(self):
        return self.cb_forn.currentData() if self.cb_forn.currentIndex() > 0 else None

    # ---------------- KPIs ----------------
    def _load_kpis(self):
        comp = self._current_comp()
        forn = self._current_forn()
        filtros = []
        params = []
        if comp:
            filtros.append("Competencia = ?")
            params.append(comp)
        if forn:
            filtros.append("FornID = ?")
            params.append(forn)
        where = "WHERE " + " AND ".join(filtros) if filtros else ""
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*), SUM(ValorCobrado), SUM(IFNULL(ValorPago,0)) FROM FinanceiroFaturas {where}", params)
        total, cobrado, pago = cur.fetchone() or (0, 0, 0)
        cur.execute(f"SELECT COUNT(*) FROM FinanceiroFaturas {where + (' AND ' if where else 'WHERE ')} Status IN ('Pago','Quitado')", params)
        quitadas = (cur.fetchone() or (0,))[0]
        conn.close()
        percent = (quitadas / total * 100) if total else 0
        saldo = (cobrado or 0) - (pago or 0)
        self.lbl_total_faturas.setText(str(total))
        self.lbl_total_cobrado.setText(self._brl(cobrado or 0))
        self.lbl_total_pago.setText(self._brl(pago or 0))
        self.lbl_percent_quitado.setText(f"{percent:.1f}%")
        self.lbl_saldo.setText(self._brl(saldo))
        cor = "#B00020" if saldo > 0 else "#2E7D32"
        self.lbl_saldo.setStyleSheet(f"font-size:18px;font-weight:bold;color:{cor};")

    # ---------------- Gráfico Status ----------------
    def _load_chart_status(self):
        comp = self._current_comp()
        forn = self._current_forn()
        filtros = []
        params = []
        if comp:
            filtros.append("Competencia = ?")
            params.append(comp)
        if forn:
            filtros.append("FornID = ?")
            params.append(forn)
        where = "WHERE " + " AND ".join(filtros) if filtros else ""
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute(f"SELECT Status, COUNT(*) FROM FinanceiroFaturas {where} GROUP BY Status", params)
        rows = cur.fetchall()
        conn.close()
        if not rows:
            self.chart_view.setHtml("<h3 style='text-align:center;color:#666;'>Nenhum dado para gráfico</h3>")
            self._last_fig_status = None
            return
        import plotly.express as px
        statuses = [r[0] for r in rows]
        counts = [r[1] for r in rows]
        titulo = "Status das Faturas"
        fig = px.pie(names=statuses, values=counts, title=titulo)
        self._last_fig_status = fig
        html = fig.to_html(include_plotlyjs='cdn')
        self.chart_view.setHtml(html)

    # ---------------- Gráfico Evolução ----------------
    def _load_chart_evolucao(self):
        forn = self._current_forn()
        filtros = []
        params = []
        if forn:
            filtros.append("FornID = ?")
            params.append(forn)
        where = "WHERE " + " AND ".join(filtros) if filtros else ""
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute(f"""
            SELECT Competencia, SUM(ValorCobrado), SUM(IFNULL(ValorPago,0))
            FROM FinanceiroFaturas {where}
            GROUP BY Competencia ORDER BY Competencia
        """, params)
        rows = cur.fetchall()
        conn.close()
        if not rows:
            self.evolucao_view.setHtml("<h3 style='text-align:center;color:#666;'>Nenhum dado para evolução</h3>")
            self._last_fig_evolucao = None
            return
        import plotly.graph_objects as go
        comps = [r[0] for r in rows]
        cobrado = [r[1] for r in rows]
        pago = [r[2] for r in rows]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=comps, y=cobrado, mode='lines+markers', name='Cobrado'))
        fig.add_trace(go.Scatter(x=comps, y=pago, mode='lines+markers', name='Pago'))
        fig.update_layout(title="Evolução Mensal", xaxis_title="Competência", yaxis_title="Valor (R$)")
        self._last_fig_evolucao = fig
        html = fig.to_html(include_plotlyjs='cdn')
        self.evolucao_view.setHtml(html)

    # ---------------- Últimas Faturas ----------------
    def _load_last_faturas(self):
        comp = self._current_comp()
        forn = self._current_forn()
        filtros = []
        params = []
        if comp:
            filtros.append("f.Competencia = ?")
            params.append(comp)
        if forn:
            filtros.append("f.FornID = ?")
            params.append(forn)
        where = "WHERE " + " AND ".join(filtros) if filtros else ""
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute(f"""
            SELECT forn.Nome, f.Competencia, f.Status
            FROM FinanceiroFaturas f
            JOIN Seguradora forn ON forn.FornID = f.FornID
            {where}
            ORDER BY f.FatID DESC LIMIT 5
        """, params)
        rows = cur.fetchall()
        conn.close()
        self.tbl_last.setRowCount(len(rows) if rows else 1)
        if not rows:
            item = QTableWidgetItem("Sem registros")
            item.setTextAlignment(Qt.AlignCenter)
            self.tbl_last.setItem(0, 0, item)
            self.tbl_last.setSpan(0, 0, 1, 3)
            return
        for i, (forn, comp, status) in enumerate(rows):
            self.tbl_last.setItem(i, 0, QTableWidgetItem(forn))
            self.tbl_last.setItem(i, 1, QTableWidgetItem(comp))
            self.tbl_last.setItem(i, 2, QTableWidgetItem(status))

    # ---------------- Exportações ----------------
    def _export_chart_png(self):
        if self._last_fig_status:
            self._last_fig_status.write_image("grafico_status.png", scale=2)
        if self._last_fig_evolucao:
            self._last_fig_evolucao.write_image("grafico_evolucao.png", scale=2)
        self.host.show_status("Gráficos exportados como PNG.")

    def _export_chart_html(self):
        if self._last_fig_status:
            with open("grafico_status.html", "w", encoding="utf-8") as f:
                f.write(self._last_fig_status.to_html(include_plotlyjs='cdn'))
        if self._last_fig_evolucao:
            with open("grafico_evolucao.html", "w", encoding="utf-8") as f:
                f.write(self._last_fig_evolucao.to_html(include_plotlyjs='cdn'))
        self.host.show_status("Gráficos exportados como HTML.")

    def _export_dashboard_pdf(self):
        try:
            c = canvas.Canvas("dashboard.pdf", pagesize=A4)
            w, h = A4
            y = h - 40
            c.setFont("Helvetica-Bold", 14)
            c.drawString(40, y, "Relatório do Dashboard"); y -= 30
            c.setFont("Helvetica", 11)
            c.drawString(40, y, f"Total Faturas: {self.lbl_total_faturas.text()}"); y -= 16
            c.drawString(40, y, f"Total Cobrado: {self.lbl_total_cobrado.text()}"); y -= 16
            c.drawString(40, y, f"Total Pago: {self.lbl_total_pago.text()}"); y -= 16
            c.drawString(40, y, f"% Quitado: {self.lbl_percent_quitado.text()}"); y -= 16
            c.drawString(40, y, f"Saldo: {self.lbl_saldo.text()}"); y -= 30
            c.drawString(40, y, "Gráficos exportados separadamente (PNG/HTML)."); y -= 16
            c.save()
            self.host.show_status("Dashboard exportado para PDF (dashboard.pdf).")
        except Exception as e:
            self.host.show_status(f"Erro ao gerar PDF: {e}")

    # ---------------- Helpers ----------------
    def _style_kpi(self, lbl):
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setStyleSheet("font-size:18px;font-weight:bold;color:#333;")

    @staticmethod
    def _brl(v):
        s = f"{(v or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {s}"
