# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from __future__ import annotations

from pathlib import Path

from lbh.bus import LBHBus
from lbh.protocol import AntRole, SignalType
from lbh.shortener import BitlyClient, ShortenerError


class AcortadoraAnt:
    """Hormiga utilitaria: acorta enlaces y emite el resultado como trama LBH firmada."""

    def __init__(self, bus: LBHBus, human_file: Path, shortener: BitlyClient):
        self.bus = bus
        self.human_file = Path(human_file)
        self.shortener = shortener

    def run(self, long_url: str, session_id: str, custom_back_half: str | None = None) -> Path:
        human_ok = self.human_file.exists() and self.human_file.stat().st_size > 0
        if not human_ok:
            out = {
                "session_id": session_id,
                "ok": False,
                "reason": "contrato_human_ausente_o_vacio",
            }
            return self.bus.emit(AntRole.ACORTADORA, SignalType.ALERT, out, step_tag=session_id)

        try:
            result = self.shortener.shorten(long_url, custom_back_half)
        except ShortenerError as exc:
            out = {"session_id": session_id, "ok": False, "reason": str(exc)}
            return self.bus.emit(AntRole.ACORTADORA, SignalType.ALERT, out, step_tag=session_id)

        out = {"session_id": session_id, "ok": True, **result}
        return self.bus.emit(AntRole.ACORTADORA, SignalType.SHORT_LINK, out, step_tag=session_id)
