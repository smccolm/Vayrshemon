"""Connect the cited astronomy supplement to the dictionary's offline search."""
import json

REGISTER_URL="../../data/language/astronomical-prose/Open the Galileo register.html"
SCRIPT_URL="../../data/language/astronomical-prose/dictionary-search.js"


def connect(html,indexed=True):
    if REGISTER_URL not in html:
        assert "</nav></footer>" in html
        html=html.replace("</nav></footer>",'<a href="'+REGISTER_URL+'">Galileo · Astronomy and natural philosophy</a></nav></footer>',1)
    if indexed and SCRIPT_URL not in html:
        assert '<div id="hits"></div>' in html and "</html>" in html
        html=html.replace('<div id="hits"></div>','<div id="hits"></div><div id="galileo-hits"></div>',1)
        html=html.replace("</html>",'<script src="'+SCRIPT_URL+'"></script></html>',1)
    return html


def search_script(entries):
    data=[[k,e["label"],e["roman"],e["form"],e["meaning"]] for k,e in sorted(entries.items())]
    return r"""(() => {
  const records = RECORDS;
  const url = BASEURL;
  const query = document.getElementById("query");
  const hits = document.getElementById("galileo-hits");
  const fold = value => value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const index = records.map(row => row.slice(1).map(fold));
  function search() {
    hits.replaceChildren();
    const term = fold(query.value.trim());
    if (!term) return;
    const parts = term.split(/\s+/);
    const found = [];
    for (const [i, fields] of index.entries()) {
      if (!parts.every(part => fields.some(field => field.includes(part)))) continue;
      const head = fields.slice(0, 3);
      const rank = head.includes(term) ? 0 : head.some(field => field.startsWith(term)) ? 1 : 2;
      found.push([rank, i]);
    }
    if (!found.length) return;
    found.sort((a, b) => a[0] - b[0] || records[a[1]][1].localeCompare(records[b[1]][1]));
    const heading = document.createElement("h2");
    heading.textContent = "Galileo · Astronomy and natural philosophy";
    const list = document.createElement("ul");
    for (const [, i] of found.slice(0, 8)) {
      const [key, label, roman] = records[i];
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = url + "#" + encodeURIComponent(key);
      link.textContent = roman + " · " + label;
      item.append(link);
      list.append(item);
    }
    hits.append(heading, list);
    if (found.length > 8) {
      const more = document.createElement("a");
      more.href = url + "?q=" + encodeURIComponent(query.value.trim());
      more.textContent = "Search the full Galileo register";
      hits.append(more);
    }
  }
  query.addEventListener("input", search);
  search();
})();""".replace("BASEURL",json.dumps(REGISTER_URL)).replace("RECORDS",json.dumps(data,ensure_ascii=False,separators=(",",":")))
