// Mini-runtime dos templates do Radar Clima (campos {{x}}, <sc-for>, <sc-if>, onClick)
(function () {
  class DCLogic {
    constructor(p) { this.props = p || {}; this.state = {}; }
    setState(o) { Object.assign(this.state, typeof o === 'function' ? o(this.state) : o); if (this.__render) this.__render(); }
  }
  window.DCLogic = DCLogic;
  const HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
  function code(link) { const m = /\/(?:p|reel)\/([^/?#]+)/.exec(link || ''); return m ? m[1] : ''; }
  function get(path, scope) {
    path = path.trim();
    if (path.startsWith('img:')) { const c = code(get(path.slice(4), scope)); return c ? 'img/' + c + '.jpg' : ''; }
    if (path === 'true') return true; if (path === 'false') return false;
    let v = scope;
    for (const k of path.split('.')) { if (v == null) return undefined; v = v[k]; }
    return v;
  }
  function str(v) { return v == null ? '' : String(v); }
  function fill(text, scope) { return text.replace(HOLE, (_, p) => str(get(p, scope))); }
  function single(text) { const m = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/.exec(text); return m ? m[1] : null; }
  function render(node, scope, out) {
    if (node.nodeType === 3) { out.appendChild(document.createTextNode(fill(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    const tag = node.tagName.toLowerCase();
    if (tag === 'sc-for') {
      const list = get(single(node.getAttribute('list')) || '', scope) || [];
      const as = node.getAttribute('as') || 'item';
      list.forEach((item, i) => { const s = Object.create(scope); s[as] = item; s.$index = i; node.childNodes.forEach((c) => render(c, s, out)); });
      return;
    }
    if (tag === 'sc-if') {
      if (get(single(node.getAttribute('value')) || '', scope)) node.childNodes.forEach((c) => render(c, scope, out));
      return;
    }
    const el = document.createElementNS(node.namespaceURI, node.localName);
    for (const a of node.attributes) {
      if (a.name.startsWith('hint-')) continue;
      const p = single(a.value);
      if (/^on[a-z]/i.test(a.name) && p) {
        const fn = get(p, scope);
        if (typeof fn === 'function') el.addEventListener(a.name.slice(2).toLowerCase(), fn);
        continue;
      }
      el.setAttribute(a.name, fill(a.value, scope));
    }
    const kids = tag === 'template' ? node.content.childNodes : node.childNodes;
    kids.forEach((c) => render(c, scope, el));
    out.appendChild(el);
  }
  window.mountDC = function (root, Comp) {
    const tpl = document.createElement('div');
    tpl.innerHTML = root.querySelector('script[type="text/x-tpl"]').textContent;
    const comp = new Comp({});
    const host = document.createElement('div');
    root.appendChild(host);
    comp.__render = () => {
      const vals = comp.renderVals();
      const frag = document.createDocumentFragment();
      tpl.childNodes.forEach((c) => render(c, vals, frag));
      const keep = [...host.querySelectorAll('[data-keep-scroll]')].map((e) => e.scrollLeft);
      host.replaceChildren(frag);
      host.querySelectorAll('[data-keep-scroll]').forEach((e, i) => { if (keep[i]) e.scrollLeft = keep[i]; });
    };
    comp.__render();
  };
})();
