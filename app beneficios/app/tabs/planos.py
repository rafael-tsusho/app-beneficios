from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QComboBox, QLineEdit, QSpinBox,
    QDateEdit, QPushButton, QTableView, QHBoxLayout, QMessageBox
)
from core.db import create_table_model, sql_conn
from core.utils import human_money

class PagePlanos(QWidget):
    """Cadastro e lista de Planos (Operadoras)."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)
        gb = QGroupBox("Cadastro — Plano", self); f = QFormLayout(gb)

        self.cb_forn = QComboBox()
        self.cb_tipo = QComboBox(); self.cb_tipo.addItems(["Saude","Odonto"])
        self.in_produto = QLineEdit()
        self.in_ans = QLineEdit()
        self.cb_acom = QComboBox(); self.cb_acom.addItems(["","enfermaria","apartamento"])
        self.in_copart = QLineEdit(); self.in_franquia = QLineEdit()
        self.sp_car = QSpinBox(); self.sp_car.setRange(0, 365)
        self.dt_ini = QDateEdit(); self.dt_ini.setCalendarPopup(True)
        self.dt_fim = QDateEdit(); self.dt_fim.setCalendarPopup(True)
        self.in_regras = QLineEdit()

        f.addRow("Operadora:", self.cb_forn); f.addRow("Tipo:", self.cb_tipo); f.addRow("Produto:", self.in_produto)
        f.addRow("Código ANS:", self.in_ans); f.addRow("Acomodação:", self.cb_acom)
        f.addRow("Coparticipação:", self.in_copart); f.addRow("Franquia:", self.in_franquia)
        f.addRow("Carência (dias):", self.sp_car); f.addRow("Vigência inicial:", self.dt_ini)
        f.addRow("Vigência final:", self.dt_fim); f.addRow("Regras Elegibilidade:", self.in_regras)

        btn_add = QPushButton("Adicionar Plano"); btn_add.clicked.connect(self._salvar)
        f.addRow(btn_add)

        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        bot = QHBoxLayout(); btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self._submit)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self._revert)
        bot.addStretch(1); bot.addWidget(btn_s); bot.addWidget(btn_r)

        v.addWidget(gb); v.addWidget(self.view); v.addLayout(bot)

    def on_show(self):
        self._load_operadoras()
        self.refresh_model()

    def _load_operadoras(self):
        try:
            conn = sql_conn(); cur = conn.cursor()
            cur.execute("SELECT FornID, Nome FROM Fornecedores WHERE Tipo='Operadora' AND IFNULL(Status,'Ativo')='Ativo' ORDER BY Nome")
            rows = cur.fetchall(); conn.close()
            self.cb_forn.clear()
            for fid, nome in rows: self.cb_forn.addItem(nome, fid)
        except Exception as e:
            self.host.show_status(f"Falha ao carregar Operadoras: {e}")

    def refresh_model(self):
        self.model = create_table_model(self, "Planos", sort_field="PlanoID", sort_order=Qt.DescendingOrder)
        self.view.setModel(self.model); self.view.resizeColumnsToContents()
        self.host.show_status("Planos carregados.")

    def _salvar(self):
        forn_id = self.cb_forn.currentData()
        tipo = self.cb_tipo.currentText()
        prod = self.in_produto.text().strip()
        if not forn_id or not prod:
            QMessageBox.information(self, "Plano", "Operadora e Produto são obrigatórios."); return
        ans = self.in_ans.text().strip() or None
        acom = self.cb_acom.currentText() or None
        def _num(v): v=(v or "").replace(".", "").replace(",", "."); return float(v) if v else 0.0
        try:
            cop = _num(self.in_copart.text()); fra = _num(self.in_franquia.text())
        except Exception:
            QMessageBox.warning(self, "Plano", "Coparticipação/Franquia inválidas."); return
        car = self.sp_car.value()
        ini = self.dt_ini.date().toString('yyyy-MM-dd') if self.dt_ini.date().isValid() else None
        fim = self.dt_fim.date().toString('yyyy-MM-dd') if self.dt_fim.date().isValid() else None
        regras = self.in_regras.text().strip() or None
        try:
            conn = sql_conn(); cur = conn.cursor()
            cur.execute("""
                INSERT INTO Planos (FornID, Tipo, Produto, CodigoANS, Acomodacao, Coparticipacao, Franquia,
                                    CarenciaDias, VigenciaIni, VigenciaFim, RegrasElegibilidade)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (forn_id, tipo, prod, ans, acom, cop, fra, car, ini, fim, regras))
            conn.commit(); conn.close()
            self.host.show_status("Plano salvo.")
            self.refresh_model()
            self.in_produto.clear(); self.in_ans.clear(); self.in_regras.clear()
            self.in_copart.clear(); self.in_franquia.clear(); self.sp_car.setValue(0)
            self.cb_acom.setCurrentIndex(0); self.cb_tipo.setCurrentIndex(0)
            self.dt_ini.setDate(QDate.currentDate()); self.dt_fim.setDate(QDate())
        except Exception as e:
            QMessageBox.critical(self, "Plano", f"Erro ao salvar: {e}")

    def _submit(self):
        if hasattr(self, 'model') and not self.model.submitAll():
            QMessageBox.critical(self, "Planos", "Falha ao salvar alterações.")
        else:
            self.host.show_status("Alterações salvas (Planos).")

    def _revert(self):
        if hasattr(self, 'model'):
            self.model.revertAll(); self.host.show_status("Alterações revertidas (Planos).")