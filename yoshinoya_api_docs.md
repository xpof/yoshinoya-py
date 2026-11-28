

# 吉野家APIの取り扱いに関するAPIドキュメント。

## 1. 対象ドメイン

本ライブラリが通信するドメインは以下に限定される。

- `api.app4.yoshinoya.com`

このドメインは吉野家公式アプリのAPIサーバーである。


## 2. 認証情報の取り扱い

### 2.1 uuid (Android ID)

- 端末固有の `Settings.System.ANDROID_ID` に相当する値。
- アプリの `AccountManager` は `SharedPreferences("account")` に `"uuid"` キーで保存する。
- **この値をリポジトリにコミットしないこと。**

### 2.2 ad_uid (Advertising ID)

- Google Advertising ID (`AdvertisingIdClient.getAdvertisingInfo().getId()`) に相当する値。
- 端末ごとに異なり、ユーザーがリセット可能。
- **この値をリポジトリにコミットしないこと。**

### 2.3 auth_token

- `MD5(uuid + "ymjph0Ih")` で生成される。
- `uuid` から決定論的に導出されるため、`uuid` が漏れれば `auth_token` も再現可能。
- **`uuid` と同様に機密情報として扱うこと。**

### 2.4 api_token

- `GET /api/account` のレスポンスに含まれる `api_token` フィールドから取得する。
- 形式は `<uuid>_9700052` のような文字列。
- **この値をリポジトリにコミットしないこと。**

### 2.5 セッションクッキー

- 引き継ぎ系 (`/yos/migrations/`) では `http_token` クッキーが必要。
- `requests.Session` が自動管理するが、ログに出力しないこと。

## 3. エンドポイント一覧

| Method | Path | 認証 | 備考 |
|---|---|---|---|
| GET | `/api/feeds?p=N` | x-api-token | トップ広告・フィード |
| GET | `/api/coupons` | x-api-token | クーポン一覧 |
| GET | `/api/menus?category_id=N` | x-api-token | カテゴリ別メニュー |
| GET | `/api/stores` | x-api-token | 店舗一覧 |
| GET | `/api/account` | クエリ (uuid, ad_uid, auth_token) | api_token払い出し |
| PUT | `/api/account` | JSON body | プロフィール更新 |
| GET | `/yos/eula` | tokenヘッダー | 利用規約 |
| GET | `/yos/migrations/codes/new` | tokenヘッダー | パスワード設定フォーム |
| POST | `/yos/migrations/codes` | tokenヘッダー + CSRF | 引き継ぎコード発行 |
| GET | `/yos/migrations/codes` | tokenヘッダー | 引き継ぎコード表示 |
| GET | `/yos/migrations/code_notifications/new` | tokenヘッダー | メール入力フォーム |
| POST | `/yos/migrations/code_notifications` | tokenヘッダー + CSRF | メール送信 |
| GET | `/yos/migrations/take_overs/new` | tokenヘッダー | 引き継ぎフォーム |
| POST | `/yos/migrations/take_overs` | tokenヘッダー + CSRF | 引き継ぎ実行 |

## 4. バーコード生成

- クーポンのバーコード値は `"C" + no + "D"`。
- 形式は **CODABAR** (`EnumC1544e.CODABAR`)。
- 生成には ZXing の CodabarWriter 相当の処理を使用 (`zxing-cpp`)。
- 生成したバーコードが実際のPOSで読める保証はない。アプリと同じ形式・値を使用しているが、店舗のスキャナ設定に依存する。

## 5. 禁止事項

以下は行わないこと。

- 取得したデータの再配布・販売
- 高頻度アクセスによるサーバー負荷
- ステージング環境へのアクセス
- 認証情報の公開リポジトリへのコミット
- 本ライブラリを用いた営利目的のサービス提供

