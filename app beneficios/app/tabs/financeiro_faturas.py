from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QLineEdit, QComboBox,
    QDateEdit, QHBoxLayout, QPushButton, QTableView, QMessageBox, QHeaderView, QLabel
)
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QDoubleValidator
from PySide6.QtSql import QSqlRelationalTableModel, QSqlRelation
from core.db import db_exists, DB_PATH
from core.utils import competencia_from_qdate, export_model_to_csv
from core.delegates import CurrencyDelegate, DateDelegate, StatusColorDelegate
import sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


class PageFinanceiroFaturas(QWidget):
    """
    Tabela: FinanceiroFaturas
    Campos: FatID, FornID (relacionado a Seguradora.Nome), Competencia, ValorCobrado, ValorPago,
            Vencimento, DataPagamento, Status
    """
    def __init__(self, host):
        super().__init__(host)
        self.host = host

        # --- Cadastro ---
        gb = QGroupBox("Cadastro — Fatura"); f = QFormLayout(gb)

        self.cb_forn = QComboBox()
        self.dt_comp = QDateEdit(); self.dt_comp.setCalendarPopup(True); self.dt_comp.setDate(QDate.currentDate())

        self.ed_val_cob = QLineEdit(); self.ed_val_cob.setPlaceholderText("Ex.: 1.234,56")
        self.ed_val_pag = QLineEdit(); self.ed_val_pag.setPlaceholderText("Ex.: 1.234,56 (opcional)")

        validator = QDoubleValidator(0.0, 999_999_999.99, 2)
        validator.setNotation(QDoubleValidator.StandardNotation)
        self.ed_val_cob.setValidator(validator)
        self.ed_val_pag.setValidator(validator)

        self.dt_venc = QDateEdit(); self.dt_venc.setCalendarPopup(True); self.dt_venc.setDate(QDate.currentDate())
        self.dt_pag  = QDateEdit(); self.dt_pag.setCalendarPopup(True); self.dt_pag.setDate(QDate())

        self.cb_status = QComboBox(); self.cb_status.addItems(["Em Aberto","Pago","Quitado","Cancelado"])
        self.cb_status.currentTextChanged.connect(self._auto_fill_pagamento)

        f.addRow("Seguradora:", self.cb_forn)
        f.addRow("Competência:", self.dt_comp)
        f.addRow("Valor Cobrado:", self.ed_val_cob)
        f.addRow("Valor Pago:", self.ed_val_pag)
        f.addRow("Vencimento:", self.dt_venc)
        f.addRow("Data Pagamento:", self.dt_pag)
        f.addRow("Status:", self.cb_status)
        btn_add = QPushButton("Adicionar Fatura"); btn_add.clicked.connect(self.adicionar_fatura); f.addRow(btn_add)

        # --- Filtros ---
        filt = QHBoxLayout()
        self.cb_filt_forn = QComboBox()
        self.cb_filt_status = QComboBox(); self.cb_filt_status.addItems(["(Todos)","Em Aberto","Pago","Quitado","Cancelado"])
        self.cb_filt_comp = QComboBox(); self.cb_filt_comp.addItem("(Todas)")
        self.dt_filt_de = QDateEdit(); self.dt_filt_de.setCalendarPopup(True); self.dt_filt_de.setDate(QDate.currentDate().addMonths(-2))
        self.dt_filt_ate= QDateEdit(); self.dt_filt_ate.setCalendarPopup(True); self.dt_filt_ate.setDate(QDate.currentDate().addMonths(2))
        self.ed_busca = QLineEdit(); self.ed_busca.setPlaceholderText("Busca (FatID, Competência, Status)")
        btn_apl = QPushButton("Aplicar filtro"); btn_apl.clicked.connect(self.apply_filter)
        btn_lim = QPushButton("Limpar filtro");  btn_lim.clicked.connect(self.clear_filter)
        filt.addWidget(QLabel("Seguradora:")); filt.addWidget(self.cb_filt_forn)
        filt.addWidget(QLabel("Status:"));     filt.addWidget(self.cb_filt_status)
        filt.addWidget(QLabel("Competência:"));filt.addWidget(self.cb_filt_comp)
        filt.addWidget(QLabel("Venc. de:"));   filt.addWidget(self.dt_filt_de)
        filt.addWidget(QLabel("até:"));        filt.addWidget(self.dt_filt_ate)
        filt.addWidget(self.ed_busca)
        filt.addStretch(1); filt.addWidget(btn_apl); filt.addWidget(btn_lim)

        # --- Tabela ---
        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        self.view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.view.setEditTriggers(QTableView.AllEditTriggers)

        # Delegates
        self.currency_delegate = CurrencyDelegate(self.view)
        self.date_delegate = DateDelegate(self.view)
        self.status_delegate = StatusColorDelegate(self.view)

        # --- Botões ---
        bot = QHBoxLayout()
        btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self.submit_changes)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self.revert_changes)
        btn_e_csv = QPushButton("Exportar CSV"); btn_e_csv.clicked.connect(lambda: export_model_to_csv(self, self.model, "financeiro_faturas_filtrado.csv"))
        btn_e_pdf = QPushButton("Exportar PDF"); btn_e_pdf.clicked.connect(self.export_pdf)
        bot.addStretch(1); bot.addWidget(btn_s); bot.addWidget(btn_r); bot.addWidget(btn_e_csv); bot.addWidget(btn_e_pdf)

        v = QVBoxLayout(self)
        v.addWidget(gb); v.addLayout(filt); v.addWidget(self.view); v.addLayout(bot)

    def on_show(self):
        self._load_Seguradora()
        self._load_competencias()
        self.refresh_model()

    # -------- Dados --------
    def _load_Seguradora(self):
        self.cb_forn.clear(); self.cb_filt_forn.clear(); self.cb_filt_forn.addItem("(Todos)", None)
        if not db_exists(): return
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT FornID, Nome FROM Seguradora ORDER BY Nome")
        rows = cur.fetchall(); conn.close()
        for fid, nome in rows:
            self.cb_forn.addItem(nome, fid)
            self.cb_filt_forn.addItem(nome, fid)

    def _load_competencias(self):
        self.cb_filt_comp.clear(); self.cb_filt_comp.addItem("(Todas)")
        if not db_exists(): return
        conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
        cur.execute("SELECT DISTINCT Competencia FROM FinanceiroFaturas ORDER BY Competencia DESC")
        rows = cur.fetchall(); conn.close()
        for (comp,) in rows:
            self.cb_filt_comp.addItem(comp)

    def refresh_model(self):
        filtro = self._current_filter_sql()
        self.model = QSqlRelationalTableModel(self)
        self.model.setTable("FinanceiroFaturas")
        self.model.setSort(self.model.fieldIndex("FatID"), Qt.DescendingOrder)
        self.model.setFilter(filtro)
        self.model.setRelation(self.model.fieldIndex("FornID"), QSqlRelation("Seguradora", "FornID", "Nome"))
        self.model.select()

        self.idx_valor_cob = self.model.fieldIndex("ValorCobrado")
        self.idx_valor_pag = self.model.fieldIndex("ValorPago")
        self.idx_venc      = self.model.fieldIndex("Vencimento")
        self.idx_dpag      = self.model.fieldIndex("DataPagamento")
        self.idx_status    = self.model.fieldIndex("Status")
        self.model.statusFieldIndex = self.idx_status

        self.view.setModel(self.model)
        self.view.setItemDelegateForColumn(self.idx_valor_cob, self.currency_delegate)
        self.view.setItemDelegateForColumn(self.idx_valor_pag, self.currency_delegate)
        self.view.setItemDelegateForColumn(self.idx_venc, self.date_delegate)
        self.view.setItemDelegateForColumn(self.idx_dpag, self.date_delegate)
        self.view.setItemDelegateForColumn(self.idx_status, self.status_delegate)
        self.view.resizeColumnsToContents()
        self.host.show_status("Faturas carregadas.")

    # -------- Inserção --------
    def adicionar_fatura(self):
        forn_id = self.cb_forn.currentData()
        if not forn_id: return QMessageBox.information(self, "Faturas", "Selecione uma Seguradora.")
        comp_str = competencia_from_qdate(self.dt_comp.date())
        vcob = self._to_float(self.ed_val_cob.text())
        if vcob <= 0: return QMessageBox.warning(self, "Faturas", "Valor cobrado deve ser maior que zero.")
        vpag = self._to_float(self.ed_val_pag.text()) if self.ed_val_pag.text().strip() else None
        venc = self._date_to_str(self.dt_venc)
        dpag = self._date_to_str(self.dt_pag) if (vpag or self.cb_status.currentText() in ("Pago","Quitado")) else None
        if venc and venc < f"{comp_str}-01": return QMessageBox.warning(self, "Faturas", "Vencimento não pode ser anterior à competência.")
        status = self.cb_status.currentText() or "Em Aberto"
        try:
            conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
            cur.execute("""INSERT INTO FinanceiroFaturas (FornID, Competencia, ValorCobrado, ValorPago, Vencimento, DataPagamento, Status)
                           VALUES (?,?,?,?,?,?,?)""", (forn_id, comp_str, vcob, vpag, venc, dpag, status))
            conn.commit(); conn.close()
            QMessageBox.information(self, "Faturas", "Fatura adicionada.")
            self.ed_val_cob.clear(); self.ed_val_pag.clear(); self.dt_pag.setDate(QDate()); self.cb_status.setCurrentIndex(0)
            self.refresh_model()
        except Exception as e:
            QMessageBox.critical(self, "Faturas", f"Erro ao salvar: {e}")

    # -------- Filtro --------
    def _current_filter_sql(self):
        filtros = []
        fid = self.cb_filt_forn.currentData()
        if fid: filtros.append(f"FornID = {int(fid)}")
        st = self.cb_filt_status.currentText()
        if st and st != "(Todos)": filtros.append(f"IFNULL(Status,'Em Aberto') = '{st}'")
        comp = self.cb_filt_comp.currentText()
        if comp and comp != "(Todas)": filtros.append(f"Competencia = '{comp}'")
        de = self.dt_filt_de.date().toString("yyyy-MM-dd"); ate = self.dt_filt_ate.date().toString("yyyy-MM-dd")
        if de: filtros.append(f"date(IFNULL(Vencimento,'1900-01-01')) >= date('{de}')")
        if ate: filtros.append(f"date(IFNULL(Vencimento,'2100-12-31')) <= date('{ate}')")
        txt = (self.ed_busca.text() or "").strip()
        if txt:
            conds = [f"Competencia LIKE '%{txt}%'", f"Status LIKE '%{txt}%'"]
            if txt.isdigit(): conds.append(f"FatID = {int(txt)}")
            filtros.append("(" + " OR ".join(conds) + ")")
        return " AND ".join(filtros) if filtros else ""

    def apply_filter(self): self.refresh_model()
    def clear_filter(self):
        self.cb_filt_forn.setCurrentIndex(0); self.cb_filt_status.setCurrentIndex(0); self.cb_filt_comp.setCurrentIndex(0)
        self.dt_filt_de.setDate(QDate.currentDate().addMonths(-2)); self.dt_filt_ate.setDate(QDate.currentDate().addMonths(2))
        self.ed_busca.clear(); self.refresh_model()

    # -------- Grid --------
    def submit_changes(self):
        if hasattr(self, "model") and not self.model.submitAll():
            QMessageBox.critical(self, "Faturas", "Falha ao salvar alterações.")
        else:
            QMessageBox.information(self, "Faturas", "Alterações salvas.")

    def revert_changes(self):
        if hasattr(self, "model"): self.model.revertAll()

    # -------- Exportação PDF --------
    def export_pdf(self):
        try:
            dados = []
            idx_fatid = self.model.fieldIndex("FatID")
            idx_forn  = self.model.fieldIndex("FornID")
            idx_comp  = self.model.fieldIndex("Competencia")
            idx_vcob  = self.model.fieldIndex("ValorCobrado")
            idx_vpag  = self.model.fieldIndex("ValorPago")
            idx_status= self.model.fieldIndex("Status")
            for row in range(self.model.rowCount()):
                dados.append({
                    "FatID": self.model.data(self.model.index(row, idx_fatid)),
                    "Seguradora": self.model.data(self.model.index(row, idx_forn)),  # Nome via relação
                    "Competencia": self.model.data(self.model.index(row, idx_comp)) or "",
                    "ValorCobrado": float(self.model.data(self.model.index(row, idx_vcob)) or 0),
                    "ValorPago": float(self.model.data(self.model.index(row, idx_vpag)) or 0),
                    "Status": self.model.data(self.model.index(row, idx_status)) or "",
                })
            arquivo_pdf = "relatorio_faturas.pdf"
            c = canvas.Canvas(arquivo_pdf, pagesize=A4)
            w, h = A4; y = h - 40
            total_cobrado = sum(d["ValorCobrado"] for d in dados)
            total_pago = sum(d["ValorPago"] for d in dados)
            def brl(v): s=f"{v:,.2f}"; return "R$ "+s.replace(",", "X").replace(".", ",").replace("X",".")
            c.setFont("Helvetica-Bold",14); c.drawString(40,y,"Relatório Mensal - Financeiro Faturas"); y-=22
            c.setFont("Helvetica",11); c.drawString(40,y,f"Total Cobrado: {brl(total_cobrado)}"); y-=16
            c.drawString(40,y,f"Total Pago:    {brl(total_pago)}"); y-=24
            c.setFont("Helvetica-Bold",11); c.drawString(40,y,"Detalhes:"); y-=16
            c.setFont("Helvetica",9)
            for d in dados:
                linha=f"{d['FatID']} | {d['Seguradora']} | {d['Competencia']} | {brl(d['ValorCobrado'])} | {brl(d['ValorPago'])} | {d['Status']}"
                c.drawString(40,y,linha); y-=12
                if y<40: c.showPage(); y=h-40; c.setFont("Helvetica",9)
            c.save()
            QMessageBox.information(self,"Exportar PDF",f"Relatório gerado: {arquivo_pdf}")
        except Exception as e:
            QMessageBox.critical(self,"Exportar PDF",f"Falha ao gerar PDF: {e}")

    # -------- Helpers --------
    @staticmethod
    def _to_float(txt): txt=(txt or "").strip().replace(".","").replace(",","."); return float(txt) if txt else 0.0
    @staticmethod
    def _date_to_str(dte): d=dte.date(); return d.toString("yyyy-MM-dd") if d.isValid() and not d.isNull() else None
    def _auto_fill_pagamento(self,status): self.dt_pag.setDate(QDate.currentDate() if status in("Pago","Quitado") else QDate())
