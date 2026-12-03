# Alcance y Verificacion — HormigasAIS (Borrador en Ensayo)

| Afirmacion | Evidencia / Test | Reproducibilidad |
| :--- | :--- | :--- |
| Codificacion, decodificacion y rechazo de alteraciones HMAC-SHA256 en tramas LBH1 | `tests/test_protocol.py` | `python3 -m unittest tests/test_protocol.py` |
| Aislamiento de clave via `LBH_KEY_PATH`, permisos restrictivos y rechazo de entradas invalidas | `tests/test_protocol_extra.py` | `python3 -m unittest tests/test_protocol_extra.py` |
| La Vigia rechaza una cadena de tramas ya aprobada (por su MAC) y tramas fuera de la ventana de frescura; una cadena rechazada no registra sus tramas | `tests/test_vigia_anti_replay.py` | `python3 -m unittest tests/test_vigia_anti_replay.py` |

## Limitaciones, suposiciones y no verificado
- **Identidad de agente:** los roles comparten clave HMAC; el MAC verifica integridad y posesion de la clave compartida, no identidad criptografica individual por hormiga.
- **Anti-repeticion (parcial):** la Vigia rechaza una cadena cuyas tramas (identificadas por su MAC) ya fueron aprobadas por esa misma instancia, y las tramas fuera de la ventana de frescura (`max_age_sec`, 300 s por defecto, simetrica). El registro es en memoria, FIFO y acotado (4096 MAC); no persiste. `scripts/run_cycle.py` crea una Vigia por proceso, asi que el filtro solo cubre repeticiones dentro de un mismo proceso (p. ej. `scripts/chat.py`); no protege entre ciclos ni entre procesos. No cubre las tramas que no pasan por la Vigia (feromona de conocimiento, veredicto). `decode_lbh_frame` sigue sin estado y el formato de la trama no cambia.
- **Estado del ensayo:** el ensayo inicial se realizo en `_tmp/`; posteriormente, `docs/SCOPE.md` y `tests/test_protocol_extra.py` se incorporaron al repositorio mediante la rama `chore/scope-y-protocol-extra-tests`.
