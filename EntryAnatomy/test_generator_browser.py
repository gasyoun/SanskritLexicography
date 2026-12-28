"""Real Chromium regression tests for the generated EntryAnatomy fixture.

No dictionary checkout, remote image, CDN, OCR or real citation is used.
The exact generator's AST supplies the HTML, CSS and JavaScript. Only source
loading, raster bytes and the output sink are replaced by invented fixtures.
Run --fixture-only to verify fixture construction without launching Chromium.
The ordinary CI run never skips a missing/unlaunchable browser.
"""
import ast
import base64
import contextlib
import html
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import sys
import unittest

SOURCE = Path(__file__).with_name("build_entry_anatomy.py")
FUNCTIONS = {"_AnchorSource", "wrap_once", "_callout_nth", "callout_html",
             "specimen_page", "build_markup_specimen", "build_image_specimen",
             "page", "scrolly_wrap", "_beat_head"}
CONSTANTS = {"PAGE_CSS", "CALLOUT_JS", "LIGHT_VARS", "DARK_VARS", "SPECIMEN_CSS",
             "SPEC_JS", "GENERIC_EXTRA_CSS", "SCROLLY_CSS", "SCROLLY_JS"}
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" '
       'viewBox="0 0 200 100"><rect width="200" height="100" fill="#eee"/>'
       '<rect x="20" y="20" width="50" height="30" fill="#999"/></svg>')
IMAGE_URI = "data:image/svg+xml;base64," + base64.b64encode(SVG.encode()).decode()

def generator():
    """Execute only named exact source nodes, not the CLI or corpus imports."""
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    nodes = []
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in FUNCTIONS:
            nodes.append(node)
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            found = {t.id for t in node.targets if isinstance(t, ast.Name)} & CONSTANTS
            if found:
                nodes.append(node)
                names.update(found)
    if names != FUNCTIONS | CONSTANTS:
        raise RuntimeError("generator fixture dependencies changed: " + str(names))
    env = {"HTMLParser": HTMLParser, "html": html, "re": re,
           "Path": Path, "json": json}
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])),
                 str(SOURCE), "exec"), env)
    def forbidden(*args, **kwargs):
        raise RuntimeError("unexpected external source or fallback")
    env.update({
        "load_dict_records": lambda *_: {"R": ("fixture",)},
        "select_groups": lambda *_: [["R"]],
        "parse_header": lambda *_: {"pc": "fixture"},
        "DICT_LABEL": {"mw": "Invented fixture"},
        "propose_callouts": forbidden,
        "fetch_facsimile": forbidden,
        "data_uri": lambda *_a, **_kw: IMAGE_URI,
        "rasterize": lambda *_: SVG.encode(),
        "slp_iast": lambda text: text,
        "spec_foot": lambda *_: "Invented source, not a real citation",
        "write_specimen": lambda result, *_: result,
    })
    return env


def markup_fixture():
    g = generator()
    # Only the first literal is uniquely eligible. Text that looks like the
    # target in an attribute/comment/script is not a visible second match;
    # actual decoded duplicates and presentation-ambiguous alternatives are.
    center = (
        '<p id="unique" title="Unique &amp; safe">Unique &amp; safe</p>'
        '<p id="duplicate-a">REPEAT</p><p id="duplicate-b">R&#69;PEAT</p>'
        '<p id="split-a">TOKEN SPAN</p><p id="split-b">TOKEN <b>SPAN</b></p>'
        '<p id="presentation-a">CONDITIONAL</p>'
        '<div style="visibility:hidden"><span id="presentation-b" '
        'style="visibility:visible">CONDITIONAL</span></div>'
        '<p data-note="ATTR_ONLY">attribute fixture</p><!--COMMENT_ONLY-->'
        '<script>window.fixtureMarker="SCRIPT_ONLY";</script>'
        '<p id="pair-a" class="pair">first selector</p>'
        '<p id="pair-b" class="pair">second selector</p>'
        '<p id="stale-target">original target</p>'
    )
    g["group_paragraph"] = lambda *_: center
    rows = [
        {"target": "Unique & safe", "note": "Unique literal"},
        {"target": "REPEAT", "note": "Rejected decoded duplicate"},
        {"target": "TOKEN SPAN", "note": "Rejected split duplicate"},
        {"target": "CONDITIONAL", "note": "Rejected presentation duplicate"},
        {"target": "ATTR_ONLY", "note": "Rejected attribute"},
        {"target": "COMMENT_ONLY", "note": "Rejected comment"},
        {"target": "SCRIPT_ONLY", "note": "Rejected script"},
        {"target": ".pair", "note": "Missing selector occurrence"},
        {"target": ".pair", "nth": 1, "note": "Explicit second selector"},
        {"target": ".pair", "nth": 0.5, "note": "Rejected fractional nth"},
        {"target": "#stale-target", "nth": 0, "note": "Stale target guard"},
    ]
    with contextlib.redirect_stdout(io.StringIO()):
        return g["build_markup_specimen"]("mw", "fixture", rows, facs_img="fixture")


def image_fixture():
    g = generator()
    rows = [
        {"target": [0.1, 0.2, 0.25, 0.3], "note": "First region"},
        {"target": [0.5, 0.4, 0.2, 0.25], "note": "Second region"},
        {"target": ".region", "note": "Missing region occurrence"},
        {"target": [0.2, 0.2, 0.3, 0.3], "nth": 1.5, "note": "Rejected fractional region"},
    ]
    return g["build_image_specimen"]("fixture.svg", rows)


def scrolly_fixture():
    g = generator()
    tour = {"hint": "Invented five-beat tour", "beats": [
        {"n": 1, "title": "Start", "text": "Synthetic first beat"},
        {"n": 2, "title": "Second", "text": "Synthetic second", "match": ["#tour-target"]},
        {"n": 3, "title": "Third", "text": "Synthetic third", "match": ["#other-target"]},
        {"n": 4, "title": "Digital", "text": "Synthetic digital"},
        {"n": 5, "title": "Compare", "text": "Synthetic comparison"},
    ]}
    sections = (
        '<section class="tourbeat" id="beat4">' + g["_beat_head"](4, "Digital", "Fixture")
        + '<div class="rawgrid"><pre class="raw">Invented raw text</pre>'
        '<div class="rendered">Invented rendered text</div></div></section>'
        '<section class="tourbeat" id="beat5">' + g["_beat_head"](5, "Compare", "Fixture")
        + '<div class="twinrow"><div>Invented first</div><div>Invented second</div></div></section>'
    )
    page = g["page"]("Invented tour", "Synthetic only",
                    [("First", '<p id="tour-target">First fixture</p>'),
                     ("Second", '<p id="other-target">Second fixture</p>')],
                    [("left", "#tour-target", 0, "Second beat label"),
                     ("right", "#other-target", 0, "Third beat label")],
                    IMAGE_URI, "Invented image", "Invented about", "Fixture only")
    return g["scrolly_wrap"](page, tour, sections)


# Invented display text only. These are not entries, editions, quotations or
# scan metadata from any dictionary.
LOCALIZED_CASES = (
    ("fr", "L’été, l’élève décrit une œuvre : cœur et lumière.",
     "Référence non vérifiée — exemple fictif.", "Autre élément fictif."),
    ("ru", "Ёж, съёмка, тест: значение и ссылка.",
     "Ссылка не проверена — вымышленный пример.", "Другой вымышленный элемент."),
)


def localized_card_fixtures(lang, definition, citation, other):
    """Actual generator fixture paths with invented localized text, no real scan."""
    g = generator()
    # This is an intentionally absent facsimile, not a request to a scan server.
    g["fetch_facsimile"] = lambda *_: None
    g["DICT_LABEL"] = {"fixture": f"Invented language card ({lang})"}
    escaped = html.escape(definition)
    unresolved = (f'<p class="fixture-unverified-citation" lang="{lang}">'
                  f'{html.escape(citation)}</p>')
    center = (f'<p id="localized-entry" lang="{lang}">{escaped}</p>'
              + unresolved + unresolved)
    g["group_paragraph"] = lambda *_: center
    rows = [{"target": definition, "note": "Invented anatomy label"},
            {"target": citation, "note": "Rejected repeated unverified citation"}]
    with contextlib.redirect_stdout(io.StringIO()):
        markup = g["build_markup_specimen"](
            "fixture", "fixture", rows, title=f"Invented card ({lang})")

    # The supported scrolly path wraps the legacy page() layout, not
    # build_markup_specimen()'s distinct .board.spec-text layout.
    tour = {"hint": "Invented localized five-beat tour", "beats": [
        {"n": 1, "title": "Start", "text": "Invented display"},
        {"n": 2, "title": "Second", "text": "Anatomy", "match": ["#tour-target"]},
        {"n": 3, "title": "Third", "text": "Anatomy", "match": ["#other-target"]},
        {"n": 4, "title": "Digital", "text": "Invented text"},
        {"n": 5, "title": "Compare", "text": "Invented comparison"},
    ]}
    sections = (
        '<section class="tourbeat" id="beat4">' + g["_beat_head"](4, "Digital", "Fixture")
        + '<div class="rawgrid"><pre class="raw">Invented raw text</pre>'
        + f'<div class="rendered" lang="{lang}">{escaped}</div></div></section>'
        + '<section class="tourbeat" id="beat5">' + g["_beat_head"](5, "Compare", "Fixture")
        + '<div class="twinrow"><div>Invented first</div><div>Invented second</div></section>'
    )
    page = g["page"](
        f"Invented tour ({lang})", "Synthetic display only",
        [("First", f'<p id="tour-target" lang="{lang}">{escaped}</p>' + unresolved),
         ("Second", f'<p id="other-target" lang="{lang}">{html.escape(other)}</p>' + unresolved)],
        [("left", "#tour-target", 0, "Invented first label"),
         ("right", "#other-target", 0, "Invented second label")],
        IMAGE_URI, "Invented illustration — not a scan", "Invented about", "Fixture only")
    return markup, g["scrolly_wrap"](page, tour, sections)


class FixtureTests(unittest.TestCase):
    def test_generated_markup_fixture_has_one_literal_and_no_guessed_nth(self):
        result = markup_fixture()
        self.assertEqual(result.count('class="mark anchor"'), 1)
        self.assertIn('>Unique &amp; safe</span>', result)
        self.assertIn('data-target=".pair">Missing selector occurrence', result)
        self.assertIn('data-target=".pair" data-nth="1">Explicit second selector', result)
        self.assertNotIn("Rejected decoded duplicate", result)
        self.assertNotIn("Rejected split duplicate", result)
        self.assertNotIn("Rejected presentation duplicate", result)
        self.assertNotIn("Rejected fractional nth", result)

    def test_generated_image_and_scrolly_fixture_contract(self):
        image = image_fixture()
        self.assertEqual(image.count('class="region"'), 2)
        self.assertIn('data-target=".region">Missing region occurrence', image)
        self.assertNotIn("Rejected fractional region", image)
        self.assertIn(IMAGE_URI, image)
        tour = scrolly_fixture()
        for name in ("beat1", "beat4", "beat5"):
            self.assertIn('id="' + name + '"', tour)
        self.assertIn('window.__TOUR = ', tour)
        self.assertIn('prefers-reduced-motion', tour)
        self.assertIn('class="board-scroll" role="region" aria-label="Specimen board" '
                      'tabindex="0">\n<div class="board">', tour)
        self.assertIn('</div>\n</div>\n<div class="bottomrow">', tour)
        self.assertNotIn('class="board-scroll"', image)


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # A missing dependency or browser is a real failure, not a skip.
        from playwright.sync_api import sync_playwright
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(headless=True)
        except BaseException:
            cls.pw.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            cls.browser.close()
        finally:
            cls.pw.stop()

    def open_fixture(self, generated, *, mobile=False, reduced=False):
        context = self.browser.new_context(
            viewport={"width": 390, "height": 844} if mobile else {"width": 1800, "height": 950},
            device_scale_factor=2 if mobile else 1,
            is_mobile=mobile, has_touch=mobile, color_scheme="light",
            reduced_motion="reduce" if reduced else "no-preference",
            offline=True, service_workers="block",
        )
        attempts, errors = [], []
        self.addCleanup(context.close)
        # Any attempted HTTP(S) request is a test failure even if offline.
        context.route(re.compile(r"^https?://"), lambda route: route.abort())
        page = context.new_page()
        page.on("request", lambda req: attempts.append(req.url)
                if req.url.startswith(("http://", "https://")) else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        # Check before context.close (unittest cleanups are LIFO).
        self.addCleanup(lambda: self.assertEqual(errors, [], "page JavaScript error"))
        self.addCleanup(lambda: self.assertEqual(attempts, [], "external request attempted"))
        page.set_content(generated, wait_until="load")
        return page

    def wait_markup(self, page):
        page.wait_for_function("""() =>
            [...document.querySelectorAll('.callout')].filter(c=>c._wired).length===3
            && document.querySelectorAll('svg.leaders path').length===3""", timeout=10000)

    def test_desktop_dom_literal_uniqueness_and_explicit_selector(self):
        p = self.open_fixture(markup_fixture())
        self.wait_markup(p)
        mark = p.locator("#unique .mark")
        self.assertEqual(mark.count(), 1)
        self.assertEqual(mark.inner_text(), "Unique & safe")
        self.assertTrue(mark.is_visible())
        self.assertTrue(mark.evaluate("(e)=>e.classList.contains('hl')"))
        for target in ("#duplicate-a", "#duplicate-b", "#split-a", "#split-b",
                       "#presentation-a", "#presentation-b", "#pair-a"):
            self.assertEqual(p.locator(target + " .mark").count(), 0)
            self.assertFalse(p.locator(target).evaluate("(e)=>e.classList.contains('hl')"))
        self.assertTrue(p.locator("#presentation-b").is_visible())
        self.assertTrue(p.locator("#pair-b").evaluate("(e)=>e.classList.contains('hl')"))
        missing = p.locator('.callout[data-target=".pair"]:not([data-nth])')
        self.assertEqual(missing.count(), 1)
        self.assertEqual(missing.evaluate("(e)=>getComputedStyle(e).display"), "none")
        self.assertEqual(p.locator("svg.leaders path").count(), 3)
        self.assertTrue(p.locator("svg.leaders path").evaluate_all("(xs)=>xs.every(x=>x.getTotalLength()>0)"))
        mark.hover()
        self.assertTrue(mark.evaluate("(e)=>e.classList.contains('hl-active')"))
        mark.click()
        p.locator("header").hover()
        self.assertTrue(mark.evaluate("(e)=>e.classList.contains('hl-active')"))
        mark.click()
        self.assertFalse(mark.evaluate("(e)=>e.classList.contains('hl-active')"))

    def test_stale_native_click_retires_original_leader_and_never_rebinds(self):
        p = self.open_fixture(markup_fixture())
        self.wait_markup(p)
        p.locator("#stale-target").click()
        label = p.locator('.callout[data-target="#stale-target"]')
        self.assertTrue(label.evaluate("(c)=>c._pin && c._p.classList.contains('on')"))
        result = p.evaluate("""() => {
          const old=document.getElementById('stale-target');
          const c=document.querySelector('.callout[data-target="#stale-target"]');
          const leader=c._p;
          const replacement=document.createElement(old.tagName);
          replacement.id=old.id; replacement.textContent='new unrelated target';
          old.replaceWith(replacement);
          old.dispatchEvent(new MouseEvent('click',{bubbles:true}));
          return {retired:!leader.isConnected,oldClear:!old.classList.contains('hl-active'),
            hidden:getComputedStyle(c).display==='none',unwired:!c._wired&&!c._pin,
            replacementClear:!replacement.classList.contains('hl')&&!replacement.classList.contains('hl-active')};
        }""")
        self.assertEqual(result, {k: True for k in ("retired", "oldClear", "hidden",
                                                      "unwired", "replacementClear")})
        # Exercise the exact source functions again after the DOM change.
        p.evaluate("() => { layout(); wire(); }")
        self.assertTrue(label.evaluate("(c)=>!c._wired && c._p===null && !c._pin"))
        self.assertFalse(p.locator("#stale-target").evaluate("(e)=>e.classList.contains('hl')"))
        self.assertEqual(p.locator("svg.leaders path").count(), 2)

    def test_native_keyboard_theme_and_print_media(self):
        p = self.open_fixture(markup_fixture())
        self.wait_markup(p)
        button = p.locator("#themebtn")
        sheet = p.locator(".sheet")
        light = sheet.evaluate("(e)=>getComputedStyle(e).backgroundColor")
        button.focus()
        p.keyboard.press("Enter")
        self.assertEqual(p.locator("html").get_attribute("data-theme"), "dark")
        self.assertNotEqual(sheet.evaluate("(e)=>getComputedStyle(e).backgroundColor"), light)
        p.keyboard.press("Space")
        self.assertEqual(p.locator("html").get_attribute("data-theme"), "light")
        self.assertEqual(sheet.evaluate("(e)=>getComputedStyle(e).backgroundColor"), light)
        p.keyboard.press("Enter")
        self.assertIsNone(p.locator("html").get_attribute("data-theme"))
        p.keyboard.press("Enter")
        self.assertEqual(p.locator("html").get_attribute("data-theme"), "dark")
        p.emulate_media(media="print")
        self.assertEqual(button.evaluate("(e)=>getComputedStyle(e).display"), "none")
        self.assertEqual(sheet.evaluate("(e)=>getComputedStyle(e).backgroundColor"), light)
        self.assertIn("@page", p.locator("#pagesize").text_content())
        pdf = p.pdf(prefer_css_page_size=True, print_background=True)
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 1000)

    def test_mobile_image_region_geometry_and_no_ambiguous_region(self):
        p = self.open_fixture(image_fixture(), mobile=True)
        p.wait_for_function("""() => [...document.querySelectorAll('.callout')]
            .filter(c=>c._wired).length===2 && document.querySelectorAll('svg.leaders path').length===2
            && document.querySelector('.imgwrap img').naturalWidth===200""", timeout=10000)
        self.assertTrue(p.evaluate("() => matchMedia('(max-width:1100px)').matches"))
        rects = p.evaluate("""() => {
            const plane=document.querySelector('.imgwrap').getBoundingClientRect();
            return [...document.querySelectorAll('.region')].map(r=>{
                const b=r.getBoundingClientRect();
                return [(b.x-plane.x)/plane.width,(b.y-plane.y)/plane.height,
                        b.width/plane.width,b.height/plane.height];
            });
        }""")
        self.assertEqual(len(rects), 2)
        for actual, expected in zip(rects, ([.1,.2,.25,.3], [.5,.4,.2,.25])):
            for a, e in zip(actual, expected):
                self.assertAlmostEqual(a, e, delta=.004)
        self.assertEqual(p.locator('.region.hl').count(), 2)
        self.assertEqual(p.locator('.callout[data-target=".region"]').evaluate(
            "(e)=>getComputedStyle(e).display"), "none")
        self.assertEqual(p.locator("svg.leaders path").count(), 2)

    def test_mobile_scrolly_keyboard_reduced_motion_and_print(self):
        p = self.open_fixture(scrolly_fixture(), mobile=True, reduced=True)
        p.wait_for_function("() => document.querySelectorAll('.beatdot').length===5 "
                            "&& document.querySelectorAll('svg.leaders path').length===2", timeout=10000)
        self.assertTrue(p.evaluate("() => matchMedia('(prefers-reduced-motion: reduce)').matches"))
        self.assertEqual(p.locator("html").evaluate("(e)=>getComputedStyle(e).scrollBehavior"), "auto")
        self.assertEqual(p.locator(".beatdot").first.evaluate("(e)=>getComputedStyle(e).width"), "26px")
        self.assertEqual(len(p.locator(".rawgrid").evaluate(
            "(e)=>getComputedStyle(e).gridTemplateColumns.split(' ')")), 1)
        dot = p.locator('.beatdot[data-n="4"]')
        # A real mobile layout must fit the root viewport; the specimen's
        # fixed geometry is scrollable inside its own region, not clipped.
        dimensions = p.evaluate("""() => {
          const root=document.scrollingElement, doc=document.documentElement;
          const box=document.querySelector('.board-scroll'), board=document.querySelector('.board');
          const rail=document.querySelector('.beat-rail').getBoundingClientRect();
          const beat=document.getElementById('beat4').getBoundingClientRect();
          return {rootWidth:root.clientWidth,rootScrollWidth:root.scrollWidth,
            rootHeight:root.clientHeight,innerWidth,innerHeight,
            boardWidth:board.clientWidth,boardScrollWidth:box.scrollWidth,
            boardViewport:box.clientWidth,railLeft:rail.left,railRight:rail.right,
            beatLeft:beat.left,beatRight:beat.right,docWidth:doc.clientWidth};
        }""")
        print("SCROLLY_VIEWPORT_DIMENSIONS " + json.dumps(dimensions, sort_keys=True), flush=True)
        self.assertLessEqual(dimensions["rootScrollWidth"], dimensions["rootWidth"] + 1)
        self.assertLessEqual(abs(dimensions["innerWidth"] - dimensions["rootWidth"]), 1)
        self.assertLessEqual(abs(dimensions["innerHeight"] - dimensions["rootHeight"]), 1)
        self.assertEqual(dimensions["boardWidth"], 1660)
        self.assertGreaterEqual(dimensions["boardScrollWidth"], dimensions["boardWidth"])
        self.assertLess(dimensions["boardViewport"], dimensions["boardWidth"])
        self.assertGreaterEqual(dimensions["railLeft"], 0)
        self.assertLessEqual(dimensions["railRight"], dimensions["docWidth"] + 1)
        self.assertGreaterEqual(dimensions["beatLeft"], 0)
        self.assertLessEqual(dimensions["beatRight"], dimensions["docWidth"] + 1)
        # Observe, rather than alter, the real mobile scroll and keyboard
        # lifecycle. The generator's pin is closure-private: click handling,
        # scroll/resize, active dot and data-beat mutations are its observable
        # evidence. No call to generator sync(), scrollTo(), or fake click.
        p.evaluate("""() => {
          const doc=document.documentElement;
          const box=e=>{if(!e)return null;const b=e.getBoundingClientRect();
            return {x:b.x,y:b.y,width:b.width,height:b.height,bottom:b.bottom};};
          const target=e=>e && e.getAttribute ?
            {tag:e.tagName,id:e.id||null,beat:e.getAttribute('data-n')} : null;
          const snapshot=label=>{
            const v=window.visualViewport,s=document.scrollingElement;
            const runway=document.querySelector('.scroll-runway');
            return {label,t:Math.round(performance.now()),
              viewport:{innerWidth,innerHeight,clientWidth:doc.clientWidth,clientHeight:doc.clientHeight,
                visual:v?{width:v.width,height:v.height,scale:v.scale,pageTop:v.pageTop,
                  pageLeft:v.pageLeft,offsetTop:v.offsetTop,offsetLeft:v.offsetLeft}:null},
              scroll:{x:scrollX,y:scrollY,rootTop:s?s.scrollTop:null,
                documentHeight:doc.scrollHeight,
                maxAsGenerator:Math.max(0,doc.scrollHeight-innerHeight),
                rootMax:s?Math.max(0,s.scrollHeight-s.clientHeight):null},
              targetBeat4:box(document.getElementById('beat4')),
              dot4:box(document.querySelector('.beatdot[data-n="4"]')),
              focused:target(document.activeElement),beat:document.body.dataset.beat||null,
              activeDots:[...document.querySelectorAll('.beatdot.on')].map(e=>e.getAttribute('data-n')),
              reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,
              scrollBehavior:getComputedStyle(doc).scrollBehavior,
              runway:box(runway),runwayDisplay:runway?getComputedStyle(runway).display:null};
          };
          const events=[],motion=[];
          const note=(label,detail,stream=events)=>{
            const r={...snapshot(label),detail};
            if(stream.length>=48)stream.shift();
            stream.push(r);
          };
          document.addEventListener('keydown',e=>note('keydown',{key:e.key,target:target(e.target)}),true);
          document.addEventListener('keyup',e=>note('keyup',{key:e.key,target:target(e.target)}),true);
          document.addEventListener('click',e=>{
            note('click-capture',{target:target(e.target),defaultPrevented:e.defaultPrevented,trusted:e.isTrusted});
            queueMicrotask(()=>note('click-after-handler',{target:target(e.target),defaultPrevented:e.defaultPrevented}));
          },true);
          window.addEventListener('scroll',()=>note('scroll',null,motion),{passive:true});
          window.addEventListener('resize',()=>note('resize',null,motion),{passive:true});
          if(window.visualViewport){
            visualViewport.addEventListener('scroll',()=>note('visual-scroll',null,motion),{passive:true});
            visualViewport.addEventListener('resize',()=>note('visual-resize',null,motion),{passive:true});
          }
          new MutationObserver(records=>{for(const r of records)note('beat-mutation',{old:r.oldValue});})
            .observe(document.body,{attributes:true,attributeFilter:['data-beat'],attributeOldValue:true});
          window.__fixtureScrollProbe={snapshot,events,motion};
        }""")
        before = p.evaluate("() => window.__fixtureScrollProbe.snapshot('before-focus')")
        dot.focus()
        focused = p.evaluate("() => window.__fixtureScrollProbe.snapshot('after-focus')")
        p.keyboard.press("Enter")
        after = p.evaluate("() => window.__fixtureScrollProbe.snapshot('after-enter')")
        try:
            p.wait_for_function("() => document.body.dataset.beat==='4' && scrollY>0", timeout=10000)
            self.assertTrue(dot.evaluate("(e)=>e.classList.contains('on')"))
            # The active pin alone is insufficient: the actual root scroll
            # reaches the section within the available scroll range.
            self.assertTrue(p.evaluate("""() => {
              const root=document.scrollingElement;
              const beat=document.getElementById('beat4').getBoundingClientRect();
              return root.scrollTop>0 && Math.abs(beat.top)<=4;
            }"""))
        finally:
            diagnostic = p.evaluate("""() => ({
              final:window.__fixtureScrollProbe.snapshot('after-wait'),
              events:window.__fixtureScrollProbe.events,
              motion:window.__fixtureScrollProbe.motion
            })""")
            print("SCROLLY_KEYBOARD_DIAGNOSTIC " + json.dumps({
                "before":before,"focused":focused,"after":after,**diagnostic
            },sort_keys=True),flush=True)
        self.assertEqual(dot.evaluate("(e)=>getComputedStyle(e).transitionDuration"), "0s")
        p.emulate_media(media="print")
        for selector in (".beat-rail", ".progress", ".tourhint", ".scroll-runway"):
            self.assertEqual(p.locator(selector).evaluate("(e)=>getComputedStyle(e).display"), "none")
        self.assertEqual(p.locator(".callout").evaluate_all(
            "(xs)=>xs.map(x=>getComputedStyle(x).opacity)"), ["1", "1"])
        self.assertEqual(p.locator("html").evaluate("(e)=>getComputedStyle(e).scrollBehavior"), "auto")
        self.assertEqual(p.locator(".sheet").evaluate("(e)=>e.offsetWidth"), 1720)
        self.assertEqual(p.locator(".board").evaluate("(e)=>e.clientWidth"), 1660)
        self.assertEqual(p.locator(".board-scroll").evaluate(
            "(e)=>getComputedStyle(e).overflowX"), "visible")


    def test_mobile_fr_ru_card_unicode_and_citation_hold(self):
        for lang, definition, citation, other in LOCALIZED_CASES:
            with self.subTest(language=lang):
                markup, tour = localized_card_fixtures(lang, definition, citation, other)
                p = self.open_fixture(markup, mobile=True, reduced=True)
                p.wait_for_function("""() =>
                    [...document.querySelectorAll('.callout')].filter(c=>c._wired).length===1
                    && document.querySelectorAll('svg.leaders path').length===1""",
                    timeout=10000)
                entry = p.locator("#localized-entry")
                mark = entry.locator(".mark")
                self.assertEqual(entry.get_attribute("lang"), lang)
                self.assertEqual(entry.text_content(), definition)
                self.assertEqual(mark.count(), 1)
                self.assertEqual(mark.text_content(), definition)
                self.assertTrue(mark.is_visible())
                self.assertTrue(mark.evaluate("(e)=>e.classList.contains('hl')"))
                citations = p.locator(".fixture-unverified-citation")
                self.assertEqual(citations.all_text_contents(), [citation, citation])
                self.assertEqual(citations.evaluate_all("(xs)=>xs.map(x=>x.lang)"), [lang, lang])
                self.assertEqual(p.locator(".fixture-unverified-citation .mark, "
                                           ".fixture-unverified-citation.hl, "
                                           ".fixture-unverified-citation.hl-active").count(), 0)
                self.assertEqual(p.locator(".fixture-unverified-citation a[href]").count(), 0)
                self.assertEqual(p.locator(".facsimile, .region").count(), 0)

                # Real native mobile keyboard and scroll behavior on the
                # supported scrolly shell, with identical Unicode display.
                p = self.open_fixture(tour, mobile=True, reduced=True)
                p.wait_for_function("() => document.querySelectorAll('.beatdot').length===5 "
                                    "&& document.querySelectorAll('svg.leaders path').length===2",
                                    timeout=10000)
                self.assertEqual(p.locator("#tour-target").text_content(), definition)
                self.assertEqual(p.locator("#tour-target").get_attribute("lang"), lang)
                self.assertEqual(p.locator("#other-target").text_content(), other)
                self.assertEqual(p.locator(".fixture-unverified-citation").all_text_contents(),
                                 [citation, citation])
                self.assertEqual(p.locator(".fixture-unverified-citation .mark, "
                                           ".fixture-unverified-citation.hl, "
                                           ".fixture-unverified-citation.hl-active, "
                                           ".fixture-unverified-citation a[href]").count(), 0)
                self.assertEqual(p.locator(".facsimile img").get_attribute("src"), IMAGE_URI)
                self.assertTrue(p.evaluate("() => {const r=document.scrollingElement;"
                                           "return r.scrollWidth<=r.clientWidth+1}"))
                self.assertTrue(p.evaluate("() => matchMedia('(prefers-reduced-motion: reduce)').matches"))
                dot = p.locator('.beatdot[data-n="4"]')
                dot.focus()
                p.keyboard.press("Enter")
                p.wait_for_function("() => document.body.dataset.beat==='4' && scrollY>0",
                                    timeout=10000)
                self.assertTrue(dot.evaluate("(e)=>e.classList.contains('on')"))
                self.assertTrue(p.evaluate("""() => {
                    const root=document.scrollingElement;
                    const beat=document.getElementById('beat4').getBoundingClientRect();
                    return root.scrollTop>0 && Math.abs(beat.top)<=4;
                }"""))
                rendered = p.locator("#beat4 .rendered")
                self.assertEqual(rendered.get_attribute("lang"), lang)
                self.assertEqual(rendered.text_content(), definition)
                self.assertTrue(rendered.is_visible())


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixture-only"]:
        unittest.main(argv=[sys.argv[0], "FixtureTests"], verbosity=2)
    else:
        unittest.main(verbosity=2)
