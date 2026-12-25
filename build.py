"""Compile the standalone CSV dashboard from the same template and aliases."""
import json
from pathlib import Path
from analysis import FIELDS, SECTORS

root = Path(__file__).parent
def read(name):
    return (root / name).read_text(encoding="utf-8")

html = read("dashboard.html").replace("// analytics module", read("analytics.js"))
samples = {"/" + name: read(name) for name in ["sample.csv", "history.csv"]}
start = html.index(" let body=typeof file")
end = html.index(" $('error').textContent", start)
html = html[:start] + """
 if(file.size>5000000)throw Error('Choose a CSV under 5 MB.');
 if(file.name && !file.name.toLowerCase().endsWith('.csv'))throw Error('Use CSV here or Python for Excel.');
 let result=offline(typeof file==='string'?samples[file]:await file.text(),history);
""" + html[end:]
html = html[:html.index("<!-- kite start -->")] + html[html.index("<!-- kite end -->")+len("<!-- kite end -->"):]
html = html[:html.index("// quotes start")] + html[html.index("// quotes end")+len("// quotes end"):]
script = "const sectorsBySymbol=" + json.dumps(SECTORS) + ";const aliases=" + json.dumps([v for k,v in FIELDS.items() if k != "Exchange"]) + ",samples=" + json.dumps(samples).replace("<", "\\u003c") + ";\n"
html = html.replace("<script>", "<script>\n" + script + read("offline.js") + "\n")
html = html.replace(".csv,.xlsx", ".csv").replace("Import holdings", "Import holdings CSV")
html = html.replace("Kite refresh sends exchange symbols only", "Offline CSV mode").replace("File prices unless refreshed", "Use Start.cmd for Kite prices")
(root / "PortfolioLens.html").write_text(html, encoding="utf-8", newline="\n")
