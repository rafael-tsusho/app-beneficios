from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout, QLabel, QLineEdit, QSpinBox,
    QComboBox, QPushButton, QTableView, QHBoxLayout, QMessageBox
)
from core.db import create_table_model, sql_conn
from core.delegates import CNPJDelegate

class PageSeguradoras(QWidget):
    """Cadastro e lista de Seguradoras (tabela Fornecedores, Tipo='Seguradora')."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)
        gb = QGroupBox("Cadastro — Seguradora", self); f = QFormLayout(gb)

        self.lbl_tipo = QLabel("Seguradora (fixo)")
        self.in_nome = QLineEdit()
        self.in_cnpj = QLineEdit(); self.in_cnpj.setPlaceholderText("00.000.000/0000-00")
        self.in_contato = QLineEdit()
        self.sp_sla = QSpinBox(); self.sp_sla.setRange(0, 999); self.sp_sla.setValue(0)
        self.cb_status = QComboBox(); self.cb_status.addItems(["Ativo","Inativo"])

        f.addRow("Tipo:", self.lbl_tipo); f.addRow("Nome:", self.in_nome)
        f.addRow("CNPJ:", self.in_cnpj); f.addRow("Contato:", self.in_contato)
        f.addRow("SLA (dias):", self.sp_sla); f.addRow("Status:", self.cb_status)
        btn_add = QPushButton("Adicionar Seguradora"); btn_add.clicked.connect(self._salvar); f.addRow(btn_add)

        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        bot = QHBoxLayout()
        btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self._submit)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self._revert)
        bot.addStretch(1); bot.addWidget(btn_s); bot.addWidget(btn_r)

        v.addWidget(gb); v.addWidget(self.view); v.addLayout(bot)

    def on_show(self):
        self.refresh_model()

    def refresh_model(self):
        self.model = create_table_model(self, "Fornecedores", sort_field="FornID", sort_order=Qt.DescendingOrder, filter_sql="Tipo='Seguradora'")
        self.view.setModel(self.model)
        cnpj_idx = self.model.fieldIndex("CNPJ")
        if cnpj_idx >= 0:
            self.view.setItemDelegateForColumn(cnpj_idx, CNPJDelegate(parent=self.view))
        self.view.resizeColumnsToContents()
        self.host.show_status("Seguradoras carregadas.")

    def _salvar(self):
        nome = self.in_nome.text().strip()
        cnpj_raw = self.in_cnpj.text().strip()
        if not nome:
            QMessageBox.information(self, "Seguradora", "Nome é obrigatório."); return
        if not cnpj_raw:
            QMessageBox.warning(self, "Seguradora", "CNPJ inválido."); return
        cnpj = "".join(ch for ch in cnpj_raw if ch.isdigit())
        contato = self.in_contato.text().strip() or None
        sla = int(self.sp_sla.value())
        status = self.cb_status.currentText() or "Ativo"
        try:
            conn = sql_conn(); cur = conn.cursor()
            cur.execute("SELECT 1 FROM Fornecedores WHERE Tipo='Seguradora' AND CNPJ=?", (cnpj,))
            if cur.fetchone():
                conn.close(); QMessageBox.warning(self, "Seguradora", "Já existe uma Seguradora com este CNPJ."); return
            cur.execute("""
                INSERT INTO Fornecedores (Tipo, Nome, CNPJ, Contato, SLA_Dias, Status)
                VALUES (?,?,?,?,?,?)
            """, ("Seguradora", nome, cnpj, contato, sla, status))
            conn.commit(); conn.close()
            self.host.show_status("Seguradora salva.")
            self.in_nome.clear(); self.in_cnpj.clear(); self.in_contato.clear()
            self.sp_sla.setValue(0); self.cb_status.setCurrentIndex(0)
            self.refresh_model()
        except Exception as e:
            QMessageBox.critical(self, "Seguradora", f"Erro ao salvar: {e}")

    def _submit(self):
        if hasattr(self, 'model') and not self.model.submitAll():
            QMessageBox.critical(self, "Seguradoras", "Falha ao salvar alterações.")
        else:
            self.host.show_status("Alterações salvas (Seguradoras).")

    def _revert(self):
        if hasattr(self, 'model'):
            self.model.revertAll(); self.host.show_status("Alterações revertidas (Seguradoras).")