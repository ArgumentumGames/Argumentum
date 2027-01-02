#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la liste blanche EAV app 48 / app 50 (#458 pool item 7) - stdlib, hors ligne.

    python tools/test_458-eav-export-guards.py

POURQUOI CE FICHIER EXISTE. `tools/458-eav-content-export.py` lit la base DNN, ce que
seule la lane qui la sert peut faire : son `selftest` exige la base. Les gardes ajoutées
pour l'app 50 (MobiusForms5) doivent pourtant pouvoir se rejouer partout, parce que la
même app stocke les soumissions des visiteurs (`RawData`, données personnelles) et que le
dépôt est public. Ce test charge le module SANS se connecter et éprouve chaque garde sur
des rangées synthétiques, avec son contrôle inverse.

CE QUI EST ÉPINGLÉ :
  1. `RawData` refusé à la configuration (aussi en casse différente : la collation de la
     base est insensible à la casse), dans le SQL, et sur chaque rangée lue.
  2. La liste des champs exportés de l'app 50 est RE-DÉRIVÉE des vues committées du
     formulaire de contact - jamais recopiée : une vue qui change rougit ce test.
  3. Le filtre de champs garde `Html` seul pour l'app 48, les champs lus par le
     formulaire pour l'app 50, et ne touche pas aux autres types.
  4. Les témoins : une entrée qui ne rapporte rien fait échouer l'export au lieu de
     produire un vert silencieux (le défaut de l'ancienne entrée `(52, "Content")`).
     Trois depuis la suite de #2847 (c.8290446788) : le témoin suit la source, jamais
     l'inverse — un corps HTML se reconnaît à son balisage et à l'hôte du formulaire
     qu'il intègre, un bouton et un titre à leur libellé ; le registre committé passe
     chaque témoin ; les deux états mesurés du fragment newsletter passent, un autre
     fragment sans le formulaire est refusé.
  5. L'app 48 est bornée à l'entité mesurée E10181 : un autre fragment HTML de la même
     app, ou une rangée sans EntityId, ne sort jamais (fermé, pas ouvert).
  6. Le registre committé passe toujours la garde (le jeton `RawData` ajouté ne casse pas
     l'export courant).
  7. Chaque actualité (`app 52`, type `News`) a Title, Teaser et Content non vides dans
     les 8 langues (#2182). Le contrôle inverse vide une cellule dans une COPIE du
     registre et exige l'échec sur cette cellule précise.
  8. Le français d'une fiche enregistrée depuis l'écran d'édition du site est lu sur la
     rangée fr-FR quand la rangée sans langue ne le porte plus (W2-123, #2457) : une
     fiche déplacée, une fiche non déplacée, une fiche sans français, deux français
     différents refusés en nommant la cellule, le pivot exécuté tel quel sur des
     rangées synthétiques, et l'outil aveugle à la rangée fr-FR, qui lit un français
     vide — le défaut mesuré sur la base servie.
"""
import importlib.util
import pathlib
import re
import sqlite3
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
TOOL = HERE / "458-eav-content-export.py"
LIVE = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "MobiusForms5" / "live"
REGISTRY = REPO / "docs" / "dnn-localization" / "eav-content.csv"

_spec = importlib.util.spec_from_file_location("eav_export", TOOL)
eav = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eav)

APP48 = (48, "HtmlFragment")
APP50 = (50, "App-Resources")


def row(app, ctype, field, fr="x", guid="00000000-0000-0000-0000-000000000001", eid=None):
    # The SQL returns EntityId as a string (the reader casts every value).
    if eid is None:
        eid = "10181" if (app, ctype) == APP48 else "1"
    return {
        "app_id": str(app),
        "content_type": ctype,
        "entity_id": eid,
        "entity_guid": guid,
        "field": field,
        "fr": fr,
        "key": f"{guid}|{field}",
    }


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"@\*.*?\*@", "", text, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", text)


def derive_contact_form_fields(strip=True):
    """Every Resources.<Field> read by the contact form's view chain."""
    seen, todo, fields = set(), ["_Contact Form.cshtml"], set()
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        text = (LIVE / rel).read_text(encoding="utf-8")
        if strip:
            text = strip_comments(text)
        for m in re.finditer(r'(?:Html\.Partial|CreateInstance)\("([^"]+)"', text):
            todo.append(m.group(1))
        for m in re.finditer(r"\bResources\.(\w+)", text):
            if m.group(1) != "Get":
                fields.add(m.group(1))
        for m in re.finditer(
            r'\bFieldBuilder\.(?:Text|Multiline|EMail|DropDown)\("(\w+)"', text
        ):
            fields.add("Label" + m.group(1))
    return seen, fields


class RawDataIsNeverExported(unittest.TestCase):
    def test_config_refuses_rawdata_in_any_case(self):
        eav.assert_whitelist_safe()  # the committed configuration passes
        for name in ("RawData", "rawdata", "RAWDATA"):
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_whitelist_safe(
                    whitelist=[*eav.WHITELIST, (50, name, "label")]
                )
            self.assertIn("type interdit", str(ctx.exception))

    def test_config_refuses_field_allow_outside_whitelist(self):
        with self.assertRaises(SystemExit) as ctx:
            eav.assert_whitelist_safe(
                field_allow={**eav.FIELD_ALLOW, (50, "RawData"): {"Html"}}
            )
        self.assertIn("FIELD_ALLOW hors liste blanche", str(ctx.exception))

    def test_sql_excludes_rawdata_after_the_whole_or_group(self):
        clause = eav.where_clause()
        self.assertTrue(clause.startswith("((ct.AppId = "), clause[:40])
        self.assertTrue(clause.endswith(") AND ct.Name NOT IN ('RawData')"), clause[-60:])
        self.assertIn("(ct.AppId = 50 AND ct.Name IN ('App-Resources'))", clause)
        self.assertIn("(ct.AppId = 48 AND ct.Name IN ('HtmlFragment'))", clause)

    def test_rawdata_row_is_refused_with_its_own_reason(self):
        eav.assert_export_safe([row(50, "App-Resources", "ButtonSend")])
        for name in ("RawData", "rawdata"):
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_export_safe([row(50, name, "Message")])
            # Inverse control: the refusal comes from the forbidden-type rule,
            # not from the generic whitelist rule that would also reject it.
            self.assertIn("type interdit", str(ctx.exception))
            self.assertNotIn("hors liste blanche", str(ctx.exception))

    def test_rawdata_token_in_a_whitelisted_value_is_refused(self):
        with self.assertRaises(SystemExit) as ctx:
            eav.assert_export_safe([row(50, "App-Resources", "ButtonSend", fr="see RawData")])
        self.assertIn("jeton interdit", str(ctx.exception))


class FieldAllowIsDerivedFromTheConsumer(unittest.TestCase):
    def test_contact_form_fields_equal_the_view_chain(self):
        seen, derived = derive_contact_form_fields()
        # Anti-vacuity: the walk reached the partial that renders the messages
        # and the button, and found the measured served button.
        self.assertIn("shared/_Submit with Messages.cshtml", seen)
        self.assertIn("shared/FieldBuilders.cs", seen)
        self.assertGreaterEqual(len(derived), 20)
        self.assertIn("ButtonSend", derived)
        self.assertIn("LabelSubject", derived)
        self.assertEqual(derived, eav.FIELD_ALLOW[APP50])

    def test_comment_stripping_is_load_bearing(self):
        # Inverse control: FieldBuilders.cs carries an example call in a block
        # comment (`FieldBuilder.EMail("Email", true)`). Without stripping, the
        # walk reads a field no view uses - the instrument can see a 1.
        _seen, raw = derive_contact_form_fields(strip=False)
        _seen, clean = derive_contact_form_fields()
        self.assertIn("LabelEmail", raw)
        self.assertNotIn("LabelEmail", clean)

    def test_mail_templates_stay_out(self):
        for field in eav.FIELD_ALLOW[APP50]:
            self.assertFalse(field.startswith(("Mail", "Owner", "Customer")), field)

    def test_filter_keeps_only_allowed_fields(self):
        rows = [
            row(48, "HtmlFragment", "Html", guid="a"),
            row(48, "HtmlFragment", "Title", guid="a"),
            row(50, "App-Resources", "LabelSubject", guid="b"),
            row(50, "App-Resources", "MailOwnerSubject", guid="b"),
            row(50, "App-Resources", "OwnerMail", guid="b"),
            row(33, "Content", "Title", guid="c"),
        ]
        kept = [(r["app_id"], r["field"]) for r in eav.apply_field_allow(rows)]
        self.assertEqual(kept, [("48", "Html"), ("50", "LabelSubject"), ("33", "Title")])

    def test_app48_exports_html_only(self):
        self.assertEqual(eav.FIELD_ALLOW[APP48], {"Html"})
        self.assertEqual(eav.KIND_BY_TYPE[APP48], "editorial")
        self.assertEqual(eav.KIND_BY_TYPE[APP50], "label")


def tool_with(needle, replacement):
    """Une COPIE de l'outil, un texte changé : l'aiguille doit exister, sinon la
    mutation serait muette et le cas épinglerait autre chose que cette ligne."""
    src = TOOL.read_text(encoding="utf-8")
    assert needle in src, f"aiguille de mutation introuvable: {needle!r}"
    ns = {"__file__": str(TOOL)}
    exec(compile(src.replace(needle, replacement), str(TOOL), "exec"), ns)  # noqa: S102
    return ns


# La forme mesurée des trois valeurs (base servie et pages servies, 2027-01-02) : le
# fragment newsletter ouvre sur une balise et nomme l'hôte du formulaire ; le bouton et
# le titre portent leur libellé. L'URL du formulaire est raccourcie : son hôte est ce
# que le témoin lit.
IFRAME = ('<p><iframe src="https://exemple.sibforms.com/serve/UIE" width="540" '
          'height="800"></iframe></p>')
TITRE_ACTUS = "Dernières nouvelles"


def witness_rows():
    return [
        row(48, "HtmlFragment", "Html", fr=IFRAME, guid="a"),
        row(50, "App-Resources", "ButtonSend", fr="Envoyer", guid="b"),
        row(52, "ViewConfiguration", "Title", fr=TITRE_ACTUS, guid="c"),
    ]


class WitnessesFailLoud(unittest.TestCase):
    def rows(self):
        return witness_rows()

    def test_every_witness_present_passes(self):
        eav.assert_witnesses(self.rows())

    def test_every_witness_names_an_exported_cell(self):
        # Un témoin sur une cellule que l'outil n'exporte pas est toujours absent.
        for app, ctype, field, *_reste in eav.WITNESSES:
            with self.subTest(temoin=(app, ctype, field)):
                self.assertIn((app, ctype), eav.KIND_BY_TYPE)
                self.assertIn(field, eav.FIELD_ALLOW.get((app, ctype), {field}))

    def test_missing_carrier_fails(self):
        for drop in range(len(self.rows())):
            rows = [r for i, r in enumerate(self.rows()) if i != drop]
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_witnesses(rows)
            self.assertIn("témoin absent", str(ctx.exception))

    def test_wrong_label_fails_by_name(self):
        for i, cellule in ((1, "(50, App-Resources).ButtonSend commençant par 'Envoyer'"),
                           (2, "(52, ViewConfiguration).Title commençant par 'Dernières nouvelles'")):
            rows = self.rows()
            rows[i]["fr"] = "autre libellé"
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_witnesses(rows)
            self.assertEqual(str(ctx.exception), "témoin absent: " + cellule)

    def test_null_value_is_a_missing_witness_not_a_crash(self):
        # A NULL cell can reach the guard as None: it must read as "absent"
        # (SystemExit with the reason), never as an AttributeError.
        for i in range(len(self.rows())):
            rows = self.rows()
            rows[i]["fr"] = None
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_witnesses(rows)
            self.assertIn("témoin absent", str(ctx.exception))
        # ...and a None row before the real carriers does not hide them.
        eav.assert_witnesses([row(50, "App-Resources", "ButtonSend", fr=None, guid="c"),
                              row(48, "HtmlFragment", "Html", fr=None, guid="d"),
                              *self.rows()])


class WitnessFollowsTheSource(unittest.TestCase):
    """Le témoin suit la source, jamais l'inverse (ai-01, #2847 c.8290446788) : le libellé
    d'une cellule appartient à l'owner.

    Épinglé sur `<!-- Begin Sendinblue Form -->`, le témoin de l'app 48 a refusé tout
    `selftest` de la base servie à partir du 30/11 (P24-65, #2428) : le bloc Sendinblue
    était devenu une iframe Brevo (W2-123, #2457). Mesuré sur le registre d'avant et
    d'après : 13 314 caractères, puis 447 ; l'hôte `sibforms.com` est dans les deux.
    """

    ANCIEN_BLOC = ('<!-- Begin Sendinblue Form --><script>'
                   ' src="https://sibforms.com/c/start.js"></script>')
    LIGNE_TEMOIN = '    (48, "HtmlFragment", "Html", "<", "sibforms.com"),\n'
    LIGNE_TITRE = '    (52, "ViewConfiguration", "Title", "Dernières nouvelles"),\n'
    LIGNE_MARQUEUR = "and (marker is None or marker in fr)"

    def sans(self, valeur):
        """Les trois porteurs, le fragment newsletter portant `valeur`."""
        return [row(48, "HtmlFragment", "Html", fr=valeur, guid="a"), *witness_rows()[1:]]

    # -- la cellule passe dans chacun de ses états mesurés ---------------------------
    def test_both_measured_states_of_the_newsletter_cell_pass(self):
        for valeur in (self.ANCIEN_BLOC, IFRAME):
            with self.subTest(valeur=valeur[:34]):
                eav.assert_witnesses(self.sans(valeur))

    def test_a_layout_change_around_the_form_keeps_the_witness(self):
        # Le changement du 30/11, rejoué : la mise en page du fragment bouge, le
        # formulaire reste — le témoin ne suit pas la mise en page.
        for valeur in ('<div class="encadre">' + IFRAME + "</div>",
                       "<section>" + IFRAME + "</section>",
                       IFRAME.replace("<p>", '<p style="text-align:center">', 1)):
            with self.subTest(valeur=valeur[:44]):
                eav.assert_witnesses(self.sans(valeur))

    def test_another_markup_fragment_is_refused_by_name(self):
        # Une iframe qui n'est pas le formulaire, un fragment sans formulaire : la
        # balise ouvrante seule ne dit pas quelle cellule on lit.
        for valeur in ("<div>autre fragment</div>", "<p>Texte sans formulaire</p>",
                       '<iframe src="https://exemple.org/"></iframe>'):
            with self.subTest(valeur=valeur):
                with self.assertRaises(SystemExit) as ctx:
                    eav.assert_witnesses(self.sans(valeur))
                self.assertEqual(
                    str(ctx.exception),
                    "témoin absent: (48, HtmlFragment).Html commençant par '<' "
                    "et portant 'sibforms.com'")

    # -- le défaut, rejoué : le témoin d'avant refuse la forme servie ------------------
    def test_the_witness_of_before_refuses_the_served_shape(self):
        ancien = tool_with(self.LIGNE_TEMOIN,
                           '    (48, "HtmlFragment", "Html", "<!-- Begin Sendinblue Form -->"),\n')
        for valeur in (IFRAME, IFRAME.replace("800", "305")):  # P24-73, puis P24-65
            with self.assertRaises(SystemExit) as ctx:
                ancien["assert_witnesses"](self.sans(valeur))
            self.assertIn("commençant par '<!-- Begin Sendinblue Form -->'", str(ctx.exception))
        # ...et passait l'ancien bloc : c'est la source qui a bougé, pas la lecture.
        ancien["assert_witnesses"](self.sans(self.ANCIEN_BLOC))

    def test_a_copy_that_reads_one_condition_only_accepts_what_the_other_refuses(self):
        # Le marqueur tient l'identité de la cellule : sans lui, un fragment de démo
        # de la même app passe pour le formulaire.
        sans_marqueur = tool_with(self.LIGNE_MARQUEUR, "and (marker is None or True)")
        sans_marqueur["assert_witnesses"](self.sans("<div>autre fragment</div>"))
        with self.assertRaises(SystemExit):
            eav.assert_witnesses(self.sans("<div>autre fragment</div>"))
        # Le préfixe tient la nature de la cellule : sans lui, du texte qui cite
        # l'hôte en passant passe pour un fragment.
        sans_prefixe = tool_with(
            "return fr.startswith(prefix) and (marker is None or marker in fr)",
            "return (marker is None or marker in fr)")
        sans_prefixe["assert_witnesses"](self.sans("lisez sibforms.com"))
        with self.assertRaises(SystemExit):
            eav.assert_witnesses(self.sans("lisez sibforms.com"))

    # -- le témoin de titre ------------------------------------------------------------
    def test_the_title_witness_is_the_news_page_h1_of_the_committed_registry(self):
        porteur = next(r for r in eav.read_csv(REGISTRY)
                       if r["key"] == "438836CC-C11A-4B56-B81C-9919E8BD44F1|Title")
        self.assertEqual((porteur["app_id"], porteur["content_type"]),
                         ("52", "ViewConfiguration"))
        self.assertEqual(porteur["fr"], TITRE_ACTUS)
        temoins = {(w[0], w[1], w[2]): w[3:] for w in eav.WITNESSES}
        self.assertEqual(temoins[(52, "ViewConfiguration", "Title")], (porteur["fr"],))

    def test_a_copy_without_the_title_witness_stays_silent_without_the_h1(self):
        # Un titre disparu de la base doit arrêter l'export : sans ce témoin, la
        # copie exporte sans rien dire.
        sans_titre = tool_with(self.LIGNE_TITRE, "")
        sans_titre["assert_witnesses"](witness_rows()[:2])
        with self.assertRaises(SystemExit) as ctx:
            eav.assert_witnesses(witness_rows()[:2])
        self.assertIn("(52, ViewConfiguration).Title commençant par 'Dernières nouvelles'",
                      str(ctx.exception))

    def test_the_committed_registry_passes_every_witness(self):
        # Le registre committé porte les trois valeurs : le contrôle qui, sans la
        # correction, est rouge — le témoin d'avant refusait le registre lui-même.
        eav.assert_witnesses(eav.read_csv(REGISTRY))


class HtmlFragmentIsBoundToTheMeasuredEntity(unittest.TestCase):
    def test_entity_allow_pins_the_measured_carrier(self):
        self.assertEqual(eav.ENTITY_ALLOW, {APP48: {10181}})
        with self.assertRaises(SystemExit) as ctx:
            eav.assert_whitelist_safe(entity_allow={(50, "RawData"): {1}})
        self.assertIn("ENTITY_ALLOW hors liste blanche", str(ctx.exception))

    def test_read_filter_keeps_only_e10181_for_app48(self):
        rows = [
            row(48, "HtmlFragment", "Html", guid="a", eid="10181"),
            row(48, "HtmlFragment", "Html", guid="b", eid="10182"),
            row(48, "HtmlFragment", "Html", guid="c", eid=""),
            row(48, "HtmlFragment", "Html", guid="d", eid="10181x"),
            row(50, "App-Resources", "ButtonSend", guid="e", eid="9169"),
            row(33, "Content", "Title", guid="f", eid="7"),
        ]
        kept = [r["entity_guid"] for r in eav.apply_entity_allow(rows)]
        # Inverse control: the unlisted, empty and non-numeric ids are dropped,
        # and the types without an entity bound are untouched.
        self.assertEqual(kept, ["a", "e", "f"])

    def test_post_read_applies_both_bounds(self):
        # finish_rows is what fetch_rows returns: both bounds, kind and key.
        raw = [
            {"app_id": "48", "content_type": "HtmlFragment", "entity_id": "10181",
             "entity_guid": "a", "field": "Html", "fr": "<p>"},
            {"app_id": "48", "content_type": "HtmlFragment", "entity_id": "10181",
             "entity_guid": "a", "field": "Title", "fr": "t"},
            {"app_id": "48", "content_type": "HtmlFragment", "entity_id": "999",
             "entity_guid": "b", "field": "Html", "fr": "<p>"},
            {"app_id": "50", "content_type": "App-Resources", "entity_id": "9169",
             "entity_guid": "c", "field": "OwnerMail", "fr": "m"},
        ]
        out = eav.finish_rows(raw)
        self.assertEqual([r["key"] for r in out], ["a|Html"])
        self.assertEqual(out[0]["value_kind"], "editorial")

    def test_export_guard_refuses_an_unlisted_or_absent_entity(self):
        eav.assert_export_safe([row(48, "HtmlFragment", "Html")])
        for eid in ("10182", "", None):
            bad = row(48, "HtmlFragment", "Html", eid="x")
            if eid is None:
                del bad["entity_id"]
            else:
                bad["entity_id"] = eid
            with self.assertRaises(SystemExit) as ctx:
                eav.assert_export_safe([bad])
            self.assertIn("entité hors liste", str(ctx.exception))

    def test_a_read_without_entity_id_fails_loud(self):
        # If the SELECT lost its EntityId column, the bound must not open: every
        # app 48 row is dropped, and the witness turns that into a refusal.
        rows = witness_rows()
        for r in rows:
            del r["entity_id"]
        with self.assertRaises(SystemExit) as ctx:
            eav.assert_witnesses(eav.apply_entity_allow(rows))
        self.assertIn("témoin absent: (48, HtmlFragment).Html", str(ctx.exception))


class CommittedRegistryStillPasses(unittest.TestCase):
    def test_registry_passes_the_content_guards(self):
        # The registry carries no EntityId (not a COLUMN), so the per-row DB guard
        # does not apply to it; the content guards and the type bound do.
        rows = eav.read_csv(REGISTRY)
        self.assertGreater(len(rows), 500)
        eav.assert_no_forbidden(rows)
        for r in rows:
            self.assertIn((int(r["app_id"]), r["content_type"]), eav.ALLOWED_TYPES)
        # verify and classify join on the key: it stays unique, as the DB guard
        # required. Inverse control: one duplicated row is seen.
        def dupes(rs):
            keys = [r["key"] for r in rs]
            return sorted({k for k in keys if keys.count(k) > 1})
        self.assertEqual(dupes(rows), [])
        self.assertEqual(dupes([*rows, rows[0]]), [rows[0]["key"]])


class NewsAreCompleteInEightLanguages(unittest.TestCase):
    """#2182: une actualité ne se déclare pas traduite avec un titre ou un corps vide."""

    LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
    FIELDS = ("Title", "Teaser", "Content")

    @staticmethod
    def assert_news_complete(rows):
        """Return measured news count or fail with every missing/blank cell."""
        articles = {}
        for item in rows:
            if item["app_id"] == "52" and item["content_type"] == "News":
                articles.setdefault(item["entity_guid"], {})[item["field"]] = item
        missing = []
        for guid, fields in sorted(articles.items()):
            for field in NewsAreCompleteInEightLanguages.FIELDS:
                item = fields.get(field)
                if item is None:
                    missing.append(f"{guid}|{field}: rangée absente")
                    continue
                for lang in NewsAreCompleteInEightLanguages.LANGS:
                    if not (item.get(lang) or "").strip():
                        missing.append(f"{guid}|{field}|{lang}: vide")
        if missing:
            raise AssertionError(
                "actualités app 52 incomplètes: " + "; ".join(missing[:20])
                + (f" (+{len(missing) - 20} autres)" if len(missing) > 20 else "")
            )
        return len(articles)

    def test_committed_news_are_complete(self):
        count = self.assert_news_complete(eav.read_csv(REGISTRY))
        # Anti-vacuité: zéro article ne peut pas rendre cette garde verte.
        # 13 depuis P24-120 (#2471, 2026-12-15) : l'article 8 entre au registre. Mesuré sur
        # le registre d'avant : 12 actualités, 0 cellule manquante ; après : 13, 0 cellule
        # manquante. Une actualité de plus au registre doit bouger ce compte, jamais la garde.
        # 14 depuis P24-184 (#2471, #135, 2026-12-27) : l'article 9 y entre, ses 21 cellules
        # non-fr venues de la chaîne de #2182 (7 langues × Title, Teaser, Content).
        self.assertEqual(count, 14)

    def test_empty_cells_in_registry_copy_fail_on_each_language_and_field(self):
        with tempfile.TemporaryDirectory(prefix="argumentum-2182-") as tmp:
            copied_registry = pathlib.Path(tmp) / "eav-content.csv"
            copied_registry.write_bytes(REGISTRY.read_bytes())
            rows = eav.read_csv(copied_registry)
            original = REGISTRY.read_bytes()
            for lang in self.LANGS:
                for field in self.FIELDS:
                    with self.subTest(lang=lang, field=field):
                        target = next(
                            item for item in rows
                            if item["app_id"] == "52" and item["content_type"] == "News"
                            and item["field"] == field
                        )
                        saved = target[lang]
                        self.assertTrue(saved.strip(), "témoin inverse non vide")
                        target[lang] = " \n"
                        with self.assertRaises(AssertionError) as ctx:
                            self.assert_news_complete(rows)
                        self.assertIn(f"{target['entity_guid']}|{field}|{lang}: vide",
                                      str(ctx.exception))
                        target[lang] = saved
            self.assert_news_complete(rows)
            self.assertEqual(REGISTRY.read_bytes(), original, "le registre reste intact")

    def test_missing_news_row_fails(self):
        rows = eav.read_csv(REGISTRY)
        target = next(
            item for item in rows
            if item["app_id"] == "52" and item["content_type"] == "News"
            and item["field"] == "Teaser"
        )
        with self.assertRaises(AssertionError) as ctx:
            self.assert_news_complete([item for item in rows if item is not target])
        self.assertIn(f"{target['entity_guid']}|Teaser: rangée absente", str(ctx.exception))


class FrenchOfAMovedFicheIsRead(unittest.TestCase):
    """W2-123 (#2457, c.8270650833) : le français d'une fiche enregistrée depuis l'écran
    d'édition du site quitte la rangée sans langue pour celle de la dimension fr-FR.

    Lu sur la seule rangée sans langue, il revenait VIDE : un ré-export l'aurait vidé
    dans le registre (mesuré le 01/01 sur la base servie : 15 cellules de 5 actualités).
    Le SELECT rend deux colonnes, `fr` (sans langue) et `fr_dim` (fr-FR), et
    `resolve_fr` lit la première, sinon la seconde, rangée par rangée.
    """

    FR_DIM = eav.FR_DIM
    DIMS = {"en": [31], "ru": [32], "pt": [33], "es": [34], "ar": [35], "fa": [36],
            "zh": [37], FR_DIM: [30]}
    SANS_LANGUE = "00000000-0000-0000-0000-0000000000A1"
    DEPLACEE = "00000000-0000-0000-0000-0000000000B2"
    SANS_FR = "00000000-0000-0000-0000-0000000000C3"

    @staticmethod
    def raw(guid, fr, fr_dim, field="Title"):
        """Une rangée telle que le SELECT la rend : chaîne vide pour une colonne NULL."""
        return {"app_id": "52", "content_type": "News", "entity_id": "1", "sort_order": "0",
                "entity_guid": guid, "field": field, "fr": fr, eav.FR_DIM: fr_dim}

    def read(self, *raws):
        return {r["key"]: r for r in eav.finish_rows(list(raws))}

    def tool_with(self, needle, replacement):
        """Une COPIE de l'outil, une ligne changée : l'aiguille doit exister, sinon la
        mutation serait muette et le cas épinglerait autre chose que cette ligne."""
        src = TOOL.read_text(encoding="utf-8")
        self.assertIn(needle, src, f"aiguille de mutation introuvable: {needle!r}")
        ns = {"__file__": str(TOOL)}
        exec(compile(src.replace(needle, replacement), str(TOOL), "exec"), ns)  # noqa: S102
        return ns

    # -- une fiche non déplacée, une fiche déplacée ---------------------------------
    def test_an_unmoved_fiche_keeps_its_dimensionless_french(self):
        r = self.read(self.raw(self.SANS_LANGUE, "Titre A", ""))[self.SANS_LANGUE + "|Title"]
        self.assertEqual((r["fr"], r["fr_source"]), ("Titre A", "sans-langue"))

    def test_a_moved_fiche_is_read_on_the_fr_fr_row(self):
        r = self.read(self.raw(self.DEPLACEE, "", "Titre B"))[self.DEPLACEE + "|Title"]
        self.assertEqual((r["fr"], r["fr_source"]), ("Titre B", "fr-FR"))
        # La colonne du pivot ne survit pas à la lecture : le CSV garde ses colonnes.
        self.assertNotIn(eav.FR_DIM, r)
        self.assertNotIn(eav.FR_DIM, eav.COLUMNS)
        with tempfile.TemporaryDirectory(prefix="argumentum-w2123-") as tmp:
            out = pathlib.Path(tmp) / "registre.csv"
            eav.write_csv([r], out)
            with out.open("r", encoding="utf-8", newline="") as fh:
                lines = fh.read().splitlines()
        self.assertEqual(lines[0].split(","), eav.COLUMNS)
        # Colonne `fr` remplie, les 7 traductions vides : le CSV ne porte ni la
        # colonne du pivot ni l'origine du français.
        self.assertTrue(lines[1].endswith(",Titre B,,,,,,,"), lines[1])
        self.assertEqual(eav.moved_fr([r]), 1)

    def test_a_fiche_without_french_stays_empty(self):
        r = self.read(self.raw(self.SANS_FR, "", ""))[self.SANS_FR + "|Title"]
        self.assertEqual((r["fr"], r["fr_source"]), ("", ""))
        self.assertEqual(eav.moved_fr([r]), 0)

    def test_null_columns_read_as_absent_not_as_a_crash(self):
        # Une cellule NULL peut parvenir comme None : elle se lit « absente ».
        r = self.read(self.raw(self.SANS_FR, None, None))[self.SANS_FR + "|Title"]
        self.assertEqual((r["fr"], r["fr_source"]), ("", ""))
        r = self.read(self.raw(self.DEPLACEE, None, "Titre B"))[self.DEPLACEE + "|Title"]
        self.assertEqual(r["fr"], "Titre B")

    def test_the_read_is_the_same_for_every_tool_row(self):
        # Trois fiches côte à côte, l'ordre du registre : chacune lit SA rangée.
        rows = self.read(self.raw(self.SANS_LANGUE, "Titre A", ""),
                         self.raw(self.DEPLACEE, "", "Titre B"),
                         self.raw(self.SANS_FR, "", ""))
        self.assertEqual([rows[g + "|Title"]["fr"] for g in
                          (self.SANS_LANGUE, self.DEPLACEE, self.SANS_FR)],
                         ["Titre A", "Titre B", ""])
        self.assertEqual([rows[g + "|Title"]["fr_source"] for g in
                          (self.SANS_LANGUE, self.DEPLACEE, self.SANS_FR)],
                         ["sans-langue", "fr-FR", ""])

    # -- deux français sur la même cellule ------------------------------------------
    def test_two_equal_french_values_read_the_dimensionless_one(self):
        r = self.read(self.raw(self.SANS_LANGUE, "Titre A", "Titre A"))[self.SANS_LANGUE + "|Title"]
        self.assertEqual((r["fr"], r["fr_source"]), ("Titre A", "sans-langue"))

    def test_two_different_french_values_are_refused_by_name(self):
        # Laquelle le site affiche n'a pas été mesuré : l'outil n'exporte pas un choix.
        with self.assertRaises(SystemExit) as ctx:
            self.read(self.raw(self.SANS_LANGUE, "Un", "Deux"))
        self.assertIn(f"deux rangées, différemment: {self.SANS_LANGUE}|Title", str(ctx.exception))
        self.assertIn("sans langue 2 c., fr-FR 4 c.", str(ctx.exception))

    # -- le SELECT : deux colonnes, jamais une --------------------------------------
    PIVOT = re.compile(r"MAX\(CASE WHEN \((.*?)\) THEN CAST\(v\.Value AS nvarchar\(max\)\) END\) AS (\w+)")

    def pivots(self, dims):
        return {alias: cond for cond, alias in self.PIVOT.findall(eav.fetch_sql(dims))}

    def test_the_pivot_keeps_the_two_french_columns_apart(self):
        pivots = self.pivots(self.DIMS)
        # Le sans-langue se reconnaît à l'absence de rangée de dimension, pas à un id.
        self.assertIn("MAX(CASE WHEN vd.ValueId IS NULL THEN CAST(v.Value AS nvarchar(max)) END) AS fr,",
                      eav.fetch_sql(self.DIMS))
        self.assertEqual(pivots[eav.FR_DIM], "vd.DimensionId = 30")
        self.assertEqual({k: v for k, v in pivots.items() if k != eav.FR_DIM},
                         {"en": "vd.DimensionId = 31", "ru": "vd.DimensionId = 32",
                          "pt": "vd.DimensionId = 33", "es": "vd.DimensionId = 34",
                          "ar": "vd.DimensionId = 35", "fa": "vd.DimensionId = 36",
                          "zh": "vd.DimensionId = 37"})
        # Un fr-FR réparti sur plusieurs zones : autant d'ids que de zones, rien de plus.
        deux_zones = dict(self.DIMS, **{eav.FR_DIM: [4, 30]})
        self.assertEqual(self.pivots(deux_zones)[eav.FR_DIM], "vd.DimensionId = 4 OR vd.DimensionId = 30")
        for lang in ("fr", eav.FR_DIM, *eav.LANGS):
            self.assertIn(f"ISNULL(p.{lang}, '') AS {lang}", eav.fetch_sql(self.DIMS))

    def test_a_base_without_fr_fr_dimension_selects_nothing_for_it(self):
        # Installation sans dimension fr-FR : la colonne existe et reste NULL pour
        # toute rangée — un `IN ()` vide casserait le SQL.
        dims = dict(self.DIMS, **{eav.FR_DIM: []})
        self.assertEqual(self.pivots(dims)[eav.FR_DIM], "1 = 0")

    def test_dimensions_are_looked_up_by_key_folded(self):
        # La collation de la base ignore la casse : une rangée fr-FR écrite autrement
        # doit être résolue, sinon le français déplacé redevient vide, en silence.
        dims = [7, 8, 9, 10, 11, 12, 13, 30]
        exts = [*eav.DIM_EXTERNAL_KEY.values(), "fr-fr"]
        rows = [{"id": i, "ext": ext} for i, ext in zip(dims, exts)]
        with mock.patch.object(eav, "run_query", return_value=rows):
            lu = eav.language_dimensions("synthétique")
        self.assertEqual(lu[eav.FR_DIM], [30])
        self.assertEqual(lu["en"], [7])
        # Pas de dimension fr-FR sur l'installation : aucun id, et pas de refus.
        with mock.patch.object(eav, "run_query", return_value=rows[:-1]):
            self.assertEqual(eav.language_dimensions("synthétique")[eav.FR_DIM], [])
        # Une langue traduite absente reste un refus, comme avant.
        with mock.patch.object(eav, "run_query", return_value=rows[1:]):
            with self.assertRaises(SystemExit) as ctx:
                eav.language_dimensions("synthétique")
        self.assertIn("dimensions de culture absentes: en", str(ctx.exception))

    def test_the_pivot_runs_as_written_on_synthetic_rows(self):
        # Le pivot TEL QUEL (le texte que l'outil envoie), exécuté par SQLite sur des
        # rangées synthétiques — le nom de type `nvarchar(max)` y devient TEXT, seul
        # écart : CASE et LEFT JOIN se lisent de même chez SQLite et SQL Server. Ce que
        # SQL Server rend sur la base servie se mesure par `verify`, pas ici.
        sql = eav.fetch_sql(self.DIMS)
        # Ancre : la LIGNE de fermeture de la sous-requete. Sans le saut de ligne,
        # `) AS p` se lit deja dans `ISNULL(p.pt, '') AS pt` et la tranche est vide.
        inner = sql[sql.index("SELECT v.EntityId,"):sql.index("\n) AS p")]
        self.assertIn("GROUP BY v.EntityId, v.AttributeId", inner)
        # SQLite ne connait pas le nom de type `nvarchar(max)` : il prend TEXT à sa
        # place, et rien d'autre ne change — le texte exécuté est celui de l'outil,
        # au nom du type près (un CAST par colonne pivotée, plus celui du sans-langue).
        self.assertEqual(inner.count("nvarchar(max)"), 2 + len(eav.LANGS))
        self.assertNotIn("CONVERT", inner)  # l'autre syntaxe de SQL Server, absente ici
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executescript("""
CREATE TABLE TsDynDataValue (ValueId INTEGER PRIMARY KEY, EntityId INTEGER, AttributeId INTEGER, Value TEXT);
CREATE TABLE TsDynDataValueDimension (ValueId INTEGER, DimensionId INTEGER);
-- 1 : fiche non déplacée ; 2 : fiche déplacée ; 3 : traduite seulement ;
-- 4 : déplacée ET traduite ; 5 : déplacée, deux valeurs (le MAX prend l'une).
INSERT INTO TsDynDataValue (ValueId, EntityId, AttributeId, Value) VALUES
 (1, 1, 10, 'Titre A'), (2, 2, 10, 'Titre B'), (3, 3, 10, 'Title C'),
 (4, 4, 10, 'Title D'), (5, 4, 10, 'Titre D'), (6, 5, 10, 'Zut'), (7, 5, 10, 'Abc');
INSERT INTO TsDynDataValueDimension (ValueId, DimensionId) VALUES
 (2, 30), (3, 31), (4, 31), (5, 30), (6, 30), (7, 30);
""")
        names = [d[0] for d in conn.execute(inner.replace("nvarchar(max)", "TEXT")).description]
        lu = {row[names.index("EntityId")]: dict(zip(names, row))
              for row in conn.execute(inner.replace("nvarchar(max)", "TEXT"))}
        self.assertEqual(sorted(lu), [1, 2, 3, 4, 5])
        self.assertEqual((lu[1]["fr"], lu[1][eav.FR_DIM], lu[1]["en"]), ("Titre A", None, None))
        self.assertEqual((lu[2]["fr"], lu[2][eav.FR_DIM], lu[2]["en"]), (None, "Titre B", None))
        self.assertEqual((lu[3]["fr"], lu[3][eav.FR_DIM], lu[3]["en"]), (None, None, "Title C"))
        self.assertEqual((lu[4]["fr"], lu[4][eav.FR_DIM], lu[4]["en"]), (None, "Titre D", "Title D"))
        self.assertEqual(lu[5][eav.FR_DIM], "Zut")  # MAX : déterminisme, pas une résolution
        # Chaque rangée lue par l'outil, colonnes NULL rendues vides comme dans le SELECT.
        lu_par_entite = {}
        for eid in (1, 2, 3, 4):
            row = {"entity_guid": f"guid-{eid}", "field": "Title",
                   "fr": lu[eid]["fr"] or "", eav.FR_DIM: lu[eid][eav.FR_DIM] or ""}
            eav.resolve_fr(row)
            lu_par_entite[eid] = (row["fr"], row["fr_source"])
        self.assertEqual(lu_par_entite, {1: ("Titre A", "sans-langue"), 2: ("Titre B", "fr-FR"),
                                          3: ("", ""), 4: ("Titre D", "fr-FR")})

    # -- le défaut, rejoué : l'outil d'avant lit un français vide -------------------
    def test_the_tool_blind_to_the_fr_fr_row_reads_an_empty_french(self):
        # L'outil d'avant ne lisait que la rangée sans langue. Réintroduit dans une
        # copie, il vide la fiche déplacée : c'est le contrôle qui, sans la correction,
        # est rouge (les cas ci-dessus, joués sur cette copie).
        blind = self.tool_with('row["fr"] = base or moved', 'row["fr"] = base')
        row = self.raw(self.DEPLACEE, "", "Titre B")
        blind["resolve_fr"](row)
        self.assertEqual(row["fr"], "")
        # Un pivot qui ne lirait pas la dimension fr-FR produit le même aveuglement.
        sourd = self.tool_with("dimension_pivot(dims[FR_DIM], FR_DIM)", "dimension_pivot([], FR_DIM)")
        self.assertNotIn("vd.DimensionId = 30", sourd["fetch_sql"](self.DIMS))
        # Et l'outil du dépôt, lui, lit le français où il est.
        row = self.raw(self.DEPLACEE, "", "Titre B")
        self.assertEqual((eav.resolve_fr(row), row["fr"]), ("fr-FR", "Titre B"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
