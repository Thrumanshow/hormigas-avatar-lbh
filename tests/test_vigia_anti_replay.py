# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import time
import unittest
from unittest import mock

from ants.ant_06_vigia_contrato import VigiaContratoAnt
from lbh.replay import ReplayFilter
from tests.helpers import build_ants, make_root, run_until_render


class VigiaAntiReplayTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root(self)
        self.ns = build_ants(self.root)

    def _veredicto(self, vigia, chain):
        return self.ns.bus.read(vigia.run(chain))["payload"]

    def test_misma_cadena_dos_veces_falla_solo_por_no_replay(self):
        chain = run_until_render(self.ns, "¿Qué es el nodo?", "r1")
        v1 = self._veredicto(self.ns.a6, chain)
        self.assertTrue(v1["approved"])
        v2 = self._veredicto(self.ns.a6, chain)
        self.assertFalse(v2["approved"])
        self.assertFalse(v2["checks"]["no_replay"])
        self.assertTrue(v2["checks"]["chain_integrity"])
        self.assertTrue(v2["checks"]["frames_fresh"])

    def test_cadenas_distintas_se_aprueban_sin_falsos_positivos(self):
        c1 = run_until_render(self.ns, "¿Qué es el nodo?", "r2")
        c2 = run_until_render(self.ns, "¿Qué es el nodo?", "r3")
        self.assertTrue(self._veredicto(self.ns.a6, c1)["approved"])
        self.assertTrue(self._veredicto(self.ns.a6, c2)["approved"])

    def test_cadena_rechazada_no_registra_sus_tramas(self):
        flt = ReplayFilter()
        vigia = VigiaContratoAnt(self.ns.bus, self.root / ".human", replay_filter=flt)
        chain = run_until_render(self.ns, "¿Qué es el nodo?", "r4")
        mala = [chain[0], chain[2], chain[1], chain[3], chain[4]]
        v = self._veredicto(vigia, mala)
        self.assertFalse(v["approved"])
        for p in chain:
            self.assertFalse(flt.seen(self.ns.bus.read(p)["mac_hex"]))
        self.assertTrue(self._veredicto(vigia, chain)["approved"])

    def test_tramas_viejas_o_del_futuro_se_rechazan_por_frescura(self):
        chain = run_until_render(self.ns, "¿Qué es el nodo?", "r5")
        ahora = time.time()
        for desfase in (3600, -3600):
            with mock.patch("ants.ant_06_vigia_contrato.time.time", return_value=ahora + desfase):
                v = self._veredicto(self.ns.a6, chain)
            self.assertFalse(v["approved"])
            self.assertFalse(v["checks"]["frames_fresh"])
            self.assertTrue(v["checks"]["chain_integrity"])
            self.assertTrue(v["checks"]["no_replay"])

    def test_filtro_acotado_descarta_lo_mas_antiguo(self):
        flt = ReplayFilter(capacity=2)
        for k in ("a", "b", "c"):
            flt.register(k)
        self.assertFalse(flt.seen("a"))
        self.assertTrue(flt.seen("b"))
        self.assertTrue(flt.seen("c"))


if __name__ == "__main__":
    unittest.main()
