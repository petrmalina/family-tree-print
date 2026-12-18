"""Measures the text in the drawn tree: what overflows its box and how small the smallest text will be on paper (in points).
  TREE=<definition.json> python measure.py     (reads _<definition>.html written by tree.py)
Below 5 pt the text is hard to read: use larger paper or shorter captions."""
import html, json, os, pathlib, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from treedata import NAME, DIR
import tools

JS = '''<script>document.fonts.ready.then(()=>{let o=[],e=[],f=[];for(const g of document.querySelectorAll('g[text-anchor=middle] > *')){
if(g.tagName=='ellipse'){if(g.getAttribute('fill')!='none'&&!g.hasAttribute('opacity'))e=['cx','cy','rx','ry'].map(a=>+g.getAttribute(a));continue}
const b=g.getBBox(),v=+g.getAttribute('font-size'),y=+g.getAttribute('y');let m=0;f.push([v,g.textContent]);
for(const Y of [y-v*.62,y])for(const X of [b.x,b.x+b.width])m=Math.max(m,((X-e[0])/(e[2]-1.25))**2+((Y-e[1])/(e[3]-1.25))**2);
if(m>0.97)o.push(g.textContent)}
const s=document.querySelector('svg'),J=parseFloat(s.getAttribute('width'))/s.viewBox.baseVal.width*2.8346;
const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify({overflow:o,text:f.map(x=>[+(x[0]*J).toFixed(1),x[1]])});document.body.prepend(p)})</script>'''
f = os.path.join(DIR, f"_{NAME}.html")
if not os.path.exists(f): sys.exit(f"{os.path.basename(f)} not found. Run tree.py (or make.py) first.")
with open(f, encoding="utf-8") as fh: s = fh.read()
with tempfile.TemporaryDirectory(prefix="_measure_", dir=DIR) as d:      # next to the definition: Chromium from snap cannot read /tmp
    h = os.path.join(d, "m.html"); tools.write_text(h, s.replace("</body>", JS + "</body>"))
    dom = tools.run(tools.headless("--virtual-time-budget=20000", "--dump-dom", pathlib.Path(h).as_uri()), "Measuring the text").stdout
m = re.search(r'<pre id="out">(.*?)</pre>', dom, re.S) or sys.exit("Measuring failed (the browser returned no result).")
v = json.loads(html.unescape(m.group(1))); f = sorted(v["text"])
print("texts", len(f), "| overflowing a box:", v["overflow"] or "none")
print("smallest text (pt):", " | ".join(f"{a} {b}" for a, b in f[:8]))
print("median", f[len(f) // 2][0], "pt | below 5 pt:", sum(a < 5 for a, _ in f))
sys.exit(1 if v["overflow"] else 0)
