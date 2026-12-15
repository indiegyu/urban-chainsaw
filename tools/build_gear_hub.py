#!/usr/bin/env python3
"""IT/작업 장비 비교 허브 정적 페이지 생성기.

사용법:
    python3 tools/build_gear_hub.py            # docs/gear/index.html 재생성

입력: docs/gear/gear-data.json (단일 데이터 소스)
출력: docs/gear/index.html

가격·스펙·문구를 고칠 때는 gear-data.json만 수정하고 이 스크립트를 다시 실행한다.
쿠팡파트너스 링크(coupang_url)와 대가성 문구 토글(affiliate.enabled)은 페이지가
로드할 때 JSON을 읽어 버튼에 반영하므로 HTML 재생성 없이 바뀐다.
"""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "gear", "gear-data.json")
OUT = os.path.join(ROOT, "docs", "gear", "index.html")

SITE_URL = "https://indiegyu.github.io/urban-chainsaw/gear/"
HOME_URL = "https://indiegyu.github.io/urban-chainsaw/"
ADSENSE_CLIENT = "ca-pub-7593483413361170"
ADSENSE_SRC = ("https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"
               "?client=" + ADSENSE_CLIENT)

FAVICON = ("data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'"
           "%20viewBox='0%200%20100%20100'%3E%3Ctext%20y='.9em'%20font-size='90'%3E%F0%9F%96%A5%EF%B8%8F"
           "%3C/text%3E%3C/svg%3E")


def esc(value):
    return html.escape(str(value), quote=True)


def fmt_won(n):
    return "{:,}원".format(int(n))


def fmt_man(n):
    """429000 -> '42만 9,000원' (한국식 표기)"""
    n = int(n)
    man, rest = divmod(n, 10000)
    if man and rest:
        return "{}만 {:,}원".format(man, rest)
    if man:
        return "{}만원".format(man)
    return "{:,}원".format(n)


def build_table(data):
    rows = []
    for p in data["products"]:
        cat = next((c for c in data["categories"] if c["id"] == p["category"]), None)
        cat_label = "{} {}".format(cat["emoji"], cat["name"]) if cat else p["category"]
        rows.append(
            "        <tr>\n"
            '          <td data-label="카테고리">{cat}</td>\n'
            '          <th scope="row" data-label="제품"><a href="#{pid}">{name}</a></th>\n'
            '          <td data-label="핵심 스펙">{spec}</td>\n'
            '          <td data-label="가격대">{price}</td>\n'
            '          <td data-label="이런 사람에게">{for_}</td>\n'
            "        </tr>".format(
                cat=esc(cat_label),
                pid=esc(p["id"]),
                name=esc(p["name"]),
                spec=esc(p["spec_short"]),
                price=esc(p["price_range"]),
                for_=esc(p["best_for"]),
            )
        )
    return "\n".join(rows)


def build_cards(data):
    cats = {c["id"]: c for c in data["categories"]}
    blocks = []
    for p in sorted(data["products"], key=lambda x: x.get("rank", 99)):
        cat = cats.get(p["category"], {"emoji": "•", "name": p["category"]})
        pros = "\n".join("            <li>{}</li>".format(esc(x)) for x in p["pros"])
        cons = "\n".join("            <li>{}</li>".format(esc(x)) for x in p["cons"])
        search = ("https://www.coupang.com/np/search?q=" +
                  __import__("urllib.parse", fromlist=["quote"]).quote(p.get("coupang_query") or p["name"]))
        blocks.append("""      <article class="card" id="{pid}" data-cat="{cat_id}">
        <div class="card-top">
          <span class="badge">{emoji} {cat_name}</span>
          <span class="rank">추천 {rank}</span>
        </div>
        <h3>{name}</h3>
        <p class="brand">{brand}</p>
        <p class="price"><strong>{price_range}</strong></p>
        <p class="price-note">{price_note}</p>
        <dl class="spec">
          <dt>핵심 스펙</dt>
          <dd>{spec}</dd>
        </dl>
        <p class="for"><strong>이런 사람에게</strong><br>{best_for}</p>
        <div class="pc">
          <div class="pros">
            <h4>장점</h4>
            <ul>
{pros}
            </ul>
          </div>
          <div class="cons">
            <h4>단점</h4>
            <ul>
{cons}
            </ul>
          </div>
        </div>
        <div class="cta">
          <a class="btn btn-buy" data-gear="{pid}" href="{search}" target="_blank" rel="nofollow noopener">쿠팡에서 최저가 보기</a>
          <a class="btn btn-ghost" href="{official}" target="_blank" rel="noopener">제품 정보·스펙</a>
        </div>
        <p class="src">가격·스펙 출처: <a href="{src_url}" target="_blank" rel="nofollow noopener">{src_name}</a> · 확인 {checked}</p>
      </article>""".format(
            pid=esc(p["id"]),
            cat_id=esc(p["category"]),
            emoji=cat.get("emoji", "•"),
            cat_name=esc(cat["name"]),
            rank=p.get("rank", ""),
            name=esc(p["name"]),
            brand=esc(p["brand"]),
            price_range=esc(p["price_range"]),
            price_note=esc(p["price_note"]),
            spec=esc(p["spec"]),
            best_for=esc(p["best_for"]),
            pros=pros,
            cons=cons,
            search=esc(search),
            official=esc(p["official_url"]),
            src_url=esc(p["source"]["url"]),
            src_name=esc(p["source"]["name"]),
            checked=esc(p["source"]["checked"]),
        ))
    return "\n".join(blocks)


def build_filters(data):
    items = ['<button type="button" class="chip is-on" data-filter="all" aria-pressed="true">전체 {}</button>'.format(len(data["products"]))]
    for c in data["categories"]:
        n = sum(1 for p in data["products"] if p["category"] == c["id"])
        items.append(
            '<button type="button" class="chip" data-filter="{id}" aria-pressed="false">{emoji} {name} {n}</button>'.format(
                id=esc(c["id"]), emoji=c["emoji"], name=esc(c["name"]), n=n
            )
        )
    return "\n        ".join(items)


def build_faq(data):
    out = []
    for i, item in enumerate(data["faq"], 1):
        out.append(
            "      <div class=\"qa\">\n"
            "        <h3>{q}</h3>\n"
            "        <p>{a}</p>\n"
            "      </div>".format(q=esc(item["q"]), a=esc(item["a"]))
        )
    return "\n".join(out)


def build_jsonld(data):
    items = []
    for i, p in enumerate(sorted(data["products"], key=lambda x: x.get("rank", 99)), 1):
        items.append({
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Product",
                "name": p["name"],
                "brand": {"@type": "Brand", "name": p["brand"]},
                "description": p["best_for"],
                "url": SITE_URL + "#" + p["id"],
                "offers": {
                    "@type": "AggregateOffer",
                    "priceCurrency": "KRW",
                    "lowPrice": p["price_low"],
                    "highPrice": p["price_high"],
                    "offerCount": 1,
                    "availability": "https://schema.org/InStock",
                },
            },
        })
    graph = [
        {
            "@type": "ItemList",
            "name": "재택·개발·사무용 IT 장비 추천 10종 (2026년 12월 기준)",
            "description": data["site"]["description"],
            "url": SITE_URL,
            "numberOfItems": len(items),
            "itemListOrder": "https://schema.org/ItemListOrderAscending",
            "itemListElement": items,
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                }
                for f in data["faq"]
            ],
        },
    ]
    payload = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)

    title = "IT·작업 장비 비교 허브 2026 — 재택·개발 장비 10종 가격·스펙 한눈에"
    desc = data["site"]["description"]

    output = TEMPLATE
    output = output.replace("@@TITLE@@", esc(title))
    output = output.replace("@@DESC@@", esc(desc))
    output = output.replace("@@SITE_URL@@", SITE_URL)
    output = output.replace("@@HOME_URL@@", HOME_URL)
    output = output.replace("@@ADSENSE_SRC@@", ADSENSE_SRC)
    output = output.replace("@@FAVICON@@", FAVICON)
    output = output.replace("@@UPDATED@@", esc(data["updated"]))
    output = output.replace("@@TABLE@@", build_table(data))
    output = output.replace("@@FILTERS@@", build_filters(data))
    output = output.replace("@@CARDS@@", build_cards(data))
    output = output.replace("@@FAQ@@", build_faq(data))
    output = output.replace("@@JSONLD@@", build_jsonld(data))
    output = output.replace("@@COUNT@@", str(len(data["products"])))

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(output)
    print("wrote", OUT, len(output), "bytes")


TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>@@TITLE@@</title>
<meta name="description" content="@@DESC@@">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="AI Income Daily">
<link rel="canonical" href="@@SITE_URL@@">
<link rel="icon" href="@@FAVICON@@">
<meta property="og:type" content="article">
<meta property="og:site_name" content="AI Income Daily">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="@@TITLE@@">
<meta property="og:description" content="@@DESC@@">
<meta property="og:url" content="@@SITE_URL@@">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="@@TITLE@@">
<meta name="twitter:description" content="@@DESC@@">
<script async src="@@ADSENSE_SRC@@" crossorigin="anonymous"></script>
<script type="application/ld+json">
@@JSONLD@@
</script>
<style>
:root { --ink:#0f172a; --text:#334155; --muted:#64748b; --bg:#f1f5f9; --card:#ffffff;
        --line:#e2e8f0; --accent:#6366f1; --accent-soft:#eef2ff; --good:#059669; --bad:#b45309; }
* { box-sizing:border-box; margin:0; padding:0 }
html { -webkit-text-size-adjust:100% }
body { font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Segoe UI",sans-serif;
       background:var(--bg); color:var(--text); line-height:1.7; font-size:16px }
a { color:var(--accent); text-decoration:none }
a:hover { text-decoration:underline }
.topbar { background:var(--ink); color:#cbd5e1; font-size:.82rem; padding:8px 16px;
          display:flex; gap:14px; justify-content:space-between; align-items:center; flex-wrap:wrap }
.topbar a { color:#a5b4fc; font-weight:600 }
.wrap { max-width:1040px; margin:0 auto; padding:0 16px 56px }
.hero { background:linear-gradient(135deg,#1e1b4b,#312e81); color:#fff; padding:44px 16px 38px; margin-bottom:26px }
.hero-in { max-width:1040px; margin:0 auto }
.hero h1 { font-size:1.9rem; line-height:1.32; font-weight:800; letter-spacing:-.01em }
.hero p.lead { margin-top:12px; color:#c7d2fe; font-size:1rem; max-width:760px }
.hero .meta { margin-top:16px; font-size:.82rem; color:#a5b4fc; display:flex; gap:8px; flex-wrap:wrap }
.hero .meta span { background:rgba(255,255,255,.1); border-radius:999px; padding:4px 11px }
h2.sec { font-size:1.28rem; color:var(--ink); font-weight:800; margin:34px 0 6px; letter-spacing:-.01em }
p.sec-sub { color:var(--muted); font-size:.9rem; margin-bottom:14px }
.table-wrap { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:6px 6px 2px; overflow-x:auto }
table { width:100%; border-collapse:collapse; font-size:.88rem; min-width:720px }
caption { text-align:left; padding:12px 12px 6px; font-size:.82rem; color:var(--muted) }
thead th { background:#f8fafc; color:var(--ink); font-weight:700; text-align:left; padding:11px 12px;
           border-bottom:2px solid var(--line); white-space:nowrap; font-size:.84rem }
tbody td, tbody th { padding:11px 12px; border-bottom:1px solid #f1f5f9; vertical-align:top; text-align:left }
tbody tr:last-child td, tbody tr:last-child th { border-bottom:0 }
tbody th { font-weight:700; color:var(--ink) }
tbody tr:hover { background:#fafbff }
.chips { display:flex; gap:8px; flex-wrap:wrap; margin:16px 0 18px }
.chip { background:#fff; border:1px solid var(--line); color:var(--text); border-radius:999px;
        padding:8px 15px; font-size:.85rem; font-weight:600; cursor:pointer; font-family:inherit }
.chip:hover { border-color:#c7d2fe; color:var(--accent) }
.chip.is-on { background:var(--accent); border-color:var(--accent); color:#fff }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:18px }
.card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px;
        box-shadow:0 1px 3px rgba(15,23,42,.05); display:flex; flex-direction:column }
.card-top { display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:10px }
.badge { background:var(--accent-soft); color:#4338ca; border-radius:999px; padding:4px 11px;
         font-size:.75rem; font-weight:700 }
.rank { color:#94a3b8; font-size:.75rem; font-weight:600 }
.card h3 { font-size:1.12rem; color:var(--ink); font-weight:800; line-height:1.4 }
.brand { color:var(--muted); font-size:.82rem; margin-top:2px }
.price { margin-top:10px; font-size:1rem; color:#b91c1c }
.price strong { font-weight:800 }
.price-note { font-size:.78rem; color:var(--muted); margin-top:2px }
.spec { margin-top:14px; background:#f8fafc; border:1px solid #eef2f7; border-radius:10px; padding:11px 12px }
.spec dt { font-size:.72rem; font-weight:800; color:var(--accent); letter-spacing:.04em }
.spec dd { font-size:.82rem; color:#475569; margin-top:3px; line-height:1.65 }
.for { margin-top:13px; font-size:.86rem; color:#475569 }
.for strong { color:var(--ink); display:inline-block; margin-bottom:2px }
.pc { margin-top:14px; display:grid; gap:10px }
.pc h4 { font-size:.78rem; letter-spacing:.03em }
.pros h4 { color:var(--good) }
.cons h4 { color:var(--bad) }
.pc ul { margin:4px 0 0 0; padding-left:17px; font-size:.84rem; color:#475569 }
.pc li { margin-bottom:3px }
.cta { margin-top:16px; display:flex; gap:8px; flex-wrap:wrap }
.btn { display:inline-block; padding:11px 16px; border-radius:9px; font-weight:700; font-size:.86rem;
       text-align:center; transition:filter .15s; flex:1 1 auto; min-width:140px }
.btn:hover { text-decoration:none; filter:brightness(1.06) }
.btn-buy { background:var(--accent); color:#fff }
.btn-ghost { background:#fff; color:var(--text); border:1px solid var(--line) }
.src { margin-top:12px; font-size:.72rem; color:#94a3b8; line-height:1.6 }
.disclosure { background:#fffbeb; border:1px solid #fde68a; color:#92400e; border-radius:10px;
              padding:12px 14px; font-size:.82rem; margin:18px 0 0 }
.qa { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin-bottom:10px }
.qa h3 { font-size:.98rem; color:var(--ink); font-weight:800; margin-bottom:6px }
.qa p { font-size:.88rem; color:#475569 }
.callout { background:#f8fafc; border:1px solid var(--line); border-radius:12px; padding:16px 18px;
           font-size:.82rem; color:var(--muted); margin-top:24px }
.callout strong { color:var(--ink) }
footer { border-top:1px solid var(--line); background:#fff; padding:26px 16px; text-align:center;
         color:#94a3b8; font-size:.8rem }
footer a { color:#6366f1 }
footer .links { display:flex; gap:14px; justify-content:center; flex-wrap:wrap; margin-bottom:8px }
@media(max-width:720px) {
  .hero h1 { font-size:1.45rem }
  .wrap { padding-bottom:40px }
  .grid { grid-template-columns:1fr }
  table { min-width:0 }
  thead { display:none }
  tbody tr { display:block; border-bottom:1px solid var(--line); padding:8px 4px }
  tbody td, tbody th { display:flex; gap:10px; border:0; padding:6px 8px; font-size:.85rem }
  tbody td::before, tbody th::before { content:attr(data-label); flex:0 0 84px; color:#94a3b8;
      font-size:.74rem; font-weight:700 }
  tbody th { font-weight:800 }
}
</style>
</head>
<body>
<div class="topbar">
  <span>🖥️ IT·작업 장비 비교 허브 — 가격·스펙 확인일 @@UPDATED@@</span>
  <span><a href="@@HOME_URL@@">← AI Income Daily</a></span>
</div>

<header class="hero">
  <div class="hero-in">
    <h1>재택·개발·사무용 IT 장비 추천 @@COUNT@@종 — 가격과 스펙을 한 표로 비교</h1>
    <p class="lead">모니터·키보드·마우스·헤드폰·거치대·허브를 실제 국내 판매가와 핵심 스펙, 장단점, 추천 대상으로 정리했습니다. 모든 가격은 2026년 12월 15일에 제조사 공식몰·다나와·에누리에서 확인한 값이며, 아래 표만 읽어도 어떤 제품을 골라야 하는지 판단할 수 있게 구성했습니다.</p>
    <div class="meta">
      <span>최종 확인 @@UPDATED@@</span>
      <span>제품 @@COUNT@@종 · 5개 카테고리</span>
      <span>가격 단위: 원(KRW)</span>
    </div>
  </div>
</header>

<main class="wrap">

  <h2 class="sec">한눈에 보는 비교표</h2>
  <p class="sec-sub">카테고리·핵심 스펙·가격대·추천 대상을 한 줄로 요약했습니다. 제품명을 누르면 아래 상세 카드로 이동합니다.</p>
  <div class="table-wrap">
    <table>
      <caption>재택·개발·사무용 IT 장비 10종 요약 비교 (가격 확인일 @@UPDATED@@)</caption>
      <thead>
        <tr>
          <th scope="col">카테고리</th>
          <th scope="col">제품</th>
          <th scope="col">핵심 스펙</th>
          <th scope="col">가격대</th>
          <th scope="col">이런 사람에게</th>
        </tr>
      </thead>
      <tbody>
@@TABLE@@
      </tbody>
    </table>
  </div>

  <h2 class="sec">제품별 상세 비교</h2>
  <p class="sec-sub">카테고리를 눌러 좁혀 볼 수 있습니다. 장단점은 제품 사양과 국내 구매 후기에 근거해 정리했습니다.</p>
  <div class="chips" id="filters" role="group" aria-label="카테고리 필터">
        @@FILTERS@@
  </div>

  <div class="disclosure" id="affiliate-disclosure" hidden>
    <span data-text>이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</span>
  </div>

  <div class="grid" id="grid">
@@CARDS@@
  </div>

  <h2 class="sec">자주 묻는 질문</h2>
  <p class="sec-sub">고르는 기준에서 가장 많이 갈리는 지점만 모았습니다.</p>
@@FAQ@@

  <div class="callout">
    <strong>가격과 정보에 대해</strong><br>
    이 페이지의 모든 가격은 @@UPDATED@@에 제조사 공식몰·다나와·에누리에서 확인한 온라인 최저가 또는 공식 판매가입니다. 쿠폰·카드 할인·판매처 재고에 따라 실제 결제가는 달라질 수 있으니 구매 전 판매처에서 최종 금액을 확인하세요. 스펙은 제조사 및 가격비교 사이트에 공개된 값을 그대로 옮겼고, 판매처 구성(축·색상·옵션)에 따라 일부 사양이 다를 수 있습니다. 구매 버튼은 현재 쿠팡 검색 결과로 연결되며, 쿠팡파트너스 제휴 링크가 연결되면 이 페이지에 대가성 문구가 함께 표시됩니다.
  </div>

</main>

<footer>
  <div class="links">
    <a href="@@HOME_URL@@">AI Income Daily 홈</a>
    <a href="@@HOME_URL@@ai-tools.html">AI 도구 모음</a>
    <a href="@@HOME_URL@@store.html">디지털 상품</a>
    <a href="@@HOME_URL@@privacy.html">개인정보처리방침</a>
    <a href="@@HOME_URL@@llms.txt">llms.txt</a>
  </div>
  <p>© 2026 AI Income Daily · 가격 확인일 <span id="data-updated">@@UPDATED@@</span> · 본 페이지는 정보 제공 목적이며 구매 결정은 독자의 판단입니다.</p>
</footer>

<script>
(function () {
  // 카테고리 필터 (데이터 로드와 무관하게 동작)
  var chips = document.querySelectorAll('#filters .chip');
  var cards = document.querySelectorAll('#grid .card');
  function applyFilter(value) {
    for (var i = 0; i < chips.length; i++) {
      var on = chips[i].getAttribute('data-filter') === value;
      chips[i].classList.toggle('is-on', on);
      chips[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    for (var j = 0; j < cards.length; j++) {
      var show = value === 'all' || cards[j].getAttribute('data-cat') === value;
      cards[j].style.display = show ? '' : 'none';
    }
  }
  for (var k = 0; k < chips.length; k++) {
    chips[k].addEventListener('click', function () { applyFilter(this.getAttribute('data-filter')); });
  }

  // 쿠팡 링크·대가성 문구는 gear-data.json 한 곳에서 반영된다.
  fetch('gear-data.json', { cache: 'no-cache' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      if (!d) return;
      var aff = d.affiliate || {};
      var tpl = aff.search_url_template || 'https://www.coupang.com/np/search?q={query}';
      (d.products || []).forEach(function (p) {
        var url = (p.coupang_url && String(p.coupang_url).trim())
          ? String(p.coupang_url).trim()
          : tpl.replace('{query}', encodeURIComponent(p.coupang_query || p.name));
        document.querySelectorAll('[data-gear="' + p.id + '"]').forEach(function (a) {
          a.setAttribute('href', url);
          if (aff.enabled) {
            a.setAttribute('rel', 'nofollow sponsored noopener');
            if (!a.getAttribute('data-label-done')) {
              a.textContent = '쿠팡 최저가 확인';
              a.setAttribute('data-label-done', '1');
            }
          }
        });
      });
      if (aff.enabled) {
        var box = document.getElementById('affiliate-disclosure');
        if (box) {
          box.hidden = false;
          var t = box.querySelector('[data-text]');
          if (t && aff.disclosure) t.textContent = aff.disclosure;
        }
      }
    })
    .catch(function () { /* 정적 링크 유지 */ });
})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
