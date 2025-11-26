from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QVBoxLayout as QV, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QTableView
)
from PySide6.QtCore import Qt
from core.db import create_table_model
from core.utils import export_model_to_csv
from core.delegates import CPFDelegate

class PageListas(QWidget):
    """Listas de Colaboradores e Dependentes com filtros + exportação."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)

        # ---- Colaboradores ----
        box_col = QGroupBox("Colaboradores", self); v_col = QV(box_col)
        f_col = QHBoxLayout()
        self.txt_busca = QLineEdit(); self.txt_busca.setPlaceholderText("Buscar por nome ou matrícula...")
        self.cb_status = QComboBox(); self.cb_status.addItems(["(Todos)","Ativo","Inativo"])
        btn_apl = QPushButton("Aplicar"); btn_apl.clicked.connect(self.apply_filter)
        btn_lim = QPushButton("Limpar");  btn_lim.clicked.connect(self.clear_filter)
        f_col.addWidget(QLabel("Busca:")); f_col.addWidget(self.txt_busca, 1)
        f_col.addWidget(QLabel("Status:")); f_col.addWidget(self.cb_status)
        f_col.addStretch(1); f_col.addWidget(btn_apl); f_col.addWidget(btn_lim)
        self.view_col = QTableView(self); self.view_col.setSortingEnabled(True)
        self.view_col.horizontalHeader().setStretchLastSection(True)
        btn_exp_col = QPushButton("Exportar CSV"); btn_exp_col.clicked.connect(lambda: export_model_to_csv(self, self.model_col, "colaboradores_filtrado.csv"))
        v_col.addLayout(f_col); v_col.addWidget(self.view_col); v_col.addWidget(btn_exp_col)

        # ---- Dependentes ----
        box_dep = QGroupBox("Dependentes", self); v_dep = QV(box_dep)
        f_dep = QHBoxLayout()
        self.txt_dep_busca = QLineEdit(); self.txt_dep_busca.setPlaceholderText("Buscar por nome do dependente...")
        self.cb_dep_eleg = QComboBox(); self.cb_dep_eleg.addItems(["(Todos)","Elegível","Não elegível"])
        btn_dep_apl = QPushButton("Aplicar"); btn_dep_apl.clicked.connect(self.apply_dep_filter)
        btn_dep_lim = QPushButton("Limpar");  btn_dep_lim.clicked.connect(self.clear_dep_filter)
        f_dep.addWidget(QLabel("Busca:")); f_dep.addWidget(self.txt_dep_busca, 1)
        f_dep.addWidget(QLabel("Elegibilidade:")); f_dep.addWidget(self.cb_dep_eleg)
        f_dep.addStretch(1); f_dep.addWidget(btn_dep_apl); f_dep.addWidget(btn_dep_lim)
        self.view_dep = QTableView(self); self.view_dep.setSortingEnabled(True)
        self.view_dep.horizontalHeader().setStretchLastSection(True)
        btn_exp_dep = QPushButton("Exportar CSV"); btn_exp_dep.clicked.connect(lambda: export_model_to_csv(self, self.model_dep, "dependentes_filtrado.csv"))
        v_dep.addLayout(f_dep); v_dep.addWidget(self.view_dep); v_dep.addWidget(btn_exp_dep)

        v.addWidget(box_col); v.addWidget(box_dep)

    # ---- Hooks de navegação ----
    def on_show(self):
        self.refresh_model()

    # ---- Modelo principal (chama os dois) ----
    def refresh_model(self):
        self.refresh_colab_model()
        self.refresh_dep_model()

    # ---- COLABORADORES ----
    def refresh_colab_model(self):
        self.model_col = create_table_model(self, "Colaboradores", sort_field="ColabID", sort_order=Qt.AscendingOrder)
        self.view_col.setModel(self.model_col)
        # Delegate CPF
        cpf_idx = self.model_col.fieldIndex("CPF")
        if cpf_idx >= 0:
            self.view_col.setItemDelegateForColumn(cpf_idx, CPFDelegate("Colaboradores","ColabID","CPF",True,self.view_col))
        self.view_col.resizeColumnsToContents()
        self.host.show_status("Colaboradores carregados.")

    def apply_filter(self):
        if not hasattr(self, 'model_col'): return
        filtros = []
        q = self.txt_busca.text().strip()
        if q:
            qs = q.replace("'", "''")
            filtros.append(f"(Nome LIKE '%{qs}%' OR IFNULL(Matricula,'') LIKE '%{qs}%')")
        st = self.cb_status.currentText()
        if st and st != "(Todos)":
            filtros.append(f"IFNULL(Status,'Ativo') = '{st}'")
        self.model_col.setFilter(" AND ".join(filtros) if filtros else "")
        self.model_col.select()
        self.host.show_status("Filtro aplicado (Colaboradores).")

    def clear_filter(self):
        if not hasattr(self, 'model_col'): return
        self.txt_busca.clear(); self.cb_status.setCurrentIndex(0)
        self.model_col.setFilter(""); self.model_col.select()
        self.host.show_status("Filtro limpo (Colaboradores).")

    # ---- DEPENDENTES ----
    def refresh_dep_model(self):
        self.model_dep = create_table_model(self, "Dependentes", sort_field="DepID", sort_order=Qt.AscendingOrder)
        self.view_dep.setModel(self.model_dep)
        self.view_dep.resizeColumnsToContents()
        self.host.show_status("Dependentes carregados.")

    def apply_dep_filter(self):
        if not hasattr(self, 'model_dep'): return
        filtros = []
        q = self.txt_dep_busca.text().strip()
        if q:
            qs = q.replace("'", "''")
            filtros.append(f"Nome LIKE '%{qs}%'")
        e = self.cb_dep_eleg.currentText()
        if e == "Elegível": filtros.append("Elegivel = 1")
        elif e == "Não elegível": filtros.append("Elegivel = 0")
        self.model_dep.setFilter(" AND ".join(filtros) if filtros else "")
        self.model_dep.select()
        self.host.show_status("Filtro aplicado (Dependentes).")

    def clear_dep_filter(self):
        if not hasattr(self, 'model_dep'): return
        self.txt_dep_busca.clear(); self.cb_dep_eleg.setCurrentIndex(0)
        self.model_dep.setFilter(""); self.model_dep.select()
        self.host.show_status("Filtro limpo (Dependentes).")