# ACT implementation — a11y-toolkit

Casos corridos: 355 · reglas con casos: 20 · errores: 0

Fuente: clon local de w3c/wcag-act-rules (regenerable con `git clone --depth 1` + `scripts/act_report.py`); outcomes del motor sin lógica por caso. Contraste (afw4f7) medido con el motor RENDERIZADO sobre file:// del clon.

Consistencia ACT por regla (esperado → outcome, recuentos):

- ✓ `23a2a8`: earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 3; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 6
- ✓ `2779a5`: earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 6
- ✓ `2ee8b8`: earl:failed→earl:failed: 16; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 2; earl:passed→earl:passed: 16
- ✓ `3e12e1`: earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 4
- ✓ `59796f`: earl:failed→earl:failed: 3; earl:inapplicable→earl:inapplicable: 4; earl:inapplicable→earl:passed: 1; earl:passed→earl:passed: 4
- ✓ `674b10`: earl:failed→earl:failed: 2; earl:inapplicable→earl:inapplicable: 2; earl:inapplicable→earl:passed: 4; earl:passed→earl:passed: 3
- ✓ `6a7281`: earl:failed→earl:failed: 7; earl:inapplicable→earl:inapplicable: 4; earl:passed→earl:inapplicable: 9; earl:passed→earl:passed: 1
- ✓ `6cfa84`: earl:failed→earl:failed: 6; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 2; earl:passed→earl:passed: 6
- ✓ `73f2c2`: earl:failed→earl:failed: 10; earl:inapplicable→earl:passed: 11; earl:passed→earl:passed: 9
- ✓ `97a4e1`: earl:failed→earl:failed: 5; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 4; earl:passed→earl:inapplicable: 1; earl:passed→earl:passed: 6
- ✓ `afw4f7`: earl:failed→earl:failed: 11; earl:inapplicable→earl:passed: 11; earl:passed→earl:passed: 12
- ✓ `b4f0c3`: earl:failed→earl:failed: 7; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 3; earl:passed→earl:passed: 5
- ✓ `b5c3f8`: earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 2; earl:passed→earl:passed: 1
- ✓ `bc659a`: earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 7; earl:passed→earl:passed: 3
- ✓ `bf051a`: earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:passed→earl:passed: 2
- ✓ `c487ae`: earl:failed→earl:failed: 11; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 5; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 9
- ✓ `cae760`: earl:failed→earl:failed: 4; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 3; earl:passed→earl:passed: 3
- ✓ `de46e4`: earl:failed→earl:failed: 9; earl:inapplicable→earl:passed: 5; earl:passed→earl:passed: 5
- ✓ `e086e5`: earl:failed→earl:failed: 9; earl:inapplicable→earl:passed: 3; earl:passed→earl:inapplicable: 2; earl:passed→earl:passed: 8
- ✓ `ffd0e9`: earl:failed→earl:failed: 8; earl:inapplicable→earl:inapplicable: 1; earl:inapplicable→earl:passed: 1; earl:passed→earl:inapplicable: 1; earl:passed→earl:passed: 4

**Reglas consistentes: 20/20**
**Fallos esperados detectados: 134/134** (ninguno perdido)
**Coincidencia exacta de outcome: 273/355 (77%)**: el resto son pasos entre passed e inapplicable (límites de aplicabilidad), que la consistencia ACT no cuenta como fallo.
Generado el 2026-11-29 contra w3c/wcag-act-rules 4ce3d61.

Datos aportados por el proveedor; el W3C no los verifica
ni respalda (alcance del listado oficial).
