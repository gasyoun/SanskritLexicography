
"""Native synthetic anchor safety tests; no dictionary files, browser or fetch."""
import ast
import contextlib
import html
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import subprocess
import unittest

SOURCE = Path(__file__).with_name("build_entry_anatomy.py")
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
# Load only exact source definitions; never import the generator's corpus/
# transliteration dependency or its entrypoint.
NAMES = {"_AnchorSource", "wrap_once", "_callout_nth", "esc", "render_sa", "render_body",
         "build_markup_specimen", "build_image_specimen", "callout_html"}
NODES = [n for n in TREE.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))
         and n.name in NAMES]
ENV = {"HTMLParser": HTMLParser, "html": html, "re": re, "Path": Path}
exec(compile(ast.fix_missing_locations(ast.Module(body=NODES, type_ignores=[])),
             SOURCE.name, "exec"), ENV)

def wrap(hay, needle, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return ENV["wrap_once"](hay, needle, "anchor", **kw)

def constant(name):
    return ast.literal_eval(next(n.value for n in TREE.body
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name)
        and t.id == name for t in n.targets)))


class LiteralTests(unittest.TestCase):
    def test_unique_visible_preserves_source_bytes(self):
        raw = '<p>before FICTIONAL ref after</p>'
        self.assertEqual(wrap(raw, 'FICTIONAL ref', ident='fixture'),
            '<p>before <span class="mark anchor" id="fixture">FICTIONAL ref</span> after</p>')

    def test_duplicate_and_overlapping_literals_refused(self):
        for raw, needle in [('same FICT same FICT','FICT'), ('aaaa','aa')]:
            self.assertEqual(wrap(raw, needle), raw)

    def test_attribute_only_and_comment_only_never_matched(self):
        for raw in ['<span title="FICT">other</span>', '<!--FICT--><div>other</div>',
                    '<span data-note="FICT > x">other</span>', '<span title="FICT']:
            self.assertEqual(wrap(raw,'FICT'), raw)

    def test_attribute_duplicate_does_not_steal_unique_visible_text(self):
        raw = '<span title="FICT">other</span><span>FICT</span>'
        result = wrap(raw,'FICT')
        self.assertIn('title="FICT"',result)
        self.assertEqual(result.count('class="mark anchor"'),1)
        self.assertIn('<span><span class="mark anchor">FICT</span></span>',result)

    def test_opaque_hidden_and_hidden_style_are_not_visible(self):
        for raw in ['<script>FICT</script>', '<style>FICT</style>', '<template><b>FICT</b></template>',
                    '<title>FICT</title>', '<div hidden>FICT</div>',
                    '<div aria-hidden="true"><span>FICT</span></div>',
                    '<div style="color:red; display: none !important">FICT</div>',
                    '<div style="visibility:hidden">FICT</div>']:
            with self.subTest(raw=raw):
                self.assertEqual(wrap(raw,'FICT'),raw)
        raw = '<div hidden>FICT</div><div>FICT</div>'
        self.assertEqual(wrap(raw,'FICT'),raw)

    def test_entity_atomic_and_multiline_source_positions(self):
        raw = '<p>synthetic &amp; safe<br>α\nfixture &#x41; end</p>'
        self.assertEqual(wrap(raw,'amp'),raw)
        self.assertEqual(wrap(raw,'x41'),raw)
        result = wrap(raw,'synthetic & safe')
        self.assertIn('<span class="mark anchor">synthetic &amp; safe</span>',result)
        self.assertIn('<span class="mark anchor">α\nfixture &#x41;</span>',wrap(raw,'α\nfixture A'))

    def test_visible_entity_equivalence_and_split_duplicate_are_ambiguous(self):
        for raw in ['<p>FICT</p><p>F&#73;CT</p>',
                    '<p>FICT REF</p><p>FICT <span>REF</span></p>']:
            needle = "FICT REF" if "REF" in raw else "FICT"
            self.assertEqual(wrap(raw,needle),raw)

    def test_unique_encoded_text_wraps_original_source_not_decoded_rewrite(self):
        raw='<p>F&#73;CT</p>'
        self.assertEqual(wrap(raw,"FICT"),'<p><span class="mark anchor">F&#73;CT</span></p>')
        raw='<p>&NotEqualTilde;</p>'
        decoded=html.unescape("&NotEqualTilde;")
        self.assertGreater(len(decoded),1)
        self.assertEqual(wrap(raw,decoded[0]),raw)
        self.assertEqual(wrap(raw,decoded),'<p><span class="mark anchor">&NotEqualTilde;</span></p>')

    def test_split_text_and_generic_markup_are_not_guessed(self):
        raw = '<p>FICT <span class="ls">REF</span> after</p>'
        self.assertEqual(wrap(raw,'FICT REF'),raw)
        self.assertEqual(wrap(raw,'<span class="ls">REF</span>'),raw)

    def test_missing_empty_and_id_collision_refused(self):
        raw = '<p id="fixture">FICT</p>'
        self.assertEqual(wrap(raw,'ABSENT'),raw)
        self.assertEqual(wrap(raw,''),raw)
        self.assertEqual(wrap(raw,'FICT',ident='fixture'),raw)

    def test_authored_complete_inline_fragment_preserves_old_positive(self):
        needle = 'prefix <span class="ls">FICT &amp; REF</span> suffix'
        raw = '<p>'+needle+' after</p>'
        self.assertEqual(wrap(raw,needle,authored_markup=True),
                         '<p><span class="mark anchor">'+needle+'</span> after</p>')

    def test_authored_duplicate_attribute_comment_and_opaque_refused(self):
        needle = '<span class="ls">FICT</span>'
        for raw in ['<p>'+needle+needle+'</p>',
                    "<div title='"+needle+"'>other</div>",
                    '<!--'+needle+'--><p>other</p>',
                    '<script>'+needle+'</script>']:
            with self.subTest(raw=raw):
                self.assertEqual(wrap(raw,needle,authored_markup=True),raw)

    def test_authored_unbalanced_nonspan_or_hidden_refused(self):
        for needle in ['<span class="ls">FICT','<em>FICT</em>',
                       '<span hidden>FICT</span>', '<span>FICT<script>x</script></span>']:
            raw='<p>'+needle+'</p>'
            self.assertEqual(wrap(raw,needle,authored_markup=True),raw)

    def test_possible_visible_duplicates_are_counted_not_guessed(self):
        # Both ARIA-hidden and an overridden inline hide can leave text
        # visually present. Neither is a license to choose the other match.
        for hidden in ('<p aria-hidden="true">FICT</p>',
                       '<p aria-hidden="true"><span>F&#73;CT</span></p>',
                       '<p style="display:none;display:block">FICT</p>',
                       '<p style="visibility:hidden;visibility:visible">FICT</p>'):
            for raw in (hidden + '<p>FICT</p>', '<p>FICT</p>' + hidden):
                with self.subTest(raw=raw):
                    self.assertEqual(wrap(raw, 'FICT'), raw)
            self.assertEqual(wrap(hidden, 'FICT'), hidden)
        # Even a lone source display:none is not a computed visibility proof.
        raw = '<p style="display:none">FICT</p><p>FICT</p>'
        self.assertEqual(wrap(raw, 'FICT'), raw)

    def test_curated_fragment_possible_visible_duplicate_refused(self):
        needle = '<span class="fixture">FICT</span>'
        for attrs in ('aria-hidden="true"', 'style="display:none;display:block"',
                      'style="visibility:hidden;visibility:visible"'):
            raw = '<p '+attrs+'>'+needle+'</p><p>'+needle+'</p>'
            self.assertEqual(wrap(raw, needle, authored_markup=True), raw)

    def test_authored_selfclosing_nonvoid_is_not_balanced(self):
        needle = '<span/>FICT'
        raw = '<p>'+needle+'</p>'
        self.assertEqual(wrap(raw, needle, authored_markup=True), raw)

    def test_visibility_hidden_ancestor_visible_descendant_is_possible_duplicate(self):
        inside = '<p style="visibility:hidden"><span style="visibility:visible">FICT</span></p>'
        for raw in (inside + '<p>FICT</p>', '<p>FICT</p>' + inside):
            with self.subTest(raw=raw):
                self.assertEqual(wrap(raw, 'FICT'), raw)
        # A single uncertain subtree still cannot provide an anchor.
        self.assertEqual(wrap(inside, 'FICT'), inside)
        needle = '<span style="visibility:visible">FICT</span>'
        raw = '<p style="visibility:hidden">'+needle+'</p><p>'+needle+'</p>'
        self.assertEqual(wrap(raw, needle, authored_markup=True), raw)
        # Static source alone does not prove the ancestor's computed display.
        raw = '<p style="display:none"><span style="display:block">FICT</span></p><p>FICT</p>'
        self.assertEqual(wrap(raw, 'FICT'), raw)

    def test_css_comment_obscures_overriding_display(self):
        uncertain = '<p style="display:none; /* fixture */ display:block">FICT</p>'
        for raw in (uncertain + '<p>FICT</p>', '<p>FICT</p>' + uncertain, uncertain):
            with self.subTest(raw=raw):
                self.assertEqual(wrap(raw, 'FICT'), raw)
        needle = '<span class="fixture">FICT</span>'
        raw = '<p style="display:none; /* fixture */ display:block">'+needle+'</p><p>'+needle+'</p>'
        self.assertEqual(wrap(raw, needle, authored_markup=True), raw)
        # No CSS cascade inference, with or without comments.
        raw = '<p style="display:none; /* fixture */ color:red">FICT</p><p>FICT</p>'
        self.assertEqual(wrap(raw, 'FICT'), raw)
        raw = '<p style="color:red; display: none !important">FICT</p><p>FICT</p>'
        self.assertEqual(wrap(raw, 'FICT'), raw)

    def test_duplicate_critical_attributes_cannot_prove_absence_or_anchor(self):
        for attrs in ('style="display:block" style="display:none"',
                      'style="display:none" style="display:block"',
                      'aria-hidden="false" aria-hidden="true"'):
            uncertain = '<p '+attrs+'>FICT</p>'
            for raw in (uncertain + '<p>FICT</p>', '<p>FICT</p>' + uncertain, uncertain):
                with self.subTest(raw=raw):
                    self.assertEqual(wrap(raw, 'FICT'), raw)
        needle = '<span class="fixture">FICT</span>'
        raw = '<p style="display:block" style="display:none">'+needle+'</p><p>'+needle+'</p>'
        self.assertEqual(wrap(raw, needle, authored_markup=True), raw)
        # Neither duplicate ID can be discarded when allocating a new ID.
        raw = '<p id="fixture" id="other">unrelated</p><p>FICT</p>'
        self.assertEqual(wrap(raw, 'FICT', ident='fixture'), raw)

    def test_presentation_hidden_duplicates_never_excluded_from_uniqueness(self):
        for attrs in ('style="display:none;all:initial"',
                      'style="display:\u00a0none"',
                      'style="display:none"', 'style="color:red"',
                      'style=""', 'style', 'hidden', 'hidden="until-found"',
                      'hidden style="display:block"', 'aria-hidden="false"',
                      'aria-hidden="true"'):
            block = '<p '+attrs+'>FICT</p>'
            for raw in (block, block+'<p>FICT</p>', '<p>FICT</p>'+block):
                with self.subTest(raw=raw):
                    self.assertEqual(wrap(raw, 'FICT'), raw)
        self.assertEqual(wrap('<p>FICT</p>', 'FICT'),
                         '<p><span class="mark anchor">FICT</span></p>')

    def test_countable_conditional_and_styled_inline_fragments(self):
        needle = '<span class="fixture">FICT</span>'
        for uncertain in ('<p style="display:none">'+needle+'</p>',
                          '<p hidden>'+needle+'</p>',
                          '<p aria-hidden="false">'+needle+'</p>',
                          '<noscript>'+needle+'</noscript>'):
            for raw in (uncertain, uncertain+'<p>'+needle+'</p>',
                        '<p>'+needle+'</p>'+uncertain):
                with self.subTest(raw=raw):
                    self.assertEqual(wrap(raw, needle, authored_markup=True), raw)
        for tag in ('textarea', 'noscript'):
            block = f'<{tag}>FICT</{tag}>'
            for raw in (block, block+'<p>FICT</p>', '<p>FICT</p>'+block):
                with self.subTest(raw=raw):
                    self.assertEqual(wrap(raw, 'FICT'), raw)

    def test_truly_non_rendered_source_syntax_keeps_unique_plain_positive(self):
        for block in ('<!-- FICT -->', '<script>FICT</script>', '<style>FICT</style>',
                      '<template><p>FICT</p></template>', '<title>FICT</title>'):
            raw = block+'<p>FICT</p>'
            with self.subTest(raw=raw):
                self.assertEqual(wrap(raw, 'FICT'),
                    block+'<p><span class="mark anchor">FICT</span></p>')

    def test_legacy_citation_label_no_fabricated_link(self):
        text=ENV['render_body']('<ls n="FICTIONAL WORK 1.">7</ls> <ls>FICTIONAL WORK 2.3</ls>','mw')
        self.assertIn('title="FICTIONAL WORK 1.7"',text)
        self.assertEqual(text.count('class="ls'),2)
        self.assertNotIn('href=',text)
        self.assertNotIn('<a ',text)

    def test_only_nine_existing_curated_static_calls_opt_in(self):
        found=[n for n in ast.walk(TREE) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Name) and n.func.id=='wrap_once'
               and any(k.arg=='authored_markup' for k in n.keywords)]
        self.assertEqual(len(found),9)
        for n in found:
            self.assertIsInstance(n.args[1],ast.Constant)
            self.assertIn('<span',n.args[1].value)
            self.assertTrue(all(isinstance(k.value,ast.Constant) and k.value.value is True
                                for k in n.keywords if k.arg=='authored_markup'))


class InputTests(unittest.TestCase):
    def test_exact_nth_input_rejects_coercion(self):
        parse=ENV['_callout_nth']
        for bad in [True,False,-1,1.5,None,'',' 1','00','01','1.5','-1','NaN','1e2',2**53]:
            self.assertIsNone(parse(bad),repr(bad))
        for value,expected in [(0,0),(1,1),('0',0),('1',1),(2**53-1,2**53-1)]:
            self.assertEqual(parse(value),expected)

    def build_markup(self,center,rows):
        e=dict(ENV)
        e.update({"load_dict_records":lambda *_:{"R":("fixture",)},
                  "select_groups":lambda *_:[["R"]],
                  "group_paragraph":lambda *_:center,
                  "parse_header":lambda *_:{"pc":"fixture"},
                  "DICT_LABEL":{"mw":"fixture"},
                  "propose_callouts":lambda *_:[],
                  "data_uri":lambda *_args,**_kw:"data:fixture",
                  "fetch_facsimile":lambda *_:self.fail("network path"),
                  "slp_iast":lambda s:s,
                  "spec_foot":lambda *_:"fixture source label",
                  "specimen_page":lambda *_args,**_kw:{"center":_args[3],"callouts":_args[4]},
                  "write_specimen":lambda result,*_:result})
        exec(compile(ast.fix_missing_locations(ast.Module(body=[n for n in NODES
                     if n.name=="build_markup_specimen"],type_ignores=[])),SOURCE.name,"exec"),e)
        return e["build_markup_specimen"]("mw","fixture",callout_rows=rows,facs_img="fixture")

    def test_unresolved_literal_and_invalid_nth_do_not_create_guessed_callout(self):
        center='<p id="anchor0">existing unrelated</p><p>FICT FICT</p>'
        rows=[{"target":"FICT","note":"fixture"},{"target":"absent","note":"fixture"},
              {"target":"#anchor0","nth":1.5,"note":"fixture"}]
        out=self.build_markup(center,rows)
        self.assertEqual(out["center"],center)
        self.assertEqual(out["callouts"],[])

    def test_literal_unique_and_explicit_selector_preserved(self):
        center='<p>FICT</p><p id="other">other</p>'
        rows=[{"target":"FICT","note":"fixture"},{"target":"#other","nth":"0","note":"fixture"},
              {"target":"FICT","nth":1,"note":"no guess"}]
        out=self.build_markup(center,rows)
        self.assertIn('id="anchor0">FICT</span>',out["center"])
        self.assertEqual(out["callouts"],[("left","#anchor0",0,"fixture"),("left","#other",0,"fixture")])


    def test_missing_selector_nth_stays_absent_end_to_end(self):
        center='<p class="fixture">one</p><p class="fixture">two</p>'
        rows=[{"target":".fixture","note":"missing nth"},
              {"target":".fixture","nth":0,"note":"explicit nth"},
              {"target":".fixture","nth":None,"note":"invalid supplied null"}]
        result=self.build_markup(center,rows)
        self.assertEqual(result["callouts"],
                         [("left",".fixture",None,"missing nth"),("left",".fixture",0,"explicit nth")])
        missing=ENV["callout_html"](*result["callouts"][0])
        explicit=ENV["callout_html"](*result["callouts"][1])
        self.assertNotIn("data-nth=",missing)
        self.assertIn('data-nth="0"',explicit)
        self.assertEqual(explicit,'<div class="callout left" data-target=".fixture" data-nth="0">explicit nth</div>')

    def test_image_positive_region_and_exact_nth_guard(self):
        e=dict(ENV)
        e.update({"rasterize":lambda *_:b"fictional-image-no-render",
                  "data_uri":lambda *_args,**_kw:"data:fixture",
                  "spec_foot":lambda *_:"fixture source",
                  "specimen_page":lambda *_args,**_kw:{"center":_args[3],"callouts":_args[4]},
                  "write_specimen":lambda result,*_:result})
        exec(compile(ast.fix_missing_locations(ast.Module(body=[n for n in NODES
                     if n.name=="build_image_specimen"],type_ignores=[])),SOURCE.name,"exec"),e)
        rows=[{"target":[0.1,0.2,0.3,0.4],"note":"valid"},
              {"target":[0.2,0.2,0.3,0.3],"nth":1.5,"note":"invalid"},
              {"target":".region","note":"unspecified occurrence"},
              {"target":".region","nth":None,"note":"invalid null"},
              {"target":[0.2,0.2,0.3,0.3],"nth":1,"note":"out of range"}]
        result=e["build_image_specimen"]("fixture.png",rows)
        self.assertIn('id="r1"',result["center"])
        self.assertNotIn('id="r2"',result["center"])
        self.assertEqual(result["callouts"],[("right","#r1",0,"valid"),("right",".region",None,"unspecified occurrence")])
        self.assertNotIn("data-nth=",ENV["callout_html"](*result["callouts"][1]))


JS_HARNESS = r"""
const vm = require('node:vm'), fs = require('node:fs'), assert = require('node:assert/strict');
const source = fs.readFileSync(0, 'utf8');
function run(raw, count, options={}) {
  const element=()=>({style:{},classes:new Set(),events:{},children:[],offsetHeight:10,offsetWidth:10,offsetTop:0,clientWidth:100,
    getBoundingClientRect(){return {top:5,left:5,right:10,height:5}},
    addEventListener(name,f){this.events[name]=f},
    removeEventListener(name,f){if(this.events[name]===f)delete this.events[name]},
    setAttribute(k,v){this[k]=v},appendChild(n){this.children.push(n);this.child=n;n.parent=this},
    remove(){if(this.parent){this.parent.children=this.parent.children.filter(x=>x!==this);
        this.parent.child=this.parent.children.at(-1);this.parent=null}},
    set innerHTML(_){this.children.forEach(x=>x.parent=null);this.children=[];this.child=null},
    get classList(){return {add:x=>this.classes.add(x),remove:x=>this.classes.delete(x),contains:x=>this.classes.has(x)}}});
  let matches=Array.from({length:count},element),all=[...matches];
  const c=element(),board=element(),sheet=element(),svg=element(),head=element(),btn=element();
  c.dataset={target:options.selector??'.fictional'};
  if(raw!==undefined)c.dataset.nth=raw;
  c.classes.add('left');
  const d={querySelector(s){return {'.board':board,'svg.leaders':svg,'.sheet':sheet}[s]||null},
    querySelectorAll(s){
      if(s==='[')throw new SyntaxError('fixture invalid');
      return s==='.callout'?[c]:s==='.fictional'?matches:s==='.hl'?all.filter(e=>e.classes.has('hl')):[];
    },
    getElementById(s){return s==='themebtn'?btn:null},createElementNS(){return element()},createElement(){return element()},
    documentElement:{scrollHeight:100,dataset:{}},head};
  const env={document:d,window:{addEventListener(){}},setTimeout(){},clearTimeout(){}};
  vm.createContext(env);vm.runInContext(source,env);
  if(!options.wireOnly)env.layout();
  env.wire();
  function fire(name){if(c.events[name])c.events[name]({stopPropagation(){}})}
  fire('mouseenter');
  function obs(){return {hl:all.map((e,i)=>e.classes.has('hl')?i:null).filter(i=>i!==null),
                       active:all.map((e,i)=>e.classes.has('hl-active')?i:null).filter(i=>i!==null),
                       wired:c._wired===true,hidden:c.style.display==='none',pin:c._pin===true,
                       leaders:svg.children.length,listenerCount:Object.keys(c.events).length};}
  return {obs,fire,layout:()=>env.layout(),wire:()=>env.wire(),
          swap(){const next=element();all.push(next);matches=[next]},
          remove(){matches=[]},restore(){matches=all.slice(0,count)},
          theme(){btn.events.click();return d.documentElement.dataset.theme},
          leader:()=>svg.child?.d,board:()=>board.style.minHeight};
}
function invalid(raw,n,options={}){
  const m=run(raw,n,options),o=m.obs();
  assert.equal(o.hl.length,0,JSON.stringify({raw,n,o}));
  assert.equal(o.active.length,0);
  assert.equal(o.wired,false);
  if(!options.wireOnly)assert.equal(o.hidden,true);
}
let m=run('1',2);
assert.deepEqual(m.obs().hl,[1]);assert.deepEqual(m.obs().active,[1]);assert.equal(m.obs().wired,true);
assert.match(m.leader(),/^M /);assert.match(m.board(),/px$/);
m.fire('mouseleave');assert.deepEqual(m.obs().active,[]);
m.fire('click');m.fire('mouseleave');assert.deepEqual(m.obs().active,[1]);assert.equal(m.obs().pin,true);
m.fire('click');assert.deepEqual(m.obs().active,[]);assert.equal(m.theme(),'dark');
m=run(undefined,1);assert.deepEqual(m.obs().hl,[0]);assert.deepEqual(m.obs().active,[0]);
for(const n of ['7','-1','0.5','1.5','',' ','NaN','Infinity','1e0','9007199254740992','true','00','01']){
  invalid(n,2);invalid(n,2,{wireOnly:true});
}
invalid(undefined,2);invalid(undefined,2,{wireOnly:true});
invalid('0',0);invalid('0',2,{selector:'['});invalid('0',2,{selector:''});
for (const ev of ['click','mouseenter']) {
  m=run('0',1);m.fire('click');assert.equal(m.obs().pin,true);
  assert.deepEqual(m.obs().hl,[0]);assert.equal(m.obs().leaders,1);
  m.swap();m.fire(ev);
  assert.deepEqual(m.obs().active,[]);assert.deepEqual(m.obs().hl,[]);assert.equal(m.obs().pin,false);
  // No visible stale leader or callable listeners before a new layout.
  assert.equal(m.obs().leaders,0);assert.equal(m.obs().hidden,true);
  assert.equal(m.obs().wired,false);assert.equal(m.obs().listenerCount,0);
  m.wire();assert.equal(m.obs().wired,false);assert.equal(m.obs().leaders,0);
  m.layout();assert.equal(m.obs().hidden,true);assert.deepEqual(m.obs().hl,[]);
  m.restore();m.layout();assert.equal(m.obs().hidden,false);assert.deepEqual(m.obs().hl,[0]);
  // The original, exact DOM identity may be explicitly wired again. Layout
  // alone must never rebind a revoked callout, substitute or activate it.
  assert.equal(m.obs().wired,false);m.fire('mouseenter');assert.deepEqual(m.obs().active,[]);
  m.wire();m.fire('mouseenter');assert.deepEqual(m.obs().active,[0]);
}
console.log('native synthetic layout/wire exact target, stale activation, print geometry and theme controls PASS');
"""


class RuntimeTests(unittest.TestCase):
    def test_actual_layout_wire_native_node(self):
        result=subprocess.run(["node","-e",JS_HARNESS],
                input=constant("CALLOUT_JS")+"\n"+constant("SPEC_JS"),
                text=True,capture_output=True,check=False,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn("PASS",result.stdout)


if __name__=="__main__":
    unittest.main()
