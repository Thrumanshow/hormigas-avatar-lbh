# Alcance y Verificacion — HormigasAIS (Borrador en Ensayo)

| Afirmacion | Evidencia / Test | Reproducibilidad |
| :--- | :--- | :--- |
| Codificacion, decodificacion y rechazo de alteraciones HMAC-SHA256 en tramas LBH1 | `tests/test_protocol.py` | `python3 -m unittest tests/test_protocol.py` |
| Aislamiento de clave via `LBH_KEY_PATH`, permisos restrictivos y rechazo de entradas invalidas | `tests/test_protocol_extra.py` | `python3 -m unittest tests/test_protocol_extra.py` |

## Limitaciones, suposiciones y no verificado
- **Identidad de agente:** los roles comparten clave HMAC; el MAC verifica integridad y posesion de la clave compartida, no identidad criptografica individual por hormiga.
- **Anti-repeticion:** `decode_lbh_frame` no impone ventana temporal ni contador de secuencia contra reenvio de tramas validas.
- **Estado del ensayo:** el ensayo inicial se realizo en `_tmp/`; posteriormente, `docs/SCOPE.md` y `tests/test_protocol_extra.py` se incorporaron a la rama local `chore/scope-y-protocol-extra-tests`. El commit permanece local y no se ha publicado en `origin`.
