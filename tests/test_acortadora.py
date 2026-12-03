# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ants.ant_08_acortadora import AcortadoraAnt
from lbh.bus import LBHBus
from lbh.protocol import AntRole, SignalType
from lbh.shortener import BitlyClient, ShortenerError, get_token
from tests.helpers import make_root


def fake_request_ok(url, token, payload):
    return {"link": "https://bit.ly/hormigasais", "id": "bit.ly/hormigasais"}


def fake_request_sin_link(url, token, payload):
    return {"status": "error"}


def fake_request_excepcion_red(url, token, payload):
    raise TimeoutError("simulated timeout")


class BitlyClientTests(unittest.TestCase):
    def test_acorta_con_mock_sin_red_real(self):
        client = BitlyClient(token="token-de-prueba", request_fn=fake_request_ok)
        r = client.shorten("https://hormigasais.com")
        self.assertEqual(r["short_url"], "https://bit.ly/hormigasais")
        self.assertEqual(r["long_url"], "https://hormigasais.com")

    def test_url_invalida_se_rechaza(self):
        client = BitlyClient(token="token-de-prueba", request_fn=fake_request_ok)
        with self.assertRaises(ShortenerError):
            client.shorten("hormigasais.com")

    def test_respuesta_sin_link_falla(self):
        client = BitlyClient(token="token-de-prueba", request_fn=fake_request_sin_link)
        with self.assertRaises(ShortenerError):
            client.shorten("https://hormigasais.com")

    def test_token_vacio_falla(self):
        with self.assertRaises(ShortenerError):
            BitlyClient(token="", request_fn=fake_request_ok)

    def test_excepcion_inesperada_se_normaliza_a_shortener_error(self):
        client = BitlyClient(token="token-de-prueba", request_fn=fake_request_excepcion_red)
        with self.assertRaises(ShortenerError):
            client.shorten("https://hormigasais.com")

    def test_get_token_desde_env_y_falla_si_falta(self):
        with tempfile.TemporaryDirectory() as tmp:
            token_file = Path(tmp) / "bitly.token"
            token_file.write_text("  mi-token-secreto \n", encoding="utf-8")
            with patch.dict(os.environ, {"BITLY_TOKEN_PATH": str(token_file)}, clear=False):
                self.assertEqual(get_token(), "mi-token-secreto")

            faltante = Path(tmp) / "no_existe.token"
            with patch.dict(os.environ, {"BITLY_TOKEN_PATH": str(faltante)}, clear=False):
                with self.assertRaises(ShortenerError):
                    get_token()


class AcortadoraAntTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root(self)
        self.bus = LBHBus(self.root)
        self.client = BitlyClient(token="token-de-prueba", request_fn=fake_request_ok)

    def test_emite_short_link_firmado_con_human_presente(self):
        ant = AcortadoraAnt(self.bus, self.root / ".human", self.client)
        path = ant.run("https://hormigasais.com", "s1")
        m = self.bus.read(path)
        self.assertEqual(m["role"], AntRole.ACORTADORA)
        self.assertEqual(m["sig_type"], SignalType.SHORT_LINK)
        self.assertTrue(m["payload"]["ok"])
        self.assertEqual(m["payload"]["short_url"], "https://bit.ly/hormigasais")
        self.assertIn("mac_hex", m)

    def test_sin_human_emite_alert_y_no_llama_al_acortador(self):
        llamado = {"veces": 0}

        def request_que_no_debe_llamarse(url, token, payload):
            llamado["veces"] += 1
            return fake_request_ok(url, token, payload)

        human_vacio = self.root / "human_vacio"
        human_vacio.touch()

        client = BitlyClient(token="t", request_fn=request_que_no_debe_llamarse)
        ant = AcortadoraAnt(self.bus, human_vacio, client)
        path = ant.run("https://hormigasais.com", "s2")
        m = self.bus.read(path)

        self.assertEqual(m["sig_type"], SignalType.ALERT)
        self.assertFalse(m["payload"]["ok"])
        self.assertEqual(llamado["veces"], 0)

    def test_fallo_del_acortador_emite_alert(self):
        client_roto = BitlyClient(token="t", request_fn=fake_request_excepcion_red)
        ant = AcortadoraAnt(self.bus, self.root / ".human", client_roto)
        path = ant.run("https://hormigasais.com", "s3")
        m = self.bus.read(path)

        self.assertEqual(m["sig_type"], SignalType.ALERT)
        self.assertFalse(m["payload"]["ok"])

    def test_acortadora_no_participa_en_expected_chain(self):
        from ants.ant_06_vigia_contrato import EXPECTED_CHAIN
        roles_de_la_cadena = [role for role, _sig in EXPECTED_CHAIN]
        self.assertNotIn(AntRole.ACORTADORA, roles_de_la_cadena)


if __name__ == "__main__":
    unittest.main()
