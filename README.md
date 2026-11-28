
## [+] -> Api Docs https://github.com/xpof/yoshinoya-py/blob/main/yoshinoya_api_docs.md
## [+] -> 配布しているid https://github.com/xpof/yoshinoya-py/blob/main/id.json
---
# yoshinoya-api

> Unofficial Python wrapper for the Yoshinoya official app API.

非公式の吉野家アプリAPIラッパーです。吉野家公式アプリが利用するエンドポイントをPythonから扱えるようにします。

**このプロジェクトは吉野家および関連会社とは一切関係ありません。自己責任でご利用ください。**

## ⚠️ 免責事項

- 本ライブラリは**教育・研究目的**で公開されています。
- 吉野家の利用規約では、アプリを構成するプログラムの複製・開示が禁止されています。本ライブラリはアプリのコードを複製したものではなく、公開されている通信プロトコルを観測・再実装したものです。
- 本ライブラリの使用によって生じたいかなる損害についても、作者は責任を負いません。
- APIの仕様は予告なく変更される可能性があります。

## 機能

- フィード取得 (`/api/feeds`)
- クーポン取得 (`/api/coupons`) + CODABARバーコード生成
- メニュー取得 (`/api/menus`)
- 店舗一覧取得 (`/api/stores`)
- アカウント取得・更新 (`/api/account`)
- 利用規約取得 (`/yos/eula`)
- 引き継ぎコード発行・メール送信・引き継ぎ実行 (`/yos/migrations/`)

## インストール

```bash
pip install requests zxing-cpp pillow
```


## 使い方

```python
from main import (
    YoshinoyaAPI,
    render_coupon_barcode,
    summarize_coupon,
    summarize_menu,
    _extract_handover_code,
    MENU_CATEGORIES,
)

# セッション開始 (auth_token / api_token は自動生成・自動取得)
api = YoshinoyaAPI.new_session(
    uuid="aa626eab661e0840",
    ad_uid="0af6d163-ae61-4338-99e5-3a66854cf47e",
)
print("auth_token:", api.auth_token)
print("api_token:", api.api_token)

# --- フィード ---
feeds = api.get_feeds(page=0)
for row in feeds.get("feeds", {}).get("rows", []):
    print("[feed]", row["title"], row["action_url"])

# --- クーポン + バーコード生成 ---
coupons = api.get_coupons().get("coupons", [])
for c in coupons:
    info = summarize_coupon(c)
    print("[coupon]", info["name"], info["barcode_value"], info["discount"])
    render_coupon_barcode(c, path=f"coupon_{info['id']}")

# --- メニュー (単一カテゴリ) ---
gyudon = api.get_menus(category_id=3)
for m in gyudon.get("menus", []):
    s = summarize_menu(m)
    print("[menu]", s["name"], s["price"], s["sizes"])

# --- メニュー (全カテゴリ一括) ---
all_menus = api.get_all_menus()
for cid, menus in all_menus.items():
    print("[category]", MENU_CATEGORIES.get(cid, cid), len(menus), "件")

# --- 店舗一覧 ---
stores = api.get_stores()
print("[stores]", len(stores.get("stores", [])), "件")

# --- アカウント取得 ---
acc = api.get_account()
print("[account]", acc.get("customer_id"), acc.get("app_customer_display_id"))

# --- アカウント更新 ---
updated = api.update_account(
    birthday="1990-01-01",
    gender=1,
    postal_code="1000005",
)
print("[updated]", updated)

# --- トークン再取得 ---
api.fetch_auth_token()

# --- 利用規約 ---
eula_html = api.get_eula()
print("[eula]", len(eula_html), "bytes")

# --- 引き継ぎコード発行 ---
api.get_migration_code_form()
api.create_migration_code(password="pass1234")
code_html = api.get_migration_code()
code = _extract_handover_code(code_html)
print("[handover_code]", code)

# --- 引き継ぎコードをメール送信 ---
api.send_migration_code_email("user@example.com")
api.get_code_notification_completed()

# --- 他端末で引き継ぎ実行 ---
api.get_take_over_form()
api.take_over(code=code, password="pass1234")
api.get_take_over_completed()
```
## 認証について

- `auth_token` は `MD5(uuid + "ymjph0Ih")` で自動生成されます。
- `api_token` は `GET /api/account` のレスポンスから自動取得されます。
- 固定の認証情報はコードに含まれていません。

## 依存関係

- `requests`
- `zxing-cpp`
- `pillow`

## ライセンス

MIT License
