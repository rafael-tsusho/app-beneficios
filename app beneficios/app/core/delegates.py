# core/delegates.py
from PySide6.QtWidgets import QStyledItemDelegate, QMessageBox, QLineEdit
from PySide6.QtGui import QColor, QBrush, QRegularExpressionValidator
from PySide6.QtCore import Qt, QLocale, QDate, QRegularExpression
from PySide6.QtSql import QSqlTableModel
from core.db import DB_PATH
from .utils import limpa_cpf, limpa_cnpj
import sqlite3


# =========================
# Utilitários de formatação
# =========================

def mascara_cpf(cpf: str) -> str:
    """Aplica máscara 000.000.000-00 se tiver 11 dígitos."""
    d = "".join(ch for ch in (cpf or "") if ch.isdigit())
    if len(d) != 11:
        return cpf or ""
    return f"{d[0:3]}.{d[3:6]}.{d[6:9]}-{d[9:11]}"

def mascara_cnpj(cnpj: str) -> str:
    """Aplica máscara 00.000.000/0000-00 se tiver 14 dígitos."""
    d = "".join(ch for ch in (cnpj or "") if ch.isdigit())
    if len(d) != 14:
        return cnpj or ""
    return f"{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"

def checa_unico(table: str, field: str, value: str, pk_field: str = None, pk_value: str = None) -> bool:
    """
    Retorna True se não existe outro registro com o mesmo valor.
    Se pk_field/pk_value informados, exclui o próprio registro (update).
    """
    if not value:
        return True
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        sql = f"SELECT COUNT(*) FROM {table} WHERE {field} = ?"
        params = [value]
        if pk_field is not None and pk_value is not None:
            sql += f" AND {pk_field} <> ?"
            params.append(pk_value)
        cur.execute(sql, params)
        (qtd,) = cur.fetchone()
        conn.close()
        return qtd == 0
    except Exception:
        # Em caso de erro de conexão, não bloquear edição
        return True


# ==========================================
# Delegates genéricos de moeda, data e status
# ==========================================

class CurrencyDelegate(QStyledItemDelegate):
    """Mostra valores numéricos no formato BRL (R$ 1.234,56), alinhados à direita."""
    def __init__(self, parent=None, currency_prefix="R$ "):
        super().__init__(parent)
        self.locale = QLocale(QLocale.Portuguese, QLocale.Brazil)
        self.currency_prefix = currency_prefix

    def displayText(self, value, locale):
        if value in (None, "", "-"):
            return ""
        try:
            v = float(value)
        except Exception:
            return str(value)
        # Ex.: R$ 1.234,56
        return self.locale.toCurrencyString(v, self.currency_prefix)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.displayAlignment = Qt.AlignRight | Qt.AlignVCenter


class DateDelegate(QStyledItemDelegate):
    """Mostra datas yyyy-MM-dd como dd/MM/yyyy (sem alterar o valor no model)."""
    def displayText(self, value, locale):
        if not value:
            return ""
        if isinstance(value, QDate) and value.isValid():
            return value.toString("dd/MM/yyyy")
        qd = QDate.fromString(str(value), "yyyy-MM-dd")
        if not qd.isValid():
            qd = QDate.fromString(str(value), "dd/MM/yyyy")
        return qd.toString("dd/MM/yyyy") if qd.isValid() else str(value)


class StatusColorDelegate(QStyledItemDelegate):
    """Pinta a linha inteira de acordo com o valor da coluna 'Status'."""
    COLORS = {
        "Em Aberto": QColor("#FFEEEE"),
        "Pago":      QColor("#E9FFEA"),
        "Quitado":   QColor("#E9F2FF"),
        "Cancelado": QColor("#F0F0F0"),
    }

    def paint(self, painter, option, index):
        model = index.model()
        status_col = getattr(model, "statusFieldIndex", None)
        if status_col is None and hasattr(model, "fieldIndex"):
            try:
                status_col = model.fieldIndex("Status")
            except Exception:
                status_col = None

        if status_col is not None:
            status = model.data(model.index(index.row(), status_col), Qt.DisplayRole)
            color = self.COLORS.get(status)
            if color:
                painter.save()
                painter.fillRect(option.rect, QBrush(color))
                painter.restore()

        super().paint(painter, option, index)


# ===================================
# Delegates de documento (CPF / CNPJ)
# ===================================

class _BaseDocDelegate(QStyledItemDelegate):
    """
    Base para normalizar, validar, formatar e (opcionalmente) garantir unicidade.
    - Apenas dígitos no editor
    - Campo obrigatório configurável
    """
    def __init__(
        self,
        table: str,
        pk_field: str,
        field_name: str,
        obrigatorio: bool = True,
        digitos: int = 11,
        normalizador=lambda s: s,
        mascarador=lambda s: s,
        checar_unicidade: bool = False,
        parent=None
    ):
        super().__init__(parent)
        self.table = table
        self.pk_field = pk_field
        self.field_name = field_name
        self.obrigatorio = obrigatorio
        self.digitos = digitos
        self.normalizador = normalizador
        self.mascarador = mascarador
        self.checar_unicidade = checar_unicidade

        # Aceita somente dígitos no editor
        self._digits_validator = QRegularExpressionValidator(
            QRegularExpression(r"^\d*$")
        )

    # -- Visual (exibição mascarada) --
    def displayText(self, value, locale):
        v = value or ""
        return self.mascarador(v)

    # -- Editor (aceita apenas dígitos) --
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setValidator(self._digits_validator)
        return editor

    def setEditorData(self, editor, index):
        # mostra apenas dígitos no editor
        raw = index.model().data(index, Qt.EditRole)
        if raw is None:
            raw = ""
        # remove não dígitos para o usuário editar "limpo"
        only_digits = "".join(ch for ch in str(raw) if ch.isdigit())
        editor.setText(only_digits)

    def setModelData(self, editor, model: QSqlTableModel, index):
        field_name = model.headerData(index.column(), Qt.Horizontal)
        if str(field_name).lower() != self.field_name.lower():
            return super().setModelData(editor, model, index)

        raw = editor.text().strip()
        if not raw:
            if self.obrigatorio:
                QMessageBox.warning(None, f"{self.field_name} obrigatório", f"Informe {self.field_name}.")
                return
            model.setData(index, None)
            return

        # normaliza (ex.: remove pontuação)
        valor = self.normalizador(raw)

        # valida tamanho
        if len(valor) != self.digitos:
            QMessageBox.warning(None, f"{self.field_name} inválido",
                                f"{self.field_name} deve conter {self.digitos} dígitos.")
            return

        # (Opcional) unicidade no banco
        if self.checar_unicidade:
            # Tentar obter PK do registro atual (se existir no model)
            pk_value = None
            try:
                pk_col = model.fieldIndex(self.pk_field)
                if pk_col >= 0:
                    pk_value = model.data(model.index(index.row(), pk_col), Qt.DisplayRole)
            except Exception:
                pk_value = None

            if not checa_unico(self.table, self.field_name, valor, self.pk_field, pk_value):
                QMessageBox.warning(None, f"{self.field_name} duplicado",
                                    f"Já existe um registro com este {self.field_name}.")
                return

        # grava normalizado (apenas dígitos)
        model.setData(index, valor)


class CPFDelegate(_BaseDocDelegate):
    def __init__(
        self,
        table: str,
        pk_field: str,
        cpf_field: str = "CPF",
        cpf_obrigatorio: bool = True,
        checar_unicidade: bool = False,
        parent=None
    ):
        super().__init__(
            table=table,
            pk_field=pk_field,
            field_name=cpf_field,
            obrigatorio=cpf_obrigatorio,
            digitos=11,
            normalizador=limpa_cpf,
            mascarador=mascara_cpf,
            checar_unicidade=checar_unicidade,
            parent=parent
        )


class CNPJDelegate(_BaseDocDelegate):
    def __init__(
        self,
        table: str = "Fornecedores",
        pk_field: str = "FornID",
        cnpj_field: str = "CNPJ",
        cnpj_obrigatorio: bool = True,
        checar_unicidade: bool = False,
        parent=None
    ):
        super().__init__(
            table=table,
            pk_field=pk_field,
            field_name=cnpj_field,
            obrigatorio=cnpj_obrigatorio,
            digitos=14,
            normalizador=limpa_cnpj,
            mascarador=mascara_cnpj,
            checar_unicidade=checar_unicidade,
            parent=parent
        )        