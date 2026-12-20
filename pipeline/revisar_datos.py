"""Freno antes de publicar: compara el paquete nuevo con el publicado.

Uso: python revisar_datos.py <meta_publicada> <meta_nueva>
Falla (y GitHub avisa por correo) si el paquete nuevo trae muchos centros menos: suele ser una descarga cortada
del MINSAL o de OpenStreetMap, y es mejor dejar los datos de la semana anterior.
"""
import json
import os
import sys

MINIMO = 0.9  # el nuevo debe tener al menos el 90 % de lo publicado


def informar(publicada, nueva):
    """Nombra las urgencias que entran, salen o quedan fuera. No frena: deja alertas.txt junto al paquete nuevo."""
    def leer(meta, archivo):
        ruta = os.path.join(os.path.dirname(meta), archivo)
        if not os.path.exists(ruta):
            return None
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)

    antes, ahora = leer(publicada, "cl.json"), leer(nueva, "cl.json")
    if antes is not None and ahora is not None:
        a = {(c["n"], c["com"]) for c in antes if c.get("u")}
        b = {(c["n"], c["com"]) for c in ahora if c.get("u")}
        for titulo, grupo in (("entra", b - a), ("sale", a - b)):
            for n, com in sorted(grupo, key=lambda x: (x[1], x[0])):
                print("[Revisión] Urgencia que {}: {} ({})".format(titulo, n, com))
    lineas = ["Urgencia abierta fuera del paquete: {nombre} ({comuna}): {motivo}".format(**x)
              for x in leer(nueva, "urgencias_fuera.json") or []]
    for linea in lineas:
        print("[Revisión] " + linea)
    with open(os.path.join(os.path.dirname(nueva), "alertas.txt"), "w", encoding="utf-8") as f:
        f.write("".join(x + "\n" for x in lineas))


def main(publicada, nueva):
    informar(publicada, nueva)
    with open(publicada, encoding="utf-8") as f:
        antes = json.load(f)
    with open(nueva, encoding="utf-8") as f:
        ahora = json.load(f)
    if ahora.get("esquema") != antes.get("esquema"):
        # Cambió a propósito qué entra al paquete: los totales no se pueden comparar con la versión anterior.
        print("[Revisión] Esquema nuevo ({} → {}): se publica sin comparar totales.".format(antes.get("esquema"), ahora.get("esquema")))
        return
    if not ahora.get("sha256"):
        sys.exit("[Revisión] No se publica: la meta nueva no trae sha256")
    problemas = []
    for clave in ("total", "con_urgencia", "con_telefono"):
        if ahora[clave] < antes[clave] * MINIMO:
            problemas.append("{}: {} → {}".format(clave, antes[clave], ahora[clave]))
    if ahora["emergencia"]["ambulancia"] != antes["emergencia"]["ambulancia"]:
        problemas.append("ambulancia cambió: {} → {}".format(antes["emergencia"]["ambulancia"], ahora["emergencia"]["ambulancia"]))
    if problemas:
        sys.exit("[Revisión] No se publica: " + "; ".join(problemas))
    print("[Revisión] OK: {total} centros, {con_urgencia} con urgencia, {con_telefono} con teléfono.".format(**ahora))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
