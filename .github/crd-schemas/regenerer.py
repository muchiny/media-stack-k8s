#!/usr/bin/env python3
"""Regenere les schemas JSON de kubeconform depuis les CRD INSTALLEES.

Le catalogue datreeio a du retard sur les outils (cf. ImageUpdater en 2026) :
la CI consulte d'abord ces schemas locaux, qui suivent exactement la version
deployee. A relancer apres chaque montee de Kargo ou d'Argo Rollouts :

    kubectl get crd <crd> [<crd>...] -o json | .github/crd-schemas/regenerer.py

Ecrit .github/crd-schemas/<groupe>/<kind>_<version>.json (format
openapi2jsonschema attendu par -schema-location de kubeconform).
"""
import json
import os
import sys

RACINE = os.path.dirname(os.path.abspath(__file__))


def crds(flux):
    """Accepte un objet CRD, une List, ou plusieurs objets concatenes."""
    dec, texte, i = json.JSONDecoder(), flux.read(), 0
    while i < len(texte):
        while i < len(texte) and texte[i].isspace():
            i += 1
        if i >= len(texte):
            break
        obj, i = dec.raw_decode(texte, i)
        yield from obj.get("items", [obj])


for crd in crds(sys.stdin):
    groupe = crd["spec"]["group"]
    kind = crd["spec"]["names"]["kind"].lower()
    for version in crd["spec"]["versions"]:
        if not version.get("served"):
            continue
        schema = {"$schema": "http://json-schema.org/draft-07/schema#"}
        schema.update(version["schema"]["openAPIV3Schema"])
        dossier = os.path.join(RACINE, groupe)
        os.makedirs(dossier, exist_ok=True)
        chemin = os.path.join(dossier, f"{kind}_{version['name']}.json")
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(schema, f, indent=2)
            f.write("\n")
        print(os.path.relpath(chemin, os.path.dirname(os.path.dirname(RACINE))))
