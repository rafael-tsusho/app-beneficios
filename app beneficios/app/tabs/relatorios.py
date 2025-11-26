from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDateEdit, QPushButton, QTableView
from PySide6.QtGui import QStandardItemModel, QStandardItem
import sqlite3
from core.db import DB_PATH
from core.utils import month_bounds, human_money

class PageRelatorios(QWidget):
    """Relatório: Custo por Vida (alocação proporcional por fornecedor)."""
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        v = QVBoxLayout(self)
        line = QHBoxLayout()
        self.dt_comp = QDateEdit(); self.dt_comp.setCalendarPopup(True); self.dt_comp.setDate(QDate.currentDate())
        btn_gerar = QPushButton("Gerar Custo por Vida"); btn_gerar.clicked.connect(self.gerar_custo_por_vida)
        line.addWidget(QLabel("Competência (AAA-MM do mês selecionado):")); line.addWidget(self.dt_comp)
        line.addStretch(1); line.addWidget(btn_gerar)
        v.addLayout(line)
        self.view = QTableView(self); self.view.setSortingEnabled(True)
        self.view.horizontalHeader().setStretchLastSection(True); v.addWidget(self.view)
        self.headers = []; self.rows = []

    def on_show(self):
        pass  # gera sob demanda

    def competencia_str(self) -> str:
        qd = self.dt_comp.date()
        return f"{qd.year():04d}-{qd.month():02d}"

    def gerar_custo_por_vida(self):
        comp = self.competencia_str()
        dt_ini, dt_fim = month_bounds(comp)
        dt_ini_s, dt_fim_s = dt_ini.isoformat(), dt_fim.isoformat()
        try:
            conn = sqlite3.connect(DB_PATH); cur = conn.cursor()
            # Faturas
            cur.execute("""
                SELECT ff.FornID, f.Nome, SUM(ValorCobrado) as Valor
                FROM FinanceiroFaturas ff
                JOIN Fornecedores f ON f.FornID = ff.FornID
                WHERE ff.Competencia = ? AND IFNULL(ff.Status,'Em Aberto') IN ('Em Aberto','Pago','Quitado')
                GROUP BY ff.FornID, f.Nome
            """, (comp,)); faturas = cur.fetchall()

            # Vidas Planos
            cur.execute(f"""
                SELECT p.FornID, f.Nome, p.Tipo, p.Produto, COUNT(*) as Vidas
                FROM BeneficiosAdesoes a
                JOIN Planos p ON p.PlanoID = a.PlanoID
                JOIN Fornecedores f ON f.FornID = p.FornID
                WHERE a.Tipo IN ('PlanoSaude','Odonto')
                AND IFNULL(a.Status,'Ativo')='Ativo'
                AND date(a.DataInicio) <= date(?)
                AND (a.DataFim IS NULL OR date(a.DataFim) >= date(?))
                GROUP BY p.FornID, f.Nome, p.Tipo, p.Produto
            """, (dt_fim_s, dt_ini_s)); planos_vidas = cur.fetchall()

            # Vidas Vida (apólices)
            cur.execute(f"""
                SELECT ap.FornID, f.Nome, ap.Numero, COUNT(*) as Vidas
                FROM VidaCoberturas vc
                JOIN Apolices ap ON ap.ApoliceID = vc.ApoliceID
                JOIN Fornecedores f ON f.FornID = ap.FornID
                WHERE (vc.VigIni IS NULL OR date(vc.VigIni) <= date(?))
                AND (vc.VigFim IS NULL OR date(vc.VigFim) >= date(?))
                GROUP BY ap.FornID, f.Nome, ap.Numero
            """, (dt_fim_s, dt_ini_s)); vida_vidas = cur.fetchall()

            conn.close()

            fat_by_forn = {fid: (fname, float(val or 0)) for fid, fname, val in faturas}
            total_vidas_forn = {}
            planos_map = {}
            for fid, fname, tipo, prod, vidas in planos_vidas:
                planos_map[(fid, tipo, prod)] = int(vidas or 0)
                total_vidas_forn[fid] = total_vidas_forn.get(fid, 0) + int(vidas or 0)
            apol_map = {}
            for fid, fname, numero, vidas in vida_vidas:
                apol_map[(fid, numero)] = int(vidas or 0)
                total_vidas_forn[fid] = total_vidas_forn.get(fid, 0) + int(vidas or 0)

            headers = ["Competência","Fornecedor","Categoria","Item","Vidas","Valor Alocado","Custo por Vida"]
            rows = []
            for fid, (fname, valor_fat) in fat_by_forn.items():
                total_vidas = total_vidas_forn.get(fid, 0)
                if total_vidas <= 0:
                    rows.append([comp, fname, "Fornecedor", "-", 0, valor_fat, None]); continue
                for (pfid, tipo, prod), vidas in planos_map.items():
                    if pfid != fid: continue
                    val_al = valor_fat * (vidas / total_vidas); cpv = val_al / vidas if vidas > 0 else None
                    rows.append([comp, fname, f"Plano {tipo}", prod, vidas, val_al, cpv])
                for (afid, numero), vidas in apol_map.items():
                    if afid != fid: continue
                    val_al = valor_fat * (vidas / total_vidas); cpv = val_al / vidas if vidas > 0 else None
                    rows.append([comp, fname, "Apólice Vida", numero, vidas, val_al, cpv])

            self.headers, self.rows = headers, rows
            model = QStandardItemModel(len(rows), len(headers), self.view)
            model.setHorizontalHeaderLabels(headers)
            for r, row in enumerate(rows):
                for c, val in enumerate(row):
                    text = "-"
                    if c in (5, 6):
                        text = "-" if val is None else human_money(val)
                    else:
                        text = str(val if val is not None else "-")
                    item = QStandardItem(text)
                    if c in (5, 6): item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    model.setItem(r, c, item)
            self.view.setModel(model); self.view.resizeColumnsToContents()
            self.host.show_status("Relatório gerado.")
        except Exception as e:
            self.host.show_status(f"Erro ao gerar relatório: {e}")