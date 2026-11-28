\# yoshinoya-api



> Unofficial Python wrapper for the Yoshinoya official app API.



非公式の吉野家アプリAPIラッパーです。吉野家公式アプリが利用するエンドポイントをPythonから扱えるようにします。



\*\*このプロジェクトは吉野家および関連会社とは一切関係ありません。自己責任でご利用ください。\*\*



\## ⚠️ 免責事項



\- 本ライブラリは\*\*教育・研究目的\*\*で公開されています。

\- 吉野家の利用規約では、アプリを構成するプログラムの複製・開示が禁止されています。本ライブラリはアプリのコードを複製したものではなく、公開されている通信プロトコルを観測・再実装したものです。

\- 本ライブラリの使用によって生じたいかなる損害についても、作者は責任を負いません。

\- APIの仕様は予告なく変更される可能性があります。



\## 機能



\- フィード取得 (`/api/feeds`)

\- クーポン取得 (`/api/coupons`) + CODABARバーコード生成

\- メニュー取得 (`/api/menus`)

\- 店舗一覧取得 (`/api/stores`)

\- アカウント取得・更新 (`/api/account`)

\- 利用規約取得 (`/yos/eula`)

\- 引き継ぎコード発行・メール送信・引き継ぎ実行 (`/yos/migrations/`)



\## インストール



```bash

pip install requests zxing-cpp pillow

```



\## 使い方



\## 使い方



```python

from main import (

&#x20;   YoshinoyaAPI,

&#x20;   render\_coupon\_barcode,

&#x20;   summarize\_coupon,

&#x20;   summarize\_menu,

&#x20;   \_extract\_handover\_code,

&#x20;   MENU\_CATEGORIES,

)



\# セッション開始 (auth\_token / api\_token は自動生成・自動取得)

api = YoshinoyaAPI.new\_session(

&#x20;   uuid="your\_android\_id",

&#x20;   ad\_uid="your\_advertising\_id",

)

print("auth\_token:", api.auth\_token)

print("api\_token:", api.api\_token)



\# --- フィード ---

feeds = api.get\_feeds(page=0)

for row in feeds.get("feeds", {}).get("rows", \[]):

&#x20;   print("\[feed]", row\["title"], row\["action\_url"])



\# --- クーポン + バーコード生成 ---

coupons = api.get\_coupons().get("coupons", \[])

for c in coupons:

&#x20;   info = summarize\_coupon(c)

&#x20;   print("\[coupon]", info\["name"], info\["barcode\_value"], info\["discount"])

&#x20;   render\_coupon\_barcode(c, path=f"coupon\_{info\['id']}")



\# --- メニュー (単一カテゴリ) ---

gyudon = api.get\_menus(category\_id=3)

for m in gyudon.get("menus", \[]):

&#x20;   s = summarize\_menu(m)

&#x20;   print("\[menu]", s\["name"], s\["price"], s\["sizes"])



\# --- メニュー (全カテゴリ一括) ---

all\_menus = api.get\_all\_menus()

for cid, menus in all\_menus.items():

&#x20;   print("\[category]", MENU\_CATEGORIES.get(cid, cid), len(menus), "件")



\# --- 店舗一覧 ---

stores = api.get\_stores()

print("\[stores]", len(stores.get("stores", \[])), "件")



\# --- アカウント取得 ---

acc = api.get\_account()

print("\[account]", acc.get("customer\_id"), acc.get("app\_customer\_display\_id"))



\# --- アカウント更新 ---

updated = api.update\_account(

&#x20;   birthday="1990-01-01",

&#x20;   gender=1,

&#x20;   postal\_code="1000005",

)

print("\[updated]", updated)



\# --- トークン再取得 ---

api.fetch\_auth\_token()



\# --- 利用規約 ---

eula\_html = api.get\_eula()

print("\[eula]", len(eula\_html), "bytes")



\# --- 引き継ぎコード発行 ---

api.get\_migration\_code\_form()

api.create\_migration\_code(password="pass1234")

code\_html = api.get\_migration\_code()

code = \_extract\_handover\_code(code\_html)

print("\[handover\_code]", code)



\# --- 引き継ぎコードをメール送信 ---

api.send\_migration\_code\_email("user@example.com")

api.get\_code\_notification\_completed()



\# --- 他端末で引き継ぎ実行 ---

api.get\_take\_over\_form()

api.take\_over(code=code, password="pass1234")

api.get\_take\_over\_completed()

```

\## 認証について



\- `auth\_token` は `MD5(uuid + "ymjph0Ih")` で自動生成されます。

\- `api\_token` は `GET /api/account` のレスポンスから自動取得されます。

\- 固定の認証情報はコードに含まれていません。



\## 依存関係



\- `requests`

\- `zxing-cpp`

\- `pillow`



\## ライセンス



MIT License



