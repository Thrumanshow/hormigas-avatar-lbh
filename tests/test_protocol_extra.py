import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lbh import protocol as proto


class ProtocolExtraTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.key_path = Path(self.tmpdir.name) / "test_lbh.key"
        self.env_patcher = mock.patch.dict(
            os.environ, {"LBH_KEY_PATH": str(self.key_path)}, clear=False
        )
        self.env_patcher.start()
        if hasattr(proto, "_KEY_CACHE"):
            proto._KEY_CACHE = None

    def tearDown(self):
        if hasattr(proto, "_KEY_CACHE"):
            proto._KEY_CACHE = None
        self.env_patcher.stop()
        self.tmpdir.cleanup()

    def test_clave_aislada_en_ruta_temporal_y_permisos(self):
        frame = proto.encode_lbh_frame(
            proto.AntRole.EXPLORADORA,
            proto.SignalType.KNOWLEDGE_PHEROMONE,
            {"tema": "ensayo-hormigasais"},
        )
        decoded = proto.decode_lbh_frame(frame)
        self.assertEqual(decoded["role"], proto.AntRole.EXPLORADORA)
        self.assertEqual(decoded["sig_type"], proto.SignalType.KNOWLEDGE_PHEROMONE)
        self.assertEqual(decoded["payload"]["tema"], "ensayo-hormigasais")
        self.assertTrue(self.key_path.exists())
        mode = stat.S_IMODE(self.key_path.stat().st_mode)
        self.assertEqual(mode & 0o077, 0)

    def test_trama_vacia_o_muy_corta_lanza_value_error(self):
        for bad in (b"", b"L", b"LB", b"LBH", b"LBH1", b"\x00" * 8):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    proto.decode_lbh_frame(bad)

    def test_longitud_declarada_inconsistente_lanza_value_error(self):
        frame = bytearray(
            proto.encode_lbh_frame(
                proto.AntRole.RAZONADORA,
                proto.SignalType.STRUCTURED_REPLY,
                {"ok": True},
            )
        )
        body_len_offset = proto.HEADER_STRUCT.size - 4
        frame[body_len_offset : proto.HEADER_STRUCT.size] = (999999).to_bytes(4, "big")
        with self.assertRaises(ValueError):
            proto.decode_lbh_frame(bytes(frame))

    def test_payload_no_serializable_falla(self):
        with self.assertRaises((TypeError, ValueError)):
            proto.encode_lbh_frame(
                proto.AntRole.EXPLORADORA,
                proto.SignalType.KNOWLEDGE_PHEROMONE,
                {"objeto": object()},
            )


if __name__ == "__main__":
    unittest.main()
