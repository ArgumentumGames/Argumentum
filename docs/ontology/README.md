# Argumentum Ontology

**OWL ontologies for the Argumentum fallacy & virtue taxonomy**, reconciled against the [ASPIC+ / AIF (Argument Interchange Format)](http://www.argumentationresearch.org/aif.html) framework. This directory holds the canonical artefacts for publication (#133).

<!-- index-of-record -->

Ce README est un **index of record** : chaque fichier suivi du dossier est cité avec son statut (`current`, `superseded`, `historical`) — la table des artefacts ci-dessous et la §8 en fin de page. Ajouter un fichier ici sans sa ligne rougit la CI (`python tools/test_docs-index-contract.py`) ; la méthode est dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

| Artefact | Namespace IRI | Size | Subjects | Statut |
|---|---|---|---:|---|
| [`argumentum.owl`](argumentum.owl) | `https://www.argumentum.games/argumentum_fallacies.owl#` | 5 958 474 B (fichier suivi, mesurés 2026-12-29, re-mesurés 2026-12-30) | 1408 fallacies | `current` |
| [`argumentum_virtues.owl`](argumentum_virtues.owl) | `https://www.argumentum.games/argumentum_virtues.owl#` | 1 087 688 B (fichier suivi, mesurés 2026-12-30) | 223 virtues | `current` |

Ce que mesure la colonne « Size » : la taille **en octets du fichier suivi dans le dépôt** (`git cat-file -s <révision>:docs/ontology/<fichier>`), et non celle d'une génération du jour. `argumentum.owl` est mesuré sur la tête de la PR #2806 (blob `75813d96`), `argumentum_virtues.owl` sur `master` `d712e60f` (blob `fff1d7ca`, inchangé par cette PR). La page générée du dossier (`index.html`) porte les mêmes deux tailles (5 958 474 o et 1 087 688 o) ; les tailles de l'instantané de tag `v2.0.0/` (6 010 302 et 1 087 446 o) sont, elles, citées dans la §6.

L'OWL Vertus a été **régénéré le 24/11** (P24-37) : le gel institué le 17/11 (révisé le 21/11) tombe parce que son motif a disparu — le remède d'épinglage des IRI (P24-34, §6.1) tient sur le corpus réel, la régénération ne déplace **aucune** IRI servie (224 → 224 classes, 0 perdue) et ses 114 clés changées sont toutes rattachées à un changement du CSV, `seeAlso` compris (78 retirés / 61 ajoutés, solde −17) — constat [`133-owl-virtues-regen-2026-11-24.md`](133-owl-virtues-regen-2026-11-24.md), empreinte `884be0f3…` ; la prédiction inverse (rupture d'IRI) reste lisible dans [`133-owl-virtues-peremption-mesuree-2026-10-09.md`](133-owl-virtues-peremption-mesuree-2026-10-09.md). L'OWL Fallacies avait été régénéré le 17/11 (#2295).

**Version:** 2.0.0 · **License:** CC BY-SA 4.0 (see root [`LICENSE-CONTENT.md`](../../LICENSE-CONTENT.md) §1 — derived artefacts of the CC BY-SA taxonomies, decision Q-15a 2026-09-24; the C# generator itself remains LGPL-3.0) · **Format:** OWL/XML.

---

## 1. What the ontology models

Each fallacy and virtue is published as an OWL **named individual** (`#fallacy` / `#virtue` class hierarchy) with:

- a stable IRI (`https://www.argumentum.games/argumentum_fallacies.owl#<camelCaseName>`);
- **bilingual preferred labels and descriptions** (FR canonical + EN secondary) via `skos:prefLabel` / `rdfs:comment`;
- a **full hierarchy** via `skos:broader` (1407 `broader` assertions in the Fallacies ontology);
- links to the **Walton AIF scheme ontology** and the **relational / attack layers** (below).

### Scope note (honest)
The OWL generator is **bilingual (FR + EN)**. It does **not** carry the 6 other release languages (RU/PT/ES/AR/FA/ZH). The 8-language claim of v0.9.0 applies to the CSV / PDF / SVG assets, **not** to the OWL artefact.

---

> **⚠️ Count freshness — measured 2026-09-15 on master `5bdbdfd1`; the AIF attack layer re-measured 2026-12-29 on master `0a24a16b` (P24-196).** The layer tables in §2 and the
> coverage table in §3 are the **2026-07-12 validation snapshot** (#787), and the relational layers have
> moved since. Against the committed artefact: `skos` Walton mappings **70 → 116**
> (`broadMatch` 64 / `closeMatch` 33 / `narrowMatch` 19) and the crossLink layer restructured by
> #1247/#1286 (**1 985 raw assertions → 674 unique relation triples**) are still carried below as the
> snapshot values they are; Virtues attack-typed **222 → 142** (#1242 — the virtues without a measured
> attack are no longer emitted) is **applied** in the Layer 3 table and in §3 since 2026-12-29, the
> 2026-07-12 split reading 206 / 13 / 3. The structural rows still reproduce exactly
> (`skos:broader` 1 407 · `skos:inScheme` 1 408 · `skos:prefLabel` 2 816 — re-measured 2026-12-29).
> Current measured values for the other layers live in [`aif-export/README.md`](aif-export/README.md);
> every other table below is kept as the dated snapshot it is, not silently rewritten.

## 2. The three relational layers

The ontology serializes three distinct relational layers, each grounded in a different CSV column family:

### Layer 1 — skos Walton mappings (native scheme classification)
Each typed fallacy is mapped to one or more **Walton AIF conflict / inference schemes** via `skos:{broadMatch, closeMatch, narrowMatch, exactMatch, relatedMatch}`. Source columns: `AIF_skosDirectRef`, `AIF_skosExceptionRef`, `AIF_skosOther` (#753).

| Predicate | Count |
|---|---:|
| `skos:broadMatch` | 57 |
| `skos:closeMatch` | 10 |
| `skos:narrowMatch` | 3 |
| **Total** | **70** |

The ontology references **56 distinct AIF scheme classes** from `http://www.arg.dundee.ac.uk/aif#` (Conflict, Inference, Deductive, Analogy, Bias, CauseToEffect, ConflictingGoals, Waste, PositionToKnow, …).

### Layer 2 — crossLink inter-fallacy relations (#763)
Eight **inter-fallacy relational verbs** capture how fallacies relate to each other, emitted as OWL annotation/object properties with symmetric-flag handling. Source columns: `crossLink_*`. Emitted by `OwlGeneratorConfig.cs:310` (the verb table) and `:354` (the emission loop).

| Verb | Count | Symmetric |
|---|---:|---|
| `predatesOn` | 15 | no |
| `denounces` | 3 | no |
| `leverages` | 300 | no |
| `allows` | 59 | no |
| `opposes` | 50 | yes |
| `inverts` | 82 | yes |
| `mirrors` | 2 | yes |
| `isRelatedTo` | 134 | yes |
| **Total** | **645** | |

> Counts **re-measured on 2026-12-29** (P24-201) on the committed artefact: one relation = one `ObjectPropertyAssertion` **and** one `AnnotationAssertion` (the two forms are emitted together). The table read 1 985 relations on the 2026-07-12 snapshot (`mirrors` 721, `isRelatedTo` 643) — figures that no longer described the artefact (the emitted `mirrors` relations number 2). The counts the emitter must write are recomputed from the taxonomy CSV by `OwlE2EGenerationValidationTests`, which pins them exactly: a link whose target carries the same identifier as the source is skipped, which is why the totals dropped (722 → 645).

Coverage: 485 fallacies (34.4 %) carry at least one crossLink relation (re-measured 2026-12-29, P24-201 ; the 2026-07-12 snapshot said 844 / 59.9 %).

> ⚠️ **Re-measured on 2026-12-29 (P24-201, [#2802](https://github.com/ArgumentumGames/Argumentum/issues/2802)).** Two facts this section did not carry, now measured on the committed artefact:
>
> **1. 89 identifiers serve several nodes.** The IRI of a concept is the fragment pinned on its PK ([`OwlIriRegistry`](../../Generation/Converters/Argumentum.AssetConverter/Ontology/OwlIriRegistry.cs)); 89 fragments over 1 408 PK are carried by 2 or 3 PK, because the taxonomy files **the same fallacy under two families** — “Preuve anecdotique” is at `1.1.2.1` (Insuffisance, PK 34) and at `6.3.1.1.2.3.4` (Tricherie, PK 1087), and both are `anecdotalEvidence`. The identifiers **do not change** — they are published and frozen since #133, and OWL allows a concept to have several parents. **No card of the game is duplicated** (0 identifier shared by two cards). For **11** of the 89, the nodes do not even share the French title — `deepity` is « Effet puits » (PK 206) and « Appel à la pseudo-profondeur » (PK 307) — a *content* question, left untouched by this change and listed in the pull request.
>
> **2. A relation to oneself is no longer written.** The taxonomy often links the two occurrences of a fallacy to each other; once the names are merged, that link reads “Preuve anecdotique is related to Preuve anecdotique”, which says nothing. The artefact measured **77 such relations over 867** (8.9 %) — 40 `isRelatedTo`, 16 `predatesOn`, 14 `leverages`, 6 `denounces`, 1 `allows` — plus the 77 annotations of the same kind. The emitter now skips the link whose target carries the **same identifier** as the source (`OwlGeneratorConfig.cs`, crossLink loop) and writes the number of skipped links in the log; the link **stays in the CSV**, where it does relate two distinct nodes. The committed artefact now carries **790 relations** (645 crossLink + 145 AIF attack), 608 unique crossLink triples, and **0 relation to itself** — pinned by `OwlSelfLinkContractTests`, and countable with [`tools/2802-auto-liens-ontologie.py`](../../tools/2802-auto-liens-ontologie.py) (exit 1 when one is found). The AIF export (`aif-relations-graph.csv`) skips them too.

### Layer 3 — AIF attack (#498 Fallacies, #499 Virtues)
Each attack-typed fallacy/virtue carries a formal **ASPIC+ attack semantics**: an `attackType` (`undercut` / `undermine` / `rebut`) and the `attackedNode` it defeats (`RA-node` = inference/rule, `I-node` = premise, `CA-node` = conclusion). **Reading direction:** the row is the **attacker** — `AIF_attackType` is the type of attack *that fallacy commits*, and `AIF_attackedNode` is the role of the node it attacks in the opponent's argument; the edge never runs from the attacked argument to the attacker. The graph is **bipartite**: an attacker → an abstract node-type, never attacker → fallacy ([`aif-export/README.md`](aif-export/README.md)). The node map is **deterministic** (ASPIC+ Option (a), [#707](../../docs/taxonomy/498-reconciliation-p1-closure.md) §4). Emitted by `OwlGeneratorConfig.cs:330-400` — the two properties at 330-332, the per-fallacy annotation and assertion at 386-400 (the three emission instructions at 388, 395 and 398), where the subject is always the fallacy's concept. Since P24-196 the edge — the annotation **and** the object assertion — is emitted only when the attacked node is filled: the two forms share a single guard, as in the Virtues generator (pinned by `OwlAifAttackEmissionTests`).

| attackType | attackedNode | Fallacies | Virtues | Attacks… |
|---|---|---:|---:|---|
| `undercut` | `RA-node` | 87 | 63 | the inference / rule |
| `undermine` | `I-node` | 53 | 74 | the premise |
| `rebut` | `CA-node` | 5 | 5 | the conclusion |
| **Total** | | **145** | **142** | |

**Re-measured on 2026-12-29 (P24-196) on `master` `0a24a16b`.** Each cell is read by its exact column name (`AIF_attackType`, `AIF_attackedNode`) in the two taxonomy CSVs, and the same three splits are found in the committed OWL files and in the exports `aif-attack-edges.csv` / `aif-virtues-attack-edges.csv`. The 2026-07-12 snapshot read Virtues 206 / 13 / 3 (222); the current Virtues values are the #989 architecture-B ones — a Virtue's attack derives from the strict majority of the fallacies it opposes (`VirtuesAifDerivationContractTests`). 142 of the 223 virtues are attack-typed, and no row of either CSV carries an attack type with a blank attacked node. The commands are in [`498-p24-196-attaques-aif-valeurs-2026-12-29.md`](../taxonomy/498-p24-196-attaques-aif-valeurs-2026-12-29.md).

Coverage: 145 / 1408 fallacies (10.3 %) — the fully-reconciled skos-only subset (P1 complete, 93 → 145, 0 residual, 0 token fabricated). The remaining ~1263 leaves have no skos signature (Layer C, deferred to a post-v0.9.0 decision).

**Rebut rarity:** relational fallacies (personal attack, genetic fallacy, moving the goalposts) are modelled as `undermine` / `undercut`, not `rebut`, because they reject without presenting an independent counter-conclusion. **Rebut is structurally localized to the `Obstruction` family** — the 5 `rebut` rows are PK 1280 (Obstruction), 1281 and 1282 (Refus du débat), 1313 (Évasion, Sabotage du débat) and 1361 (Procès en incohérence, Ad hominem), ~3 % of the 145 attack-typed rows. *Re-measured on the Fallacies CSV of `master` `6cbbc57d` on 29/12/2026; the same five rows are in the export `aif-export/aif-attack-edges.csv`.*

> ⚠️ **Corrected on 29/12/2026 (P24-189).** This paragraph used to localize rebut to **appeal-to-consequences**. The CSV refutes it: PK 340 (`Appel aux conséquences`, family `Influence`) is `undermine / I-node`, as the anchor audit of July already recorded ([`498-audit-18-anchors.csv`](../taxonomy/498-audit-18-anchors.csv)). The measurement and its commands are in [`498-p24-189-rebut-obstruction-2026-12-29.md`](../taxonomy/498-p24-189-rebut-obstruction-2026-12-29.md).

---

## 3. Coverage summary (regenerated 2026-07-12, master `95b4210b`)

| Metric | Fallacies | Virtues |
|---|---:|---:|
| Named individuals | 1408 | 223 |
| `skos:prefLabel` | 2816 (FR + EN) | — |
| `skos:broader` (hierarchy) | 1407 | — |
| EN literals | 5558 | — |
| FR literals | 4861 | — |
| AIF attack-typed | 145 | 142 † |
| crossLink relations | 1985 | — |
| skos Walton mappings | 70 | — |

† Virtues attack-typed: re-measured on 2026-12-29 (P24-196); the 2026-07-12 value was 222. Every other cell of this table is the 2026-07-12 snapshot it is titled with.

See [`argumentum-owl-validation-2026-07-12.md`](argumentum-owl-validation-2026-07-12.md) for the layer-by-layer validation report.

### Consumable CSV exports (Layer 3, for downstream consumers)

The AIF attack-graph (Layer 3 above) is also exported as **consumable CSV** in [`aif-export/`](aif-export/README.md) — bipartite typed attack-edges (Fallacies 145 + Virtues 142), OWL good-tenor edges (Virtues 222 → 14 schemes), canonical concepts, the taxonomy tree, and inter-fallacy semantic relations. Reproducible via `python tools/aif-attack-graph-export.py` + `python tools/aif-virtues-export.py` (read-only on sources). Consumers: CoursIA ICT #7289 / uplift #5721, Layer C v1.0 #790. *Row counts re-measured on 2026-12-29 (P24-196) on the four export files.*

---

## 4. Regeneration

The OWL is **regenerable** from the CSV taxonomy via a single-stage entry-point (no harvest / PDF / mindmap):

```bash
dotnet run --project Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj -- --generate-owl
```

`Program.cs:397` routes `--generate-owl` to `Mode = ConverterMode.OwlGenerator`, which reads the Fallacies + Virtues CSV datasets and emits both OWL files to `Target/<lang>/Ontology/`. The committed artefacts in this directory are the canonical copies staged from that run.

Every correction of a `link_fr` / `link_en` cell changes the `rdfs:seeAlso` of the OWL, and nothing regenerates it on its own.
`python tools/2616-owl-seealso-vs-csv.py` compares the committed files with the two CSVs (exit 1: at least one address differs) and runs in CI;
`--before <folder>` also proves that a regeneration moved nothing but the addresses. After copying the two files, rewrite
[`index.html`](index.html) with `python tools/133-ontology-index-page.py`: it prints their sizes and digests.

---

## 5. Known limitations

- **Bilingual only** (FR + EN) — see §1 scope note.
- **Layer C not covered** — ~1263 fallacy leaves without a skos signature are not AIF-typed (generative pass deferred). See the P1 closure report.
- **OWLSharp round-trip bug** (#133): the `rdf:type` / `skos:inScheme` assertions are dropped by the OWL/XML round-trip. Readers are scoped on the surviving annotations (`prefLabel`, `broader`, the 3 relational layers). This does not affect the generated artefact.
- **`versionInfo` = 2.0.0** — the number of the release tag (#134), and it only moves with the next one. The bump is a **config diff** (recipe in §6.1), pinned by `OwlVersionInfoContractTests` — nothing else may move this value.

---

## 6. Publication — endpoint (#133)

These artefacts are published as static files by
[`.github/workflows/static.yml`](../../.github/workflows/static.yml), which mounts `docs/ontology/` into
the GitHub Pages artifact **on every push to `master`**. Publishing is therefore not a recurring manual
step: regenerating the OWL, committing it and merging republishes it.

| Served URL | Source (committed blob) |
|---|---|
| `https://argumentumgames.github.io/Argumentum/docs/ontology/argumentum.owl` | `docs/ontology/argumentum.owl` |
| `https://argumentumgames.github.io/Argumentum/docs/ontology/argumentum_virtues.owl` | `docs/ontology/argumentum_virtues.owl` |

CardPen keeps its position at the artifact **root**, so its served URLs are unchanged.

**The snapshots (`v1.0.0/`, `v2.0.0/`) are served too, and they declare the same `ontologyIRI`.** `static.yml` mounts
all of `docs/ontology/`, so `…/docs/ontology/v1.0.0/argumentum.owl` and `…/argumentum_virtues.owl`
answer as well — measured 2026-11-28: `200`, `application/rdf+xml`, body byte-identical to the
committed blobs (sha256 `e6da4eb8…` / `d4099c79…`, 6 019 161 and 1 094 832 bytes). Both declare the
`ontologyIRI` of their canonical counterpart (`https://www.argumentum.games/argumentum_fallacies.owl#`
/ `…_virtues.owl#`). **Accepted** (ai-01 arbitration, 2026-11-27): these are the bytes the site served
until the 24/11 Virtues regeneration, and a readable versioned snapshot is normal use — the canonical
path serves the **latest** generation and the version lives in `owl:versionInfo` (§6.1).
[`v2.0.0/`](v2.0.0/) is the frozen copy of the release: the same two blobs as the canonical files on the
day of the tag (`89bcfc40…` / `a7f236d7…`, 6 010 302 and 1 087 446 bytes). Every snapshot
is frozen: [`tools/test_133-owl-snapshot-pin.py`](../../tools/test_133-owl-snapshot-pin.py) pins the two
oids of each folder (`6ae37077…` / `a9f5b7ec…` for `v1.0.0/`) and the shared `ontologyIRI`, so one changed
byte reddens the CI.

A readable page sits at the entry of the folder: [`index.html`](index.html) is the human-readable
index of what is served here — which file, under which namespace IRI, at which version, with which
bytes (sha256). It is **generated** from the files of the folder by
[`tools/133-ontology-index-page.py`](../../tools/133-ontology-index-page.py) — every figure on it is
read from the `.owl` headers or computed on the bytes, never copied from a document. It carries **no
date**, so replaying the script yields the same bytes: `python tools/133-ontology-index-page.py --check`
exits 0 only while the page still matches the files it describes, and the contract
[`tools/test_133-ontology-index-page.py`](../../tools/test_133-ontology-index-page.py) runs that check in
CI, so one changed byte in an `.owl` reddens the pull request. The folder being mounted as a whole by
`static.yml`, the page is served at `…/docs/ontology/index.html` — **derived** from the mount, not
measured (the served URLs of the artefacts are the ones measured above).

### Post-merge smoke

```bash
tools/133-pages-owl-smoke.sh              # base URL and oracle ref overridable
```

Checks status, `Content-Type` and **sha256 of the served body against the committed blob**, with a live
control (`/` must stay `200`) and a dead control (a missing path must stay `404`). The hash is the point:
before this workflow landed, both OWL URLs returned the Pages "file not found" page — a 9 379-byte HTML
body, the same size as any other missing path on that host — so neither size nor "does it look like XML"
discriminates a served artefact from an error page.

### Honest limitations

- **No content negotiation.** GitHub Pages is a static host: no `Accept`-header dispatch and no `303`
  redirect from the namespace IRI. Distinct URLs are used instead (standard static practice). A
  W3C-style negotiated endpoint needs the `argumentum.myia.io` server and is deferred to #132.
- **`Content-Type` is the host's, not ours — and the host answers `application/rdf+xml`.** This bullet
  originally predicted `application/octet-stream` (`.owl` assumed absent from the host's MIME map); the
  live measurement refuted that prediction: both OWL URLs are served `application/rdf+xml` (#133,
  2026-09-15 — pre-pose 404 / post-pose 200 + sha256 = committed blob; re-measured 2026-09-15 by the
  counter-review, both URLs `200 application/rdf+xml`). The smoke still reports the header instead of
  asserting it — the host remains ours to verify, not to dictate. *(Erratum 2026-09-15 of the pre-merge
  prediction.)*
- **The namespace IRIs do not resolve, and nothing in the artefact bridges them.** `ontologyIRI` is
  `https://www.argumentum.games/argumentum_fallacies.owl#` (decided 2026-06-02). The file's
  `rdfs:seeAlso` assertions point to **external** references (e.g. Wikipedia) — measuring the committed
  artefact shows **no** assertion pointing at this endpoint, so the served URL and the namespace IRI are
  currently unlinked. Adding that bridge is a generator change, deliberately out of scope here.
- **This endpoint and the live DNN copy are two different artefacts.** The DNN webroot serves an
  **untraced March-2024** generation (1 405 terms, sha256 `258a9e43…`); this endpoint serves the
  committed generation. The gap between them — 1 264 common, 141 published-only, 175 committed-only — is
  measured in [`../quality/133-iri-impact-before-owl-publication.md`](../quality/133-iri-impact-before-owl-publication.md)
  and is **documented, not repaired** by the Pages change.
- **Publishing pins a surface that already moves.** `IRI = Camelize(text_en)`: any English label edit —
  including punctuation alone — relocates the IRI, so the "stable endpoint" asks for a naming policy the
  name itself cannot provide. The three options (decouple the IRI from the label / resolve by version /
  accept the move) remain open on #133; the owner has exercised the third once, for PK 511 (§3.1 of the
  dossier above).

### 6.1 Version bump and `v{semver}/` snapshot recipe (P24-05, 2026-11-21)

**Doctrine** (issue #133, 2026-10) : the canonical URL always serves the **latest** generation; the
version lives **in the file** via `owl:versionInfo`; snapshot copies under `v{semver}/` are made at
**release tags only**. Nothing freezes between updates.

**The bump is a config diff, not a code edit.** The version is a property of the two document configs —
`OwlGeneratorConfig.cs` and `VirtueOwlGeneratorConfig.cs`, `Version = new Version(2,0,0)` (the C#
initializers **are** the configuration, `SkipConfigFile = true`; **two** initializers per file). At each tag:

1. Bump `Version` in **both** configs (`new Version(2,0,0)` was done this way for #134) — one reviewed commit;
2. Regenerate: `--generate-owl` (§4) and commit both artefacts — the emitted `owl:versionInfo` follows
   the config (pinned by `OwlVersionInfoContractTests`: defaults at the release number, emission
   carries the configured value, literal survives the OWL2XML reload, **no Argumentum-namespace IRI
   moves** — A/B control);
3. Copy each artefact to `v{semver}/argumentum[_virtues].owl` (the versioned snapshot — a new tracked
   directory per tag; its line in the §8 index-of-record comes with the copy). The canonical path is
   left untouched: latest stays latest. ⚠️ With `core.autocrlf=true`, `git add` turns the CRLF of a
   **new** file into LF, so the copy silently stops being the published bytes: stage it with
   `git -c core.autocrlf=false add docs/ontology/v{semver}` and check that `git ls-files -s` shows the
   same oid for the copy and the canonical file;
4. Add the two oids to `PINS` in `tools/test_133-owl-snapshot-pin.py` and regenerate `index.html`
   (`python tools/133-ontology-index-page.py`).

**Why the Virtues freeze outlives this recipe** (décision #133 du 17/11, **révisée le 21/11**,
c.7062194283) : regenerating `argumentum_virtues.owl` renames **2 already-served IRIs**
(`acceptableInformalLogic`→`solidInformalLogic`, `takingTheOpponentsIdeas…`→`takingTheParties…` —
cause measured in
[`133-owl-virtues-peremption-mesuree-2026-10-09.md`](133-owl-virtues-peremption-mesuree-2026-10-09.md)).
The first version of the decision held the freeze « until this recipe is in place » — **withdrawn**:
a `v{semver}/` snapshot carries the **same IRIs** as the canonical file, the canonical path serves
the **latest** generation, and the version served today is copied nowhere, so the renaming breaks
what the canonical URL serves whatever the snapshot. The freeze now holds until the **IRI-pinning
remedy** (grain P24-34, #458). **Fait le 2026-11-24 (P24-37)** : les artefacts gelés ont été copiés
dans [`v1.0.0/`](v1.0.0/) avant la régénération — à l'octet les blobs committés, eux-mêmes les
octets que le site servait (mesuré) — la génération d'avant reste donc récupérable.

**Structural remedy = grain P24-34** (17/11, root cause of the same measure; numbered in #458 by the
revised decision): the IRI is minted from the English label (`GetId(TextEn)`), so **any** label
rename relocates a served IRI — the « stable endpoint » asks a naming policy the label cannot
provide (§6 « Publishing pins a surface that already moves »). Remedy: **pin the existing IRIs** —
decouple minting from the label so a rename never breaks a served IRI again, in both generators.
Done when a Virtues regeneration on a branch makes **0 served IRI disappear** (gate: P24-05 merged;
counter-review po-2023). This section is where the decision lives; the implementation is P24-34.

**Implemented (21/11, P24-34)**: fragments now resolve through the pk-keyed `OwlIriRegistry`
(`Ontology/OwlIriRegistry.cs`, frozen from the committed artefacts — Fallacies 1408/1408, Virtues
223/223), both generators call `Resolve{Fallacy,Virtue}IriFragment` at every mint site, and an
unknown pk **refuses loudly** (a new corpus row extends the registry in the same reviewed diff —
the label never mints a served IRI). Measured on the branch regen (`--generate-owl`): **0 served
IRI disappears** (Fallacies 1445/1445 fragments, Virtues 227/227), both regenerated artefacts
carry `owl:versionInfo` 1.0.0, and the two renamed titles (pk 128/176) keep their served IRIs —
pinned by `OwlIriPinningContractTests` (8 facts; 5 mutation controls redden per generator, call
site included). **Exécutée le 2026-11-24 (P24-37)** : la régénération des artefacts committés
était une **décision séparée** (ai-01/owner), ouverte par le dispatch ai-01 du 24/11 ; le remède
étant en place, elle ne rompt plus rien — **0 IRI servie disparaît** sur le corpus réel (224 → 224 ;
les deux titres renommés ci-dessus gardent leur IRI), et l'instantané `v1.0.0/` porte désormais la
génération d'avant — mesures et rejeu dans
[`133-owl-virtues-regen-2026-11-24.md`](133-owl-virtues-regen-2026-11-24.md).

### Rollback

Bounded and complete: `git revert` the workflow commit → Pages rebuilds → both URLs return 404 again.
The `.owl` files stay tracked, so nothing is lost. No database, no server, no CSV or OWL write involved.

### Still staged (not done here)

The bump to `2.0.0` and its snapshot are **done** (§6.1 executed for the `v2.0.0` tag, #134).
The download link in the root `README.md`, a WebVOWL index page, and cross-linking from the Walton AIF
portal / LOV remain follow-ups.

---

## 7. Provenance

- **Generated by:** `Argumentum.AssetConverter` — `Ontology/OwlGeneratorConfig.cs` (Fallacies) and `Ontology/VirtueOwlGeneratorConfig.cs` (Virtues), using the [OWLSharp](https://github.com/mdesalvo/owlsharp) serializer.
- **Source data:** `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` (1408 rows × 104 cols) and `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` (223 rows × 81 cols).
- **Methodology:** AIF reconciliation tier-par-confiance documented in [`docs/taxonomy/498-reconciliation-p1-closure.md`](../taxonomy/498-reconciliation-p1-closure.md) (P1 skos-only back-fill, 7 tranches, 0 token fabricated, deterministic ASPIC+ node map #707 §4).
- **Last change to the artefacts** (re-mesuré 2026-12-23) : **les deux fichiers, 2026-12-23 (#134)** —
  `owl:versionInfo` passe de `1.0.0` à `2.0.0` ; la régénération ne change aucun autre octet.
  Avant cela : **les deux fichiers, 2026-12-22 (#2616)** — les
  adresses corrigées dans les CSV depuis #2611, #2614, #2617 et #2620 : `argumentum.owl` 26 `seeAlso` retirés
  et 24 ajoutés, `argumentum_virtues.owl` 7 retirés et 3 ajoutés ; déclarations et autres annotations
  identiques. Avant cela : `argumentum.owl` 2026-12-14 (`16ac3d12`, #2438 — 18 liens entre sophismes) et 2026-11-17 (`7a39d9ad`,
  #2295 — régénération : schéma imité (a) + questions critiques (c) + `seeAlso`, contrôle « 0 IRI
  disparue ») ; avant cela 2026-09-15 (`2b572787`, #1379 — PK 511 IRI `nonverbalCommunication`,
  PK 598 `hastyInduction`). `argumentum_virtues.owl` **2026-11-24 (P24-37 — régénération sur corpus
  à jour : 0 IRI perdue, 114 clés changées toutes rattachées au CSV, `884be0f3…`, 1 088 889 o ;
  constat [`133-owl-virtues-regen-2026-11-24.md`](133-owl-virtues-regen-2026-11-24.md))** ; avant
  cela 2026-09-30 (`c1491de9`, #1681 — reconcile après regen mindmaps x8). Le layer counts in
  §2/§3 are the older 2026-07-12 snapshot — see the freshness note in §1.

---

## 8. Index of record — les fichiers du dossier

Mesuré le 2026-11-24 sur master `0543ab69`. Le dossier comptait alors **24 fichiers suivis**
(`git ls-files docs/ontology | wc -l`) : les deux artefacts (table ci-dessus), ce README, les
constats datés, le sous-dossier [`aif-export/`](aif-export/) (10 fichiers couverts par leur
ligne ci-dessous — son propre README ne porte pas la marque, il n'engage que lui) et le
sous-dossier [`v1.0.0/`](v1.0.0/) (2 fichiers, couverts par leur ligne ci-dessous).

**Le compte courant ne se récite pas, il se re-mesure** : même commande (`git ls-files
docs/ontology | wc -l`). Chaque fichier ajouté depuis porte sa ligne au tableau des fichiers
ci-dessous, et c'est ce tableau qui fait foi — un total écrit ici serait faux au fichier suivant.

### Où en sont les deux sujets

- **Publication #133 (ouvert).** Re-mesuré le 19/11 : les deux URL répondent 200 et le corps servi
  est à l'octet près le blob committé (smoke [`tools/133-pages-owl-smoke.sh`](../../tools/133-pages-owl-smoke.sh) —
  sha256 `e6da4eb8…` / `d4099c79…`). **P24-37 (24/11) change le blob Vertus en `884be0f3…` : au
  merge, Pages republie et le sha servi doit suivre — le smoke est la mesure, à rejouer après le
  merge.** Anomalie concomitante : le témoin mort (chemin absent) reçoit
  **503** au lieu de 404, deux exécutions de suite — comportement de l'hôte, sans effet sur
  l'identité des artefacts, à re-vérifier avant de citer un « 404 propre » n'importe où. Le bump
  `versionInfo` 2.0.0 et l'instantané `v2.0.0/` sont faits (23/12) ; l'état vivant vit sur
  [#133](https://github.com/ArgumentumGames/Argumentum/issues/133).
- **Chantier AIF #498 (clos le 17/11/2026).** Les constats ci-dessous sont les enregistrements
  datés du chantier ; la méthodologie de réconciliation citée en §7 vit dans
  [`docs/taxonomy/`](../taxonomy/), dont la tranche #498 est déjà indexée (`91707a7e`).

### Les fichiers

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`index.html`](index.html) | 2026-11-28 | `current` | Page d'accueil lisible du dossier (P24-46) : quel fichier, sous quel IRI d'espace de noms, en quelle version, avec quels octets (sha256). Elle est **générée** par [`tools/133-ontology-index-page.py`](../../tools/133-ontology-index-page.py) à partir des fichiers eux-mêmes, porte **aucune date** (rejeu ⇒ octets identiques) et son contrôle `--check` échoue dès qu'un `.owl` du dossier change — garde [`tools/test_133-ontology-index-page.py`](../../tools/test_133-ontology-index-page.py) |
| [`133-etat-servi-2026-11-05.md`](133-etat-servi-2026-11-05.md) | 2026-11-05 | `historical` | Mesure HTTP lecture-seule de l'état servi, canal par canal (05/11) — l'état courant de la publication vit sur [#133](https://github.com/ArgumentumGames/Argumentum/issues/133) et dans le smoke ci-dessus |
| [`133-owl-publication-certificate.md`](133-owl-publication-certificate.md) | 2026-07-12 | `historical` | Certificat « publication-safe » de l'artefact de juillet — l'OWL a été régénéré depuis (15/09 puis 17/11) sans nouveau certificat |
| [`133-owl-virtues-peremption-mesuree-2026-10-09.md`](133-owl-virtues-peremption-mesuree-2026-10-09.md) | 2026-10-09 | `historical` | Péremption mesurée de l'OWL Vertus et coût caché d'une régénération (rupture d'IRI) — la décision vive est le gel, pris le 17/11 sur [#133](https://github.com/ArgumentumGames/Argumentum/issues/133) |
| [`133-owl-virtues-regen-2026-11-24.md`](133-owl-virtues-regen-2026-11-24.md) | 2026-11-24 | `current` | Régénération de l'OWL Vertus (P24-37) : 0 IRI perdue, 114 clés changées toutes rattachées au CSV, `seeAlso` 78 retirés / 61 ajoutés, empreinte `884be0f3…` — la mesure vive, rejouable par [`tools/133-owl-regen-delta.py`](../../tools/133-owl-regen-delta.py) |
| [`133-owl-note-de-version-brouillon-2026-11-28.md`](133-owl-note-de-version-brouillon-2026-11-28.md) | 2026-11-28 | `current` | **Brouillon** de note de version de l'ontologie (P24-47, reprend CL-06) : les changements de sens entre le blob servi (`v1.0.0/`) et le blob de master, **classés par IRI**, chaque changement rattaché au commit qui a changé la cellule CSV responsable. Généré par [`tools/133-owl-release-note.py`](../../tools/133-owl-release-note.py) à partir du delta de [`tools/133-owl-regen-delta.py`](../../tools/133-owl-regen-delta.py) ; son contrôle `--check` relit l'historique du CSV (câblage CI à faire). **Rien n'est publié** par ce document |
| [`v1.0.0/`](v1.0.0/) | 2026-11-24 | `superseded` | Instantané de la génération **servie avant** la régénération P24-37 (2 fichiers, blobs `e6da4eb8…` / `d4099c79…` — les octets que le site servait, mesuré) — recours de comparaison ; le successeur est la génération canonique courante, décidée sur [#133](https://github.com/ArgumentumGames/Argumentum/issues/133) |
| [`v2.0.0/`](v2.0.0/) | 2026-12-23 | `current` | Copie figée des deux ontologies publiées avec le tag `v2.0.0` (2 fichiers, mêmes blobs que les fichiers canoniques du jour du tag : `89bcfc40…` / `a7f236d7…`) ; ne change plus, les fichiers canoniques continuent d'avancer |
| [`498-cadrage-exceptions-schemes-2026-09-21.md`](498-cadrage-exceptions-schemes-2026-09-21.md) | 2026-09-21 | `historical` | Cadrage « sophismes comme exceptions à des schemes » — **ses chiffres d'héritage sont retirés depuis le 06/11** (avertissement en tête du fichier : l'instrument découpait `decimal_path` aux virgules) ; pièce à citer, jamais chiffre à reprendre |
| [`498-instrument-path-2026-11-06.md`](498-instrument-path-2026-11-06.md) | 2026-11-06 | `historical` | Correctif d'instrument : la hiérarchie se lit dans `path`, pas `decimal_path` — l'instrument corrigé ([`tools/498-aif-cadrage-measure.py`](../../tools/498-aif-cadrage-measure.py)) reste en usage |
| [`498-grain9-cadrage-scheme-imite-2026-11-10.md`](498-grain9-cadrage-scheme-imite-2026-11-10.md) | 2026-11-10 | `historical` | Cadrage du schéma imité (a) pour les 7 groupes restants — a préparé les tranches P3 mergées du 14 au 16/11 ; #498 clos le 17/11 |
| [`498-grain10-mappingtype-mesure-2026-11-10.md`](498-grain10-mappingtype-mesure-2026-11-10.md) | 2026-11-10 | `historical` | Verdicts du DoD 2 sur les 116 correspondances (partition 60 inchangées + 56 reclassées, revue ai-01 du 11/11) |
| [`argumentum-owl-validation-2026-07-12.md`](argumentum-owl-validation-2026-07-12.md) | 2026-07-12 | `historical` | Validation layer-par-layer de l'OWL de juillet — c'est le snapshot que reproduisent les tables §2/§3 (voir l'avertissement de fraîcheur en §1) |
| [`aif-export/`](aif-export/) | 2026-10-22 | `current` | Exports CSV consommables (10 fichiers, README compris) — la couche attaque est inchangée par la regen du 17/11 (#2295 : ajouts seulement) ; la ligne de provenance du README interne cite encore l'OWL de septembre |

---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. **The
limit**: the rows already here are what cut the table into intervals, so an EMPTY table has a
single one — its first two additions still meet on the same line (measured: 100 % of the
pairs while the table is empty, 14 % after a dozen rows, 3 % after fifty). A conflict is then
resolved by keeping both rows and re-running `check`, which names the one to move. The rows
of the tables above stay where they are.

<!-- grain-fiches:begin -->
| Slot | File | Date | Status | What it is |
|---|---|---|---|---|
| `ab` | [`2634-w278-liens-owl-servis-2026-12-18.md`](2634-w278-liens-owl-servis-2026-12-18.md) | 2026-12-18 | `current` | Recensement des liens du site vers le .owl brut (128 pages, 6 cibles, 18/12 ; premiere lecture corrigee le meme jour) et proposition en forme fermee : (a) via l'index Pages, (a2) l'article AIF, (b) XSLT cote pipeline, (c) statu quo ; revue NanoClaw du 18/12 (banc seul change, 19/12 : mutant non distinguable selon l'hote, trois mutants et quatre fixtures de plus, mutant mal forme refuse — 51/51, 41 mutants). |
| `ac` | [`2802-auto-liens-ontologie-2026-12-29.md`](2802-auto-liens-ontologie-2026-12-29.md) | 2026-12-29 | `current` | P24-201 (#2802) : l'ontologie publiee ne se relie plus a elle-meme -- 77 relations et 77 annotations d'un concept vers soi retirees (867 -> 790 relations, 0 auto-lien) ; la cause (89 identifiants portes par plusieurs noeuds) et le constat des 11 identifiants aux titres francais differents ; contrat OwlSelfLinkContractTests + tools/2802-auto-liens-ontologie.py |
| `ff` | [`2634-w279-repointage-menu-owl-2026-12-19.md`](2634-w279-repointage-menu-owl-2026-12-19.md) | 2026-12-19 | `current` | Préparation W2-79 : repointer l'onglet de menu `nav-171` par la seule colonne `Tabs.Url` vers la page lisible de l'ontologie — outil, essai à blanc joué sur la ligne servie, retour arrière, témoin servi dans les 8 langues, cache d'onglets glissant ; aucune pose, feu vert nommé attendu |
<!-- grain-fiches:end -->
