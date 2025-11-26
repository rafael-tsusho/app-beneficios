# -*- coding: utf-8 -*-
import sys
import os
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QSizePolicy, QPushButton, QStatusBar, QStackedWidget, QLabel
)
from PySide6.QtCore import Qt, QSettings

# Imports relativos
from core.db import ensure_dirs
from tabs.console import PageDashboard
from tabs.cadastro import PageCadastro
from tabs.listas import PageListas
from tabs.planos import PagePlanos
from tabs.apolices import PageApolices
from tabs.seguradoras import PageSeguradoras
from tabs.alertas import PageAlertas
from tabs.parametros import PageParametros
from tabs.relatorios import PageRelatorios
from tabs.kpis import PageKPIs
from tabs.financeiro_faturas import PageFinanceiroFaturas


class MainWindow(QMainWindow):
    TAB_CONSOLE     = 0
    TAB_CADASTRO    = 1
    TAB_LISTAS      = 2
    TAB_PLANOS      = 3
    TAB_APOLICES    = 4
    TAB_SEGURADORAS = 5
    TAB_ALERTAS     = 6
    TAB_PARAMETROS  = 7
    TAB_RELATORIOS  = 8
    TAB_KPIS        = 9
    TAB_FATURAS     = 10

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Benefícios & Seguros")
        self.resize(1400, 860)

        ensure_dirs()

        # QSettings como atributo
        self.settings = QSettings("SuaEmpresa", "BeneficiosSeguros")

        self._build_left_nav_and_stack()
        self._create_statusbar()

        # Restaurar última página
        last = self.settings.value("last_page", self.TAB_CONSOLE, int)
        self._goto(last)

    def _build_left_nav_and_stack(self):
        wrapper = QWidget(self)
        self.setCentralWidget(wrapper)

        h = QHBoxLayout()
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(8)
        wrapper.setLayout(h)

        nav = QVBoxLayout()
        nav_panel = QWidget(self)
        nav_panel.setLayout(nav)
        nav_panel.setFixedWidth(200)

        # Função separador
        def sep():
            ln = QFrame(self)
            ln.setFrameShape(QFrame.HLine)
            ln.setFrameShadow(QFrame.Sunken)
            return ln

        # Logo da empresa
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)

        logo_path = os.path.join(os.path.dirname(__file__), "toyota.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path).scaledToWidth(160, Qt.SmoothTransformation)
            logo_label.setPixmap(pixmap)
        else:
            logo_label.setText("Logo não encontrado")

        nav.addWidget(logo_label)
        nav.addWidget(sep())

        # Stack
        self.stack = QStackedWidget(self)

        # Páginas
        self.page_console     = PageDashboard(self)
        self.page_cadastro    = PageCadastro(self)
        self.page_listas      = PageListas(self)
        self.page_planos      = PagePlanos(self)
        self.page_apolices    = PageApolices(self)
        self.page_seguradoras = PageSeguradoras(self)
        self.page_alertas     = PageAlertas(self)
        self.page_parametros  = PageParametros(self)
        self.page_relatorios  = PageRelatorios(self)
        self.page_kpis        = PageKPIs(self)
        self.page_faturas     = PageFinanceiroFaturas(self)

        for w in (
            self.page_console, self.page_cadastro, self.page_listas, self.page_planos,
            self.page_apolices, self.page_seguradoras, self.page_alertas, self.page_parametros,
            self.page_relatorios, self.page_kpis, self.page_faturas
        ):
            self.stack.addWidget(w)

        def nav_btn(text, idx):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.clicked.connect(lambda _, i=idx: self._goto(i))
            return b

        # Botões laterais
        nav.addWidget(nav_btn("Console", self.TAB_CONSOLE))
        nav.addWidget(sep())
        nav.addWidget(nav_btn("Cadastro", self.TAB_CADASTRO))
        nav.addWidget(nav_btn("Listas", self.TAB_LISTAS))
        nav.addWidget(sep())
        nav.addWidget(nav_btn("Planos", self.TAB_PLANOS))
        nav.addWidget(nav_btn("Apólices", self.TAB_APOLICES))
        nav.addWidget(nav_btn("Seguradoras", self.TAB_SEGURADORAS))
        nav.addWidget(sep())
        nav.addWidget(nav_btn("Alertas", self.TAB_ALERTAS))
        nav.addWidget(nav_btn("Parâmetros", self.TAB_PARAMETROS))
        nav.addWidget(sep())
        nav.addWidget(nav_btn("Relatórios", self.TAB_RELATORIOS))
        nav.addWidget(nav_btn("KPIs", self.TAB_KPIS))
        nav.addWidget(sep())
        nav.addWidget(nav_btn("Financeiro — Faturas", self.TAB_FATURAS))
        nav.addStretch(1)

        h.addWidget(nav_panel)
        h.addWidget(self.stack, 1)

    def _create_statusbar(self):
        self.setStatusBar(QStatusBar(self))
        self.show_status("Pronto")

    def show_status(self, msg: str):
        self.statusBar().showMessage(msg, 5000)

    def _goto(self, idx: int):
        self.stack.setCurrentIndex(idx)
        # Persistir última página
        self.settings.setValue("last_page", idx)
        # Carregar sob demanda
        page = self.stack.currentWidget()
        for hook in ("on_show", "refresh_model", "update_kpis"):
            if hasattr(page, hook):
                getattr(page, hook)()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
