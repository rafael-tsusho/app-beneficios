from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QGroupBox, QFormLayout, QLineEdit, QDateEdit,
    QComboBox, QCheckBox, QPushButton, QMessageBox
)
import sqlite3
from core.db import DB_PATH
from core.utils import limpa_cpf

class PageCadastro(QWidget):
    """Cadastro de Colaborador e Dependente (inserções pontuais via sqlite3)."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        h = QHBoxLayout(self)

        # Colaborador
        gb_col = QGroupBox("Cadastro — Colaborador", self); f = QFormLayout(gb_col)
        self.in_nome = QLineEdit(); self.in_cpf = QLineEdit(); self.in_matricula = QLineEdit()
        self.dt_adm = QDateEdit(); self.dt_adm.setCalendarPopup(True); self.dt_adm.setDate(QDate.currentDate())
        self.in_cargo = QLineEdit(); self.in_cc = QLineEdit(); self.in_filial = QLineEdit()
        self.cb_regime = QComboBox(); self.cb_regime.addItems(["CLT","Estagiario","PJ","Aprendiz"])
        self.in_email = QLineEdit(); self.cb_status = QComboBox(); self.cb_status.addItems(["Ativo","Inativo"])
        f.addRow("Nome:", self.in_nome); f.addRow("CPF:", self.in_cpf); f.addRow("Matrícula:", self.in_matricula)
        f.addRow("Admissão:", self.dt_adm); f.addRow("Cargo:", self.in_cargo); f.addRow("Centro de Custo:", self.in_cc)
        f.addRow("Filial:", self.in_filial); f.addRow("Regime:", self.cb_regime); f.addRow("Email:", self.in_email); f.addRow("Status:", self.cb_status)
        btn = QPushButton("Salvar Colaborador"); btn.clicked.connect(self._salvar_colab); f.addRow(btn)

        # Dependente
        gb_dep = QGroupBox("Cadastro — Dependente", self); f2 = QFormLayout(gb_dep)
        self.cb_dep_colab = QComboBox()
        self.in_dep_nome = QLineEdit(); self.in_dep_cpf = QLineEdit()
        self.dt_dep_nasc = QDateEdit(); self.dt_dep_nasc.setCalendarPopup(True); self.dt_dep_nasc.setDate(QDate(2005,1,1))
        self.cb_dep_grau = QComboBox(); self.cb_dep_grau.addItems(["Conjuge","Filho","Enteado","Agregado","Estudante"])
        self.chk_dep_eleg = QCheckBox(); self.chk_dep_eleg.setChecked(True)
        self.dt_dep_inc = QDateEdit(); self.dt_dep_inc.setCalendarPopup(True); self.dt_dep_inc.setDate(QDate.currentDate())
        f2.addRow("Colaborador:", self.cb_dep_colab); f2.addRow("Nome:", self.in_dep_nome); f2.addRow("CPF (opcional):", self.in_dep_cpf)
        f2.addRow("Nascimento:", self.dt_dep_nasc); f2.addRow("Grau:", self.cb_dep_grau); f2.addRow("Elegível:", self.chk_dep_eleg); f2.addRow("Inclusão:", self.dt_dep_inc)
        btn2 = QPushButton("Salvar Dependente"); btn2.clicked.connect(self._salvar_dep); f2.addRow(btn2)

        h.addWidget(gb_col, 1); h.addWidget(gb_dep, 1)
        self.load_colaboradores_combo()

    # ---- Colaborador ----
    def _salvar_colab(self):
        nome = self.in_nome.text().strip()
        cpf = limpa_cpf(self.in_cpf.text().strip())
        if not nome: QMessageBox.information(self, "Colaborador", "Nome é obrigatório."); return
        if len(cpf) != 11: QMessageBox.warning(self, "Colaborador", "CPF inválido."); self.in_cpf.setFocus(); return
        matricula = self.in_matricula.text().strip()
        adm = self.dt_adm.date().toString('yyyy-MM-dd')
        cargo = self.in_cargo.text().strip()
        cc = self.in_cc.text().strip()
        filial = self.in_filial.text().strip()
        regime = self.cb_regime.currentText()
        email = self.in_email.text().strip()
        status = self.cb_status.currentText() or "Ativo"
        try:
            conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
            cur.execute("SELECT 1 FROM Colaboradores WHERE CPF=?", (cpf,))
            if cur.fetchone(): conn.close(); QMessageBox.warning(self, "Colaborador", "CPF já cadastrado."); return
            cur.execute("""
                INSERT INTO Colaboradores
                (Nome, CPF, Matricula, DataAdmissao, Cargo, CentroCusto, Filial, Regime, Email, Status)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (nome, cpf, matricula or None, adm or None, cargo or None, cc or None, filial or None, regime or None, email or None, status))
            conn.commit(); conn.close()
            self.host.show_status("Colaborador salvo.")
            # limpa
            self.in_nome.clear(); self.in_cpf.clear(); self.in_matricula.clear()
            self.in_cargo.clear(); self.in_cc.clear(); self.in_filial.clear(); self.in_email.clear()
            self.cb_regime.setCurrentIndex(0); self.cb_status.setCurrentIndex(0); self.dt_adm.setDate(QDate.currentDate())
            self.load_colaboradores_combo()
        except Exception as e:
            QMessageBox.critical(self, "Colaborador", f"Erro ao salvar: {e}")

    # ---- Dependente ----
    def _salvar_dep(self):
        if self.cb_dep_colab.currentIndex() < 0:
            QMessageBox.information(self, "Dependente", "Selecione um colaborador."); return
        colab_id = self.cb_dep_colab.currentData()
        nome = self.in_dep_nome.text().strip()
        if not nome: QMessageBox.information(self, "Dependente", "Nome é obrigatório."); return
        cpf_raw = self.in_dep_cpf.text().strip()
        cpf_norm = limpa_cpf(cpf_raw) if cpf_raw else None
        nasc = self.dt_dep_nasc.date().toString('yyyy-MM-dd')
        grau = self.cb_dep_grau.currentText()
        eleg = 1 if self.chk_dep_eleg.isChecked() else 0
        inc = self.dt_dep_inc.date().toString('yyyy-MM-dd')
        try:
            conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
            if cpf_norm:
                cur.execute("SELECT 1 FROM Dependentes WHERE CPF=?", (cpf_norm,))
                if cur.fetchone(): conn.close(); QMessageBox.warning(self, "Dependente", "CPF de dependente já cadastrado."); return
            cur.execute("""
                INSERT INTO Dependentes
                (ColabID, Nome, CPF, DataNascimento, GrauParentesco, Elegivel, DataInclusao)
                VALUES (?,?,?,?,?,?,?)
            """, (colab_id, nome, cpf_norm, nasc or None, grau or None, eleg, inc or None))
            conn.commit(); conn.close()
            self.host.show_status("Dependente salvo.")
            # limpa
            self.in_dep_nome.clear(); self.in_dep_cpf.clear(); self.cb_dep_grau.setCurrentIndex(0)
            self.chk_dep_eleg.setChecked(True); self.dt_dep_nasc.setDate(QDate(2005,1,1)); self.dt_dep_inc.setDate(QDate.currentDate())
        except Exception as e:
            QMessageBox.critical(self, "Dependente", f"Erro ao salvar: {e}")

    def load_colaboradores_combo(self):
        try:
            conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
            cur.execute("SELECT ColabID, IFNULL(Matricula,'') || ' - ' || Nome FROM Colaboradores ORDER BY Nome")
            rows = cur.fetchall(); conn.close()
            self.cb_dep_colab.clear()
            for cid, label in rows: self.cb_dep_colab.addItem(label, cid)
        except Exception as e:
            self.host.show_status(f"Falha ao carregar colaboradores: {e}")