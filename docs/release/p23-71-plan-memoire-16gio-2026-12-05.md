# P23-71 — plan mémoire pour le créneau de régénération v2.0.0

**Mesures du 2026-12-05, 15:20Z–15:31Z, en lecture seule, sur `myia-po-2023`.**
Lane : po-2023:Argumentum. Aucun conteneur arrêté, aucun `web.config` touché, aucun geste hors lecture.

**Complété le 2026-12-05 au soir (UTC)**, après la revue NanoClaw de 17:33 et la décision de coordination
d'ai-01 de 20:42Z : unités du §4.2 corrigées, option B re-dimensionnée et calendriée (§7), retour du
`memory.reclaim` érigé en GO/NO-GO (§8, §9). Les mesures n'ont pas été reprises.

---

## 0. Ce que ce plan corrige

Le 04/12 20:35Z, la conclusion publiée était : « le seuil de 16 Gio n'est pas atteignable depuis cette
lane ». Elle est exacte **si l'on ne compte que ce que la lane peut fermer elle-même** (mesuré : ≈ 0).
Elle est **incomplète** : elle ne regardait pas *où* la mémoire du siège est chargée. Deux gisements
mesurables aujourd'hui n'y figuraient pas :

1. **8,72 Gio dans une seule tranche cgroup** (`coursia-ci.slice`), dont **8,37 Gio de cache de pages**
   et **70 Mo de mémoire anonyme** : un résidu de builds passés, pas un service vivant. Il se récupère
   **sans arrêter quoi que ce soit** (`memory.reclaim` sur cette seule tranche ; noyau 6.18, cgroup v2,
   fichier présent et inscriptible en root).
2. **8,00 Gio répartis dans 14 conteneurs non essentiels** (tts / whisper / comfyui / demucs /
   fast-downward), tous attribuables nominativement à **deux lanes** par le répertoire compose.

⇒ Le seuil est atteignable **par une demande de créneau**, pas par une attente.

---

## 1. Le seuil, et ce qu'il protège

- Seuil : **≥ 16 Gio de RAM libre mesurés** avant de lancer (fixé après l'écran bleu du 05/10).
- Instrument : `Win32_OperatingSystem.FreePhysicalMemory`, **en Ko**, divisé par **1 MB**. Divisé par
  `1GB` il rend 0,06 pour 64 Gio — piège déjà pris sur ce siège.
- **Unités** : Gio = MiB ÷ **1 024**, dans tout le document (3 112,9 MiB = 3,04 Gio ; 8 195,9 MiB = 8,00
  Gio).
- Ce que l'instrument ne voit pas : `Get-Counter` échoue ici (« objet spécifié introuvable ») ⇒ **pas de
  mesure de la liste de veille** ⇒ **un seul instrument**. Le chiffre publié est un plancher, jamais une
  moyenne.

---

## 2. Mesures du 05/12 — hôte

| Heure UTC | RAM libre | `vmmemWSL` | Commit |
|---|---|---|---|
| 15:20 | 8,15 Gio | — | — |
| 15:27 | 8,48 Gio | 18,13 Gio | — |
| 15:29 | 6,37 Gio | — | — |
| 15:29:58 | 6,43 Gio | 18,45 Gio | 116,8 / 159,7 Gio (73 %) |

**Volatilité** : 2,1 Gio perdus en trois minutes alors que `vmmemWSL` ne bougeait que de +0,32 Gio ⇒ la
consommation qui bouge est **côté hôte**, pas côté VM. Conséquence pour le plan : la base de calcul ne
peut pas être un seul échantillon — le calcul retient **la plus basse (6,37 Gio)**.

**Top processus** (WorkingSet cumulé par nom, 15:27Z) :

| Nom | Processus | Gio |
|---|---:|---:|
| vmmemWSL | 1 | 18,13 |
| Code | 86 | 12,87 |
| node | 97 | 5,57 |
| claude | 20 | 4,34 |
| python | 52 | 2,38 |
| Memory Compression | 1 | 2,37 |
| pwsh | 32 | 2,05 |
| w3wp | 31 | 1,67 |
| svchost | 97 | 1,48 |
| conhost | 177 | 1,25 |
| powershell | 24 | 1,05 |
| MsMpEng | 1 | 0,78 |

---

## 3. Mesures du 05/12 — VM WSL (15:27:52Z)

`/proc/meminfo`, noyau partagé par les deux distros :

| Champ | Valeur |
|---|---|
| MemTotal | 23,5 Gio (plafond `.wslconfig` : 24 Go) |
| MemFree | 1,56 Gio |
| MemAvailable | 11,08 Gio |
| Buffers | 0,90 Gio |
| Cached | 8,86 Gio |
| AnonPages | **10,78 Gio** |
| Shmem | 0,59 Gio |
| SReclaimable | 0,65 Gio |
| Swap | 6,0 Gio au total, 5,86 libres (0,14 utilisés) |
| Committed_AS | 44,6 Gio |

Configuration (`%USERPROFILE%\.wslconfig`) : `memory=24GB`, `swapFile` à chemin fixe,
`autoMemoryReclaim=gradual`, `vmIdleTimeout=-1`. Noyau **6.18.58.1-microsoft-standard-WSL2**, cgroup v2
avec contrôleur `memory`.

### La question laissée ouverte le 04/12 23:31Z — « la mémoire revient-elle à l'hôte sans arrêter la VM ? »

**Oui, progressivement, et c'est mesuré.** Le contenu de la VM vaut ≈ 10,78 (anonyme) + 8,86 (cache) +
0,90 (tampons) ≈ **20,5 Gio**, alors que `vmmemWSL` côté hôte pèse **18,13–18,45 Gio** ⇒ **≈ 2 Gio déjà
rendus** à l'hôte, `autoMemoryReclaim=gradual` étant actif. Un `memory.reclaim` explicite rend le geste
**immédiat** au lieu d'attendre l'inactivité de la VM.

---

## 4. Les leviers, classés par coût

### L1 — cache de la tranche CI CoursIA : **8,37 Gio, aucun service arrêté**

`/sys/fs/cgroup/coursia.slice/coursia-ci.slice/memory.stat` :

| Champ | Valeur |
|---|---|
| `memory.current` | **8,72 Gio** |
| `anon` | **70,4 MiB** |
| `file` | **8,37 Gio** |
| `active_file` | 5,53 Gio |
| `inactive_file` | 2,79 Gio |
| `slab` | 290 MiB |

Processus vivants dans la tranche : 3 `Runner.Listener` (~300 Mo de RSS cumulés) + `dockerd`,
`containerd`, `docker` (~160 Mo) = **≈ 0,46 Gio**. Les 8,37 Gio de `file` sont donc du **cache de pages
de builds passés**, pas un build en cours.

- **Levier** : `echo 8G > /sys/fs/cgroup/coursia.slice/coursia-ci.slice/memory.reclaim` (root dans le
  distro Ubuntu). Le fichier existe (`--w-------`, mesuré 16:29 locale) et le noyau 6.18 le supporte.
- **Effet sur le service** : nul sur l'état ; seule conséquence, une relecture disque au prochain build
  (le cache se re-remplit tout seul). Aucun conteneur, aucun processus CI arrêté.
- **Propriétaire** : **CoursIA** (les runners CI tournent dans le distro Ubuntu) ⇒ **demande**, pas geste.
- **Fallback** : `echo 1 > /proc/sys/vm/drop_caches` (cache noyau entier) — même caractère non
  destructif, mais il vide aussi le cache utile aux builds ; à garder en dernier.
- **Limite** : le cache **repousse** dès qu'un build tourne ⇒ réclamer **juste avant** la passe et
  demander à CoursIA de ne pas lancer de build lourd dans la fenêtre.

### L2 — conteneurs non essentiels : **8,00 Gio mesurés**

`docker stats --no-stream`, 15:27Z. Attribution par le projet compose (`com.docker.compose.project.working_dir`).

| Conteneur | Mesure | Propriétaire (répertoire compose) |
|---|---|---|
| tts-fishaudio | 3 278,8 MiB | CoursIA (`D:\Dev\CoursIA`) |
| tts-api | 1 029,1 MiB | CoursIA |
| comfyui-video | 764,2 MiB | CoursIA |
| comfyui-qwen | 749,2 MiB | CoursIA |
| whisper-webui | 614,5 MiB | CoursIA |
| tts-tada | 465,9 MiB | tts-multi (`D:\Dev\CoursIA-tada-load`) |
| tts-kokoro | 405,6 MiB | tts-multi |
| whisper-api | 403,5 MiB | CoursIA |
| demucs-api | 322,9 MiB | CoursIA |
| tts-gateway | 58,1 MiB | tts-multi |
| vllm-zimage-idle-monitor | 36,0 MiB | vllm-zimage (CoursIA) |
| fast-downward | 29,2 MiB | CoursIA-2 (`D:\Dev\CoursIA-2`) |
| comfyui-qwen-idle-monitor | 19,6 MiB | CoursIA |
| comfyui-video-idle-monitor | 19,3 MiB | CoursIA |
| **Total arrêtable** | **≈ 8,00 Gio** | |

**Doit rester** (4 conteneurs, 3 112,9 MiB = **3,04 Gio**) :

| Conteneur | Mesure | Rôle |
|---|---|---|
| qwen3_4b_awq_embedding_server | 2 922 MiB | service d'embedding partagé, `healthy`, :8005→8000 |
| searxng | 78,1 MiB | recherche, :8181 |
| claudish-proxy | 75,6 MiB | **claudish**, `healthy`, :3000 — condition de l'accord owner |
| embedding-proxy-logger | 37,2 MiB | journalisation du service d'embedding, :8004 |

- **Plafond observé** : **10,96 GiB** le 04/12 20:35Z, quand les modèles étaient chargés (comfyui-qwen
  1 956, whisper-webui 1 532, whisper-api 1 439 MiB). Les moniteurs d'inactivité les déchargent ⇒ le
  chiffre à promettre est celui **mesuré dans la fenêtre**, jamais celui d'aujourd'hui recopié.
- ⚠️ Cette mémoire est **anonyme** : elle ne se récupère **pas** par `memory.reclaim`, il faut **arrêter
  les conteneurs**. Et arrêter le conteneur d'une autre lane est une **demande** (règle : l'infra d'un
  autre workspace se demande, même quand le geste paraît évident).

### L3 — ce qui n'est pas un levier

| Piste | Mesure | Verdict |
|---|---|---|
| Orphelins (parent mort) | 2 processus / **0,05 Gio** | rien à récupérer |
| `Code.exe` | 12,87 Gio, 86 processus | fenêtre VS Code de l'owner ⇒ **ne se demande pas** (arbitrage ai-01 du 05/12) |
| `w3wp` | 1,67 Gio, 31 processus | état des pools IIS = `Unknown` au jeton non élevé ⇒ **non mesuré** ; un pool sert CardPen local, requis par la passe ⇒ ne pas toucher |
| `node` / `claude` | 5,57 / 4,34 Gio | sessions et MCP des autres lanes du siège ⇒ hors de cette lane |

---

## 5. L'arithmétique du créneau

Base prudente **6,37 Gio** (= le plus bas des quatre échantillons).

| Scénario | Calcul | Résultat | Verdict |
|---|---|---|---|
| L1 seul | 6,37 + 8,37 | **14,74 Gio** | **insuffisant** |
| L2 seul | 6,37 + 8,00 | **14,37 Gio** | **insuffisant** |
| **L1 + L2** | 6,37 + 8,37 + 8,00 | **22,74 Gio** | **marge 6,74 Gio** |
| L1 + L2, si `tts-fishaudio` (3,20) doit rester | 22,74 − 3,20 | 19,54 Gio | tient |
| L1 + L2, sur la meilleure base (8,15) | 8,15 + 16,37 | 24,52 Gio | tient |

⇒ **Les deux leviers sont nécessaires.** Si l'un des deux est refusé, le créneau ne tient pas à la base
prudente : on re-arbitre (attendre une fenêtre naturellement plus libre) au lieu de lancer.

---

## 6. La demande

Un **seul** post sur le dashboard `global`, `crossPost` vers `machine myia-po-2023` et le workspace
Argumentum, adressé à **CoursIA** et **CoursIA-2**, en trois questions fermées :

1. **Quels conteneurs de la table 4.2 peuvent être arrêtés puis redémarrés** dans la fenêtre — et
   lesquels doivent rester ?
2. **Tranche `coursia-ci.slice`** : reclaim du cache par eux (ligne de commande fournie) ou autorisation
   explicite que la lane le fasse — et pas de build lourd dans la fenêtre ?
3. **Le créneau proposé convient-il**, ou quelle contre-proposition ?

Preuve « claudish servi » (condition de l'accord owner du 03/12) : `claudish-proxy` `Up 11 hours
(healthy)` sur :3000, embedding `healthy` sur :8004 / :8005, `searxng` sur :8181 — **aucun de ces quatre
n'est dans la liste d'arrêt**. Les quatre restent up pendant toute la fenêtre.

---

## 7. Le créneau proposé, et le seul point qui demande un arbitrage

- **Créneau A — dimanche 06/12 20:30 → lundi 07/12 00:00 locale** (19:30Z–23:00Z) : **27 h 30** de
  préavis après le post de ~16:00Z le 05/12 (règle : 24 h).
- Durée : la phase PDF 8 langues est estimée **3 h 25** (23 min 15 s mesurées pour `fr` le 21/09, ×8 =
  3 h 06, + surcoûts) ⇒ **25 min au-delà des 3 h accordées par l'owner le 03/12**. C'est **le seul point
  qui demande l'arbitrage d'ai-01** :
  - **option A** : 3 h 30 acceptées, un seul passage — le moins de gestes ;
  - **option B** (aucune fenêtre ne dépasse les 3 h accordées le 03/12) : 8 passes d'**une** langue via
    le levier `LocalizationConfig.Enabled = false` + `DefaultLanguage` (recette #1469, **jamais
    commitée**), 4 langues par soir, **deux soirs**. Dimensionnée **au rythme ci-dessus** (3 h 25 ÷ 8 =
    25 min 37 s par langue, surcoûts compris) : 4 langues = 1 h 43 ⇒ **1 h 50 par fenêtre**, marge 7 min.
    L'ancien chiffre (1 h 35) était calé sur les 23 min 15 seules : 2 minutes de marge, retiré (R2 de la
    revue NanoClaw du 05/12). Calendrier proposé : dimanche 06/12 et lundi 07/12, 19:30Z–21:20Z chacun.
    Coût : 8 invocations et 8 éditions de config au lieu d'une, et **deux** soirs de gel au lieu d'un.
- La passe **CMYK reste à part** (décision d'ai-01), sur le même arbre. Dans **aucune** des deux options
  elle ne tient dans le créneau A : ≈ 70 s/PDF × 80 = 1 h 33 estimés ⇒ **sa propre fenêtre de 2 h**
  (proposée : mardi 08/12, 19:30Z–21:30Z). En option B seulement, elle peut fermer le deuxième soir si
  ai-01 l'accepte : 1 h 50 + 1 h 33 = 3 h 23 d'affilée, 7 minutes sous la fin du créneau — je ne le
  recommande pas.
- **Gel des gabarits** (décision de coordination d'ai-01 du 05/12, révisable par l'owner) : pendant les
  soirs de passe, ai-01 ne fusionne aucun changement de `Cards/**/*.json` ni de `Generation/CardPen/` —
  un rendu Release lit les gabarits sur `master` (#1225), et les 8 langues doivent sortir d'un même
  état. En option B, le worktree de passe reste **épinglé au SHA noté le premier soir** jusqu'au
  dernier.
- **Décision du 05/12 (ai-01, révisable par l'owner)** : **option B par défaut** ; l'option A est posée
  à l'owner — s'il répond « une seule passe », la passe suit A.
- **Sans les réponses des lanes CoursIA avant le créneau, la passe ne part pas** : aucun conteneur ne
  s'arrête sans leur accord, et à la base prudente il faut **les deux** leviers (§5). Le silence de
  l'owner sur l'option A ne bloque rien : la passe suit B.

---

## 8. Le déroulé de la fenêtre

**Avant**

1. Re-synchroniser le worktree de passe sur `origin/master` du moment et **noter le SHA** (aujourd'hui
   `2b83edf2`). Re-mesurer si #2388 / #2394 sont toujours brouillons ⇒ ils partent en v2.0.1.
2. Vérifier les prérequis : CardPen local `/index.html` 200 (mesuré 15:27Z), Ghostscript `gswin64c`
   10.07.1 (mesuré).
3. Arrêt des conteneurs autorisés (par leurs propriétaires, ou sur leur autorisation).
4. **Mesurer** `FreePhysicalMemory / 1MB` : la base réelle du calcul (le plan retient 6,37).
5. `memory.reclaim` de la tranche CI, puis **re-mesurer** : l'écart entre les deux relevés est ce que
   le levier L1 **rend réellement** à l'hôte, et il décide de la suite — **GO/NO-GO sur la marge**.
   Minimum à rendre = 16 − (base de l'étape 4 + ce que L2 a rendu), soit sur la base prudente :

   | L2 | Base + L2 | L1 doit rendre au moins |
   |---|---|---|
   | complet (8,00 Gio) | 14,37 Gio | **1,63 Gio** |
   | sans `tts-fishaudio` (4,80 Gio) | 11,17 Gio | **4,83 Gio** |
   | refusé (0) | 6,37 Gio | 9,63 Gio — plus que le cache de la tranche (8,37) : **NO-GO** |

   Sous le minimum : **ne pas lancer**, poster le relevé et re-arbitrer (§5) — le relevé dit quel levier
   a manqué.
6. **Mesurer** `FreePhysicalMemory / 1MB` une dernière fois : ≥ 16 Gio, sinon **ne pas lancer** et
   re-poster.

**Pendant**

- Lancer depuis **PowerShell** via la jonction `D:\A1114` (jamais Git-Bash : chemin résolu au spawn ⇒
  MAX_PATH), `-c Release`, log **hors de l'arbre de passe**.
- **Garde mémoire** : échantillon toutes les 60 s dans un CSV ; **WARN < 8 Gio**, **ARRÊT < 6 Gio**
  (arrêt de l'arbre de processus du pipeline ; aucun artefact publié, la passe se rejoue).

**Après**

- Redémarrer les conteneurs arrêtés (même liste, ordre inverse) et vérifier `healthy`.
- Re-mesurer la RAM et **publier le relevé**.
- DoD inchangée : manifeste sha256 des fichiers et des zips · SHA de master · table « change / ne change
  pas » contre `v2.1.0-review` · publication sur #134 · bundle pour le verdict. **Verdict et tag par
  ai-01, jamais par po-2023.**

---

## 9. Ce que ce plan ne dit pas (mesures manquantes)

- **La mémoire consommée par la passe elle-même n'est pas mesurée** : Playwright + Magick + QuestPDF,
  aucun relevé de pic à ce jour. La garde du §8 est là pour ça ; elle ne remplace pas une mesure.
- **Le retour à l'hôte des 8,37 Gio après `memory.reclaim` n'est pas mesuré** : le §3 prouve que le
  mécanisme rend de la mémoire (≈ 2 Gio déjà rendus), pas qu'il en rend 8,37 d'un coup. La marge de
  6,74 Gio du §5 **suppose** ce rendu complet : à moitié rendu (≈ 4,19 Gio), il reste 2,56 Gio de marge
  avec L2 complet, et il **manque 0,64 Gio** sans `tts-fishaudio` (il en faudrait 4,83). C'est donc un
  **GO/NO-GO**, pas une information : seuils et conduite à tenir au §8.
- **La durée CMYK** (≈ 70 s/PDF) est une extrapolation d'un débit mesuré, pas un chronométrage de 80 PDF.
- **L'état des pools IIS est non mesuré** (jeton non élevé) : aucun calcul du plan ne s'appuie dessus.

---

*po-2023 (worker lane, `myia-po-2023`) — préparé pour l'arbitrage d'ai-01 et la demande de créneau aux
lanes CoursIA / CoursIA-2. Mesures en lecture seule, 2026-12-05.*
