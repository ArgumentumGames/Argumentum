#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recensement des noeuds d'une carte mentale FreeMind, noeud par noeud (#2488).

Ce que mesure cet outil
-----------------------
Sur un fichier `.mm` (carte mentale FreeMind), pour chaque noeud, sur SA PROPRE note
(le `<richcontent>` qui est son ENFANT DIRECT) :

  description  le texte des `<p>` de la note, HORS ce qui est dans un `<i>` ;
  exemple      le texte des `<i>` de la note ;
  lien         l'attribut `LINK` DU NOEUD.

Puis la repartition des liens : `http(s)`, ancre `#guid`, guid nu, autre.

PIEGE -- LE COMPTE PAR SOUS-ARBRE
---------------------------------
`node.iter("i")` parcourt le SOUS-ARBRE du noeud : la note d'un enfant est alors
comptee chez son parent. Sur la carte mentale FR mesuree dans #2488, le compte par
sous-arbre trouve 839 noeuds "avec exemple" (donc 174 sans) alors que le compte
par noeud en trouve 798 (donc 215 sans) -- la difference est le nombre de
parents dont un enfant porte l'exemple. C'est le compte PAR NOEUD qui fait foi ;
l'outil affiche les deux pour que l'ecart soit visible et non subi.

CONDITION D'EXECUTION
---------------------
Hors ligne, std-lib seule, aucun reseau, aucune ecriture, aucun artefact de
depot requis : l'outil se joue sur un CHEMIN passe en argument. Le `.mm` mesure
ici (carte FR publiee dans l'archive de la page Telechargements) n'est pas dans
le depot -- c'est ce qui rend ce script hors du workflow CI : il n'a pas
d'entree commitee. `--self-test` se rejoue sans aucun fichier.

Usage :
    python tools/2488-mindmap-node-census.py <fichier.mm>
    python tools/2488-mindmap-node-census.py --self-test

Codes de sortie : 0 = succes ; 1 = auto-test en echec ; 2 = entrée illisible
(nom de la cause dans la sortie).
"""

import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

GUID_RE = re.compile(r"^#?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def own_note(node):
    """La note du noeud : ses enfants <richcontent> directs, jamais ceux de ses descendants."""
    return [c for c in node if c.tag == "richcontent"]


def text_outside_i(elem):
    """itertext de elem, en sautant chaque sous-arbre <i>."""
    if elem.tag == "i":
        return ""
    parts = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        parts.append(text_outside_i(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def census(nodes):
    """Renvoie le recensement par noeud et le compte par sous-arbre (le piege)."""
    desc = ex = link = 0
    all_three = 0
    without_desc, without_ex, without_link = [], [], []
    links = {"http(s)": [], "#guid": [], "guid nu": [], "autre": []}
    subtree_with_example = 0
    for n in nodes:
        note = own_note(n)
        d = "".join(text_outside_i(p) for r in note for p in r.iter("p")).strip()
        e = "".join("".join(i.itertext()) for r in note for i in r.iter("i")).strip()
        l = n.get("LINK") or ""
        if d:
            desc += 1
        else:
            without_desc.append(n.get("TEXT"))
        if e:
            ex += 1
        else:
            without_ex.append(n.get("TEXT"))
        if d and e and l:
            all_three += 1
        if l:
            link += 1
            if l.lower().startswith(("http://", "https://")):
                links["http(s)"].append(l)
            elif GUID_RE.match(l):
                links["#guid" if l.startswith("#") else "guid nu"].append(l)
            else:
                links["autre"].append(l)
        else:
            without_link.append(n.get("TEXT"))
        if any("".join(i.itertext()).strip() for i in n.iter("i")):
            subtree_with_example += 1
    return {
        "nodes": len(nodes),
        "desc": desc, "ex": ex, "link": link, "all_three": all_three,
        "without_desc": without_desc, "without_ex": without_ex, "without_link": without_link,
        "links": links,
        "subtree_with_example": subtree_with_example,
        "nodes_with_id": sum(1 for n in nodes if n.get("ID")),
    }


def render(c, hosts_note=True):
    lines = []
    lines.append("NOEUX : %d" % c["nodes"])
    lines.append("avec description : %d | sans : %d" % (c["desc"], len(c["without_desc"])))
    lines.append("avec exemple     : %d | sans : %d" % (c["ex"], len(c["without_ex"])))
    lines.append("avec lien        : %d | sans : %d" % (c["link"], len(c["without_link"])))
    lines.append("les trois a la fois : %d" % c["all_three"])
    total = c["nodes"]
    lines.append("noeuds portant un ID : %d" % c["nodes_with_id"])
    parts = c["links"]
    lines.append("LIENS : %d | http(s) : %d | #guid : %d | guid nu : %d | autre : %d" % (
        sum(len(v) for v in parts.values()), len(parts["http(s)"]), len(parts["#guid"]),
        len(parts["guid nu"]), len(parts["autre"])))
    if hosts_note and parts["http(s)"]:
        hosts = Counter(l.split("/")[2].lower() for l in parts["http(s)"])
        lines.append("hotes distincts : %d | premiers : %s" % (
            len(hosts), ", ".join("%s (%d)" % (h, n) for h, n in hosts.most_common(6))))
    lines.append("PIEGE -- compte par SOUS-ARBRE (a ne pas utiliser) : %d avec exemple" % c["subtree_with_example"])
    return "\n".join(lines)


def synthetic_tree():
    """Un parent sans exemple, un enfant qui en porte un : le piege du sous-arbre.

    Et un noeud « exemple seul » : sa note ne porte QUE l'exemple, aucun texte
    hors <i>. Sans lui, un outil qui lirait l'exemple comme une description
    garderait un auto-test vert (reserve K1 de #2494)."""
    xml = """<map version="1.0.1">
  <node TEXT="parent">
    <richcontent TYPE="NOTE"><html><body><p><font size="4">description du parent</font></p><p><i /></p></body></html></richcontent>
    <node TEXT="enfant">
      <richcontent TYPE="NOTE"><html><body><p><font size="4">description de l'enfant</font></p><p><i>exemple de l'enfant</i></p></body></html></richcontent>
    </node>
    <node TEXT="sans lien">
      <richcontent TYPE="NOTE"><html><body><p><font size="4">description seule</font></p></body></html></richcontent>
    </node>
    <node TEXT="exemple seul">
      <richcontent TYPE="NOTE"><html><body><p><i>exemple sans description</i></p></body></html></richcontent>
    </node>
  </node>
</map>"""
    return list(ET.fromstring(xml).iter("node"))


def self_test():
    """Chaque attendue est ecrite a la main, jamais par l'outil ; un piege non distingue est un echec."""
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    c = census(synthetic_tree())
    check("4 noeuds", c["nodes"] == 4, "obtenu %d" % c["nodes"])
    check("3 descriptions", c["desc"] == 3, "obtenu %d" % c["desc"])
    # le texte des <i> est l'exemple, jamais la description : le noeud « exemple seul »
    # a du texte dans sa note et n'a PAS de description
    check("sans description = ['exemple seul']", c["without_desc"] == ["exemple seul"],
          "obtenu %r" % (c["without_desc"],))
    # le parent n'a PAS d'exemple, meme si son enfant en a un
    check("2 noeuds avec exemple (l'enfant, l'exemple seul)", c["ex"] == 2, "obtenu %d" % c["ex"])
    check("sans exemple = ['parent', 'sans lien']", c["without_ex"] == ["parent", "sans lien"],
          "obtenu %r" % (c["without_ex"],))
    check("aucun lien, aucun noeud avec les trois", c["link"] == 0 and c["all_three"] == 0,
          "obtenu (%d, %d)" % (c["link"], c["all_three"]))
    # le piege : par sous-arbre, le parent serait compte comme porteur d'exemple
    check("le compte par sous-arbre trouve 3 porteurs (le piege)", c["subtree_with_example"] == 3,
          "obtenu %d" % c["subtree_with_example"])
    check("les deux comptes different (le piege est distingue)", c["ex"] != c["subtree_with_example"],
          "les deux valent %d" % c["ex"])

    # la repartition des liens, sur une carte ou chaque forme figure une fois ;
    # « f » porte un exemple et un lien, mais aucune description
    xml = """<map version="1.0.1">
  <node TEXT="a" ID="ID_1" LINK="https://exemple.org/a"/>
  <node TEXT="b" LINK="#0123abcd-4567-89ab-cdef-0123456789ab"/>
  <node TEXT="c" LINK="0123abcd-4567-89ab-cdef-0123456789ab"/>
  <node TEXT="d" LINK="www.exemple.org/sans-schema"/>
  <node TEXT="e" LINK="une phrase en anglais."/>
  <node TEXT="f" LINK="https://exemple.org/f">
    <richcontent TYPE="NOTE"><html><body><p><i>exemple seul, avec lien</i></p></body></html></richcontent>
  </node>
</map>"""
    c2 = census(list(ET.fromstring(xml).iter("node")))
    got = tuple(len(c2["links"][k]) for k in ("http(s)", "#guid", "guid nu", "autre"))
    check("liens : http(s), #guid, guid nu, autre = (2, 1, 1, 2)", got == (2, 1, 1, 2), "obtenu %r" % (got,))
    check("un seul noeud porte un ID", c2["nodes_with_id"] == 1, "obtenu %d" % c2["nodes_with_id"])
    check("sans exemple : 5 (aucune note)", len(c2["without_ex"]) == 5, "obtenu %d" % len(c2["without_ex"]))
    check("exemple + lien sans description : ni « les trois » ni de description pour f",
          c2["all_three"] == 0 and c2["without_desc"] == ["a", "b", "c", "d", "e", "f"],
          "obtenu (%d, %r)" % (c2["all_three"], c2["without_desc"]))

    red = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        print("%s  %s%s" % ("OK  " if ok else "ECHEC", name, (" -- " + detail) if detail and not ok else ""))
    if red:
        print("auto-test : %d controle(s) rouge(s) sur %d" % (len(red), len(checks)))
        return 1
    print("auto-test : %d controles, tous verts" % len(checks))
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if len(argv) != 1:
        print("usage : python tools/2488-mindmap-node-census.py <fichier.mm> | --self-test", file=sys.stderr)
        return 2
    path = argv[0]
    if not os.path.isfile(path):
        print("refus : fichier introuvable : %s" % path, file=sys.stderr)
        return 2
    try:
        raw = open(path, "rb").read()
        root = ET.fromstring(raw)
    except (ET.ParseError, OSError) as exc:
        print("refus : lecture ou analyse impossible (%s) : %s" % (type(exc).__name__, path), file=sys.stderr)
        return 2
    nodes = list(root.iter("node"))
    if not nodes:
        print("refus : aucun noeud <node> dans la carte : %s" % path, file=sys.stderr)
        return 2
    c = census(nodes)
    print("octets : %d" % len(raw))
    print(render(c))
    print("SANS EXEMPLE (10 premiers) : %s" % ", ".join(repr(t) for t in c["without_ex"][:10]))
    print("SANS LIEN (%d) : %s" % (len(c["without_link"]), ", ".join(repr(t) for t in c["without_link"][:30])))
    for l in c["links"]["autre"]:
        print("LIEN AUTRE : %s" % l[:110])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
