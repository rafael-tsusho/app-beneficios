from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDateEdit,
    QPushButton, QTableView
)
from core.db import create_table_model
from core.utils import export_model_to_csv

class PageAlertas(QWidget):
    """Lista e filtros de Alertas."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)

        f = QHBoxLayout()
        self.cb_tipo = QComboBox(); self.cb_tipo.addItem("(Todos)", None)
        for t in ["Renovacao","Carencia","IdadeLimiteDep","Fatura","FlexExpiracao","SLAChamado","VencimentoAdesao","VencimentoVT","VencimentoDocumento"]:
            self.cb_tipo.addItem(t, t)
        self.cb_status = QComboBox(); self.cb_status.addItems(["(Todos)","Pendente","Resolvido","Ignorado"])
        self.dt_de = QDateEdit(); self.dt_de.setCalendarPopup(True); self.dt_de.setDate(QDate.currentDate().addMonths(-1))
        self.dt_ate = QDateEdit(); self.dt_ate.setCalendarPopup(True); self.dt_ate.setDate(QDate.currentDate().addMonths(1))
        btn_apl = QPushButton("Aplicar"); btn_apl.clicked.connect(self.apply_filter)
        btn_lim = QPushButton("Limpar");  btn_lim.clicked.connect(self.clear_filter)
        f.addWidget(QLabel("Tipo:")); f.addWidget(self.cb_tipo); f.addWidget(QLabel("Status:")); f.addWidget(self.cb_status)
        f.addWidget(QLabel("Data alvo de:")); f.addWidget(self.dt_de); f.addWidget(QLabel("até:")); f.addWidget(self.dt_ate)
        f.addStretch(1); f.addWidget(btn_apl); f.addWidget(btn_lim)
        v.addLayout(f)

        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self.view)

        hb = QHBoxLayout()
        btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self._submit)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self._revert)
        btn_e = QPushButton("Exportar CSV"); btn_e.clicked.connect(lambda: export_model_to_csv(self, self.model, "alertas_filtrado.csv"))
        hb.addStretch(1); hb.addWidget(btn_s); hb.addWidget(btn_r); hb.addWidget(btn_e)
        v.addLayout(hb)

    def on_show(self):
        self.refresh_model()

    def refresh_model(self):
        self.model = create_table_model(self, "Alertas", sort_field="AlertaID", sort_order=Qt.DescendingOrder)
        self.view.setModel(self.model)
        self.view.resizeColumnsToContents()
        self.host.show_status("Alertas carregados.")

    def apply_filter(self):
        if not hasattr(self, 'model'): return
        filtros = []
        tipo = self.cb_tipo.currentData()
        if tipo: filtros.append(f"Tipo = '{tipo}'")
        st = self.cb_status.currentText()
        if st and st != "(Todos)": filtros.append(f"IFNULL(Status,'Pendente') = '{st}'")
        de = self.dt_de.date().toString('yyyy-MM-dd'); ate = self.dt_ate.date().toString('yyyy-MM-dd')
        if de:  filtros.append(f"date(DataAlvo) >= '{de}'")
        if ate: filtros.append(f"date(DataAlvo) <= '{ate}'")
        self.model.setFilter(" AND ".join(filtros) if filtros else "")
        self.model.select()
        self.host.show_status("Filtro aplicado (Alertas).")

    def clear_filter(self):
        if not hasattr(self, 'model'): return
        self.cb_tipo.setCurrentIndex(0); self.cb_status.setCurrentIndex(0)
        self.dt_de.setDate(QDate.currentDate().addMonths(-1)); self.dt_ate.setDate(QDate.currentDate().addMonths(1))
        self.model.setFilter(""); self.model.select()
        self.host.show_status("Filtro limpo (Alertas).")

    def _submit(self):
        if hasattr(self, 'model') and not self.model.submitAll():
            self.host.show_status("Falha ao salvar alterações (Alertas).")
        else:
            self.host.show_status("Alterações salvas (Alertas).")

    def _revert(self):
        if hasattr(self, 'model'):
            self.model.revertAll(); self.host.show_status("Alterações revertidas (Alertas).")