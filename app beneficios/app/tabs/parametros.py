from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableView, QHBoxLayout, QPushButton
from core.db import create_table_model

class PageParametros(QWidget):
    """Edição direta da tabela Parametros."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)
        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        v.addWidget(self.view)
        hb = QHBoxLayout(); btn_s = QPushButton("Salvar alterações"); btn_s.clicked.connect(self._submit)
        btn_r = QPushButton("Desfazer alterações"); btn_r.clicked.connect(self._revert)
        hb.addStretch(1); hb.addWidget(btn_s); hb.addWidget(btn_r)
        v.addLayout(hb)

    def on_show(self):
        self.refresh_model()

    def refresh_model(self):
        self.model = create_table_model(self, "Parametros")
        self.view.setModel(self.model); self.view.resizeColumnsToContents()
        self.host.show_status("Parâmetros carregados.")

    def _submit(self):
        if hasattr(self, 'model') and not self.model.submitAll():
            self.host.show_status("Falha ao salvar (Parâmetros).")
        else:
            self.host.show_status("Parâmetros salvos.")

    def _revert(self):
        if hasattr(self, 'model'):
            self.model.revertAll(); self.host.show_status("Alterações revertidas (Parâmetros).")