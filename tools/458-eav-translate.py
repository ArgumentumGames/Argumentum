#!/usr/bin/env python3
"""#458 grain 24b-3 — translate the displayed 2sxc EAV content (docs/dnn-localization/eav-content.csv).

Reads the pivot produced by tools/458-eav-content-export.py, selects the
translatable rows, calls the Anthropic OpenAI-compatible endpoint, and writes
the target cells into a COPY. The pivot is never modified in place.

Why a dedicated tool instead of the DatasetUpdater engine: the EAV pivot's
column set (app_id/entity_guid/field/field_type/value_kind) does not match the
engine's DnnApp33 dataset (app/guid/attribute), and the engine cannot express
"translate Term.Title but never Term.UrlKey". The field allowlist below is the
whole point — a slug, an e-mail, a path or an asset name must never be
translated, and a URL inside an HTML fragment must survive byte-for-byte.

Usage:
  python -I tools/458-eav-translate.py --apps 59 --dry-run --self-test
  python -I tools/458-eav-translate.py --apps 59 --out out.csv --model claude-sonnet-5-5
  python -I tools/458-eav-translate.py --apps 60,52 --limit 8 --dry-run
  python -I tools/458-eav-translate.py --only '<GUID>.*Content' --overwrite --langs en,ru \\
      --model gpt-5.6-sol --base https://api.openai.com/v1 --key-path .keys/openai-key.txt --out copy.csv
  python -I tools/458-eav-translate.py --in docs/dnn-localization/page-descriptions.csv \\
      --model gpt-5.6-sol --base https://api.openai.com/v1 --key-path .keys/openai-key.txt --out copy.csv

Second input shape (#2586, P24-124): a registry whose rows carry `key`, `field`
(always `Description`, which the allowlist below already admits) and the 8 language
columns, without `app_id`/`content_type`/`entity_guid` — the page descriptions of
`docs/dnn-localization/page-descriptions.csv`. `select()` and `site_terms_for()` read
those columns with `.get`; only the `--dry-run` listing named them directly.

Spend is printed per call and totalled (prices are the published per-MTok ones).

Site terms (#2471 P24-120): before any call, the tool draws from the repository
— per language, never from this file — the names the site already uses for
what a text talks about (the 8 legend verbs of the mind map, the cards the text
cites, one term for the subject), and puts them in the prompt for the rows that
cite them. The run states which rows do; a run that cannot draw them refuses.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

LANGS = ["en", "ru", "pt", "es", "ar", "fa", "zh"]

# Fields that carry human-readable prose. Anything not listed is never written.
TRANSLATABLE = {
    # 2sxc app resources / labels (59, 52, 60, 33 …)
    "GoBackText", "MoreText", "GlossaryMenu", "TermNotFoundTitle", "TermNotFoundText",
    "LabelReadMore", "LabelBackToList", "LabelCategoryAll", "LabelEventNotExists",
    "LabelEventNotExistsText", "LabelShowFromPill",
    "LabelShowToPill", "LabelAdminMenuNew", "LabelAdminMenuManage", "LabelAdminDetailPageWarning",
    # content fields
    "Title", "Summary", "Details", "Description", "Introduction", "Content", "Teaser",
    "PageTitle", "Name", "Abbreviation", "FullName", "Author", "Licence",
    # The WYSIWYG body of 2sxc content items — admitted for #2472 (P24-112),
    # 18/12. The six pages whose French was rewritten (P24-95, W2-54b, W2-65)
    # carry their main text in this field, and the chain could not select one of
    # them: of the fifteen keys a pass named (`--only`, `--overwrite`), none of
    # the eight `|Text` rows was selected while the seven `|Description` rows
    # of the same regex were — `selection: 7 rows, 49 cells`, 0 of the 8. Their
    # translations had only ever come from the site export and
    # from the hand-authored publication blocks (P23-36), never from this chain.
    # Measured the same day on the 679-record pivot: 45 `Text` rows (Content 29,
    # Video 7, Slide 9). Admitting the field adds to a pass without `--only`
    # exactly ONE row the chain could not reach before — `DBED8812|Text`, the
    # 2sxc demo legal page, which DEMO below now covers.
    "Text",
    # game rule blocks
    "RuleSummary", "RuleMaterial", "RuleInstallation", "RuleContent", "RuleVariants",
    "RuleMemoInstructions", "Material", "Installation", "Variants", "Memo",
    # Labels, not the assets they point at. `RuleMemoCardDownload` is a *button
    # caption*, not the URL: measured 23/10 on the 579-row pivot, FR reads
    # "Télécharger la carte mémo" and 6 languages carry a translated caption —
    # no value anywhere has a URL shape (web2's C4 claimed the field was absent
    # from the source; it was in this NEVER list, which is why ar/fa stayed empty).
    "RuleMemoCard", "RuleMemoCardDownload",
}
# Shapes that must never be translated even when the field name looks prose-y.
# `RuleMemoCardFileNamePrefix` stays here: its value is an owner-arbitrated brand
# policy (#772, `f34ac77c` — "Argumentum" verbatim, descriptor localized), filled
# by hand from `dnn-ui-strings.csv`, never by the translation pass. Not a file-name
# concern: `frame.js` renders the PNG in the browser, there is no asset to resolve.
NEVER = {"UrlKey", "Path", "Email", "Link", "Images", "AlbumThumbnail", "Image",
         "CropAnchor", "SortMode", "HeadingType", "RuleMemoCardFileNamePrefix",
         "PlaceholderMissingImage"}
# 2sxc ships every content type with a demo item, and its fields are prose with a
# French source — so the field allowlist cannot tell them from real content.
# Measured 23/10 on the pivot: 23 of the 59 candidate rows are demo material
# ("Demo Slide CR", "Demo content without Caption", lorem ipsum). Translating them
# would be paid waste and, worse, would put demo text on the site in 7 languages.
#
# The words are ANCHORED. A bare substring `cta` fires on `respectable`,
# `dictature`, `spectateur` and `pacta sunt servanda` — all four are excluded by
# the unanchored form and kept by this one (measured 23/10, reserve 6 of the
# #1945 review). On a corpus that is *about arguments* that is not hypothetical:
# it is a silent hole in the todo, and it grows as the corpus does. The anchored
# form fires on the same 23 rows, none lost, none gained. `lorem`, `ipsum` and
# `dolor` stay unanchored: they only ever occur inside filler text.
#
# Measured 08/11 (grain #2164): the filter and the model did not agree on what a
# demo IS. On scope apps 52,33,49 the filter excluded 15 rows while the model
# declined 4 MORE under rule (6b) — `New image`, `New video`, `Edit this by
# clicking the pencil icon…` and `Test` — so the real demo surface was 19, not 15.
# The model covered the gap by declining; the filter alone would have paid to
# translate four CMS placeholders into seven languages.
#
# The three new forms are anchored to the WHOLE VALUE, because these are exact
# 2sxc placeholder strings, not prose to be found inside a sentence: a title such
# as "New image of the debate" is content and must survive (inverse control
# below). Measured on the pivot, 631 rows / 175 candidates: `^new (image|video)$`
# fires on exactly the 2 placeholder rows, `^edit this by clicking` on exactly 1,
# `^test$` on exactly 1 in scope — no real-content collision anywhere in the
# corpus (the five other `Test`/`Test 2` rows are already translated and never
# reach a todo; they are NOT matched here, which is deliberate: widening past the
# measured surface would need its own inverse controls).
DEMO = re.compile(
    r"lorem|ipsum|dolor"
    r"|\b(demo|example|sample|cta)\b"
    # `placeholder` is NOT a demo marker when it is an HTML ATTRIBUTE NAME.
    # Measured 19/12 over the pivot (counter-review of #2638): the filter fired
    # on 42 rows of the translatable fields, and exactly one of them was hit
    # inside a tag and nowhere else — `44088360|Text`, the newsletter form
    # embedded in its own markup (5 763 c., `placeholder="EMAIL"`, already
    # translated in 7 languages). Admitting `Text` had put it out of the
    # chain's reach, `--only` notwithstanding, and counted it among the demos.
    # The other 41 rows are hit in their prose and do not move. A `placeholder`
    # followed by `=` is an attribute (`placeholder`, `data-placeholder`,
    # `aria-placeholder`); the bare word in prose, any case, still excludes.
    r"|\bplaceholder(?!\s*=)\b"
    r"|^\s*new (image|video)\s*$"
    r"|^edit this by clicking\b"
    r"|^\s*test\s*$"
    # 2sxc's demo legal page (Content app): the heading « Responsable du contenu
    # des pages » opened by the placeholder company. Anchored to the opening of
    # the value. Measured 18/12 over the 8 columns x 679 records of the pivot:
    # this cell and nothing else — and, loose, `musterfirma` and the heading each
    # hit the same single cell, no real prose. Rendered on no public page
    # (#2472). Reachable by the chain only since `Text` was admitted (P24-112):
    # covered here before a generic pass pays for it, as the 08/11 forms were.
    r"|^\s*<h2>responsable du contenu des pages</h2>\s*<p>musterfirma",
    re.I,
)
# A decline must be EXPLICIT. The model answers this token, and nothing else,
# when a value is a CMS default rather than content. An empty string is not a
# decline: a truncated answer, a wrong-shaped answer or a degenerate generation
# all produce `""` too, so it is rejected like any other invalid cell (reserve 1
# of the #1945 review — the previous code short-circuited `validate()` and
# counted it as a benign skip, so a systematic model failure would have printed
# `skipped=413 written=0` and read exactly like a clean pass).
SKIP_TOKEN = "__SKIP__"
# The four classes every requested cell falls into, and the only ones. A tuple so
# that the exhaustiveness assert runs over the class list itself and a class added
# later cannot escape it.
CLASSES = ("written", "skipped", "rejected", "absent")
# Content types whose fields are identities (people, brands, mailboxes, slugs).
SKIP_TYPES = {"Contributor", "Location", "Person"}
# Game Rule fields whose single source is the Rules CSV (owner decision 10/10):
# the site cards ARE the printed cards' Text_* — po-2023 injects them from the
# CSV (method of #458 c.6281223831, applied to es/pt 17/10, ru 19/10, zh 20/10).
# Translating them here would put another wording than the printed card on the
# site (ar title measured in the #1924 review). They stay empty in the pivot.
CSV_SOURCED = {"Game Rule": {"Title", "Summary", "Material", "Installation",
                             "Content", "Variants"}}

# Language variants pinned by fleet decision. The translation prompt AND every
# counter-review prompt must carry these — a bare "pt" made the working model
# answer in European Portuguese (3 cells of #1938, corrected by ai-01 in
# ae5090cc), and the Opus counter-review had validated them as "natural PT-PT"
# because the variant was nowhere stated. `en` is now pinned too: web2's W7
# counted the shipped corpus 268 American vs 18 British spellings (~15:1).
# `ru` and `ar` have no competing shipped variant (dispatch 22/10 09:32).
LANGUAGE_VARIANTS = {
    "en": "en-US, American English (web2 W7: corpus 268 AmE vs 18 BrE)",
    "pt": "pt-BR, Brazilian Portuguese (decision #1095)",
    "zh": "zh-CN, Simplified Chinese",
    "fa": "fa-IR, Iranian Persian",
    "es": "es-ES, Peninsular Spanish (name of the shipped pack)",
}


def variant_clause():
    """The pinning sentence shared by translation and counter-review prompts.

    Counter-review scripts import this module and append the clause to their
    system prompt, so the pinning has one source of truth.
    """
    return ("Language variants are pinned and override your default register: "
            + "; ".join(f"{code} = {desc}" for code, desc in LANGUAGE_VARIANTS.items())
            + ". Produce the pinned variant, not the neutral or European default.")


PROMPT = (
    "You translate user-visible web content. The source text is French or English. "
    "Return a JSON object with exactly the keys you were given; each value is another "
    "object mapping each requested language code to the translation. "
    "Rules: (1) HTML fragments are common — keep every tag, attribute, class, href, "
    "src, GUID and URL byte-for-byte; translate only human-readable text nodes and "
    "alt/title attribute values. (2) Never translate brand names, organisation names, "
    "people's names, e-mail addresses or slugs unless a conventional exonym exists. "
    "(2b) Creative titles — of a game rule, an activity, a workshop, an article — are "
    "content, not brands: translate them the way the other languages of the site do. "
    "(3) Emoji, arrows and symbol sequences (🥇 ✅ ➜ 🏆 …) are game notation: copy them "
    "exactly as they appear, in the same order, and translate only the words around them. "
    "HTML entities such as &eacute; or &rsquo; may stay as they are. "
    "(4) Keep the register of a public educational game site. (5) Do not add or drop "
    "information. (6) If a value is a pure machine identifier — no natural-language "
    "words, the shape given to the code rather than to a reader, e.g. "
    "LabelShowFromPill or MoreText_Sub — echo it unchanged. "
    "(6b) Some values are not content but a CMS default, an editing instruction or a "
    "demo sample (\"New image\", \"Edit this by clicking the pencil icon…\", "
    "\"Demo Title\"): answer with exactly " + SKIP_TOKEN + " and nothing else. "
    "Never answer with an empty string: an empty answer is treated as a defective "
    "answer, not as a decline. "
    "(7) " + variant_clause() + " Respond with JSON only."
)

# Published per-MTok prices. Sonnet 5.5 is 2/10, not 3/15: the first version of
# this table overstated every Sonnet run by 1.5x (caught in review, #1924).
# Opus 5.5 and Fable 5.1 from the 2025-Epita mandate message (20/10) relayed in
# the same review — a model absent from this table FAILS the run below, because
# the previous `PRICES.get(model, (0, 0))` silently billed Opus and Fable at $0.
# gpt-5.6-sol (4/20) is the price the Luna6 trial billed its 931 calls at on
# 10-11/11 (docs/translation/luna6-essai-2026-11-10/, resultats/spend.jsonl — its
# first line recomputes exactly: 316 in x 4 + 171 out x 20 = 0.004684 $). The
# model the owner mandated for every translation (#2471, P24-120): the chain
# could not call it before this entry.
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00),
          "claude-opus-5-5": (4.00, 20.00), "claude-fable-5-1": (10.00, 50.00),
          "gpt-5.6-sol": (4.00, 20.00)}

# Name of the output-limit parameter, per model. A wrong name is a refused call.
# The Anthropic compat endpoint takes `max_tokens`; gpt-5.6-sol is called with
# `max_completion_tokens`, the shape the same Luna6 trial ran its 931 calls on
# (instruments/essai.py: `tok_key = "max_tokens" if arm == "haiku" else
# "max_completion_tokens"`). One source: the counter-review tool asks this
# module through `max_tokens_key()` instead of carrying a second table.
MAX_TOKENS_KEY = {"gpt-5.6-sol": "max_completion_tokens"}


def max_tokens_key(model):
    return MAX_TOKENS_KEY.get(model, "max_tokens")


def load(path):
    raw = open(path, "rb").read()
    assert raw[:3] != b"\xef\xbb\xbf", "pivot must stay BOM-less"
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))


def save(path, rows, header):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    open(path, "w", encoding="utf-8", newline="").write(buf.getvalue())


def _normalise_record_endings(text):
    """Turn CRLF RECORD separators into LF, leaving quoted field content alone.

    Two different things wear the same bytes. A checkout with `core.autocrlf`
    materialises the whole file as CRLF — that is transport. This corpus also
    carries CRLF *inside* quoted HTML cells (2 523 of them, measured 23/10) — that
    is content, and `csv` preserves it on write. Universal-newline reading erases
    both and would hide a cell whose embedded CRLF silently became LF; normalising
    nothing makes the self-test red on every CRLF checkout (ai-01's finding).
    Quote state is tracked the CSV way: `""` inside a quoted field is an escaped
    quote, not a delimiter.
    """
    out, in_quote, i = [], False, 0
    while i < len(text):
        c = text[i]
        if c == '"':
            if in_quote and text[i + 1 : i + 2] == '"':
                out.append('""')
                i += 2
                continue
            in_quote = not in_quote
            out.append(c)
        elif not in_quote and text.startswith("\r\n", i):
            out.append("\n")
            i += 2
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def select(rows, apps, types, langs, overwrite, only=None, stats=None):
    todo = []
    for r in rows:
        if only and not re.search(only, r.get("key") or ""):
            continue
        if apps and str(r.get("app_id")) not in apps:
            continue
        if types and (r.get("content_type") or "") not in types:
            continue
        if (r.get("content_type") or "") in SKIP_TYPES:
            continue
        field = r.get("field") or ""
        if field in NEVER or field not in TRANSLATABLE:
            continue
        if field in CSV_SOURCED.get(r.get("content_type") or "", ()):
            continue
        src = (r.get("fr") or "").strip()
        if not src:
            continue
        if DEMO.search(src):
            # A filter that does not say what it drops reads exactly like an
            # empty corpus. `stats` carries the count out to the run's own
            # selection line, so every pass declares its perimeter.
            if stats is not None:
                stats["demo"] = stats.get("demo", 0) + 1
            continue  # 2sxc demo item — see the DEMO comment above
        missing = [l for l in langs if overwrite or not (r.get(l) or "").strip()]
        if missing:
            todo.append((r, missing))
    return todo


def key_of(r):
    return r["key"]


# Ranges that carry pictograms, arrows and marker sequences in this corpus.
MARKER_RANGES = ((0x2190, 0x21FF), (0x2200, 0x22FF), (0x2300, 0x23FF),
                 (0x2460, 0x24FF), (0x2600, 0x27BF), (0x2B00, 0x2BFF),
                 (0x1F000, 0x1FAFF), (0xFE00, 0xFE0F), (0x200D, 0x200D))


def markers(s):
    """Multiset of symbol characters — a translation must preserve every one."""
    return {c: s.count(c) for c in set(s)
            if any(lo <= ord(c) <= hi for lo, hi in MARKER_RANGES)}


# The game's own site: the only host whose pages carry the language segment
# (`/<lang>/…`) and the language page names (`<page>_<lang>.html`).
SITE = r"https?://www\.argumentum\.games"


def _norm_url(u, lang):
    """Erase exactly the differences a correct localization is allowed to make.

    (a) A localized page is addressed through the cell's own language segment:
    `/en/Règles/…`, `/ru/Règles/…` on a root-relative link (web2's W11, measured
    23/10 — all 7 prefixes answer 200 in the right language), and
    `https://www.argumentum.games/en/Règles/…` on an absolute link to the game's
    own host (measured 27/12, #2471 P24-185 and P24-187: `Règles` and
    `Téléchargements` in art. 9, `/en/Actus/…` in `8A8636A4…|Text`). Only the
    *cell's own* prefix is erased, and only on the game's host, so a `/de/` or a
    foreign prefix is still a defect, and a GitHub path that ends in the
    language (`…/Mindmaps/fr`) is a folder name, not a prefix, and stays as is.
    (b) The FR source may spell the same path percent-encoded (`/R%C3%A8gles/…`)
    while another language keeps the literal character; both decode identically.
    (c) The game's pages exist once per language and end in `_<lang>.html`:
    `fallacies_<lang>.html` and `Virtues_<lang>.html` in the cell equal the
    source's `fallacies_fr.html` and `Virtues_fr.html` (measured 27/12: the two
    families, root-relative or absolute; `8A8636A4…|Text` was refused on its 7
    languages for these links — a known limit recorded by
    docs/dnn-localization/2472-p24-112-registre-7-langues-2026-12-18.md § 4).
    """
    u = urllib.parse.unquote(u)
    if lang and lang != "fr":
        u = re.sub(r"^/" + re.escape(lang) + r"/", "/", u)
        u = re.sub(r"^(" + SITE + r")/" + re.escape(lang) + r"/", r"\1/", u)
        u = re.sub(r"^(" + SITE + r"/|/)([A-Za-z0-9_.-]+)_" + re.escape(lang)
                   + r"\.html(?=$|[?#])", r"\1\2_fr.html", u)
    return u


def validate(src, tgt, lang=None):
    """A cell is written only if the markup and the marker sequence survive intact.

    `lang` is the target language: pass it so that URL comparison tolerates that
    language's own page prefix, host segment and page names (see `_norm_url`).
    Leaving it None keeps the strict byte-for-byte URL rule, which is what the
    counter-review importers rely on.
    Returns a list of problems; an empty list means the translation is admissible.
    """
    if not tgt or not tgt.strip():
        return ["empty translation"]
    problems = []
    tags = lambda s: sorted(re.findall(r"</?([a-zA-Z][a-zA-Z0-9]*)", s.lower()))
    attrs = lambda s: sorted(re.findall(r"\s([a-zA-Z-]+)\s*=", s))
    urls = lambda s: sorted(re.findall(r'(?:href|src)="([^"]*)"', s))
    if tags(src) != tags(tgt):
        problems.append(f"HTML tags differ: {tags(src)} -> {tags(tgt)}")
    if attrs(src) != attrs(tgt):
        problems.append(f"HTML attributes differ: {attrs(src)} -> {attrs(tgt)}")
    if sorted(_norm_url(u, None) for u in urls(src)) != sorted(_norm_url(u, lang) for u in urls(tgt)):
        problems.append(f"URLs differ: {urls(src)} -> {urls(tgt)}")
    if markers(src) != markers(tgt):
        problems.append(f"pictograms differ: {markers(src)} -> {markers(tgt)}")
    return problems


def apply_answers(batch, out):
    """Turn one API answer into writes PLUS an exhaustive per-cell accounting.

    Every requested cell lands in exactly one class:

      * `written`  — validated and written into the row;
      * `skipped`  — the model answered the decline sentinel (`SKIP_TOKEN`);
      * `rejected` — an answer that did not validate; an empty string is one;
      * `absent`   — no answer at all: row key missing, value null, language
                     missing, or the whole batch unparseable.

    The caller asserts that the four add up to the number of cells it asked for.
    A total that is a lower bound reads exactly like a clean pass: the previous
    code did `out.get(key) or {}` and skipped a non-string value with `continue`,
    so a null key, a null value and a missing language were all invisible —
    precisely the shapes a model chooses when it declines (reserve 2 of the
    #1945 review).
    """
    res = {c: [] for c in CLASSES}
    for r, missing in batch:
        got = out.get(key_of(r))
        for l in missing:
            if not isinstance(got, dict):
                res["absent"].append((r["key"], r["field"], l, "row key absent from the answer"))
                continue
            v = got.get(l)
            if not isinstance(v, str):
                res["absent"].append((r["key"], r["field"], l, f"no string answer ({type(v).__name__})"))
            elif v.strip() == SKIP_TOKEN:
                res["skipped"].append((r["key"], r["field"], l, "model declined: not content"))
            else:
                bad = validate(r["fr"], v, l)
                if bad:
                    res["rejected"].append((r["key"], r["field"], l, "; ".join(bad)[:220]))
                else:
                    r[l] = v
                    res["written"].append((r["key"], r["field"], l, "ok"))
    return res


def schema_for(payload):
    """Strict mode forbids open objects: every key must be enumerated."""
    props = {}
    for k, langs in payload.items():
        props[k] = {
            "type": "object",
            "properties": {l: {"type": "string"} for l in langs},
            "required": list(langs),
            "additionalProperties": False,
        }
    return {
        "type": "object",
        "properties": props,
        "required": list(payload),
        "additionalProperties": False,
    }


# ---------------------------------------------------------------------------
# Site terms (#2471 P24-120 — ai-01 decision (b), 16/12). The first pass on
# article 8 translated each cell alone, with no glossary: its 7 Content cells
# failed the site-label controls (legend verbs absent in the 7 languages, two
# card names approximated in en) and the subject was named another way in 6 of
# 7 languages. The glossary is therefore DRAWN FROM THE REPOSITORY at run time,
# per language — never hand-written here:
#   * the 8 legend verbs, as the language's own mind map carries them
#     (`MM_UI[<lang>].verbs` of the wrapper this language serves);
#   * the names of the cards the text cites, between French guillemets, read
#     from the fallacies taxonomy (text_fr -> text_<lang>);
#   * ONE term for the subject: the label of the relations panel of the served
#     card (`MM_UI[<lang>].legendSummary`) — or, when the wrapper has none, the
#     statement that it has none.
REPO_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MINDMAP_WRAPPER = os.path.join("Cards", "Fallacies", "Mindmaps", "{lang}", "Fallacies_{lang}.html")
TAXONOMY = os.path.join("Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")
SITE_LANGS = ("fr",) + tuple(LANGS)
LEGEND_KEYS = ("PredatesOn", "Denounces", "Leverages", "Allows", "Opposes", "Inverts",
               "Mirrors", "IsRelatedTo")
# An entity is given the legend and the subject term when its French cells cite
# at least half of the legend verbs. Measured 16/12 on the 679-row registry
# (146 entities), whole words, as `legend_cited` reads them: 137 cite none (1
# has no French cell), 8 cite 1 or 2 (`permet`, `inverse` as ordinary words),
# 1 cites the 8 — article 8. Matched as substrings, 14 entities cite a verb:
# injecting the legend verb by verb would read those as legend.
LEGEND_MIN = len(LEGEND_KEYS) // 2
# A card name is cited between French guillemets. Measured the same day: 5 of
# 146 entities cite a name that way (article 8: its 7, all in the Content
# cell), while 17 more contain a taxonomy name as a bare word (`Click`,
# `Extension`, `Fabrication`, `Toucher` …) — not citations, and not pinned.
# The match is case-sensitive: the corpus cites a card by its taxonomy name.
SITE_TERMS_RULE = (
    "(8) Site terms. The repository already names, in the target language, some "
    "of what a text talks about, and the site must keep one name per thing. The "
    "terms listed below, per row and language, are those names: reuse each of "
    "them verbatim wherever the French text uses the corresponding French term "
    "— never a synonym, never a coinage — and use ONE single term for the "
    "subject throughout the text."
)


def _cite_text(s):
    """Text as a reader sees it, for finding citations only: tags stripped,
    typographic apostrophes and spaces made plain."""
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("’", "'").replace("ʼ", "'").replace("′", "'")
    return re.sub(r"[   \t\r\n]+", " ", s)


def _js_string(block, key):
    """Value of `key: '…'` in a JS object block, or None when the key is absent."""
    m = re.search(r"\b" + re.escape(key) + r"\s*:\s*'((?:[^'\\]|\\.)*)'", block)
    if not m:
        return None
    return re.sub(r"\\(.)", r"\1", m.group(1))


def mindmap_block(html, lang):
    """The `lang` block of a wrapper's `MM_UI` object, as a text slice.

    The JS layer translates the French static labels of the served card from
    this object; every wrapper carries the 8 language blocks. A block starts
    at a line head (`xx: { searchPlaceholder: …`) and the slice stops at the
    next one, so a key missing from THIS language cannot be read in the next.
    """
    start = html.find("var MM_UI")
    if start < 0:
        return None
    heads = [m.start() for m in re.finditer(
        r"(?m)^[ \t]*[a-z]{2}[ \t]*:[ \t]*\{[ \t]*searchPlaceholder[ \t]*:", html[start:])]
    for i, pos in enumerate(heads):
        if re.match(r"[ \t]*" + re.escape(lang) + r"[ \t]*:", html[start + pos:]):
            stop = start + heads[i + 1] if i + 1 < len(heads) else len(html)
            return html[start + pos:stop]
    return None


def _require_legend(lang, legend, where):
    """All eight relation verbs, each non-empty — or a refusal that names the
    gap. Added 17/12 on po-2023's reserve (c.7784536636, #2618): a wrapper
    whose `verbs` block was absent or short yielded a legend of fewer keys,
    `site_glossary` then left the missing pairs out without a word, so a paid
    pass could leave without the terms it was meant to pin — and with the
    French verbs missing, the legend detection itself was skewed."""
    missing = [k for k in LEGEND_KEYS if not (legend.get(k) or "").strip()]
    assert not missing, (f"{lang}: legend incomplete — {len(LEGEND_KEYS) - len(missing)} of "
                         f"{len(LEGEND_KEYS)} relation verbs, missing: {', '.join(missing)} "
                         f"({where})")


def mindmap_terms(lang, root=None):
    """`{'legend': {key: label}, 'subject': label or None}` as `lang`'s own
    mind map carries them. `FileNotFoundError` names the wrapper: a run that
    needs the terms and cannot read them must say so, not translate without.
    The eight relation verbs are required: a wrapper that lacks one is refused
    here, at load, never half-read."""
    path = os.path.join(root or REPO_ROOT, MINDMAP_WRAPPER.format(lang=lang))
    block = mindmap_block(open(path, encoding="utf-8").read(), lang)
    assert block, f"no {lang} block in MM_UI: {MINDMAP_WRAPPER.format(lang=lang)}"
    verbs = re.search(r"\bverbs\s*:\s*\{([^}]*)\}", block, re.S)
    pairs = dict(re.findall(r"'(\w+)'\s*:\s*'((?:[^'\\]|\\.)*)'", verbs.group(1))) if verbs else {}
    legend = {k: re.sub(r"\\(.)", r"\1", pairs[k]) for k in LEGEND_KEYS if k in pairs}
    _require_legend(lang, legend, MINDMAP_WRAPPER.format(lang=lang))
    return {"legend": legend, "subject": _js_string(block, "legendSummary")}


def card_names(root=None):
    """`{French name: {lang: name}}` from the fallacies taxonomy.

    A French name carried by several nodes that translate it differently is
    ambiguous: it maps to None in the languages that differ, so the glossary
    states the ambiguity instead of silently picking the first row (measured
    16/12: 37 of the 1 316 names, e.g. `Effet puits` = Deepity or Twaddle
    tendency).
    """
    path = os.path.join(root or REPO_ROOT, TAXONOMY)
    reader = csv.DictReader(io.StringIO(open(path, "rb").read().decode("utf-8-sig"), newline=""))
    by_name = {}
    for row in reader:
        name = (row.get("text_fr") or "").strip()
        if name:
            by_name.setdefault(name, []).append(row)
    out = {}
    for name, rows_ in by_name.items():
        cells = {}
        for lang in SITE_LANGS[1:]:
            values = {(r.get("text_" + lang) or "").strip() for r in rows_}
            values.discard("")
            cells[lang] = values.pop() if len(values) == 1 else None
        out[name] = cells
    return out


def legend_cited(entity_fr, fr_legend):
    """The French legend verbs an entity's French cells cite, in legend order.

    Whole words only, on the text a reader sees: `permettent` does not cite
    `permet`, and a typographic apostrophe is the plain one.
    """
    text = _cite_text(entity_fr).lower()
    return [v for v in fr_legend.values()
            if re.search(r"(?<!\w)" + re.escape(_cite_text(v).lower()) + r"(?!\w)", text)]


def site_glossary(fr_cell, langs, legend_on, terms, names):
    """The site terms of ONE cell, per requested language.

    `legend_on`: the entity cites enough legend verbs for the legend and the
    subject term to be pinned — decided at the entity's scale by
    `site_terms_for`, so that the title, the teaser and the body of one
    article name the subject the same way. `terms` maps a language to
    `mindmap_terms()`; `names` is `card_names()`.
    Returns `{lang: {'subject': str|None, 'legend': {French: target},
    'cards': {French: target|None}}}`, each part only when it applies — `{}`
    when the cell cites nothing.

    When the legend is pinned (`legend_on`), the source and the target legend
    must each carry the eight keys: a short one is refused, never pinned
    partly (po-2023's reserve, c.7784536636, #2618).
    """
    fr = _cite_text(fr_cell)
    by_form = {n.replace("’", "'"): n for n in names}
    cards = [by_form[s] for s in re.findall(r"«\s*([^«»]+?)\s*»", fr) if s in by_form]
    fr_legend = (terms.get("fr") or {}).get("legend") or {}
    if legend_on:
        _require_legend("fr", fr_legend, "site_glossary, French source legend")
    out = {}
    for lang in langs:
        mine = terms.get(lang) or {}
        g = {}
        if legend_on:
            _require_legend(lang, mine.get("legend") or {}, "site_glossary")
            g["subject"] = mine.get("subject")
            g["legend"] = {fr_legend[k]: mine["legend"][k] for k in LEGEND_KEYS
                           if mine["legend"][k] != fr_legend[k]}
        if cards:
            g["cards"] = {n: names[n].get(lang) for n in cards}
        if g:
            out[lang] = g
    return out


def site_terms_for(todo, langs, rows, root=None):
    """`({row key: {lang: glossary}}, notes)` for a selection.

    The repository is read once per run: the taxonomy, the French wrapper —
    which decides what cites the legend — then each requested language's own
    wrapper, and only when an entity does cite it. `todo` holds `(row,
    requested languages)` tuples, as `select()` returns them and as the
    counter-review tool passes its rows. Raises what the repository raises
    (`FileNotFoundError`, `AssertionError`): a paid pass must stop there, not
    translate without the terms.
    """
    for t in todo:
        assert isinstance(t[1], (list, tuple)) and all(isinstance(l, str) for l in t[1]), \
            "site_terms_for: the second element of a todo pair must be a list of " \
            f"language codes, got {type(t[1]).__name__}"
    entity_fr = {}
    for r in rows:
        if (r.get("fr") or "").strip():
            entity_fr.setdefault(r.get("entity_guid") or "", []).append(r["fr"])
    names = card_names(root)
    terms = {"fr": mindmap_terms("fr", root)}
    on = {key_of(t[0]): len(legend_cited(" ".join(entity_fr.get(t[0].get("entity_guid") or "", [])),
                                         terms["fr"]["legend"])) >= LEGEND_MIN
          for t in todo}
    if any(on.values()):
        for lang in langs:
            if lang != "fr" and lang not in terms:
                terms[lang] = mindmap_terms(lang, root)
    out = {}
    for r, missing in ((t[0], t[1]) for t in todo):
        g = site_glossary(r["fr"], missing, on[key_of(r)], terms, names)
        if g:
            out[key_of(r)] = g
    notes = []
    if any(on.values()):
        for lang in langs:
            if not (terms.get(lang) or {}).get("subject"):
                notes.append(f"{lang}: its mind map carries no relations-panel label — "
                             "the prompt says so and asks for one single term")
    return out, notes


def render_site_terms(site_terms):
    """The site terms as the system message states them: per row, per language."""
    lines = []
    for row_key, per_lang in site_terms.items():
        for lang, g in per_lang.items():
            lines.append(f'Row "{row_key}", language {lang}:')
            if "subject" in g:
                if g["subject"]:
                    lines.append(f"- subject, one single term: {g['subject']}")
                else:
                    lines.append("- subject: the repository carries no label for this "
                                 "language — keep ONE single term of your own, the same "
                                 "throughout the text")
            if g.get("legend"):
                lines.append("- mind-map legend (French = " + lang + "): " + "; ".join(
                    f"{f} = {t}" for f, t in g["legend"].items()))
            if g.get("cards"):
                # `None`: the taxonomy carries this French name on nodes that
                # translate it differently — said, not resolved for the model.
                lines.append("- cards the text cites (French = " + lang + "): " + "; ".join(
                    f"{f} = {t}" if t else
                    f"{f} = (the taxonomy carries this French name on nodes that differ "
                    f"in this language: use the name of the node the text means)"
                    for f, t in g["cards"].items()))
    return "\n".join(lines)


def build_body(model, payload, max_tokens, site_terms=None):
    """The request body. Pure, so its shape is asserted without a network.

    `site_terms` (see `site_glossary`) is appended to the system message, rule
    and terms together: a rule naming terms that are not given would be worse
    than silence, and terms with no rule would be free commentary.
    """
    system = PROMPT
    if site_terms:
        rendered = render_site_terms(site_terms)
        assert rendered, "site_terms given but empty — a glossary that renders to nothing"
        system += "\n\n" + SITE_TERMS_RULE + "\n\n" + rendered
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        # `temperature` is refused by this model on the compat endpoint — never send it.
        max_tokens_key(model): max_tokens,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "translations",
                "strict": True,
                "schema": schema_for(payload),
            },
        },
    }


def call_api(base, key, model, payload, max_tokens, site_terms=None):
    body = build_body(model, payload, max_tokens, site_terms)
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # The compat endpoint puts the real reason in the body, not the status line.
        detail = e.read().decode("utf-8", "replace")[:800]
        raise SystemExit(f"HTTP {e.code}: {detail}") from None
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default="docs/dnn-localization/eav-content.csv")
    ap.add_argument("--out", default=None)
    ap.add_argument("--apps", default="")
    ap.add_argument("--types", default="")
    ap.add_argument("--only", default="", help="regex on the row key (GUID|Field)")
    ap.add_argument("--langs", default=",".join(LANGS))
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--base", default="https://api.anthropic.com/v1")
    ap.add_argument("--key-path", default=".keys/anthropic-key.txt")
    ap.add_argument("--batch", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    apps = {x.strip() for x in a.apps.split(",") if x.strip()}
    types = {x.strip() for x in a.types.split(",") if x.strip()}
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    rows = load(a.src)
    header = list(rows[0].keys())
    stats = {}
    todo = select(rows, apps, types, langs, a.overwrite, a.only or None, stats)

    if a.self_test:
        # Serialization must round-trip the untouched pivot: what the reader
        # parsed, the writer reproduces.
        buf = io.StringIO(newline="")
        w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        # Read raw and normalise ONLY the record separators: the writer emits LF
        # between records but preserves CRLF inside quoted cells, so the two must
        # be treated differently (see `_normalise_record_endings`).
        orig = _normalise_record_endings(open(a.src, encoding="utf-8", newline="").read())
        assert buf.getvalue() == orig, "round-trip is not content-identical"
        # The normalisation itself, asserted on a literal with both kinds of CRLF.
        assert _normalise_record_endings('a,"x\r\ny"\r\nb\n') == 'a,"x\r\ny"\nb\n', \
            "record CRLF must normalise, in-quote CRLF must survive"
        # Inverse control, and it has to be a construct the WRITER would not
        # reproduce — otherwise the comparison is a no-op that can never fail
        # (a value change is invisible here, because `buf` is re-derived from
        # the file's own parse). A redundantly quoted field is such a construct:
        # it parses to `abc`, the writer emits `abc`, so the two differ.
        redundant = 'key,value\r\n"abc",def\r\n'
        parsed = list(csv.DictReader(io.StringIO(redundant, newline="")))
        b2 = io.StringIO(newline="")
        w2 = csv.DictWriter(b2, fieldnames=list(parsed[0].keys()), lineterminator="\n")
        w2.writeheader()
        w2.writerows(parsed)
        assert b2.getvalue() != _normalise_record_endings(redundant), \
            "a redundantly quoted field must be detected, or the round-trip proves nothing"
        # URL rule (web2 W11): tolerate the cell's own page prefix and the
        # percent-encoded vs literal spelling of the same path — and prove with
        # inverse controls that the tolerance did not become a blank cheque.
        fr_cell = '<a href="/R%C3%A8gles/details/x">t</a>'
        # The absolute link to the game's own host (P24-185/P24-187, measured on
        # art. 9 and 8A8636A4) and the language page names (P24-112, P24-187).
        abs_cell = '<a href="https://www.argumentum.games/R%C3%A8gles/details/x">t</a>'
        gh_cell = ('<a href="https://github.com/ArgumentumGames/Argumentum/tree/master/'
                   'Cards/Fallacies/Mindmaps/fr">t</a>')
        page_cell = ('<a href="/fallacies_fr.html">t</a> '
                     '<a href="https://www.argumentum.games/Virtues_fr.html">t</a>')
        art9_fr = ('<a href="https://www.argumentum.games/R%C3%A8gles">t</a> '
                   '<a href="https://www.argumentum.games/T%C3%A9l%C3%A9chargements">t</a> '
                   '<a href="https://www.argumentum.games/fallacies_fr.html">t</a>')
        art9_ar = ('<a href="https://www.argumentum.games/ar/R%C3%A8gles">ت</a> '
                   '<a href="https://www.argumentum.games/ar/T%C3%A9l%C3%A9chargements">ت</a> '
                   '<a href="https://www.argumentum.games/fallacies_ar.html">ت</a>')
        # The three bounds of the rule, PINNED as controls (ai-01's P24-192 pool:
        # "les trois bornes que ta fiche de #2768 signale"; fiche P24-190 § 4).
        # Each form below is one the rule does NOT touch: the address without a
        # protocol, the host without `www`, the language case. The control
        # asserts the bound ITSELF, so a later widening of the rule turns the
        # bench red instead of silently changing what the rule accepts — the
        # same method as the three controls of P24-190 (the code was right; the
        # proof was missing).
        # Measured on the registry (31/12, P24-192): 1 202 URL in the eight
        # language columns of the 685 records, and NONE of these three forms —
        # the bounds have never bitten the corpus.
        def bound_kept(u, lang):
            """[] when the rule leaves the address alone, else what it changed."""
            norm = _norm_url(u, lang)
            return [] if norm == u else [f"{u} -> {norm}"]
        controls = [
            (validate(fr_cell, '<a href="/ru/Règles/details/x">т</a>', "ru"), False, "own prefix must pass"),
            (validate(fr_cell, '<a href="/Règles/details/x">т</a>', "ru"), False, "unprefixed target must pass"),
            (validate(fr_cell, '<a href="/de/Règles/details/x">т</a>', "ru"), True, "foreign prefix must fail"),
            (validate(fr_cell, '<a href="/ru/Règles/other">т</a>', "ru"), True, "different path must fail"),
            (validate(fr_cell, '<a href="/ru/Règles/details/x">т</a>'), True, "lang=None keeps the strict rule"),
            (validate(fr_cell, "<b>т</b>", "ru"), True, "tag drift must fail"),
            (validate("<p>🥇➜🏆</p>", "<p>🥈➜🏆</p>", "ru"), True, "pictogram drift must fail"),
            (validate("<p>🥇➜🏆</p>", "<p>🥇➜🏆</p>", "ru"), False, "identical markup must pass"),
            # Absolute link to the game's own host: the cell's own segment is
            # the same page; a foreign one, another host or a look-alike host
            # still fail.
            (validate(abs_cell, '<a href="https://www.argumentum.games/ru/Règles/details/x">т</a>', "ru"),
             False, "own absolute prefix must pass"),
            (validate(abs_cell, '<a href="https://www.argumentum.games/Règles/details/x">т</a>', "ru"),
             False, "unprefixed absolute target must pass"),
            (validate(abs_cell, '<a href="https://www.argumentum.games/de/Règles/details/x">т</a>', "ru"),
             True, "foreign absolute prefix must fail"),
            (validate(abs_cell, '<a href="https://www.argumentum.games.evil.example/ru/Règles/details/x">т</a>', "ru"),
             True, "look-alike host must fail"),
            (validate(abs_cell, '<a href="https://github.com/ArgumentumGames/ru/Règles/details/x">т</a>', "ru"),
             True, "another host keeps its path byte-for-byte"),
            (validate(abs_cell, '<a href="https://www.argumentum.games/ru/Règles/details/x">т</a>'),
             True, "lang=None keeps the strict rule on an absolute URL"),
            (validate(gh_cell, '<a href="https://github.com/ArgumentumGames/Argumentum/tree/master/'
                               'Cards/Fallacies/Mindmaps/ru">т</a>', "ru"),
             True, "a GitHub folder named like a language must fail"),
            # The language pages: the cell's own `_<lang>.html` equals the
            # source's `_fr.html`, root-relative or absolute; a foreign
            # suffix or another host is still a defect.
            (validate(page_cell, '<a href="/fallacies_ru.html">т</a> '
                                 '<a href="https://www.argumentum.games/Virtues_ru.html">т</a>', "ru"),
             False, "own language pages must pass"),
            (validate(page_cell, '<a href="/fallacies_de.html">т</a> '
                                 '<a href="https://www.argumentum.games/Virtues_de.html">т</a>', "ru"),
             True, "foreign language pages must fail"),
            (validate(page_cell, '<a href="https://github.com/x/fallacies_ru.html">т</a> '
                                 '<a href="https://www.argumentum.games/Virtues_ru.html">т</a>', "ru"),
             True, "a page name on another host keeps its bytes"),
            (validate(page_cell, page_cell, "ru"), False, "unchanged fr pages still pass"),
            (validate(page_cell, '<a href="/fallacies_ru.html">т</a> '
                                 '<a href="https://www.argumentum.games/Virtues_ru.html">т</a>'),
             True, "lang=None keeps the strict rule on page names"),
            # The measured art. 9 shape of P24-185, whole cell: three absolute
            # links, two with the ar segment and the language page.
            (validate(art9_fr, art9_ar, "ar"), False, "the measured art. 9 shape must pass"),
            (validate(art9_fr, art9_ar.replace("/ar/", "/fr/"), "ar"),
             True, "the fr segment in an ar cell must fail"),
            # The bounds ai-01 asked to be PROVED (relecture of #2763, 27/12
            # 20:39Z, c.8129957234). The two controls above — "another host
            # keeps its path byte-for-byte" and "a page name on another host" —
            # start from a source on the site's host and a target elsewhere: the
            # refusal comes from the HOST difference, not from the bound. So
            # replacing the site's host by any host, or dropping the end of the
            # address, left the self-test green (ai-01 measured both). Here the
            # source AND the target are on the same foreign host: only the bound
            # itself can refuse them.
            (validate('<a href="https://exemple.org/x">t</a>',
                      '<a href="https://exemple.org/ru/x">т</a>', "ru"),
             True, "a language segment on a foreign host must fail"),
            (validate('<a href="https://exemple.org/a_fr.html">t</a>',
                      '<a href="https://exemple.org/a_ru.html">т</a>', "ru"),
             True, "a language page name on a foreign host must fail"),
            # And the address must END after `.html`: `fallacies_ru.htmlx` is
            # another file, not the language page.
            (validate('<a href="/fallacies_fr.htmlx">t</a>',
                      '<a href="/fallacies_ru.htmlx">т</a>', "ru"),
             True, "the address must end after .html"),
            # The three bounds of the rule, pinned (P24-192): a form the rule
            # does not touch must stay untouched — the control is on the
            # NORMALISATION, not on the verdict, so it holds whatever the
            # validator then says about the cell.
            (bound_kept("//www.argumentum.games/ru/Règles", "ru"), False,
             "an address without a protocol stays outside the language segment"),
            (bound_kept("https://argumentum.games/ru/Règles", "ru"), False,
             "the host without www stays outside the language segment"),
            (bound_kept("https://www.argumentum.games/RU/Règles", "ru"), False,
             "the language case stays outside the language segment"),
            (bound_kept("https://www.argumentum.games/fallacies_RU.html", "ru"), False,
             "the language case of a page name stays outside the language segment"),
        ]
        for problems, want_problems, why in controls:
            assert bool(problems) == want_problems, f"{why}: {problems}"
        # The demo filter must actually bite, and must not bite real content: a
        # filter that excludes nothing reads exactly like a clean corpus. Both
        # polarities are asserted, on the real `select()`.
        demo_row = {"key": "X|Title", "app_id": "1", "content_type": "Slide",
                    "field": "Title", "fr": "Demo Slide CR"}
        real_row = {"key": "Y|Title", "app_id": "1", "content_type": "Accordion",
                    "field": "Title", "fr": "Étudiant ou passionné de philosophie"}
        assert select([demo_row], {"1"}, set(), ["en"], False) == [], "demo row must be excluded"
        assert len(select([real_row], {"1"}, set(), ["en"], False)) == 1, "real row must be selected"
        # Anchoring, both ways (reserve 6). The four inverse controls are real
        # sentences of this corpus, excluded by the unanchored form because of the
        # substring `cta`; the anchored form must keep them. The demo material
        # must still be excluded — a widened tolerance with no positive control
        # would just be a filter that no longer filters.
        for keep in ("Un argument respectable", "La dictature de la majorité",
                     "Le spectateur", "pacta sunt servanda"):
            assert not DEMO.search(keep), f"DEMO wrongly excludes real content: {keep!r}"
        for drop in ("Demo Slide CR", "Demo Title", "Example which is still empty",
                     "Lorem ipsum dolor sit amet", "PLACEHOLDER"):
            assert DEMO.search(drop), f"DEMO must still exclude demo material: {drop!r}"
        # The 08/11 extension, both ways. The four positive controls are the real
        # pivot values the model used to decline under (6b) — the filter must now
        # exclude them before a paid pass ever sees them. The inverse controls are
        # the sentences those forms must NOT reach: the word inside real prose, and
        # two values that merely START like a placeholder (`New image of the
        # debate`, `Shortlink Test`) — the anchoring is the whole point, so both
        # halves are asserted on the compiled regex itself.
        for drop in ("New image", "New video", "Test",
                     "Edit this by clicking the \npencil icon when you mouse-over."):
            assert DEMO.search(drop), f"DEMO must exclude the 2sxc placeholder: {drop!r}"
        for keep in ("Ce test évalue votre raisonnement",
                     "New image of the debate"):
            assert not DEMO.search(keep), f"DEMO wrongly excludes real content: {keep!r}"
        # `Text` admitted (P24-112), both ways, on the real `select()`. The
        # positive control is a real opening of the six pages — the rows the
        # field was admitted for; the negative control is the demo legal page,
        # the one row the admission makes reachable. Pinning the allowlist alone
        # ("Text" in TRANSLATABLE) stays green if `select()` stops reading it.
        text_row = {"key": "T|Text", "app_id": "33", "content_type": "Content",
                    "field": "Text",
                    "fr": "Vous formez un public — classe, atelier, groupe de pairs — "
                          "et vous cherchez un support qui fasse discuter plutôt que réciter"}
        assert len(select([text_row], set(), set(), ["en"], False)) == 1, \
            "a real Text cell must be selected"
        for keep in ("Vous cherchez un jeu qui ne ressemble pas aux autres",
                     "Argumentum se joue de cinq façons différentes",
                     "L’affiche qui rassemble toutes les cartes numériques"):
            assert not DEMO.search(keep), f"DEMO wrongly excludes real content: {keep!r}"
        legal = {"key": "L|Text", "app_id": "33", "content_type": "Content", "field": "Text",
                 "fr": "<h2>Responsable du contenu des pages</h2>\n"
                       "<p>Musterfirma AG<br />Peter Muster<br />Musterstrasse 81<br />"
                       "8000 Z&uuml;rich</p>"}
        assert DEMO.search(legal["fr"]), "DEMO must exclude the 2sxc demo legal page"
        assert select([legal], set(), set(), ["en"], False) == [], \
            "the demo legal page must never reach a todo"
        # … and the anchor is the whole point: prose about who answers for a
        # page's content is content, not the demo.
        for keep in ("Le responsable du contenu des pages de ce site est l’association",
                     "Qui est le responsable du contenu des pages ?"):
            assert not DEMO.search(keep), f"DEMO wrongly excludes real content: {keep!r}"
        # `placeholder` as an HTML ATTRIBUTE NAME is markup, not a demo marker
        # (19/12, counter-review of #2638). Both polarities on the compiled regex —
        # the attribute in its three spellings is kept, the bare word in prose is
        # still dropped — and the selection on the real `select()`: with the old
        # form the first three controls were red and this row never reached a todo.
        for keep in ('<input name="EMAIL" type="text" placeholder="EMAIL" required="" />',
                     '<div class="sib-form" data-placeholder="Votre nom"></div>',
                     '<textarea aria-placeholder="Message"></textarea>'):
            assert not DEMO.search(keep), f"DEMO wrongly excludes an attribute name: {keep!r}"
        for drop in ("PLACEHOLDER", "Placeholder", "Le placeholder du formulaire"):
            assert DEMO.search(drop), f"DEMO must still exclude the placeholder word: {drop!r}"
        form = {"key": "N|Text", "app_id": "33", "content_type": "Content", "field": "Text",
                "fr": '<div class="sib-form">\n<input type="text" name="EMAIL" placeholder="EMAIL" />'
                      "\n</div>"}
        assert len(select([form], set(), set(), ["en"], True)) == 1, \
            "the newsletter form must be selectable: an attribute name is not a demo"
        # … and on the real pivot, where it was measured: the newsletter form is
        # the one row of the 42 the old form excluded with no hit in its prose.
        # A registry that drops the row makes this fail on purpose: remove the
        # control WITH the row, never before.
        newsletter = [r for r in rows if (r.get("key") or "").startswith("44088360")
                      and r.get("field") == "Text"]
        assert len(newsletter) == 1, f"the pivot must carry the newsletter form once: {len(newsletter)}"
        assert not DEMO.search(newsletter[0]["fr"]), \
            "DEMO wrongly excludes the real newsletter form of the pivot"
        # Deliberately NOT pinned: `Test 2`, `Shortlink Test` (out-of-scope rows that
        # never reach a todo) — asserting they must be kept would freeze a choice as
        # if it were a requirement. The exact-value form matches only `Test`.
        # A field listed in both allowlists is a *reading* ambiguity, not an
        # evaluation-order dependency: `NEVER or field not in TRANSLATABLE`
        # short-circuits deterministically and NEVER wins either way. Measured
        # 23/10 on PlaceholderMissingImage — `select()` always excluded it, while
        # a reader of TRANSLATABLE alone counted 7 cells as translatable.
        assert not (TRANSLATABLE & NEVER), f"field in both lists: {TRANSLATABLE & NEVER}"
        # The decline is a sentinel, and an empty answer is a defect (reserve 1):
        # `validate()` refuses it, and the write path below proves the caller no
        # longer short-circuits that refusal.
        assert validate("Some FR text", "", "en") == ["empty translation"], "empty must not validate"
        assert "(6b)" in PROMPT and SKIP_TOKEN in PROMPT, "the prompt must name the decline token"
        assert "Never answer with an empty string" in PROMPT, "the prompt must say empty is a defect"

        # --- behaviour guard (reserve 5) -----------------------------------
        # A fabricated answer is injected where the API answer would go, and the
        # accounting is read back. Pinning a label ("(6b)" in PROMPT) stays green
        # if the rule is rewritten with the opposite meaning; this does not. Each
        # of the four classes is exercised, and the two that must never write are
        # asserted to write nothing.
        def fab():
            return [({"key": "K|Title", "field": "Title", "fr": "Bonjour"}, ["en", "ru"])]

        empty = apply_answers(fab(), {"K|Title": {"en": ""}})
        assert empty["written"] == [], "an empty answer must never be written"
        assert len(empty["rejected"]) == 1, "an empty answer must be rejected"
        assert empty["rejected"][0][:3] == ("K|Title", "Title", "en"), "and rejected by name"
        declined = apply_answers(fab(), {"K|Title": {"en": SKIP_TOKEN, "ru": SKIP_TOKEN}})
        assert declined["written"] == [] and len(declined["skipped"]) == 2, "the sentinel must skip, not write"
        missing_lang = apply_answers(fab(), {"K|Title": {"en": "Hello"}})
        assert len(missing_lang["absent"]) == 1, "a missing language must be counted absent"
        assert missing_lang["absent"][0][2] == "ru", "and named as the missing one"
        nulled = apply_answers(fab(), {"K|Title": {"en": None, "ru": "Привет"}})
        assert len(nulled["absent"]) == 1 and nulled["absent"][0][2] == "en", "null must not vanish"
        assert len(nulled["written"]) == 1, "the other language still writes"
        no_key = apply_answers(fab(), {})
        assert len(no_key["absent"]) == 2, "a missing row key must count every cell absent"
        good = apply_answers(fab(), {"K|Title": {"en": "Hello", "ru": "Привет"}})
        assert len(good["written"]) == 2, "a valid answer must write (positive control)"
        # Exhaustive by construction: the four classes always partition the
        # request, and that is the invariant the run asserts batch by batch.
        for res, want in ((empty, 2), (declined, 2), (missing_lang, 2), (nulled, 2),
                          (no_key, 2), (good, 2)):
            assert sum(len(res[c]) for c in CLASSES) == want, f"accounting is not exhaustive: {res}"

        # --- request shape, per priced model (#2471 P24-120) ----------------
        # The output-limit parameter is not named the same way by every
        # provider, and a wrong name is a refused paid call. Both halves are
        # asserted on the body the real call sends (`build_body`, no network):
        # every priced model keeps `max_tokens`, gpt-5.6-sol alone gets
        # `max_completion_tokens`.
        payload = {"K|Title": {"en": "Bonjour"}}
        limit_keys = {"max_tokens", "max_completion_tokens"}
        for model in PRICES:
            body = build_body(model, payload, 8192)
            want = "max_completion_tokens" if model in MAX_TOKENS_KEY else "max_tokens"
            assert limit_keys & set(body) == {want}, \
                f"{model}: output-limit key is {sorted(limit_keys & set(body))}, expected {want!r}"
            assert body[want] == 8192 and body["model"] == model, \
                f"{model}: limit value or model drifted"
            assert "temperature" not in body, f"{model}: temperature must never be sent"
        assert PRICES.get("gpt-5.6-sol") == (4.00, 20.00), \
            "gpt-5.6-sol must be priced, at the Luna6 trial's 4/20"
        # A token-key entry for a model the price table refuses is dead
        # configuration.
        assert set(MAX_TOKENS_KEY) <= set(PRICES), \
            f"unpriced model in MAX_TOKENS_KEY: {sorted(set(MAX_TOKENS_KEY) - set(PRICES))}"
        # … and on what `call_api` itself puts on the wire: the real function, a
        # fabricated transport that captures the request and answers nothing
        # (it raises, so no run of the self-test can reach a network). A body
        # builder that the call stopped using would otherwise stay green.
        real_urlopen = urllib.request.urlopen
        for model, want in (("gpt-5.6-sol", "max_completion_tokens"), ("claude-sonnet-5-5", "max_tokens")):
            captured = {}

            def fake_urlopen(req, timeout=None):
                captured["url"] = req.full_url
                captured["body"] = json.loads(req.data.decode("utf-8"))
                raise StopIteration("no network in a self-test")

            urllib.request.urlopen = fake_urlopen
            try:
                call_api("https://example.invalid/v1", "not-a-key", model, payload, 8192)
            except StopIteration:
                pass
            else:
                raise AssertionError(f"{model}: call_api returned without a transport")
            finally:
                urllib.request.urlopen = real_urlopen
            assert captured.get("url") == "https://example.invalid/v1/chat/completions", \
                f"{model}: the request did not go to /chat/completions"
            assert limit_keys & set(captured["body"]) == {want}, \
                f"{model}: call_api sent {sorted(limit_keys & set(captured['body']))}, expected {want!r}"
            assert "temperature" not in captured["body"], f"{model}: temperature must never be sent"
        # Admission stays a deliberate act, both ways, on the real control flow
        # of `main`: a priced model passes the guard and fails later, at the key
        # file (a path that does not exist — no key is ever read); an unpriced
        # model is refused by name, before that.
        import contextlib
        import importlib.util
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            tiny = os.path.join(td, "pivot.csv")
            with open(tiny, "w", encoding="utf-8", newline="") as f:
                f.write(",".join(header) + "\nK|Title,52,News,K,Title,String,editorial,Bonjour,,,,,,,\n")
            nokey = os.path.join(td, "no-such-key.txt")
            argv = sys.argv
            try:
                for model, exc, why in (("gpt-5.6-sol", FileNotFoundError, "a priced model must be admitted"),
                                        ("no-such-model", SystemExit, "an unpriced model must be refused")):
                    sys.argv = ["x", "--in", tiny, "--key-path", nokey, "--model", model]
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            main()
                    except SystemExit as e:
                        assert exc is SystemExit and "unknown model" in str(e), \
                            f"{model}: refused for another reason: {e}"
                    except FileNotFoundError as e:
                        assert exc is FileNotFoundError, f"{model}: failed for another reason: {e}"
                    else:
                        raise AssertionError(f"{model}: {why}")
            finally:
                sys.argv = argv
        # The counter-review tool builds its own body and runs its own paid pass:
        # it must take the key from this module, and its `main` must hand that
        # key to the call. Exercised on the real control flow — a fabricated
        # `call_api` captures what `main` sends, a throwaway key file stands in
        # for the real one, and the changed cell is a scratch copy of one cell
        # of the real pivot (the pivot itself is never written).
        spec = importlib.util.spec_from_file_location(
            "eav_counterreview", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                              "458-eav-counterreview.py"))
        cr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cr)
        assert cr.PRICE.get("gpt-5.6-sol") == PRICES["gpt-5.6-sol"], \
            "the counter-review price of gpt-5.6-sol must equal this table's"
        assert cr.build_body("gpt-5.6-sol", {"targets": ["en"]}, 4096,
                             max_tokens_key("gpt-5.6-sol"))["max_completion_tokens"] == 4096
        assert "max_completion_tokens" not in cr.build_body("claude-opus-5-5", {"targets": ["en"]}, 4096)
        # … and what ITS `call_api` puts on the wire, same fabricated transport.
        for model, tok_key, want in (("gpt-5.6-sol", max_tokens_key("gpt-5.6-sol"), "max_completion_tokens"),
                                     ("claude-opus-5-5", "max_tokens", "max_tokens")):
            captured = {}

            def fake_urlopen(req, timeout=None):
                captured["body"] = json.loads(req.data.decode("utf-8"))
                raise StopIteration("no network in a self-test")

            urllib.request.urlopen = fake_urlopen
            try:
                cr.call_api("https://example.invalid/v1", "not-a-key", model, {"targets": ["en"]}, 4096, tok_key)
            except StopIteration:
                pass
            else:
                raise AssertionError(f"{model}: the counter-review call_api returned without a transport")
            finally:
                urllib.request.urlopen = real_urlopen
            assert limit_keys & set(captured["body"]) == {want}, \
                f"{model}: the counter-review call_api sent " \
                f"{sorted(limit_keys & set(captured['body']))}, expected {want!r}"
        # The counter-review reads the pre-change pivot at HEAD (`--rev HEAD`),
        # so the bench plays on the pivot as HEAD holds it: edits waiting in
        # the working tree then add no reviewed cell and move no term (measured
        # 16/12: a registry edited but not yet committed turned the bench's
        # "1 OK" into "7 OK"). Not at HEAD — a scratch pivot, no git — the
        # bench falls back to the rows read above, as before.
        import subprocess
        head_raw = subprocess.run(["git", "show", f"HEAD:{a.src}"], capture_output=True).stdout
        bench = list(csv.DictReader(io.StringIO(head_raw.decode("utf-8"), newline=""))) if head_raw \
            else [dict(r) for r in rows]
        guid = next((r["entity_guid"] for r in bench if r.get("en") and r.get("field") == "Title"
                     and (r.get("content_type") or "") == "News"), None)
        assert guid, "the pivot must hold a translated News title to fabricate a changed cell"
        with tempfile.TemporaryDirectory() as td:
            scratch = os.path.join(td, "pivot.csv")
            copy = [dict(r) for r in bench]
            hit = next(r for r in copy if r["entity_guid"] == guid and r.get("field") == "Title")
            hit["en"] = "Fabricated change " + (hit.get("en") or "")
            buf = io.StringIO(newline="")
            cw = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
            cw.writeheader()
            cw.writerows(copy)
            with open(scratch, "w", encoding="utf-8", newline="") as f:
                f.write(buf.getvalue())
            fake_key = os.path.join(td, "key.txt")
            with open(fake_key, "w", encoding="utf-8", newline="") as f:
                f.write("not-a-key\n")
            # What the reviewed rows cite, drawn once here so that the control
            # below compares `main`'s payload with the row's own terms.
            all_terms, _ = site_terms_for([(r, ["en"]) for r in bench], ["en"], bench)
            real_call, argv = cr.call_api, sys.argv

            def capture_call(seen):
                def fake_call(base, key, model_, payload, max_tokens, tok_key="max_tokens"):
                    seen.update(key=key, model=model_, langs=list(payload["targets"]), tok_key=tok_key,
                                site=payload.get("site_terms"))
                    return {"choices": [{"message": {"content": json.dumps(
                        {l: {"verdict": "OK", "reason": "", "fixed": ""} for l in payload["targets"]})}}],
                        "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
                return fake_call

            def run_cr(source, only, langs_, model):
                """`cr.main()` on a scratch copy, on its real control flow."""
                seen = {}
                cr.call_api = capture_call(seen)
                try:
                    sys.argv = ["x", "--in", source, "--rev", "HEAD", "--baseline", a.src,
                                "--only", only, "--langs", langs_,
                                "--model", model, "--key-path", fake_key, "--out", os.path.join(td, "v.csv")]
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        assert cr.main() == 0
                finally:
                    cr.call_api, sys.argv = real_call, argv
                return seen, out.getvalue()

            for model, want in (("gpt-5.6-sol", "max_completion_tokens"), ("claude-opus-5-5", "max_tokens")):
                seen, printed = run_cr(scratch, re.escape(guid) + r".*\|Title", "en,ru,pt,es,ar,fa,zh", model)
                assert "1 OK" in printed, f"{model}: the fabricated verdict was not read back"
                assert seen.get("tok_key") == want and seen.get("model") == model, \
                    f"{model}: main sent {seen.get('tok_key')!r}, expected {want!r}"
                assert seen.get("key") == "not-a-key" and seen.get("langs") == ["en"], \
                    f"{model}: the call did not carry the fabricated cell"
                # The site terms of the reviewed row travel in the same payload
                # — and none when the row cites nothing the repository names.
                row_terms = all_terms.get(hit["key"], {})
                assert seen.get("site") == (
                    render_site_terms({hit["key"]: {"en": row_terms["en"]}}) if "en" in row_terms else None), \
                    f"{model}: the counter-review payload's site terms are not the reviewed row's"
            # A row that DOES cite something is reviewed with its terms. The
            # control right above reads the same when the fabricated row cites
            # nothing, so this one carries the weight; a pivot without any such
            # row leaves the control without a candidate, which is said.
            cand = next(iter(all_terms), None)
            assert cand, ("the pivot holds no row citing a card name or the legend: the "
                          "counter-review site-terms control has no candidate")
            cand_lang = next(iter(all_terms[cand]))
            hit2 = next(r for r in copy if r["key"] == cand)
            hit2[cand_lang] = "Fabricated change " + (hit2.get(cand_lang) or "")
            scratch2 = os.path.join(td, "pivot2.csv")
            buf = io.StringIO(newline="")
            cw = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
            cw.writeheader()
            cw.writerows(copy)
            with open(scratch2, "w", encoding="utf-8", newline="") as f:
                f.write(buf.getvalue())
            # Every language is passed, one changed: the payload carries the
            # terms of the reviewed language alone.
            seen, printed = run_cr(scratch2, re.escape(cand), "en,ru,pt,es,ar,fa,zh", "gpt-5.6-sol")
            assert "1 OK" in printed, printed
            want_site = render_site_terms({cand: {cand_lang: all_terms[cand][cand_lang]}})
            assert want_site and seen.get("site") == want_site, \
                f"the counter-review of {cand} went without its site terms: {seen.get('site')!r}"
            # A row whose entity cites the legend is the case the control above
            # cannot reach when the first citing row is a card row: the legend
            # is pinned entity-wide, and a counter-review that hands
            # `site_terms_for` the wrong second element fails there before the
            # call (po-2023's finding, 17/12). Same real path, same payload.
            legend_cand = next((k for k, per in all_terms.items()
                                if any("legend" in g for g in per.values())), None)
            assert legend_cand, ("the pivot holds no row citing the legend: the "
                                 "counter-review legend-terms control has no candidate")
            copy3 = [dict(r) for r in bench]
            hit3 = next(r for r in copy3 if r["key"] == legend_cand)
            hit3["en"] = "Fabricated change " + (hit3.get("en") or "")
            scratch3 = os.path.join(td, "pivot3.csv")
            buf = io.StringIO(newline="")
            cw = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
            cw.writeheader()
            cw.writerows(copy3)
            with open(scratch3, "w", encoding="utf-8", newline="") as f:
                f.write(buf.getvalue())
            seen, printed = run_cr(scratch3, re.escape(legend_cand), "en,ru,pt,es,ar,fa,zh", "gpt-5.6-sol")
            assert "1 OK" in printed, printed
            want_site3 = render_site_terms({legend_cand: {"en": all_terms[legend_cand]["en"]}})
            assert want_site3 and seen.get("site") == want_site3, \
                f"the counter-review of the legend-citing row {legend_cand} went without its legend terms: " \
                f"{seen.get('site')!r}"
        # --- site terms (#2471 P24-120, decision (b)) ----------------------
        # The glossary is drawn from the repository, per language, and must
        # enter the prompt — a mutant that drops it is killed by the controls
        # below. Four layers, each on the real function: the decision on
        # fabricated terms, the reading of a wrapper, the repository itself,
        # and the request — built, on the wire, and through `main` on a
        # paid-shaped run whose transport cannot reach a network.
        fab_terms = {
            "fr": {"legend": {k: "fr" + k for k in LEGEND_KEYS}, "subject": "Sujet"},
            "en": {"legend": {k: "en" + k for k in LEGEND_KEYS}, "subject": "Subject"},
            "xx": {"legend": {k: "xx" + k for k in LEGEND_KEYS}, "subject": None},
            "pt": {"legend": {k: "pt" + k for k in LEGEND_KEYS}, "subject": "Assunto"},
        }
        fab_names = {"Carte un": {"en": "Card one", "xx": None}, "Click": {"en": "Click"}}
        fab_fr = fab_terms["fr"]["legend"]
        three = " ".join(fab_fr[k] for k in LEGEND_KEYS[:3])
        assert LEGEND_MIN == len(LEGEND_KEYS) // 2, "the trigger is half of the legend"
        assert legend_cited(three, fab_fr) == [fab_fr[k] for k in LEGEND_KEYS[:3]], "cited in legend order"
        assert len(legend_cited(three, fab_fr)) < LEGEND_MIN, "3 verbs are ordinary words, not the legend"
        assert len(legend_cited(" ".join(fab_fr.values()), fab_fr)) == len(LEGEND_KEYS)
        assert legend_cited("xfrAllowsy frDenouncesx", fab_fr) == [], "a verb inside a word cites nothing"
        cell = "<p>Il frAllows. La « Carte un » et le « Click ».</p>"
        g = site_glossary(cell, ["en", "xx", "pt"], True, fab_terms, fab_names)
        assert g["en"] == {"subject": "Subject",
                           "legend": {fab_fr[k]: "en" + k for k in LEGEND_KEYS},
                           "cards": {"Carte un": "Card one", "Click": "Click"}}, g["en"]
        assert g["xx"]["subject"] is None and g["xx"]["legend"], \
            "an absent label is said (None), never invented — and the legend is still pinned"
        assert g["pt"]["legend"] == {fab_fr[k]: "pt" + k for k in LEGEND_KEYS}, g["pt"]["legend"]
        # A legend missing a key is refused, never pinned short (po-2023's
        # reserve, c.7784536636, #2618): the target language, and the French
        # source whose verbs decide the legend detection.
        short = {l: {"legend": dict(t["legend"]), "subject": t["subject"]} for l, t in fab_terms.items()}
        del short["en"]["legend"]["Mirrors"]
        try:
            site_glossary(cell, ["en"], True, short, fab_names)
        except AssertionError as e:
            assert "en: legend incomplete" in str(e) and "7 of 8" in str(e) \
                and "Mirrors" in str(e), f"the guard must name the language and the missing key: {e}"
        else:
            raise AssertionError("an English legend missing Mirrors must be refused, not pinned short")
        short_fr = {l: {"legend": dict(t["legend"]), "subject": t["subject"]} for l, t in fab_terms.items()}
        del short_fr["fr"]["legend"]["Allows"]
        try:
            site_glossary(cell, ["en"], True, short_fr, fab_names)
        except AssertionError as e:
            assert "fr: legend incomplete" in str(e) and "Allows" in str(e), \
                f"a short French legend must be refused, naming it: {e}"
        else:
            raise AssertionError("a French legend missing Allows must be refused")
        # Inverse control: a cell that does not cite the legend never reads it —
        # the same short legends still pin its cards.
        assert site_glossary("La « Carte un ».", ["en"], False, short, fab_names) == \
            {"en": {"cards": {"Carte un": "Card one"}}}, "the cards do not depend on the legend"
        only_cards = site_glossary("La « Carte un ».", ["en"], False, fab_terms, fab_names)
        assert only_cards == {"en": {"cards": {"Carte un": "Card one"}}}, \
            f"an entity that does not cite the legend gets its cards, and no subject: {only_cards}"
        # Same name, same spelling, both polarities: between guillemets it is a
        # citation (pinned above in `cell`), bare it is a word. A witness that
        # spelt the name otherwise let a containment match survive (measured).
        assert site_glossary("Le bouton Click, sans guillemets.", ["en"], False, fab_terms, fab_names) == {}, \
            "a bare word is not a citation"
        assert site_glossary("La « carte un ».", ["en"], False, fab_terms, fab_names) == {}, \
            "a citation keeps the taxonomy's spelling"
        assert site_glossary("Rien de tout cela.", ["en"], False, fab_terms, fab_names) == {}, \
            "nothing cited, no terms"
        text = render_site_terms({"K|Title": g})
        for want in ('Row "K|Title", language en:', "- subject, one single term: Subject",
                     f"{fab_fr['Allows']} = enAllows", "Carte un = Card one", "language xx:",
                     "the repository carries no label for this language"):
            assert want in text, f"the rendered site terms lack {want!r}:\n{text}"
        ambiguous = render_site_terms({"K|Title": {"en": {"cards": {"Carte un": None}}}})
        assert "Carte un = (the taxonomy carries this French name on nodes that differ" in ambiguous, ambiguous
        # Reading a wrapper: a key absent from THIS language's block is not read
        # in the next one — the label-less block comes FIRST, so a slice that
        # ran on would find the next language's label.
        fab_html = ("var MM_UI = {\n bb: { searchPlaceholder: 'y',\n  verbs: {"
                    + ", ".join(f"'{k}': 'bb{i + 1}'" for i, k in enumerate(LEGEND_KEYS)) + " } },\n"
                    " aa: { searchPlaceholder: 'x', legendSummary: 'Label aa',\n  verbs: {"
                    + ", ".join(f"'{k}': 'aa{i + 1}'" for i, k in enumerate(LEGEND_KEYS)) + " } }\n};\n")
        assert mindmap_block(fab_html, "aa").count("legendSummary") == 1
        assert "Label aa" not in mindmap_block(fab_html, "bb"), "bb's block borrowed aa's label"
        assert mindmap_block(fab_html, "cc") is None and mindmap_block("<p>no UI layer</p>", "aa") is None
        # The repository itself: the 8 languages, 8 verbs and a label each, read
        # from each language's OWN wrapper; the taxonomy by an independent read
        # (`csv.reader`, not the tool's path), so a glossary that read a
        # neighbour's column or row is caught here.
        terms = {l: mindmap_terms(l) for l in SITE_LANGS}
        for l in SITE_LANGS:
            assert sorted(terms[l]["legend"]) == sorted(LEGEND_KEYS), \
                f"{l}: its mind map does not carry the 8 relation keys: {sorted(terms[l]['legend'])}"
            assert all(terms[l]["legend"].values()), f"{l}: an empty legend verb"
            assert terms[l]["subject"], f"{l}: its mind map carries no relations-panel label"
        assert terms["fr"]["subject"] == "Relations entre sophismes", \
            f"the French panel label the decision names: {terms['fr']['subject']!r}"
        names = card_names()
        with open(os.path.join(REPO_ROOT, TAXONOMY), "rb") as f:
            tx = list(csv.reader(io.StringIO(f.read().decode("utf-8-sig"), newline="")))
        col = {c: tx[0].index(c) for c in ("text_fr",) + tuple("text_" + l for l in LANGS)}
        by_name = {}
        for r_ in tx[1:]:
            if r_[col["text_fr"]].strip():
                by_name.setdefault(r_[col["text_fr"]].strip(), []).append(r_)
        assert set(by_name) == set(names), "the glossary and the taxonomy do not hold the same French names"
        for name, cells_ in names.items():
            for l in LANGS:
                values = {r_[col["text_" + l]].strip() for r_ in by_name[name]} - {""}
                assert cells_[l] == (values.pop() if len(values) == 1 else None), \
                    f"{name!r} -> {l}: {cells_[l]!r} is not the taxonomy's own cell"
        assert any(v is None for cells_ in names.values() for v in cells_.values()), \
            "no French name is carried by nodes that translate it differently: the ambiguity " \
            "branch has no candidate — retire it and its controls together"
        anach = next(r_ for r_ in tx[1:] if r_[col["text_fr"]].strip() == "Anachronisme")
        assert names["Anachronisme"] == {l: anach[col["text_" + l]].strip() for l in LANGS}, \
            f"the row the fabricated entity cites: {names['Anachronisme']!r}"

        def fab_row(key, guid, field, fr):
            row = dict.fromkeys(header, "")
            row.update(key=key, app_id="52", content_type="News", entity_guid=guid, field=field,
                       field_type="String", value_kind="editorial", fr=fr)
            return row

        real_fr = list(terms["fr"]["legend"].values())
        k_row = fab_row("K|Content", "K", "Content",
                        "<p>" + " ".join(f"<em>{v}</em>" for v in real_fr) + " La carte cite « Anachronisme ».</p>")
        st, notes = site_terms_for([(k_row, ["en", "ru"])], ["en", "ru"], [k_row])
        assert list(st) == ["K|Content"] and notes == [], (list(st), notes)
        assert st["K|Content"]["en"]["subject"] == terms["en"]["subject"]
        assert st["K|Content"]["en"]["legend"] == {
            f: terms["en"]["legend"][k] for k, f in zip(LEGEND_KEYS, real_fr)
            if terms["en"]["legend"][k] != f}, st["K|Content"]["en"]["legend"]
        assert st["K|Content"]["en"]["cards"] == {"Anachronisme": anach[col["text_en"]].strip()}
        assert st["K|Content"]["ru"]["subject"] == terms["ru"]["subject"], "per language, from its own wrapper"
        # One term for the subject across the article: the same entity's title
        # cites no verb and still gets the legend and the subject.
        k_title = fab_row("K|Title", "K", "Title", "<p>Les liens transverses</p>")
        st2, _ = site_terms_for([(k_title, ["en"])], ["en"], [k_row, k_title])
        assert "legend" in st2["K|Title"]["en"] and st2["K|Title"]["en"]["subject"] == terms["en"]["subject"], st2
        # … while an entity that cites 3 of the 8 gets neither — and one that
        # cites exactly the threshold gets them: the edge itself is asserted.
        k_three = fab_row("J|Content", "J", "Content", "<p>Il permet, dénonce et inverse.</p>")
        assert len(legend_cited(k_three["fr"], terms["fr"]["legend"])) == 3, "the control must cite exactly 3"
        st3, notes3 = site_terms_for([(k_three, ["en"])], ["en"], [k_three])
        assert st3 == {} and notes3 == [], f"3 verbs must not open the legend: {st3} {notes3}"
        k_edge = fab_row("E|Content", "E", "Content",
                         "<p>" + " ".join(real_fr[:LEGEND_MIN]) + "</p>")
        assert len(legend_cited(k_edge["fr"], terms["fr"]["legend"])) == LEGEND_MIN
        st_edge, _ = site_terms_for([(k_edge, ["en"])], ["en"], [k_edge])
        assert st_edge.get("E|Content", {}).get("en", {}).get("subject") == terms["en"]["subject"], \
            f"exactly {LEGEND_MIN} verbs open the legend: {st_edge}"
        # A repository without the sources yields no glossary: it raises, and a
        # paid run stops there (the refusal is `main`'s, right after the selection).
        with tempfile.TemporaryDirectory() as td:
            try:
                site_terms_for([(k_row, ["en"])], ["en"], [k_row], root=td)
            except FileNotFoundError as e:
                assert "Cards" in str(e), f"the refusal must name the missing source: {e}"
            else:
                raise AssertionError("a repository without the sources must not yield a glossary")
            for lang in ("aa", "bb"):
                os.makedirs(os.path.join(td, "Cards", "Fallacies", "Mindmaps", lang), exist_ok=True)
                with open(os.path.join(td, MINDMAP_WRAPPER.format(lang=lang)), "w",
                          encoding="utf-8", newline="") as f:
                    f.write(fab_html)
            assert mindmap_terms("aa", td) == {
                "legend": {k: f"aa{i + 1}" for i, k in enumerate(LEGEND_KEYS)}, "subject": "Label aa"}
            assert mindmap_terms("bb", td)["subject"] is None, "bb has no label: said, not borrowed"
            try:
                mindmap_terms("cc", td)
            except FileNotFoundError as e:
                assert "Fallacies_cc.html" in str(e), f"the missing wrapper must be named: {e}"
            else:
                raise AssertionError("a language without a wrapper must not get terms")
            # A wrapper whose `verbs` block is short, absent, or holds an empty
            # verb: refused at load (po-2023's reserve, c.7784536636, #2618),
            # naming the language and every missing key — never half-read.

            def write_wrap(lang, verbs_src):
                os.makedirs(os.path.join(td, "Cards", "Fallacies", "Mindmaps", lang), exist_ok=True)
                with open(os.path.join(td, MINDMAP_WRAPPER.format(lang=lang)), "w",
                          encoding="utf-8", newline="") as f:
                    f.write("var MM_UI = {\n " + lang + ": { searchPlaceholder: 'q', legendSummary: 'L'"
                            + ("" if verbs_src is None else ", verbs: {" + verbs_src + " }")
                            + " },\n};\n")

            write_wrap("dd", ", ".join(f"'{k}': 'dd{i + 1}'" for i, k in enumerate(LEGEND_KEYS)
                                       if k != "Mirrors"))
            try:
                mindmap_terms("dd", td)
            except AssertionError as e:
                assert "dd: legend incomplete" in str(e) and "7 of 8" in str(e) \
                    and "Mirrors" in str(e), f"a short wrapper must be refused at load, naming it: {e}"
            else:
                raise AssertionError("a wrapper with 7 verbs must not yield a legend")
            write_wrap("ee", None)
            try:
                mindmap_terms("ee", td)
            except AssertionError as e:
                assert "ee: legend incomplete" in str(e) and "0 of 8" in str(e) \
                    and "PredatesOn" in str(e) and "IsRelatedTo" in str(e), \
                    f"a wrapper with no verbs block must name the eight keys: {e}"
            else:
                raise AssertionError("a wrapper with no verbs block must not yield a legend")
            empty_verb = {k: ("" if k == "Allows" else f"ff{i + 1}") for i, k in enumerate(LEGEND_KEYS)}
            write_wrap("ff", ", ".join(f"'{k}': '{v}'" for k, v in empty_verb.items()))
            try:
                mindmap_terms("ff", td)
            except AssertionError as e:
                assert "ff: legend incomplete" in str(e) and "7 of 8" in str(e) and "Allows" in str(e), \
                    f"an empty verb must count as missing: {e}"
            else:
                raise AssertionError("a wrapper with an empty verb must be refused at load")
        # The request: built, on the wire, and through `main`.
        payload = {"K|Title": {"en": "Bonjour"}}
        plain = build_body("gpt-5.6-sol", payload, 8192)
        assert plain["messages"][0]["content"] == PROMPT, "nothing cited: the prompt must not change"
        body = build_body("gpt-5.6-sol", payload, 8192, {"K|Title": g})
        assert body["messages"][0]["content"] == PROMPT + "\n\n" + SITE_TERMS_RULE + "\n\n" + text, \
            "the site terms must be in the prompt, rule first"
        assert {k: v for k, v in body.items() if k != "messages"} == \
            {k: v for k, v in plain.items() if k != "messages"}, "the terms change the prompt, nothing else"
        assert body["messages"][1] == plain["messages"][1], "what the model answers for must not change"
        try:
            build_body("gpt-5.6-sol", payload, 8192, {"K|Title": {}})
        except AssertionError as e:
            assert "renders to nothing" in str(e), f"refused for another reason: {e}"
        else:
            raise AssertionError("an empty glossary must be refused, not sent as a rule without terms")
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["body"] = json.loads(req.data.decode("utf-8"))
            raise StopIteration("no network in a self-test")

        urllib.request.urlopen = fake_urlopen
        try:
            call_api("https://example.invalid/v1", "not-a-key", "gpt-5.6-sol", payload, 8192, {"K|Title": g})
        except StopIteration:
            pass
        else:
            raise AssertionError("call_api returned without a transport")
        finally:
            urllib.request.urlopen = real_urlopen
        assert SITE_TERMS_RULE in captured["body"]["messages"][0]["content"] and text in \
            captured["body"]["messages"][0]["content"], "the site terms must reach the wire"

        class _Reply:
            """What `urlopen` returns: a context manager whose body is JSON."""

            def __init__(self, data):
                self.data = data

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return json.dumps(self.data).encode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            tiny = os.path.join(td, "pivot.csv")
            with open(tiny, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
                w.writeheader()
                w.writerows([k_row, k_three])
            fake_key = os.path.join(td, "key.txt")
            with open(fake_key, "w", encoding="utf-8", newline="") as f:
                f.write("not-a-key\n")
            sent = {}

            def echo_urlopen(req, timeout=None):
                body = json.loads(req.data.decode("utf-8"))
                sent[body["messages"][1]["content"]] = body["messages"][0]["content"]
                echo = json.loads(body["messages"][1]["content"])
                return _Reply({"choices": [{"message": {"content": json.dumps(echo, ensure_ascii=False)}}],
                               "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

            argv = sys.argv
            urllib.request.urlopen = echo_urlopen
            try:
                sys.argv = ["x", "--in", tiny, "--out", os.path.join(td, "out.csv"), "--langs", "en,ru",
                            "--key-path", fake_key, "--model", "gpt-5.6-sol"]
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    assert main() == 0
            finally:
                urllib.request.urlopen, sys.argv = real_urlopen, argv
            assert len(sent) == 1 and "K|Content" in next(iter(sent)), \
                f"one call for the 2 rows was expected: {list(sent)}"
            system = next(iter(sent.values()))
            assert system == PROMPT + "\n\n" + SITE_TERMS_RULE + "\n\n" + render_site_terms(st), \
                "the paid call must carry the entity's site terms, and only those"
            for want in (terms["en"]["subject"], terms["ru"]["subject"], *terms["en"]["legend"].values(),
                         *terms["ru"]["legend"].values(),
                         f"Anachronisme = {anach[col['text_en']].strip()}"):
                assert want in system, f"the paid call's site terms lack {want!r}"
            assert 'Row "J|Content"' not in system, "an entity that cites nothing must get no terms"
            printed = out.getvalue()
            assert "site terms: 1 of 2" in printed, f"the run must state its perimeter:\n{printed}"
            assert load(os.path.join(td, "out.csv"))[0]["ru"] == k_row["fr"], "the answer was not written"
            # … and a run that cannot draw them refuses before the key and any
            # call. The stub stands for a repository without the sources; the
            # transport records, so a refused run that reached it is caught.
            real_stf = globals()["site_terms_for"]
            reached = []

            def no_sources(*a_, **k_):
                raise FileNotFoundError("no Cards in this repository")

            def no_network(req, timeout=None):
                reached.append(req.full_url)
                raise AssertionError("a run refused for want of site terms must not reach a transport")

            argv = sys.argv
            globals()["site_terms_for"], urllib.request.urlopen = no_sources, no_network
            try:
                sys.argv = ["x", "--in", tiny, "--key-path", fake_key, "--model", "gpt-5.6-sol",
                            "--langs", "en"]
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        main()
                except SystemExit as e:
                    assert "refusing to translate without them" in str(e) and "no Cards" in str(e), \
                        f"refused for another reason: {e}"
                else:
                    raise AssertionError("a paid run that cannot draw the site terms must refuse")
                sys.argv = ["x", "--in", tiny, "--dry-run", "--langs", "en"]
                said = io.StringIO()  # the note goes to stderr: both streams are read
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                    assert main() == 0
                assert "SITE-TERMS not drawn: no Cards" in said.getvalue(), \
                    f"a dry run must say what it could not draw:\n{said.getvalue()}"
            finally:
                globals()["site_terms_for"], urllib.request.urlopen, sys.argv = \
                    real_stf, real_urlopen, argv
            assert reached == [], f"a refused run reached the transport: {reached}"
            # The load guard on the REAL path (po-2023's reserve, c.7784536636,
            # #2618): a repository tree whose real wrapper files carry a short
            # legend. `main` reads the actual French wrapper, draws the terms,
            # reads the English wrapper — and the guard stops the run before
            # the key is read and before any transport: no stub of
            # `site_terms_for`, the real reader, the real file.
            bad_repo = os.path.join(td, "repo_short_en")
            for l in ("fr", "en"):
                os.makedirs(os.path.join(bad_repo, "Cards", "Fallacies", "Mindmaps", l), exist_ok=True)
            with open(os.path.join(REPO_ROOT, TAXONOMY), "rb") as src, \
                    open(os.path.join(bad_repo, TAXONOMY), "wb") as dst:
                dst.write(src.read())  # the real taxonomy: a glossary row may cite a card
            with open(os.path.join(REPO_ROOT, MINDMAP_WRAPPER.format(lang="fr")), "rb") as src, \
                    open(os.path.join(bad_repo, MINDMAP_WRAPPER.format(lang="fr")), "wb") as dst:
                dst.write(src.read())  # the real French legend: the detection runs as in a real pass
            short_en = ("var MM_UI = {\n en: { searchPlaceholder: 'q', legendSummary: 'en label',\n"
                        "  verbs: {" + ", ".join(f"'{k}': 'v{i + 1}'" for i, k in enumerate(LEGEND_KEYS)
                                                 if k != "Mirrors") + " } },\n};\n")
            with open(os.path.join(bad_repo, MINDMAP_WRAPPER.format(lang="en")), "w",
                      encoding="utf-8", newline="") as f:
                f.write(short_en)
            real_root = globals()["REPO_ROOT"]
            hits = []

            def record_urlopen(req, timeout=None):
                hits.append(req.full_url)
                raise AssertionError("a run whose legend is short must not reach a transport")

            argv = sys.argv
            globals()["REPO_ROOT"], urllib.request.urlopen = bad_repo, record_urlopen
            try:
                sys.argv = ["x", "--in", tiny, "--key-path", fake_key, "--model", "gpt-5.6-sol",
                            "--langs", "en"]
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        main()
                except SystemExit as e:
                    assert "refusing to translate without them" in str(e) \
                        and "en: legend incomplete" in str(e) and "Mirrors" in str(e), \
                        f"refused for another reason: {e}"
                else:
                    raise AssertionError("a paid run on a short legend must refuse")
                sys.argv = ["x", "--in", tiny, "--dry-run", "--langs", "en"]
                said = io.StringIO()
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                    assert main() == 0
                assert "SITE-TERMS not drawn:" in said.getvalue() and "Mirrors" in said.getvalue(), \
                    f"a dry run must say what it could not draw:\n{said.getvalue()}"
            finally:
                globals()["REPO_ROOT"], urllib.request.urlopen, sys.argv = real_root, real_urlopen, argv
            assert hits == [], f"a run refused for a short legend reached the transport: {hits}"
        # On the real pivot, translatable rows as a whole (`select` with
        # overwrite): the controls above must have had real candidates.
        drawn, notes = site_terms_for(select(rows, set(), set(), langs, True), langs, rows)
        assert drawn, ("no row of this pivot cites a card name or the legend: the real-corpus "
                       "controls had no candidate")
        legend_rows = sorted({k for k, per in drawn.items() if "legend" in next(iter(per.values()))})
        print(f"site terms OK: drawn from the repository for {len(SITE_LANGS)} languages "
              f"(8 verbs and a panel label each), {len(by_name)} taxonomy names "
              f"({sum(1 for c in names.values() for v in c.values() if v is None)} ambiguous cells); "
              f"trigger at {LEGEND_MIN} of {len(LEGEND_KEYS)} legend verbs per entity; in the prompt "
              f"built, on the wire and through main, and a run that cannot draw them refuses; "
              f"{len(drawn)} of {len(select(rows, set(), set(), langs, True))} translatable row(s) of "
              f"the pivot cite something the repository names, {len(legend_rows)} the legend"
              + (f"; notes: {notes}" if notes else ""))
        print(f"self-test OK: round-trip content-identical (LF tree and CRLF checkout, "
              f"in-cell CRLF preserved), {len(rows)} rows, {len(todo)} to translate, "
              f"{stats.get('demo', 0)} demo rows excluded; URL rule on {len(controls)} controls: "
              f"accepts the own prefix, rejects a foreign one, holds the site's host and the "
              f"end of the address, and pins the three bounds (no protocol, no www, language "
              f"case); DEMO anchored on 14 inverse controls, 3 of them HTML "
              f"attribute names, the real newsletter form kept; Text admitted and "
              f"the demo legal page excluded on the real select; the 4 accounting "
              f"classes partition 6 fabricated answers; output-limit key per priced model "
              f"({len(PRICES)} models, {len(MAX_TOKENS_KEY)} on max_completion_tokens); a priced "
              f"model admitted and an unpriced one refused on the real main; the counter-review "
              f"tool takes the key from this module on its real main and carries the site terms")
        # `--self-test` is TERMINAL. It used to fall through to the selection and,
        # without `--dry-run`, to a real paid pass: measured 23/10 on ai-01, one
        # run of that shape spent $0.17 on 413 cells and wrote nothing. A control
        # that only asserts is not a control on the control flow — this return is,
        # and it is measured by running the tool with a key path that does not
        # exist: the exit stays 0 only if no key is ever read.
        print("self-test only — the run stops here, before any key read or API call")
        return 0

    if a.limit:
        todo = todo[: a.limit]
    cells = sum(len(m) for _, m in todo)
    print(f"selection: {len(todo)} rows, {cells} cells, demo-excluded={stats.get('demo', 0)} rows, "
          f"apps={sorted(apps) or 'ALL'} types={sorted(types) or 'ALL'} langs={langs}")
    # Site terms are drawn before any call — and before the key is read, so
    # that a run which cannot draw them never starts a paid pass: translating
    # without them is the defect this repairs (16/12, 17 cells of article 8).
    site_terms, notes = {}, []
    if todo:
        try:
            site_terms, notes = site_terms_for(todo, langs, rows)
        except (OSError, AssertionError) as e:
            if not a.dry_run:
                raise SystemExit(f"cannot draw the site terms from the repository ({e}): "
                                 f"refusing to translate without them") from None
            notes = [f"not drawn: {e}"]
    for note in notes:
        print("  SITE-TERMS", note, file=sys.stderr)
    if site_terms:
        print(f"site terms: {len(site_terms)} of {len(todo)} selected row(s) cite something the "
              f"repository names ({MINDMAP_WRAPPER.format(lang='<lang>').replace(os.sep, '/')}, "
              f"{TAXONOMY.replace(os.sep, '/')})")
        for k, per_lang in site_terms.items():
            print(f"  {k[:8]}|{k.split('|')[-1]}: " + "; ".join(
                f"{lang}=" + "+".join(p for p in ("subject", "legend", "cards") if p in g)
                for lang, g in per_lang.items()))
    if a.dry_run or not todo:
        for r, missing in todo[:10]:
            # `.get`: a registry without app_id/content_type (the page descriptions of
            # #2586, P24-124) is a legal `--in` for `select()`; this listing was the
            # only place that named those two columns directly.
            print(f"  {r.get('app_id') or '-'}/{r.get('content_type') or '-'}/{r['field']}: "
                  f"{r['fr'][:50]!r} -> {missing}")
        return 0

    if a.model not in PRICES:
        raise SystemExit(f"unknown model {a.model!r}: no published price, refusing to run "
                         f"(priced models: {', '.join(sorted(PRICES))})")
    key = open(a.key_path, encoding="utf-8").read()
    assert key and "\n" not in key.strip(), "key file must be a single line"
    key = key.strip()
    pin, pout = PRICES[a.model]
    tin = tout = 0
    requested = 0
    tally = {c: [] for c in CLASSES}
    for i in range(0, len(todo), a.batch):
        batch = todo[i : i + a.batch]
        requested += sum(len(m) for _, m in batch)
        payload = {key_of(r): {l: r["fr"] for l in missing} for r, missing in batch}
        data = call_api(a.base, key, a.model, payload, a.max_tokens,
                        {key_of(r): site_terms[key_of(r)] for r, _ in batch if key_of(r) in site_terms})
        usage = data.get("usage") or {}
        tin += usage.get("prompt_tokens", 0)
        tout += usage.get("completion_tokens", 0)
        content = data["choices"][0]["message"]["content"]
        try:
            out = json.loads(content)
        except json.JSONDecodeError:
            print("  !! non-JSON answer on batch", i, content[:200], file=sys.stderr)
            # A batch with no usable answer loses no cell: every one of them is
            # counted absent (reserve 2 — the old `continue` dropped the batch).
            for r, missing in batch:
                for l in missing:
                    tally["absent"].append((r["key"], r["field"], l, "batch answer was not JSON"))
        else:
            got = apply_answers(batch, out)
            for c in CLASSES:
                tally[c].extend(got[c])
        counted = sum(len(tally[c]) for c in CLASSES)
        assert counted == requested, (
            f"accounting broken at batch {i // a.batch + 1}: "
            f"{ {c: len(tally[c]) for c in CLASSES} } sum to {counted}, {requested} requested")
        print(f"  batch {i // a.batch + 1}: {len(batch)} rows, "
              f"written={len(tally['written'])} skipped={len(tally['skipped'])} "
              f"rejected={len(tally['rejected'])} absent={len(tally['absent'])}, "
              f"in={tin} out={tout}")

    # Declined and absent cells are semantics the operator must be able to audit,
    # not a silent remainder: a decline is a judgement by the model, and a false
    # negative there costs a cell that never gets translated (reserve 3).
    for cls in ("rejected", "skipped", "absent"):
        for key, field, lang, why in tally[cls]:
            print(f"  {cls.upper()}", key[:8], field, lang, "::", why, file=sys.stderr)
    counted = sum(len(tally[c]) for c in CLASSES)
    assert counted == requested, (
        f"accounting broken: { {c: len(tally[c]) for c in CLASSES} } sum to "
        f"{counted}, {requested} requested")
    spend = tin / 1e6 * pin + tout / 1e6 * pout
    print(f"TOTAL cells requested={requested} written={len(tally['written'])} "
          f"skipped={len(tally['skipped'])} rejected={len(tally['rejected'])} "
          f"absent={len(tally['absent'])} tokens in={tin} out={tout} "
          f"spend=${spend:.4f} ({a.model})")
    if a.out:
        save(a.out, rows, header)
        print("written", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())