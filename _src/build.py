#!/usr/bin/env python3
"""記事ページを組み立てるスクリプト。

使い方: python3 _src/build.py
- _src/articles/*.html（本文）から articles/<名前>.html と articles/index.html を作る
- 本文の {{AFF:キー}} は下の AFF のURLに置き換わる
- もしもアフィリエイトの提携が通ったら、AFF のURLを「もしもの広告リンク」に書き換えて再実行する
（「_」で始まるフォルダはGitHub Pagesでは公開されない）
"""
import html
import json
import pathlib
import re
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_src" / "articles"
OUT = ROOT / "articles"
SITE = "https://kaizen-01sec.github.io"
SITE_NAME = "0.1秒の改善職人｜年収アップの抜け道"

# 提携前は公式サイトへの通常リンク。提携後にもしもの広告リンクへ差し替える。
AFF = {
    "internetacademy": "https://www.internetacademy.jp/",
    "internetacademy_ai": "https://www.internetacademy.jp/course/business/chair_generative_ai_utl.html",
    "studying_itpassport": "https://studying.jp/itpassport/",
    "studying_boki": "https://studying.jp/boki/",
    "studying_shindanshi": "https://studying.jp/shindanshi/",
}

# 楽天市場（もしも経由・提携済み 2026-12-09）。特定の本ではなく検索結果へつなぐ（在庫切れでリンクが死なないように）
RAKUTEN_A_ID = "5966455"


def rakuten(keyword):
    target = "https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(keyword) + "/"
    return ("https://af.moshimo.com/af/c/click?a_id=" + RAKUTEN_A_ID +
            "&p_id=54&pc_id=54&pl_id=616&url=" + urllib.parse.quote(target, safe=""))


AFF.update({
    "rakuten_itpassport": rakuten("ITパスポート 参考書"),
    "rakuten_boki": rakuten("日商簿記3級 テキスト"),
    "rakuten_genai": rakuten("生成AI 仕事術 本"),
})

LINE_URL = "https://line.me/R/ti/p/%40402piovn"

HEAD = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜{site}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="{ogtype}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="/assets/site.css">
<script data-goatcounter="https://kaizen01sec.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</head>
<body>
<header class="site-head"><div class="in">
  <a class="logo" href="/articles/">0.1秒の改善職人</a>
  <nav><a href="/">改善タイプ診断</a><a href="/articles/">記事一覧</a><a href="/about.html">運営者情報</a></nav>
</div></header>
<main>
"""

FOOT = """</main>
<footer class="site-foot">
  <nav><a href="/">改善タイプ診断</a><a href="/articles/">記事一覧</a><a href="/about.html">運営者情報・広告ポリシー</a><a href="https://x.com/kaizen_01sec" rel="noopener">X @kaizen_01sec</a></nav>
  <div>© 2026 0.1秒の改善職人</div>
</footer>
</body>
</html>
"""

AUTHOR = """<div class="author"><b>この記事を書いた人：0.1秒の改善職人</b><br>
仕事のムダを減らして「評価に変わる数字」を作る方法を発信しています。講座の情報は公式サイトの公開情報をもとにまとめ、記事末尾に確認日と出典を載せています。料金や制度は変わることがあるので、申し込む前に必ず公式サイトで最新の情報を確認してください。</div>
"""

LINE_BOX = """<div class="box"><p class="t">自分の「伸ばしどころ」がわからない人へ</p>
<p>12問・約2分の<a href="/">改善タイプ診断</a>で、あなたの改善タイプと、明日からの一歩がわかります。結果に合わせた7日間のコツはLINEでお届けしています。</p>
<a class="btn btn-line" href="/">無料で診断してみる</a>
<p style="font-size:14px;margin-top:10px">転職の相談をしたい方はLINEで「転職相談」、チームや職場全体の改善を相談したい方は「改善相談」と送ってください。<a href="{line}" rel="noopener">LINEで友だち追加する</a></p></div>
""".format(line=LINE_URL)


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"<!--(\{.*?\})-->\s*", text, re.S)
    meta = json.loads(m.group(1))
    body = text[m.end():]
    meta["has_aff"] = "{{AFF:" in body
    # 広告ボタンのクリックをGoatCounterでイベントとして数える（例：aff-studying_boki@choose-course）
    body = re.sub(r'href="\{\{AFF:(\w+)\}\}"',
                  lambda x: f'href="{AFF[x.group(1)]}" data-goatcounter-click="aff-{x.group(1)}@{path.stem}"', body)
    body = body.replace("{{LINE_BOX}}", LINE_BOX)
    meta["slug"] = path.stem
    meta["body"] = body
    return meta


def date_ja(d):
    y, m, dd = d.split("-")
    return f"{int(y)}年{int(m)}月{int(dd)}日"


def main():
    arts = sorted((parse(p) for p in SRC.glob("*.html")), key=lambda a: a["order"])
    OUT.mkdir(exist_ok=True)
    # 診断の結果画面（/index.html）も同じ広告URLを使うので、assets/aff.js に書き出す
    (ROOT / "assets" / "aff.js").write_text(
        "// build.py が自動で作るファイル。直接書き換えず、build.py の AFF を変えて再実行する\n"
        "window.AFF = " + json.dumps(AFF, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    titles = {a["slug"]: a["title"] for a in arts}
    for a in arts:
        url = f"{SITE}/articles/{a['slug']}.html"
        rel = "".join(
            f'<li><a href="/articles/{s}.html">{html.escape(titles[s])}</a></li>'
            for s in a.get("related", []))
        page = HEAD.format(title=html.escape(a["title"]), desc=html.escape(a["description"]),
                           url=url, site=SITE_NAME, ogtype="article")
        page += "<article>\n"
        # 広告ボタン（{{AFF:…}}）がある記事は、メタの pr に関係なく必ずPR表記を出す（ステマ規制対応）
        if a.get("pr", True) or a["has_aff"]:
            page += '<p class="pr">PR　この記事はプロモーション（アフィリエイト広告）を含みます</p>\n'
        page += f"<h1>{html.escape(a['title'])}</h1>\n"
        page += f'<p class="meta">{date_ja(a["date"])} 公開・{date_ja(a["checked"])} 情報確認</p>\n'
        page += a["body"]
        page += AUTHOR
        if rel:
            page += f'<div class="related"><p class="t"><b>あわせて読みたい</b></p><ul>{rel}</ul></div>\n'
        page += "</article>\n" + FOOT
        (OUT / f"{a['slug']}.html").write_text(page, encoding="utf-8")

    items = "".join(
        f'<li><a href="/articles/{a["slug"]}.html"><span class="lt">{html.escape(a["title"])}</span>'
        f'<span class="ld">{html.escape(a["description"])}</span></a></li>\n' for a in arts)
    idx = HEAD.format(title="記事一覧", desc="年収アップにつながる学び直し講座の選び方・比較の記事一覧です。",
                      url=f"{SITE}/articles/", site=SITE_NAME, ogtype="website")
    idx += ('<h1>記事一覧</h1>\n<p>頑張っても評価が上がらない人へ、学び直しと仕事の改善で「評価に変わる数字」を作る方法をまとめています。'
            '一部の記事はアフィリエイト広告を含みます（<a href="/about.html">広告ポリシー</a>）。</p>\n')
    idx += f'<ul class="list">\n{items}</ul>\n' + FOOT
    (OUT / "index.html").write_text(idx, encoding="utf-8")
    # サイトマップ（Googleサーチコンソールに登録する）
    urls = [(f"{SITE}/", None), (f"{SITE}/articles/", None), (f"{SITE}/about.html", None)]
    urls += [(f"{SITE}/articles/{a['slug']}.html", a["checked"]) for a in arts]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append(f"  <url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"built {len(arts)} articles")


if __name__ == "__main__":
    main()
