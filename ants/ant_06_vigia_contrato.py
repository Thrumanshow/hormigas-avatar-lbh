# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from lbh.bus import LBHBus
from lbh.protocol import AntRole, SignalType
from lbh.replay import ReplayFilter

EXPECTED_CHAIN = [
    (AntRole.EXPLORADORA, SignalType.INTENT_TEXT),
    (AntRole.RAZONADORA, SignalType.STRUCTURED_REPLY),
    (AntRole.VOZ_TTS, SignalType.AUDIO_BLOCK),
    (AntRole.FONEMAS_VISEMAS, SignalType.VISEME_SEQUENCE),
    (AntRole.RENDER_AVATAR, SignalType.AVATAR_FRAME),
]


class VigiaContratoAnt:
    def __init__(
        self,
        bus: LBHBus,
        human_file: Path,
        max_frames: int = 60,
        max_duration_sec: float = 15.0,
        replay_filter: ReplayFilter | None = None,
        max_age_sec: float = 300.0,
    ):
        self.bus = bus
        self.human_file = Path(human_file)
        self.max_frames = max_frames
        self.max_duration_sec = max_duration_sec
        self.replay_filter = replay_filter if replay_filter is not None else ReplayFilter()
        self.max_age_sec = max_age_sec

    def _check_chain(self, chain: list[Path], session_id: str) -> bool:
        """Verifica HMAC, rol, tipo y sesion de cada trama previa, y coherencia del hash del audio."""
        try:
            if len(chain) != len(EXPECTED_CHAIN):
                return False
            wav_hashes = set()
            for path, (role, sig) in zip(chain, EXPECTED_CHAIN):
                m = self.bus.read(path)
                if m["role"] != role or m["sig_type"] != sig:
                    return False
                if m["payload"].get("session_id") != session_id:
                    return False
                if m["payload"].get("wav_sha256"):
                    wav_hashes.add(m["payload"]["wav_sha256"])
            return len(wav_hashes) == 1
        except Exception:
            return False

    def _frames_fresh(self, chain: list[Path]) -> bool:
        """Todas las tramas estan dentro de la ventana de frescura (simetrica, +-max_age_sec)."""
        try:
            now = time.time()
            return all(abs(now - self.bus.read(p)["timestamp"]) <= self.max_age_sec for p in chain)
        except Exception:
            return False

    def _no_replay(self, chain: list[Path]) -> bool:
        """Ninguna trama de la cadena (identificada por su MAC) fue ya aprobada por esta Vigia."""
        try:
            return not any(self.replay_filter.seen(self.bus.read(p)["mac_hex"]) for p in chain)
        except Exception:
            return False

    def _register_chain(self, chain: list[Path]) -> None:
        for p in chain:
            self.replay_filter.register(self.bus.read(p)["mac_hex"])

    def _kb_in_sync(self, chain: list[Path]) -> bool:
        """La Exploradora y la Razonadora deben haber usado la misma KB (mismo hash)."""
        try:
            a = self.bus.read(chain[0])["payload"].get("kb_sha256")
            b = self.bus.read(chain[1])["payload"].get("kb_sha256")
            return bool(a) and a == b
        except Exception:
            return False

    def run(self, chain: list[Path]) -> Path:
        """chain = [intent, reply, audio, viseme, avatar] en ese orden."""
        try:
            msg = self.bus.read(chain[-1])
            p = msg["payload"]
            session_id = p["session_id"]
        except Exception:
            out = {"session_id": "unknown", "approved": False, "checks": {"avatar_frame_readable": False}}
            return self.bus.emit(AntRole.VIGIA_CONTRATO, SignalType.ALERT, out, step_tag="unknown")

        human_ok = self.human_file.exists() and self.human_file.stat().st_size > 0
        checks = {
            "human_contract_present": human_ok,
            "chain_integrity": self._check_chain(chain, session_id),
            "frames_fresh": self._frames_fresh(chain),
            "no_replay": self._no_replay(chain),
            "knowledge_in_sync": self._kb_in_sync(chain),
            "duration_within_limit": float(p.get("duration_sec", 0.0)) <= self.max_duration_sec,
            "frame_count_within_limit": int(p.get("frame_count", 0)) <= self.max_frames,
            "audio_hash_intact": False,
            "all_frames_intact": True,
        }

        wav_rel = p.get("wav_path", "")
        if wav_rel and self.bus.is_inside(wav_rel):
            wav_file = self.bus.resolve(wav_rel)
            if wav_file.exists():
                actual = hashlib.sha256(wav_file.read_bytes()).hexdigest()
                checks["audio_hash_intact"] = actual == p.get("wav_sha256")

        for fr in p.get("frames", []):
            fr_rel = fr.get("frame_path", "")
            if not fr_rel or not self.bus.is_inside(fr_rel):
                checks["all_frames_intact"] = False
                break
            fp = self.bus.resolve(fr_rel)
            if not fp.exists() or hashlib.sha256(fp.read_bytes()).hexdigest() != fr.get("frame_sha256"):
                checks["all_frames_intact"] = False
                break

        approved = all(checks.values())
        if approved:
            self._register_chain(chain)
        sig_type = SignalType.CONTRACT_VERDICT if approved else SignalType.ALERT
        out_payload = {
            "session_id": session_id,
            "approved": approved,
            "checks": checks,
            "verified_avatar_frame_signal": msg["mac_hex"],
        }
        return self.bus.emit(AntRole.VIGIA_CONTRATO, sig_type, out_payload, step_tag=session_id)
