# modules/table_models.py
from PyQt5.QtCore import QAbstractTableModel, Qt, QModelIndex

class LotesTableModel(QAbstractTableModel):
    def __init__(self, lotes=None):
        super().__init__()
        self._lotes = lotes or []
        self._headers = ["ID Lote", "Código Lote", "Fecha", "Cantidad", "Precio", "Proveedor"]

    def rowCount(self, parent=QModelIndex()):
        # pylint: disable=unused-argument
        return len(self._lotes)

    def columnCount(self, parent=QModelIndex()):
        # pylint: disable=unused-argument
        return len(self._headers)

    def data(self, index, role=Qt.DisplayRole):  # type: ignore
        if not index.isValid() or not (0 <= index.row() < len(self._lotes)):
            return None
        lote = self._lotes[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:  # type: ignore
            if col == 0:
                return str(lote['id'])
            elif col == 1:
                return lote['codigo_lote']
            elif col == 2:
                return lote['fecha_ingreso'][:10]
            elif col == 3:
                return str(lote['cantidad_restante'])
            elif col == 4:
                return f"{lote['precio_unitario']:.2f}"
            elif col == 5:
                return lote['proveedor_nombre'] or ''
        elif role == Qt.TextAlignmentRole:  # type: ignore
            # Centrar: código, fecha, cantidad, precio; izquierda: proveedor
            if col in (1, 2, 3, 4):
                return Qt.AlignCenter | Qt.AlignVCenter  # type: ignore
            elif col == 5:
                return Qt.AlignLeft | Qt.AlignVCenter  # type: ignore
            else:
                return Qt.AlignCenter | Qt.AlignVCenter  # type: ignore
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # type: ignore
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:  # type: ignore
            return self._headers[section]
        # Alineación de los encabezados
        if orientation == Qt.Horizontal and role == Qt.TextAlignmentRole:  # type: ignore
            if section == 5:  # Proveedor
                return Qt.AlignLeft | Qt.AlignVCenter  # type: ignore
            else:
                return Qt.AlignCenter | Qt.AlignVCenter  # type: ignore
        return None

    def setLotes(self, lotes):
        self.beginResetModel()
        self._lotes = lotes
        self.endResetModel()