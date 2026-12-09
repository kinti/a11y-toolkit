# ACT implementation — a11y-toolkit

Casos corridos: 694 · reglas con casos: 43 · errores: 0

Fuente: clon local de w3c/wcag-act-rules (regenerable con `git clone --depth 1` + `scripts/act_report.py`); outcomes del motor sin lógica por caso. Las reglas renderizadas se miden con el motor RENDERIZADO sobre el clon servido en 127.0.0.1 con las rutas del W3C, sin red.

Nivel por regla con el algoritmo del W3C (act-tools, `getConsistency`): completa (ningún falso positivo ni negativo, todo probado y los criterios declarados), parcial, incoherente o sin probar. El estado de la regla (aprobada, propuesta, retirada) es el del clon.

Navegadores usados: chromium (09o5cg, 59br37, afw4f7, akn7bn, oj04fd); webkit (0ssw9k).

Reglas semiautomáticas (0va7u6, c4a8a4, qt1vmo): exigen juzgar el contenido. El motor pregunta (questions del informe estático) y una persona o un agente responde con evidencia (a11y_oracle, registro sellado a11y-oracle/1). Sin respuestas sus casos salen earl:cantTell si preguntó y earl:inapplicable si no había nada que preguntar; nunca earl:passed por sí solas. El W3C no ha dicho si acepta respuestas de un agente con visión.

- ✓ `09o5cg` (aprobada): completa; declara WCAG2:contrast-enhanced · earl:failed→earl:failed: 13; earl:inapplicable→earl:passed: 11; earl:passed→earl:passed: 11
- ✓ `0ssw9k` (aprobada): completa; declara WCAG2:keyboard, WCAG2:keyboard-no-exception · earl:failed→earl:failed: 2; earl:inapplicable→earl:inapplicable: 5; earl:inapplicable→earl:passed: 4; earl:passed→earl:passed: 4
- ◐ `0va7u6` (aprobada; semiautomática: el motor pregunta, alguien responde): parcial; declara WCAG2:images-of-text, WCAG2:images-of-text-no-exception · earl:failed→earl:cantTell: 5; earl:inapplicable→earl:inapplicable: 2; earl:passed→earl:cantTell: 6; earl:passed→earl:inapplicable: 2
- ✓ `23a2a8` (aprobada): completa; declara WCAG2:non-text-content · earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 3; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 6
- ✓ `24afc2` (aprobada): completa; declara WCAG2:text-spacing · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 5; earl:passed→earl:passed: 6
- ✓ `2779a5` (aprobada): completa; declara WCAG2:page-titled · earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 6
- ✓ `2ee8b8` (propuesta): completa; declara WCAG2:label-in-name · earl:failed→earl:failed: 16; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 2; earl:passed→earl:passed: 16
- ✓ `2t702h` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 3; earl:inapplicable→earl:passed: 4; earl:passed→earl:passed: 5
- ✓ `307n5z` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 3; earl:passed→earl:passed: 4
- ✓ `3e12e1` (propuesta): completa; declara ningún criterio · earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 4
- ✓ `46ca7f` (aprobada): completa; declara ningún criterio · earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 6
- ✓ `4e8ab6` (aprobada): completa; declara ningún criterio · earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 3; earl:passed→earl:passed: 7
- ✓ `59796f` (aprobada): completa; declara WCAG2:non-text-content, WCAG2:name-role-value · earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 1; earl:passed→earl:passed: 4
- ✓ `59br37` (propuesta): completa; declara WCAG2:resize-text · earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 1; earl:passed→earl:passed: 4
- ✓ `5c01ea` (propuesta): completa; declara ningún criterio · earl:failed→earl:failed: 2; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 1; earl:passed→earl:inapplicable: 13
- ✓ `5f99a7` (aprobada): completa; declara ningún criterio · earl:failed→earl:failed: 2; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 5
- ✓ `674b10` (aprobada): completa; declara ningún criterio · earl:failed→earl:failed: 2; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 4; earl:passed→earl:passed: 3
- ✓ `6a7281` (aprobada): completa; declara ningún criterio · earl:failed→earl:failed: 7; earl:inapplicable→earl:inapplicable: 4; earl:passed→earl:inapplicable: 9; earl:passed→earl:passed: 1
- ✓ `6cfa84` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 2; earl:passed→earl:passed: 6
- ✓ `73f2c2` (aprobada): completa; declara WCAG2:identify-input-purpose · earl:failed→earl:failed: 10; earl:inapplicable→earl:passed: 11; earl:passed→earl:passed: 9
- ✓ `78fd32` (aprobada): completa; declara WCAG2:text-spacing · earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 6; earl:passed→earl:passed: 8
- ✓ `7d6734` (aprobada): completa; declara WCAG2:non-text-content · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 3; earl:passed→earl:inapplicable: 3
- ✓ `8fc3b6` (aprobada): completa; declara WCAG2:non-text-content · earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 7; earl:passed→earl:passed: 4
- ✓ `97a4e1` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 4; earl:passed→earl:inapplicable: 1; earl:passed→earl:passed: 6
- ✓ `9e45ec` (aprobada): completa; declara WCAG2:text-spacing · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 5; earl:passed→earl:passed: 6
- ✓ `a25f45` (aprobada): completa; declara WCAG2:info-and-relationships · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 6; earl:passed→earl:passed: 8
- ✓ `afw4f7` (aprobada): completa; declara WCAG2:contrast-minimum · earl:failed→earl:failed: 11; earl:inapplicable→earl:passed: 11; earl:passed→earl:passed: 12
- ✓ `akn7bn` (aprobada): completa; declara WCAG2:keyboard, WCAG2:keyboard-no-exception · earl:failed→earl:failed: 1; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 5; earl:passed→earl:inapplicable: 2
- ✓ `b33eff` (aprobada): completa; declara WCAG2:orientation · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 5; earl:passed→earl:passed: 3
- ✓ `b4f0c3` (aprobada): completa; declara WCAG2:resize-text · earl:failed→earl:failed: 7; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 3; earl:passed→earl:passed: 5
- ✓ `b5c3f8` (aprobada): completa; declara WCAG2:language-of-page · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 2; earl:passed→earl:passed: 1
- ✓ `bc659a` (aprobada): completa; declara WCAG2:timing-adjustable, WCAG2:interruptions, WCAG2:change-on-request · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 7; earl:passed→earl:passed: 3
- ✓ `bf051a` (aprobada): completa; declara WCAG2:language-of-page · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 2
- ✓ `bisz58` (aprobada): completa; declara WCAG2:interruptions, WCAG2:change-on-request · earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 7; earl:passed→earl:passed: 2
- ✓ `c487ae` (aprobada): completa; declara WCAG2:name-role-value, WCAG2:link-purpose-in-context, WCAG2:link-purpose-link-only · earl:failed→earl:failed: 11; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 5; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 9
- ◐ `c4a8a4` (aprobada; semiautomática: el motor pregunta, alguien responde): parcial; declara WCAG2:page-titled · earl:failed→earl:cantTell: 3; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:cantTell: 3
- ✓ `cae760` (propuesta): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 3; earl:passed→earl:passed: 3
- ✓ `de46e4` (aprobada): completa; declara WCAG2:language-of-parts · earl:failed→earl:failed: 9; earl:inapplicable→earl:passed: 5; earl:passed→earl:passed: 5
- ✓ `e086e5` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 9; earl:inapplicable→earl:passed: 3; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 8
- ✓ `ffd0e9` (propuesta): completa; declara ningún criterio · earl:failed→earl:failed: 8; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 1; earl:passed→earl:inapplicable: 1; earl:passed→earl:passed: 4
- ✓ `m6b1q3` (aprobada): completa; declara WCAG2:name-role-value · earl:failed→earl:failed: 2; earl:inapplicable→earl:passed: 2; earl:passed→earl:passed: 4
- ✓ `oj04fd` (aprobada): completa; declara WCAG2:focus-visible · earl:failed→earl:failed: 1; earl:inapplicable→earl:inapplicable: 3; earl:passed→earl:passed: 5
- ◐ `qt1vmo` (aprobada; semiautomática: el motor pregunta, alguien responde): parcial; declara WCAG2:non-text-content · earl:failed→earl:cantTell: 3; earl:inapplicable→earl:inapplicable: 10; earl:passed→earl:cantTell: 3

**Reglas aprobadas del W3C: 34 completas, 3 parciales, 0 incoherentes, de 37**
**Reglas propuestas: 6 completas, 0 parciales, 0 incoherentes, de 42**
**Fallos esperados detectados: 213/224** (hay fallos perdidos)
**Coincidencia exacta de outcome: 497/694 (72%)**. De las 197 discrepancias, 174 son cambios entre passed e inapplicable y 23 tienen otros resultados.
**Casos de reglas semiautomáticas: 0 con respuesta verificada del oráculo (earl:semiAuto), 23 preguntados sin respuesta (earl:cantTell), 15 sin pregunta (earl:inapplicable)**
Generado el 2026-12-09 contra w3c/wcag-act-rules 1255390.

Datos aportados por el proveedor; el W3C no los verifica
ni respalda (alcance del listado oficial).
