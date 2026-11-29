#!/usr/bin/env python3
"""Nivel del cribado derivado de la aritmética de la nota.

`penalty_counts` y `compute_verdict` convierten los hallazgos en conteos
ponderados y en un nivel con nombre neutro. El umbral 90 sale de la tabla de
pesos (un hallazgo alto resta 12 y deja la nota en 88): no es un número
decorativo, y estos tests lo atan a `compute_score` para que no puedan
separarse. Ningún nivel afirma conformidad: `clean` es «sin hallazgos
automáticos».
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from a11y_toolkit.a11yaudit import (  # noqa: E402
    VERDICT_LEVELS, compute_score, compute_verdict, penalty_counts)

# 1. conteos por severidad: la misma tabla que la nota
c = penalty_counts([{'severity': 'high'}, {'severity': 'medium'}, {'severity': 'low'},
                    {'severity': 'low'}, {'severity': 'critical'}])  # critical no pesa
assert c == {'high': 1, 'medium': 1, 'low': 2, 'total': 4, 'penalty': 22}, c
assert penalty_counts([]) == {'high': 0, 'medium': 0, 'low': 0, 'total': 0, 'penalty': 0}
assert penalty_counts(None) == penalty_counts([]), 'None es «sin hallazgos»'
assert penalty_counts([{}, {'severity': None}, {'severity': 'HIGH'}])['high'] == 1, (
    'mayúsculas y valores vacíos no rompen el conteo')
print('1. conteos por severidad ✓')

# 2. niveles: un solo alto basta, sea cual sea la nota
assert compute_verdict([{'severity': 'high'}], score=99) == 'serious_findings'
assert compute_verdict([{'severity': 'high'}]) == 'serious_findings'
assert compute_verdict([]) == 'clean'
assert compute_verdict(None) == 'clean'
assert compute_verdict([{'severity': 'low'}, {'severity': 'low'}], score=96) == 'high_score'
assert compute_verdict([{'severity': 'low'}] * 5) == 'high_score', 'penalización 10: aún alto'
assert compute_verdict([{'severity': 'medium'}, {'severity': 'low'}] * 2) == 'needs_improvement'
# la nota explícita manda sobre una muestra recortada: 88 con un solo bajo
# visible significa que hay más hallazgos fuera del corte
assert compute_verdict([{'severity': 'low'}], score=88) == 'needs_improvement'
assert compute_verdict([{'severity': 'low'}], score=90) == 'high_score', 'el umbral exacto'
print('2. niveles ✓')

# 3. el nivel no puede separarse de la nota: sin `score`, la penalización de
#    la muestra es la nota, y el nivel tiene que cuadrar con ella
for combinacion in ([], ['low'], ['low'] * 5, ['low'] * 6, ['medium'], ['medium'] * 2,
                    ['high'], ['high', 'high', 'low'], ['medium', 'low', 'low']):
    hallazgos = [{'severity': s} for s in combinacion]
    nota = compute_score(hallazgos)
    nivel = compute_verdict(hallazgos)
    altos = sum(1 for s in combinacion if s == 'high')
    if nota == 100:
        esperado = 'clean'
    elif altos:
        esperado = 'serious_findings'
    else:
        esperado = 'high_score' if nota >= 90 else 'needs_improvement'
    assert nivel == esperado, (combinacion, nota, nivel, esperado)
    assert penalty_counts(hallazgos)['penalty'] == 100 - nota, (
        'la penalización contada es la que la nota resta', combinacion)
print('3. nivel y nota cuentan igual ✓')

# 4. superficie: los cuatro niveles, y solo esos
assert VERDICT_LEVELS == ('serious_findings', 'clean', 'high_score', 'needs_improvement')
vistos = {compute_verdict([{'severity': s} for s in c]) for c in
          ([], ['low'], ['medium'], ['high'], ['medium', 'low', 'low'], ['low'] * 7)}
assert vistos == set(VERDICT_LEVELS), vistos
print('4. los cuatro niveles ✓')

print('OK test_verdict')
