/**
 * @license
 * Copyright 2019 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const U = globalThis, B = U.ShadowRoot && (U.ShadyCSS === void 0 || U.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, V = Symbol(), J = /* @__PURE__ */ new WeakMap();
let lt = class {
  constructor(t, e, i) {
    if (this._$cssResult$ = !0, i !== V) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = t, this.t = e;
  }
  get styleSheet() {
    let t = this.o;
    const e = this.t;
    if (B && t === void 0) {
      const i = e !== void 0 && e.length === 1;
      i && (t = J.get(e)), t === void 0 && ((this.o = t = new CSSStyleSheet()).replaceSync(this.cssText), i && J.set(e, t));
    }
    return t;
  }
  toString() {
    return this.cssText;
  }
};
const vt = (r) => new lt(typeof r == "string" ? r : r + "", void 0, V), mt = (r, ...t) => {
  const e = r.length === 1 ? r[0] : t.reduce((i, s, o) => i + ((n) => {
    if (n._$cssResult$ === !0) return n.cssText;
    if (typeof n == "number") return n;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + n + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + r[o + 1], r[0]);
  return new lt(e, r, V);
}, $t = (r, t) => {
  if (B) r.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
  else for (const e of t) {
    const i = document.createElement("style"), s = U.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = e.cssText, r.appendChild(i);
  }
}, K = B ? (r) => r : (r) => r instanceof CSSStyleSheet ? ((t) => {
  let e = "";
  for (const i of t.cssRules) e += i.cssText;
  return vt(e);
})(r) : r;
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const { is: bt, defineProperty: wt, getOwnPropertyDescriptor: yt, getOwnPropertyNames: xt, getOwnPropertySymbols: At, getPrototypeOf: kt } = Object, T = globalThis, Y = T.trustedTypes, Et = Y ? Y.emptyScript : "", St = T.reactiveElementPolyfillSupport, k = (r, t) => r, I = { toAttribute(r, t) {
  switch (t) {
    case Boolean:
      r = r ? Et : null;
      break;
    case Object:
    case Array:
      r = r == null ? r : JSON.stringify(r);
  }
  return r;
}, fromAttribute(r, t) {
  let e = r;
  switch (t) {
    case Boolean:
      e = r !== null;
      break;
    case Number:
      e = r === null ? null : Number(r);
      break;
    case Object:
    case Array:
      try {
        e = JSON.parse(r);
      } catch {
        e = null;
      }
  }
  return e;
} }, ct = (r, t) => !bt(r, t), Q = { attribute: !0, type: String, converter: I, reflect: !1, useDefault: !1, hasChanged: ct };
Symbol.metadata ??= Symbol("metadata"), T.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
let w = class extends HTMLElement {
  static addInitializer(t) {
    this._$Ei(), (this.l ??= []).push(t);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(t, e = Q) {
    if (e.state && (e.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(t) && ((e = Object.create(e)).wrapped = !0), this.elementProperties.set(t, e), !e.noAccessor) {
      const i = Symbol(), s = this.getPropertyDescriptor(t, i, e);
      s !== void 0 && wt(this.prototype, t, s);
    }
  }
  static getPropertyDescriptor(t, e, i) {
    const { get: s, set: o } = yt(this.prototype, t) ?? { get() {
      return this[e];
    }, set(n) {
      this[e] = n;
    } };
    return { get: s, set(n) {
      const l = s?.call(this);
      o?.call(this, n), this.requestUpdate(t, l, i);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(t) {
    return this.elementProperties.get(t) ?? Q;
  }
  static _$Ei() {
    if (this.hasOwnProperty(k("elementProperties"))) return;
    const t = kt(this);
    t.finalize(), t.l !== void 0 && (this.l = [...t.l]), this.elementProperties = new Map(t.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(k("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(k("properties"))) {
      const e = this.properties, i = [...xt(e), ...At(e)];
      for (const s of i) this.createProperty(s, e[s]);
    }
    const t = this[Symbol.metadata];
    if (t !== null) {
      const e = litPropertyMetadata.get(t);
      if (e !== void 0) for (const [i, s] of e) this.elementProperties.set(i, s);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (const [e, i] of this.elementProperties) {
      const s = this._$Eu(e, i);
      s !== void 0 && this._$Eh.set(s, e);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(t) {
    const e = [];
    if (Array.isArray(t)) {
      const i = new Set(t.flat(1 / 0).reverse());
      for (const s of i) e.unshift(K(s));
    } else t !== void 0 && e.push(K(t));
    return e;
  }
  static _$Eu(t, e) {
    const i = e.attribute;
    return i === !1 ? void 0 : typeof i == "string" ? i : typeof t == "string" ? t.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((t) => this.enableUpdating = t), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((t) => t(this));
  }
  addController(t) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(t), this.renderRoot !== void 0 && this.isConnected && t.hostConnected?.();
  }
  removeController(t) {
    this._$EO?.delete(t);
  }
  _$E_() {
    const t = /* @__PURE__ */ new Map(), e = this.constructor.elementProperties;
    for (const i of e.keys()) this.hasOwnProperty(i) && (t.set(i, this[i]), delete this[i]);
    t.size > 0 && (this._$Ep = t);
  }
  createRenderRoot() {
    const t = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return $t(t, this.constructor.elementStyles), t;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((t) => t.hostConnected?.());
  }
  enableUpdating(t) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((t) => t.hostDisconnected?.());
  }
  attributeChangedCallback(t, e, i) {
    this._$AK(t, i);
  }
  _$ET(t, e) {
    const i = this.constructor.elementProperties.get(t), s = this.constructor._$Eu(t, i);
    if (s !== void 0 && i.reflect === !0) {
      const o = (i.converter?.toAttribute !== void 0 ? i.converter : I).toAttribute(e, i.type);
      this._$Em = t, o == null ? this.removeAttribute(s) : this.setAttribute(s, o), this._$Em = null;
    }
  }
  _$AK(t, e) {
    const i = this.constructor, s = i._$Eh.get(t);
    if (s !== void 0 && this._$Em !== s) {
      const o = i.getPropertyOptions(s), n = typeof o.converter == "function" ? { fromAttribute: o.converter } : o.converter?.fromAttribute !== void 0 ? o.converter : I;
      this._$Em = s;
      const l = n.fromAttribute(e, o.type);
      this[s] = l ?? this._$Ej?.get(s) ?? l, this._$Em = null;
    }
  }
  requestUpdate(t, e, i, s = !1, o) {
    if (t !== void 0) {
      const n = this.constructor;
      if (s === !1 && (o = this[t]), i ??= n.getPropertyOptions(t), !((i.hasChanged ?? ct)(o, e) || i.useDefault && i.reflect && o === this._$Ej?.get(t) && !this.hasAttribute(n._$Eu(t, i)))) return;
      this.C(t, e, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(t, e, { useDefault: i, reflect: s, wrapped: o }, n) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(t) && (this._$Ej.set(t, n ?? e ?? this[t]), o !== !0 || n !== void 0) || (this._$AL.has(t) || (this.hasUpdated || i || (e = void 0), this._$AL.set(t, e)), s === !0 && this._$Em !== t && (this._$Eq ??= /* @__PURE__ */ new Set()).add(t));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (e) {
      Promise.reject(e);
    }
    const t = this.scheduleUpdate();
    return t != null && await t, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
        for (const [s, o] of this._$Ep) this[s] = o;
        this._$Ep = void 0;
      }
      const i = this.constructor.elementProperties;
      if (i.size > 0) for (const [s, o] of i) {
        const { wrapped: n } = o, l = this[s];
        n !== !0 || this._$AL.has(s) || l === void 0 || this.C(s, void 0, o, l);
      }
    }
    let t = !1;
    const e = this._$AL;
    try {
      t = this.shouldUpdate(e), t ? (this.willUpdate(e), this._$EO?.forEach((i) => i.hostUpdate?.()), this.update(e)) : this._$EM();
    } catch (i) {
      throw t = !1, this._$EM(), i;
    }
    t && this._$AE(e);
  }
  willUpdate(t) {
  }
  _$AE(t) {
    this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(t)), this.updated(t);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(t) {
    return !0;
  }
  update(t) {
    this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
  }
  updated(t) {
  }
  firstUpdated(t) {
  }
};
w.elementStyles = [], w.shadowRootOptions = { mode: "open" }, w[k("elementProperties")] = /* @__PURE__ */ new Map(), w[k("finalized")] = /* @__PURE__ */ new Map(), St?.({ ReactiveElement: w }), (T.reactiveElementVersions ??= []).push("2.1.2");
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const q = globalThis, X = (r) => r, M = q.trustedTypes, G = M ? M.createPolicy("lit-html", { createHTML: (r) => r }) : void 0, dt = "$lit$", _ = `lit$${Math.random().toFixed(9).slice(2)}$`, ht = "?" + _, Ct = `<${ht}>`, $ = document, S = () => $.createComment(""), C = (r) => r === null || typeof r != "object" && typeof r != "function", F = Array.isArray, Ot = (r) => F(r) || typeof r?.[Symbol.iterator] == "function", j = `[ 	
\f\r]`, A = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, tt = /-->/g, et = />/g, v = RegExp(`>|${j}(?:([^\\s"'>=/]+)(${j}*=${j}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), it = /'/g, st = /"/g, ut = /^(?:script|style|textarea|title)$/i, pt = (r) => (t, ...e) => ({ _$litType$: r, strings: t, values: e }), p = pt(1), Pt = pt(2), y = Symbol.for("lit-noChange"), d = Symbol.for("lit-nothing"), rt = /* @__PURE__ */ new WeakMap(), m = $.createTreeWalker($, 129);
function ft(r, t) {
  if (!F(r) || !r.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return G !== void 0 ? G.createHTML(t) : t;
}
const Rt = (r, t) => {
  const e = r.length - 1, i = [];
  let s, o = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", n = A;
  for (let l = 0; l < e; l++) {
    const a = r[l];
    let h, u, c = -1, f = 0;
    for (; f < a.length && (n.lastIndex = f, u = n.exec(a), u !== null); ) f = n.lastIndex, n === A ? u[1] === "!--" ? n = tt : u[1] !== void 0 ? n = et : u[2] !== void 0 ? (ut.test(u[2]) && (s = RegExp("</" + u[2], "g")), n = v) : u[3] !== void 0 && (n = v) : n === v ? u[0] === ">" ? (n = s ?? A, c = -1) : u[1] === void 0 ? c = -2 : (c = n.lastIndex - u[2].length, h = u[1], n = u[3] === void 0 ? v : u[3] === '"' ? st : it) : n === st || n === it ? n = v : n === tt || n === et ? n = A : (n = v, s = void 0);
    const g = n === v && r[l + 1].startsWith("/>") ? " " : "";
    o += n === A ? a + Ct : c >= 0 ? (i.push(h), a.slice(0, c) + dt + a.slice(c) + _ + g) : a + _ + (c === -2 ? l : g);
  }
  return [ft(r, o + (r[e] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), i];
};
class O {
  constructor({ strings: t, _$litType$: e }, i) {
    let s;
    this.parts = [];
    let o = 0, n = 0;
    const l = t.length - 1, a = this.parts, [h, u] = Rt(t, e);
    if (this.el = O.createElement(h, i), m.currentNode = this.el.content, e === 2 || e === 3) {
      const c = this.el.content.firstChild;
      c.replaceWith(...c.childNodes);
    }
    for (; (s = m.nextNode()) !== null && a.length < l; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (const c of s.getAttributeNames()) if (c.endsWith(dt)) {
          const f = u[n++], g = s.getAttribute(c).split(_), R = /([.?@])?(.*)/.exec(f);
          a.push({ type: 1, index: o, name: R[2], strings: g, ctor: R[1] === "." ? Mt : R[1] === "?" ? Nt : R[1] === "@" ? Ht : L }), s.removeAttribute(c);
        } else c.startsWith(_) && (a.push({ type: 6, index: o }), s.removeAttribute(c));
        if (ut.test(s.tagName)) {
          const c = s.textContent.split(_), f = c.length - 1;
          if (f > 0) {
            s.textContent = M ? M.emptyScript : "";
            for (let g = 0; g < f; g++) s.append(c[g], S()), m.nextNode(), a.push({ type: 2, index: ++o });
            s.append(c[f], S());
          }
        }
      } else if (s.nodeType === 8) if (s.data === ht) a.push({ type: 2, index: o });
      else {
        let c = -1;
        for (; (c = s.data.indexOf(_, c + 1)) !== -1; ) a.push({ type: 7, index: o }), c += _.length - 1;
      }
      o++;
    }
  }
  static createElement(t, e) {
    const i = $.createElement("template");
    return i.innerHTML = t, i;
  }
}
function x(r, t, e = r, i) {
  if (t === y) return t;
  let s = i !== void 0 ? e._$Co?.[i] : e._$Cl;
  const o = C(t) ? void 0 : t._$litDirective$;
  return s?.constructor !== o && (s?._$AO?.(!1), o === void 0 ? s = void 0 : (s = new o(r), s._$AT(r, e, i)), i !== void 0 ? (e._$Co ??= [])[i] = s : e._$Cl = s), s !== void 0 && (t = x(r, s._$AS(r, t.values), s, i)), t;
}
class Ut {
  constructor(t, e) {
    this._$AV = [], this._$AN = void 0, this._$AD = t, this._$AM = e;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(t) {
    const { el: { content: e }, parts: i } = this._$AD, s = (t?.creationScope ?? $).importNode(e, !0);
    m.currentNode = s;
    let o = m.nextNode(), n = 0, l = 0, a = i[0];
    for (; a !== void 0; ) {
      if (n === a.index) {
        let h;
        a.type === 2 ? h = new P(o, o.nextSibling, this, t) : a.type === 1 ? h = new a.ctor(o, a.name, a.strings, this, t) : a.type === 6 && (h = new Tt(o, this, t)), this._$AV.push(h), a = i[++l];
      }
      n !== a?.index && (o = m.nextNode(), n++);
    }
    return m.currentNode = $, s;
  }
  p(t) {
    let e = 0;
    for (const i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(t, i, e), e += i.strings.length - 2) : i._$AI(t[e])), e++;
  }
}
class P {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(t, e, i, s) {
    this.type = 2, this._$AH = d, this._$AN = void 0, this._$AA = t, this._$AB = e, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
  }
  get parentNode() {
    let t = this._$AA.parentNode;
    const e = this._$AM;
    return e !== void 0 && t?.nodeType === 11 && (t = e.parentNode), t;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(t, e = this) {
    t = x(this, t, e), C(t) ? t === d || t == null || t === "" ? (this._$AH !== d && this._$AR(), this._$AH = d) : t !== this._$AH && t !== y && this._(t) : t._$litType$ !== void 0 ? this.$(t) : t.nodeType !== void 0 ? this.T(t) : Ot(t) ? this.k(t) : this._(t);
  }
  O(t) {
    return this._$AA.parentNode.insertBefore(t, this._$AB);
  }
  T(t) {
    this._$AH !== t && (this._$AR(), this._$AH = this.O(t));
  }
  _(t) {
    this._$AH !== d && C(this._$AH) ? this._$AA.nextSibling.data = t : this.T($.createTextNode(t)), this._$AH = t;
  }
  $(t) {
    const { values: e, _$litType$: i } = t, s = typeof i == "number" ? this._$AC(t) : (i.el === void 0 && (i.el = O.createElement(ft(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(e);
    else {
      const o = new Ut(s, this), n = o.u(this.options);
      o.p(e), this.T(n), this._$AH = o;
    }
  }
  _$AC(t) {
    let e = rt.get(t.strings);
    return e === void 0 && rt.set(t.strings, e = new O(t)), e;
  }
  k(t) {
    F(this._$AH) || (this._$AH = [], this._$AR());
    const e = this._$AH;
    let i, s = 0;
    for (const o of t) s === e.length ? e.push(i = new P(this.O(S()), this.O(S()), this, this.options)) : i = e[s], i._$AI(o), s++;
    s < e.length && (this._$AR(i && i._$AB.nextSibling, s), e.length = s);
  }
  _$AR(t = this._$AA.nextSibling, e) {
    for (this._$AP?.(!1, !0, e); t !== this._$AB; ) {
      const i = X(t).nextSibling;
      X(t).remove(), t = i;
    }
  }
  setConnected(t) {
    this._$AM === void 0 && (this._$Cv = t, this._$AP?.(t));
  }
}
class L {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(t, e, i, s, o) {
    this.type = 1, this._$AH = d, this._$AN = void 0, this.element = t, this.name = e, this._$AM = s, this.options = o, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = d;
  }
  _$AI(t, e = this, i, s) {
    const o = this.strings;
    let n = !1;
    if (o === void 0) t = x(this, t, e, 0), n = !C(t) || t !== this._$AH && t !== y, n && (this._$AH = t);
    else {
      const l = t;
      let a, h;
      for (t = o[0], a = 0; a < o.length - 1; a++) h = x(this, l[i + a], e, a), h === y && (h = this._$AH[a]), n ||= !C(h) || h !== this._$AH[a], h === d ? t = d : t !== d && (t += (h ?? "") + o[a + 1]), this._$AH[a] = h;
    }
    n && !s && this.j(t);
  }
  j(t) {
    t === d ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, t ?? "");
  }
}
class Mt extends L {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(t) {
    this.element[this.name] = t === d ? void 0 : t;
  }
}
class Nt extends L {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(t) {
    this.element.toggleAttribute(this.name, !!t && t !== d);
  }
}
class Ht extends L {
  constructor(t, e, i, s, o) {
    super(t, e, i, s, o), this.type = 5;
  }
  _$AI(t, e = this) {
    if ((t = x(this, t, e, 0) ?? d) === y) return;
    const i = this._$AH, s = t === d && i !== d || t.capture !== i.capture || t.once !== i.once || t.passive !== i.passive, o = t !== d && (i === d || s);
    s && this.element.removeEventListener(this.name, this, i), o && this.element.addEventListener(this.name, this, t), this._$AH = t;
  }
  handleEvent(t) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, t) : this._$AH.handleEvent(t);
  }
}
class Tt {
  constructor(t, e, i) {
    this.element = t, this.type = 6, this._$AN = void 0, this._$AM = e, this.options = i;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(t) {
    x(this, t);
  }
}
const Lt = q.litHtmlPolyfillSupport;
Lt?.(O, P), (q.litHtmlVersions ??= []).push("3.3.3");
const jt = (r, t, e) => {
  const i = e?.renderBefore ?? t;
  let s = i._$litPart$;
  if (s === void 0) {
    const o = e?.renderBefore ?? null;
    i._$litPart$ = s = new P(t.insertBefore(S(), o), o, void 0, e ?? {});
  }
  return s._$AI(r), s;
};
/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const Z = globalThis;
class E extends w {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    const t = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= t.firstChild, t;
  }
  update(t) {
    const e = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(t), this._$Do = jt(e, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return y;
  }
}
E._$litElement$ = !0, E.finalized = !0, Z.litElementHydrateSupport?.({ LitElement: E });
const zt = Z.litElementPolyfillSupport;
zt?.({ LitElement: E });
(Z.litElementVersions ??= []).push("4.2.2");
const ot = {
  en: {
    loading: "Loading your garden…",
    no_garden: "No Open Farm Link garden is set up yet. Add one under Settings → Devices & services.",
    offline: "Offline",
    ok: "All good",
    problem: "Needs attention",
    back: "Back",
    thirsty: "Thirsty — could use water",
    wet: "Very wet",
    watered: "Well watered",
    no_moisture: "No moisture sensor",
    moisture: "moisture",
    target: "target",
    water_now: "Water now",
    watering: "Watering…",
    light_on: "Light is on — tap to turn off",
    light_off: "Light is off — tap to turn on",
    auto_watering: "Automatic watering",
    auto_lighting: "Automatic lighting",
    vacation: "Vacation mode",
    tank: "Water tank",
    clock: "Device clock",
    hw_problem: "A module of this plant is faulted or unreachable.",
    head_unit: "Head unit",
    vitals: { temp: "Temperature", humidity: "Air humidity", light: "Light", weight: "Weight", distance: "Distance", water_level: "Water level", moisture: "Soil moisture" },
    clock_state: { ntp: "synced (NTP)", manual: "set manually", none: "not set" }
  },
  ru: {
    loading: "Загружаем ваш сад…",
    no_garden: "Сад Open Farm Link ещё не настроен. Добавьте его в Настройки → Устройства и службы.",
    offline: "Нет связи",
    ok: "Всё хорошо",
    problem: "Требует внимания",
    back: "Назад",
    thirsty: "Пора полить",
    wet: "Очень влажно",
    watered: "Полито в меру",
    no_moisture: "Нет датчика влажности",
    moisture: "влажность",
    target: "цель",
    water_now: "Полить сейчас",
    watering: "Поливаем…",
    light_on: "Свет включён — нажмите, чтобы выключить",
    light_off: "Свет выключен — нажмите, чтобы включить",
    auto_watering: "Автополив",
    auto_lighting: "Автосвет",
    vacation: "Режим отпуска",
    tank: "Бак с водой",
    clock: "Часы устройства",
    hw_problem: "Модуль этого растения неисправен или недоступен.",
    head_unit: "Головной блок",
    vitals: { temp: "Температура", humidity: "Влажность воздуха", light: "Освещённость", weight: "Вес", distance: "Расстояние", water_level: "Уровень воды", moisture: "Влажность почвы" },
    clock_state: { ntp: "синхронизированы (NTP)", manual: "выставлены вручную", none: "не выставлены" }
  }
};
function It(r) {
  return r?.startsWith("ru") ? ot.ru : ot.en;
}
const Wt = mt`
  :host {
    --ofl-good: var(--success-color, #4caf6f);
    --ofl-warn: var(--warning-color, #e0a23b);
    --ofl-wet: var(--info-color, #4f8cff);
    --ofl-idle: var(--disabled-text-color, #9e9e9e);
    --ofl-radius: var(--ha-card-border-radius, 12px);
  }
  ha-card {
    padding: 16px;
  }
  button {
    font: inherit;
    color: inherit;
    cursor: pointer;
  }
  .empty {
    color: var(--secondary-text-color);
    text-align: center;
    padding: 16px 0;
  }

  /* ---- header ---- */
  .header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 12px;
  }
  .title {
    font-size: 1.25em;
    font-weight: 500;
    color: var(--primary-text-color);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .chip {
    flex: none;
    font-size: 0.8em;
    padding: 2px 10px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .chip-ok {
    color: var(--ofl-good);
    background: color-mix(in srgb, var(--ofl-good) 15%, transparent);
  }
  .chip-warn {
    color: var(--ofl-warn);
    background: color-mix(in srgb, var(--ofl-warn) 15%, transparent);
  }
  .chip-off {
    color: var(--error-color, #db4437);
    background: color-mix(in srgb, var(--error-color, #db4437) 15%, transparent);
  }
  .chip-info {
    color: var(--ofl-wet);
    background: color-mix(in srgb, var(--ofl-wet) 20%, transparent);
  }

  /* ---- rack ---- */
  .rack {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .head-unit {
    position: relative;
    height: 56px;
    border: none;
    border-radius: var(--ofl-radius);
    background: linear-gradient(180deg, #3a3f45, #1d2124);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    padding: 0 12px;
  }
  .head-band {
    position: absolute;
    left: 0;
    right: 0;
    top: 50%;
    height: 5px;
    transform: translateY(-50%);
    background: linear-gradient(90deg, #b98a5a, #e0b988, #b98a5a);
  }
  .head-label {
    position: relative;
    display: flex;
    gap: 12px;
    align-items: center;
    font-size: 0.8em;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #e3e6e8;
    white-space: nowrap;
    background: rgba(0, 0, 0, 0.55);
    padding: 3px 12px;
    border-radius: 999px;
  }
  .head-meta {
    display: flex;
    gap: 8px;
    align-items: center;
    text-transform: none;
    letter-spacing: normal;
  }
  .tray {
    border: 1px solid var(--divider-color);
    border-left: 4px solid var(--ofl-good);
    border-radius: var(--ofl-radius);
    background: var(--secondary-background-color, transparent);
    padding: 8px 12px 10px;
    text-align: left;
    display: flex;
    flex-direction: column;
    gap: 6px;
    transition: background 0.15s;
  }
  .tray:hover {
    background: color-mix(in srgb, var(--primary-color) 6%, var(--secondary-background-color, transparent));
  }
  .tray-problem {
    border-left-color: var(--ofl-warn);
  }
  .tray-lights {
    display: flex;
    gap: 6px;
    justify-content: center;
  }
  .tray-lights span {
    width: 22px;
    height: 4px;
    border-radius: 2px;
    background: var(--divider-color);
  }
  .tray-lights.lit span {
    background: #fff3c4;
    box-shadow: 0 0 6px #ffd95a;
  }
  .tray-body {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .tray-text {
    flex: 1;
    min-width: 0;
  }
  .tray-name {
    font-weight: 500;
    color: var(--primary-text-color);
  }
  .tray-sub {
    font-size: 0.85em;
    color: var(--secondary-text-color);
  }
  .warn-icon {
    color: var(--ofl-warn);
  }

  /* ---- plant icon / tones ---- */
  .plant-icon {
    width: 40px;
    height: 40px;
    flex: none;
  }
  .tone-good {
    color: var(--ofl-good);
  }
  .tone-warn {
    color: var(--ofl-warn);
  }
  .tone-wet {
    color: var(--ofl-wet);
  }
  .tone-idle {
    color: var(--ofl-idle);
  }
  .tone-border-good {
    border-color: var(--ofl-good) !important;
  }
  .tone-border-warn {
    border-color: var(--ofl-warn) !important;
  }
  .tone-border-wet {
    border-color: var(--ofl-wet) !important;
  }
  .tone-bg-good {
    background: var(--ofl-good);
  }
  .tone-bg-warn {
    background: var(--ofl-warn);
  }
  .tone-bg-wet {
    background: var(--ofl-wet);
  }

  /* ---- plant / head views ---- */
  .plant-view {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .back {
    align-self: flex-start;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: none;
    border: none;
    padding: 4px 0;
    color: var(--primary-color);
  }
  .hero {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .hero .plant-icon {
    width: 56px;
    height: 56px;
  }
  .hero-name {
    font-size: 1.3em;
    font-weight: 500;
    color: var(--primary-text-color);
  }
  .hero-species {
    color: var(--secondary-text-color);
    text-transform: capitalize;
  }
  .alert {
    border-radius: var(--ofl-radius);
    padding: 8px 12px;
    color: var(--ofl-warn);
    background: color-mix(in srgb, var(--ofl-warn) 12%, transparent);
  }
  .status-card {
    border: 2px solid var(--ofl-idle);
    border-radius: var(--ofl-radius);
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    cursor: pointer;
  }
  .status-label {
    font-weight: 500;
    color: var(--primary-text-color);
  }
  .bar-track {
    position: relative;
    height: 10px;
    background: var(--divider-color);
    border-radius: 999px;
    overflow: hidden;
  }
  .bar-range {
    position: absolute;
    top: 0;
    bottom: 0;
    background: color-mix(in srgb, var(--ofl-good) 30%, transparent);
  }
  .bar-fill {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 0;
    border-radius: 999px;
    opacity: 0.85;
  }
  .bar-label {
    display: flex;
    justify-content: space-between;
    margin-top: 6px;
    font-size: 0.85em;
    color: var(--secondary-text-color);
  }
  .big-action,
  .secondary-action {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 48px;
    border-radius: var(--ofl-radius);
    padding: 10px 14px;
  }
  .big-action {
    border: none;
    background: var(--primary-color);
    color: var(--text-primary-color, #fff);
    font-weight: 500;
    font-size: 1.05em;
  }
  .big-action[disabled] {
    opacity: 0.6;
    cursor: progress;
  }
  .secondary-action {
    border: 1px solid var(--divider-color);
    background: none;
    color: var(--primary-text-color);
  }
  .secondary-action.on ha-icon {
    color: #f4b400;
  }
  .rows {
    display: flex;
    flex-direction: column;
  }
  .row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    min-height: 44px;
    border-top: 1px solid var(--divider-color);
    color: var(--primary-text-color);
    cursor: pointer;
  }
  .row-value {
    color: var(--secondary-text-color);
    text-align: right;
  }
`, Dt = 1e4, W = () => document.querySelector("home-assistant")?.hass, gt = (r) => r?.platform === "ofl";
let N = null, z, nt = 0;
async function Bt(r) {
  const [t, e, i, s] = window.location.pathname.split("/").slice(1), o = Object.values(r.entities ?? {}).filter(gt);
  if (t === "config" && e === "devices" && i === "device") return o.some((u) => u.device_id === s);
  if (r.panels?.[t]?.component_name !== "lovelace" || o.length === 0) return !1;
  let n;
  try {
    n = await r.callWS({ type: "lovelace/config", url_path: t === "lovelace" ? null : t });
  } catch {
    return !0;
  }
  if (n.strategy) return !0;
  const l = n.views ?? [], a = e ? l.find((u) => u.path === e) ?? l[Number(e)] : l[0];
  if (!a) return !1;
  if (a.strategy) return !0;
  const h = JSON.stringify(a);
  return h.includes('"custom:ofl-') || o.some((u) => h.includes(`"${u.entity_id}"`) || !!u.device_id && h.includes(`"${u.device_id}"`));
}
async function b() {
  const r = ++nt;
  window.clearInterval(z), z = void 0;
  const t = W();
  if (!t || document.hidden || !(N && gt(t.entities?.[N])) && !await Bt(t) || r !== nt) return;
  const e = () => {
    W()?.callWS({ type: "ofl/refresh" }).catch(() => {
    });
  };
  e(), z = window.setInterval(e, Dt);
}
function _t(r = 0) {
  const t = W();
  if (!t?.entities || !t.panels) {
    r < 60 && window.setTimeout(() => _t(r + 1), 500);
    return;
  }
  window.addEventListener("location-changed", () => void b()), window.addEventListener("popstate", () => void b()), document.addEventListener("visibilitychange", () => void b()), window.addEventListener("hass-more-info", (e) => {
    N = e.detail?.entityId || null, b();
  }), window.addEventListener("dialog-closed", (e) => {
    e.detail?.dialog === "ha-more-info-dialog" && (N = null, b());
  }), b();
}
_t();
const Vt = 6e4;
function at(r) {
  return p`<svg class="plant-icon tone-${r}" viewBox="0 0 48 48" aria-hidden="true">
    ${Pt`<path d="M24 40V22" stroke="currentColor" stroke-width="3" stroke-linecap="round" fill="none" />
    <path d="M24 26C24 26 12 24 12 14C22 14 24 22 24 26Z" fill="currentColor" opacity="0.85" />
    <path d="M24 30C24 30 36 28 36 18C26 18 24 26 24 30Z" fill="currentColor" />
    <path d="M24 34C24 34 15 33 15 25C22 25 24 30 24 34Z" fill="currentColor" opacity="0.65" />`}
  </svg>`;
}
const H = class H extends E {
  constructor() {
    super(...arguments), this._view = { kind: "rack" }, this._loading = !1;
  }
  // ---- Lovelace card contract -------------------------------------------
  setConfig(t) {
    this._config = t;
  }
  getCardSize() {
    return 2 + (this._garden?.plants.length ?? 2) * 2;
  }
  static getStubConfig() {
    return {};
  }
  // ---- Data -----------------------------------------------------------------
  connectedCallback() {
    super.connectedCallback(), this._timer = window.setInterval(() => this._loadStructure(), Vt);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), window.clearInterval(this._timer);
  }
  willUpdate(t) {
    t.has("hass") && this.hass && this._gardens === void 0 && !this._loading && this._loadStructure();
  }
  async _loadStructure() {
    if (this.hass) {
      this._loading = !0;
      try {
        const t = await this.hass.callWS({ type: "ofl/gardens" });
        this._gardens = t.gardens, this._error = void 0;
      } catch (t) {
        this._error = t.message ?? String(t);
      } finally {
        this._loading = !1;
      }
    }
  }
  get _garden() {
    const t = this._gardens ?? [];
    return this._config?.garden_id ? t.find((e) => e.garden_id === this._config.garden_id) : t[0];
  }
  get _t() {
    return It(this.hass?.locale?.language ?? this.hass?.language);
  }
  _state(t, e) {
    const i = t[e];
    return i ? this.hass?.states[i] : void 0;
  }
  _num(t, e) {
    const i = Number(this._state(t, e)?.state);
    return Number.isFinite(i) ? i : void 0;
  }
  _isOn(t, e) {
    return this._state(t, e)?.state === "on";
  }
  _call(t, e, i, s = {}) {
    !i || !this.hass || this.hass.callService(t, e, { entity_id: i, ...s });
  }
  _moreInfo(t) {
    t && this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: t }, bubbles: !0, composed: !0 }));
  }
  // ---- Plant semantics --------------------------------------------------------
  _moisture(t) {
    const e = this._t, i = this._num(t.entities, "vital/moisture"), s = t.targets.moisture_percent;
    if (i === void 0) return { tone: "idle", label: e.no_moisture };
    const o = Math.round(i);
    return s ? i < s.min ? { value: o, tone: "warn", label: e.thirsty } : i > s.max ? { value: o, tone: "wet", label: e.wet } : { value: o, tone: "good", label: e.watered } : { value: o, tone: "good", label: `${o}% ${e.moisture}` };
  }
  _lightOn(t) {
    return t["actuator/light_switch"] ? this._isOn(t, "actuator/light_switch") : (this._num(t, "actuator/dimmer") ?? 0) > 0;
  }
  _toggleLight(t) {
    const e = t.entities;
    if (e["actuator/light_switch"]) return this._call("switch", "toggle", e["actuator/light_switch"]);
    const i = e["actuator/dimmer"];
    if (!i) return;
    const s = Number(this.hass?.states[i]?.attributes.max) || 100, o = Number(t.targets.light_lux ?? t.targets.light_flux) || s / 2;
    this._call("number", "set_value", i, { value: this._lightOn(e) ? 0 : Math.min(o, s) });
  }
  // ---- Rendering -------------------------------------------------------------------
  render() {
    const t = this._t;
    if (this._error) return p`<ha-card><div class="empty">${this._error}</div></ha-card>`;
    if (!this._gardens) return p`<ha-card><div class="empty">${t.loading}</div></ha-card>`;
    const e = this._garden;
    if (!e) return p`<ha-card><div class="empty">${t.no_garden}</div></ha-card>`;
    const i = this._view, s = i.kind === "plant" ? e.plants.find((o) => o.plant_id === i.plantId) : void 0;
    return p`<ha-card>
      ${i.kind === "head" ? this._renderHead(e) : s ? this._renderPlant(s) : this._renderRack(e)}
    </ha-card>`;
  }
  _renderHeader(t) {
    const e = this._t, i = this._isOn(t.entities, "status/status");
    return p`<div class="header">
      <div class="title">${this._config?.title ?? t.name}</div>
      ${t.online ? p`<span class="chip ${i ? "chip-warn" : "chip-ok"}">${i ? e.problem : e.ok}</span>` : p`<span class="chip chip-off">${e.offline}</span>`}
    </div>`;
  }
  _renderRack(t) {
    const e = this._t, i = this._num(t.system.entities, "vital/water_level"), s = this._isOn(t.entities, "pref/vacation_mode");
    return p`${this._renderHeader(t)}
      <div class="rack">
        <button class="head-unit" @click=${() => this._view = { kind: "head" }}>
          <div class="head-band"></div>
          <div class="head-label">
            <span>${t.type ?? e.head_unit}</span>
            <span class="head-meta">
              ${s ? p`<span title=${e.vacation}>🌴</span>` : d}
              ${i !== void 0 ? p`<span>💧 ${Math.round(i)}%</span>` : d}
            </span>
          </div>
        </button>
        ${t.plants.map((o) => this._renderTray(o))}
      </div>`;
  }
  _renderTray(t) {
    const e = this._moisture(t), i = this._lightOn(t.entities), s = t.status === "problem" || this._isOn(t.entities, "status/status");
    return p`<button
      class="tray ${s ? "tray-problem" : ""}"
      @click=${() => this._view = { kind: "plant", plantId: t.plant_id }}
    >
      <div class="tray-lights ${i ? "lit" : ""}"><span></span><span></span><span></span></div>
      <div class="tray-body">
        ${at(s ? "warn" : e.tone)}
        <div class="tray-text">
          <div class="tray-name">${t.name}</div>
          <div class="tray-sub">${e.value !== void 0 ? `${e.value}% · ${e.label}` : e.label}</div>
        </div>
        ${s ? p`<ha-icon class="warn-icon" icon="mdi:alert-circle"></ha-icon>` : d}
      </div>
    </button>`;
  }
  _renderPlant(t) {
    const e = this._t, i = t.entities, s = this._moisture(t), o = t.targets.moisture_percent, l = !!this._state(i, "button/water_now")?.attributes.watering || this._isOn(i, "actuator/valve"), a = !!(i["actuator/light_switch"] || i["actuator/dimmer"]), h = this._lightOn(i), u = Object.keys(i).filter((c) => c.startsWith("vital/") && c !== "vital/moisture");
    return p`<div class="plant-view">
      <button class="back" @click=${() => this._view = { kind: "rack" }}>
        <ha-icon icon="mdi:arrow-left"></ha-icon>${e.back}
      </button>

      <div class="hero">
        ${at(s.tone)}
        <div>
          <div class="hero-name">${t.name}</div>
          ${t.species ? p`<div class="hero-species">${t.species}</div>` : d}
        </div>
      </div>

      ${t.status === "problem" ? p`<div class="alert">${e.hw_problem}</div>` : d}

      <div class="status-card tone-border-${s.tone}" @click=${() => this._moreInfo(i["vital/moisture"])}>
        <div class="status-label">${s.label}</div>
        ${s.value !== void 0 ? p`<div class="bar">
                <div class="bar-track">
                  ${o ? p`<div class="bar-range" style="left:${o.min}%;width:${o.max - o.min}%"></div>` : d}
                  <div class="bar-fill tone-bg-${s.tone}" style="width:${Math.max(0, Math.min(100, s.value))}%"></div>
                </div>
                <div class="bar-label">
                  <span>${s.value}% ${e.moisture}</span>
                  ${o ? p`<span>${e.target} ${o.min}–${o.max}%</span>` : d}
                </div>
              </div>` : d}
      </div>

      ${i["button/water_now"] ? p`<button
            class="big-action"
            ?disabled=${l}
            @click=${() => this._call("button", "press", i["button/water_now"])}
          >
            <ha-icon icon="mdi:watering-can"></ha-icon>${l ? e.watering : e.water_now}
          </button>` : d}
      ${a ? p`<button class="secondary-action ${h ? "on" : ""}" @click=${() => this._toggleLight(t)}>
            <ha-icon icon=${h ? "mdi:white-balance-sunny" : "mdi:weather-night"}></ha-icon>
            ${h ? e.light_on : e.light_off}
          </button>` : d}

      <div class="rows">
        ${this._toggleRow(i["grow_flag/watering_enabled"], e.auto_watering)}
        ${this._toggleRow(i["grow_flag/lighting_enabled"], e.auto_lighting)}
        ${u.map((c) => this._valueRow(i[c], e.vitals[c.slice(6)] ?? c.slice(6)))}
      </div>
    </div>`;
  }
  _renderHead(t) {
    const e = this._t, i = t.system.entities, s = this._state(t.entities, "diag/time_source")?.state, o = Object.keys(i).filter((l) => l.startsWith("vital/")), n = Object.keys(i).filter((l) => l.startsWith("actuator/"));
    return p`<div class="plant-view">
      <button class="back" @click=${() => this._view = { kind: "rack" }}>
        <ha-icon icon="mdi:arrow-left"></ha-icon>${e.back}
      </button>
      ${this._renderHeader(t)}
      <div class="rows">
        ${o.map((l) => this._valueRow(i[l], l === "vital/water_level" ? e.tank : e.vitals[l.slice(6)] ?? l.slice(6)))}
        ${n.map((l) => this._valueRow(i[l], this.hass?.states[i[l]]?.attributes.friendly_name ?? l))}
        ${this._toggleRow(t.entities["pref/vacation_mode"], e.vacation)}
        ${s ? p`<div class="row" @click=${() => this._moreInfo(t.entities["diag/time_source"])}>
              <span>${e.clock}</span><span class="row-value">${e.clock_state[s] ?? s}</span>
            </div>` : d}
      </div>
    </div>`;
  }
  _toggleRow(t, e) {
    if (!t) return d;
    const i = this.hass?.states[t]?.state === "on";
    return p`<div class="row">
      <span @click=${() => this._moreInfo(t)}>${e}</span>
      <ha-switch .checked=${i} @change=${() => this._call("switch", i ? "turn_off" : "turn_on", t)}></ha-switch>
    </div>`;
  }
  _valueRow(t, e) {
    if (!t) return d;
    const i = this.hass?.states[t], s = i?.attributes.unit_of_measurement ?? "";
    return p`<div class="row" @click=${() => this._moreInfo(t)}>
      <span>${e}</span><span class="row-value">${i ? `${i.state}${s ? ` ${s}` : ""}` : "—"}</span>
    </div>`;
  }
};
H.styles = Wt, H.properties = {
  hass: { attribute: !1 },
  _config: { state: !0 },
  _gardens: { state: !0 },
  _error: { state: !0 },
  _view: { state: !0 }
};
let D = H;
customElements.get("ofl-garden-card") || (customElements.define("ofl-garden-card", D), window.customCards = window.customCards ?? [], window.customCards.push({
  type: "ofl-garden-card",
  name: "Open Farm Link garden",
  description: "Your rack at a glance: plants, moisture, water and light.",
  preview: !0
}));
