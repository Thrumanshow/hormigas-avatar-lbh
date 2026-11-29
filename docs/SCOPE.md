# Alcance y Verificacion — HormigasAIS (Borrador en Ensayo)

| Afirmacion | Evidencia / Test | Reproducibilidad |
| :--- | :--- | :--- |
| Codificacion, decodificacion y rechazo de alteraciones HMAC-SHA256 en tramas LBH1 | `tests/test_protocol.py` | `python3 -m unittest tests/test_protocol.py` |
| Aislamiento de clave via `LBH_KEY_PATH`, permisos restrictivos y rechazo de entradas invalidas | `tests/test_protocol_extra.py` | `python3 -m unittest tests/test_protocol_extra.py` |

## Limitaciones, suposiciones y no verificado
- **Identidad de agente:** los roles comparten clave HMAC; el MAC verifica integridad y posesion de la clave compartida, no identidad criptografica individual por hormiga.
- **Anti-repeticion:** `decode_lbh_frame` no impone ventana temporal ni contador de secuencia contra reenvio de tramas validas.
- **Estado del ensayo:** este archivo y la prueba extra estan en `_tmp/` bajo ensayo aislado y no han modificado archivos versionados del repositorio.
