# -*- coding: utf-8 -*-
"""Guarda de paquete de datos: rechaza un cl.json malo antes de escribirlo."""
import os

import minsal_chile

REQUERIDOS = ("n", "t", "u", "lat", "lon", "tel", "dir", "com", "pub", "src", "h")


def _campos_faltantes(centro):
    faltan = []
    for campo in REQUERIDOS:
        if campo not in centro:
            faltan.append(campo)
    if centro.get("u") == 1 and "tu" not in centro:
        faltan.append("tu")
    return faltan


def _uno(v):
    if isinstance(v, str):
        return v
    if v is None:
        return "nada"
    return str(v)


def problemas(nuevo, vivo, registros, tope=0.02):
    salidas = []
    for ruta, nombre in ((minsal_chile._REVISADAS_ESP, "especialidades_revisadas.json"),
                        (minsal_chile._HORARIOS, "horarios_revisados.json"),
                        (minsal_chile._REVISADAS, "coordenadas_revisadas.json")):
        if not os.path.exists(ruta):
            salidas.append("falta el archivo {}".format(nombre))
    por_campo = {}
    ejemplos = {}
    for c in nuevo:
        for campo in _campos_faltantes(c):
            por_campo[campo] = por_campo.get(campo, 0) + 1
            if campo not in ejemplos:
                ejemplos[campo] = c.get("n") or c.get("com") or "?"
    for campo in REQUERIDOS:
        if campo in por_campo:
            salidas.append("falta el campo «{}» en {} centros (ej.: {})".format(
                campo, por_campo[campo], ejemplos[campo]))
    if "tu" in por_campo:
        salidas.append("falta el campo «tu» en {} centros (ej.: {})".format(
            por_campo["tu"], ejemplos["tu"]))
    if len(nuevo) < len(vivo) * (1 - tope):
        salidas.append("baja de {} a {} centros".format(len(vivo), len(nuevo)))
    por_codigo = {}
    for r in registros:
        codigo = str(r.get("EstablecimientoCodigo"))
        if codigo in minsal_chile.COORDENADAS_FALTANTES or codigo in minsal_chile.REVISADAS or codigo in minsal_chile.HORARIOS:
            por_codigo[codigo] = r
    for codigo in sorted(por_codigo):
        e = minsal_chile.transformar([por_codigo[codigo]])[0]
        centro = None
        for c in nuevo:
            if c.get("n") == e.get("n") and c.get("com") == e.get("com"):
                centro = c
                break
        if centro is None:
            salidas.append("codigo {}: falta el centro revisado".format(codigo))
            continue
        if codigo in minsal_chile.COORDENADAS_FALTANTES:
            r = por_codigo[codigo]
            if minsal_chile.numero(r.get("Latitud")) is None or minsal_chile.numero(r.get("Longitud")) is None:
                lat, lon = minsal_chile.COORDENADAS_FALTANTES[codigo]
                if abs(centro.get("lat", 0) - lat) > 1e-5 or abs(centro.get("lon", 0) - lon) > 1e-5:
                    salidas.append("codigo {}: coordenadas distintas de las revisadas".format(codigo))
        if codigo in minsal_chile.REVISADAS and minsal_chile.REVISADAS[codigo].get("decision") == "excluir":
            if centro.get("u") != 0:
                salidas.append("codigo {}: excluir pero u != 0".format(codigo))
        if codigo in minsal_chile.HORARIOS:
            if centro.get("ho") != minsal_chile.HORARIOS[codigo].get("h"):
                salidas.append("codigo {}: horario distinto del revisado".format(codigo))
    return salidas


def diferencias(nuevo, vivo):
    def clave(c):
        return (c.get("n"), c.get("com"))

    def contar(lista):
        m = {}
        for c in lista:
            k = clave(c)
            m[k] = m.get(k, 0) + 1
        return m

    n_nuevo = contar(nuevo)
    n_vivo = contar(vivo)
    salidas = []
    for k in sorted(set(n_nuevo) - set(n_vivo)):
        salidas.append("AGREGADO: {} ({})".format(k[0], k[1]))
    for k in sorted(set(n_vivo) - set(n_nuevo)):
        salidas.append("QUITADO: {} ({})".format(k[0], k[1]))
    por_nuevo = {}
    for c in nuevo:
        por_nuevo.setdefault(clave(c), []).append(c)
    por_vivo = {}
    for c in vivo:
        por_vivo.setdefault(clave(c), []).append(c)
    for k in sorted(set(n_nuevo) & set(n_vivo)):
        vivos = por_vivo[k]
        nue = por_nuevo[k]
        for i in range(max(len(vivos), len(nue))):
            a = vivos[i] if i < len(vivos) else {}
            b = nue[i] if i < len(nue) else {}
            campos = set(a.keys()) | set(b.keys())
            for campo in sorted(campos):
                va = a.get(campo)
                vb = b.get(campo)
                if va != vb:
                    salidas.append("CAMBIA: {} ({}): {}: {} -> {}".format(
                        k[0], k[1], campo, _uno(va), _uno(vb)))
    return salidas
