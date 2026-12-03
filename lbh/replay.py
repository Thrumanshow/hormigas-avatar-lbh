# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from __future__ import annotations


class ReplayFilter:
    """Registro acotado (FIFO) de claves de tramas ya aprobadas.

    Se usa el MAC de cada trama como clave: una trama reenviada es identica
    byte por byte y tiene el mismo MAC. Vive en memoria y no se comparte
    entre procesos. Si se llena, descarta la clave mas antigua; la ventana de
    frescura de la Vigia acota el riesgo de un replay posterior a esa eviccion.
    """

    def __init__(self, capacity: int = 4096):
        if capacity < 1:
            raise ValueError("capacity debe ser >= 1")
        self.capacity = capacity
        self._seen: dict[str, None] = {}

    def seen(self, key: str) -> bool:
        return key in self._seen

    def register(self, key: str) -> None:
        if key in self._seen:
            return
        self._seen[key] = None
        if len(self._seen) > self.capacity:
            self._seen.pop(next(iter(self._seen)))
