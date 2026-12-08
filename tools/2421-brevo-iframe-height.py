#!/usr/bin/env python3
"""#2421 P24-73 -- hauteur du document Brevo heberge dans le cadre de l'accueil servi (lecture seule).

Ouvre l'accueil, ouvre le panneau « Inscription a la Newsletter », lit la largeur du cadre et, dans
le cadre, la hauteur du document heberge et la position du bouton d'envoi -- a 1280 et 390 px de
viewport. Aucune inscription n'est soumise ; la page n'est pas modifiee.

Usage : python tools/2421-brevo-iframe-height.py [sortie.json] [--page URL]
Sortie : JSON sur la sortie standard. Necessite `playwright` (pip) et son Chromium.

Mesure du 01/12/2026 (Chromium, Windows) : cadre 540 px -> document 635 px, bouton a 569 px ;
cadre 268 px -> document 795 px, bouton a 714 px. La largeur etroite depend du navigateur (barre
de defilement) : 291 px releve par ai-01 le 30/11, meme hauteur de document.
"""
import json
import sys

from playwright.sync_api import sync_playwright

INNER = """() => {
  const d = document.documentElement;
  const btn = document.querySelector('.input__btn, button[type=submit], input[type=submit], #blinkFormSubmitButton');
  const b = btn ? btn.getBoundingClientRect() : null;
  return {
    docScrollHeight: d.scrollHeight,
    btn: b ? {top: Math.round(b.top), bottom: Math.round(b.bottom),
              text: (btn.value || btn.textContent || '').trim().slice(0, 30)} : null,
    innerWidth: window.innerWidth,
  };
}"""


def measure(page_url, widths=(1280, 390)):
    result = {"page": page_url, "viewports": {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in widths:
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.goto(page_url, wait_until="networkidle", timeout=90000)
            item = page.locator(".app-accordion4-item:has(iframe[src*=sibforms])")
            if item.count() != 1:
                result["viewports"][str(width)] = {"error": "panneau newsletter introuvable ou en double"}
                page.close()
                continue
            # l'en-tete du panneau : le dernier element visible de l'item, hors contenu
            page.evaluate("""() => {
                const item = document.querySelector(".app-accordion4-item:has(iframe[src*=sibforms])");
                const cands = [...item.querySelectorAll('a, h2, h3, h4, [role=button], div')]
                  .filter(e => !e.closest('.app-accordion4-content') && e.getBoundingClientRect().height > 0);
                cands[cands.length - 1].setAttribute('data-brevo-head', '1');
            }""")
            page.locator("[data-brevo-head]").first.click()
            page.wait_for_timeout(3500)
            entry = page.evaluate("""() => {
                const f = document.querySelector('iframe[src*=sibforms]');
                const r = f.getBoundingClientRect();
                return {attrWidth: f.getAttribute('width'), attrHeight: f.getAttribute('height'),
                        frameWidth: f.clientWidth, frameHeight: f.clientHeight};
            }""")
            frame = next((f for f in page.frames if "sibforms.com" in f.url and f != page.main_frame), None)
            if frame:
                frame.wait_for_load_state("networkidle", timeout=60000)
                frame.wait_for_timeout(2500)
                entry["hosted"] = frame.evaluate(INNER)
            else:
                entry["error"] = "cadre Brevo non charge"
            result["viewports"][str(width)] = entry
            page.close()
        browser.close()
    return result


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    url = opts.get("--page", "https://www.argumentum.games/fr/")
    payload = measure(url)
    text = json.dumps(payload, ensure_ascii=False, indent=1)
    if args:
        with open(args[0], "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
