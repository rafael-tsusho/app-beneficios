from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QComboBox, QLineEdit, QDateEdit,
    QPushButton, QTableView, QHBoxLayout, QMessageBox
)
from core.db import create_table_model, sql_conn

class PageApolices(QWidget):
    """Cadastro e lista de Apólices (Vida) ligadas a Seguradora e Corretora."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)
        gb = QGroupBox("Cadastro — Apólice", self); f = QFormLayout(gb)

        self.cb_forn = QComboBox()        # Seguradora
        self.in_numero = QLineEdit()
        self.cb_tipo = QComboBox(); self.cb_tipo.addItems(["Vida"])
        self.dt_ini = QDateEdit(); self.dt_ini.setCalendarPopup(True)
        self.dt_fim = QDateEdit(); self.dt_fim.setCalendarPopup(True)
        self.cb_corretora = QComboBox()
        self.cb_status = QComboBox(); self.cb_status.addItems(["Ativa","Encerrada"])

        f.addRow("Seguradora:", self.cb_forn); f.addRow("Número:", self.in_numero)
        f.addRow("Tipo:", self.cb_tipo); f.addRow("Vigência inicial:", self.dt_ini)
        f.addRow("Vigência final:", self.dt_fim); f.addRow("Corretora:", self.cb_corretora)
        f.addRow("Status:", self.cb_status)
        btn = QPushButton("Adicionar Apólice"); btn.clicked.connect(self._salvar); f.addRow(btn)

        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        bot = QHBoxLayout(); btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self._submit)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self._revert)
        bot.addStretch(1); bot.addWidget(btn_s); bot.addWidget(btn_r)

        v.addWidget(gb); v.addWidget(self.view); v.addLayout(bot)

    def on_show(self):
        self._load_fornecedores()
        self.refresh_model()

    def _load_fornecedores(self):
        try:
            conn = sql_conn(); cur = conn.cursor()
            cur.execute("SELECT FornID, Nome FROM Fornecedores WHERE Tipo='Seguradora' AND IFNULL(Status,'Ativo')='Ativo' ORDER BY Nome")
            segs = cur.fetchall()
            cur.execute("SELECT FornID, Nome FROM Fornecedores WHERE Tipo='Corretora' AND IFNULL(Status,'Ativo')='Ativo' ORDER BY Nome")
            cors = cur.fetchall(); conn.close()
            self.cb_forn.clear(); self.cb_corretora.clear(); self.cb_corretora.addItem("(nenhuma)", None)
            for fid, nome in segs: self.cb_forn.addItem(nome, fid)
            for fid, nome in cors: self.cb_corretora.addItem(nome, fid)
        except Exception as e:
            self.host.show_status(f"Falha ao carregar fornecedores: {e}")

    def refresh_model(self):
        self.model = create_table_model(self, "Apolices", sort_field="ApoliceID", sort_order=Qt.DescendingOrder)
        self.view.setModel(self.model); self.view.resizeColumnsToContents()
        self.host.show_status("Apólices carregadas.")

    def _salvar(self):
        forn_id = self.cb_forn.currentData()
        numero = self.in_numero.text().strip()
        if not forn_id or not numero:
            QMessageBox.information(self, "Apólice", "Seguradora e Número são obrigatórios."); return
        tipo = self.cb_tipo.currentText()
        ini = self.dt_ini.date().toString('yyyy-MM-dd') if self.dt_ini.date().isValid() else None
        fim = self.dt_fim.date().toString('yyyy-MM-dd') if self.dt_fim.date().isValid() else None
        corretora_id = self.cb_corretora.currentData()
        status = self.cb_status.currentText() or 'Ativa'
        try:
            conn = sql_conn(); cur = conn.cursor()
            cur.execute("""
                INSERT INTO Apolices (FornID, Numero, Tipo, VigenciaIni, VigenciaFim, CorretoraID, Status)
                VALUES (?,?,?,?,?,?,?)
            """, (forn_id, numero, tipo, ini, fim, corretora_id, status))
            conn.commit(); conn.close()
            self.host.show_status("Apólice salva.")
            self.refresh_model()
            self.in_numero.clear(); self.cb_tipo.setCurrentIndex(0); self.cb_status.setCurrentIndex(0)
            self.dt_ini.setDate(QDate.currentDate()); self.dt_fim.setDate(QDate())
        except Exception as e:
            QMessageBox.critical(self, "Apólice", f"Erro ao salvar: {e}")

    def _submit(self):
        if hasattr(self, 'model') and not self.model.submitAll():
            QMessageBox.critical(self, "Apólices", "Falha ao salvar alterações.")
        else:
            self.host.show_status("Alterações salvas (Apólices).")

    def _revert(self):
        if hasattr(self, 'model'):
            self.model.revertAll(); self.host.show_status("Alterações revertidas (Apólices).")