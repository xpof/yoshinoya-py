from __future__ import annotations

import hashlib
import re
from typing import Any, Optional

import requests


class YoshinoyaAPIError(Exception):
    def __init__(self, status_code: int, message: str, body: Optional[str] = None):
        super().__init__(f"[{status_code}] {message}")
        self.status_code = status_code
        self.body = body


MENU_CATEGORIES = {
    2: "期間限定",
    3: "牛丼",
    4: "牛丼・麺セット",
    5: "吉野家の丼",
    6: "から揚げ",
    7: "定食",
    9: "カレー",
}


def generate_auth_token(uuid: str) -> str:
    return hashlib.md5((uuid + "ymjph0Ih").encode("utf-8")).hexdigest()


def _extract_csrf_token(html: str) -> str:
    m = re.search(r'name="authenticity_token"\s+value="([^"]+)"', html)
    if not m:
        m = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    if not m:
        raise YoshinoyaAPIError(0, "csrf token not found in HTML")
    return m.group(1)


def _extract_handover_code(html: str) -> Optional[str]:
    m = re.search(r'id="copyTextHandoverCode"[^>]*value="([0-9a-fA-F]+)"', html)
    if m:
        return m.group(1).lower()
    m = re.search(r'([0-9a-fA-F]{4})\s*-\s*([0-9a-fA-F]{4})\s*-\s*([0-9a-fA-F]{4})\s*-\s*([0-9a-fA-F]{4})', html)
    if m:
        return "".join(m.groups()).lower()
    return None


def coupon_barcode_value(coupon: dict[str, Any]) -> str:
    return "C" + str(coupon.get("no", "")) + "D"


def render_coupon_barcode(
    coupon: dict[str, Any],
    path: str = "coupon_barcode",
    scale: int = 4,
) -> str:
    import zxingcpp
    from PIL import Image

    data = coupon_barcode_value(coupon)
    barcode = zxingcpp.create_barcode(data, zxingcpp.BarcodeFormat.Codabar)
    img = barcode.to_image(scale=scale)
    out_path = f"{path}.png"
    Image.fromarray(img).save(out_path)
    return out_path


class YoshinoyaAPI:
    BASE = "https://api.app4.yoshinoya.com"

    def __init__(
        self,
        uuid: str,
        ad_uid: str,
        auth_token: Optional[str] = None,
        app_version: str = "4.7.0",
        timeout: float = 15.0,
        api_token: Optional[str] = None,
    ):
        self.uuid = uuid
        self.ad_uid = ad_uid
        self.auth_token = auth_token or generate_auth_token(uuid)
        self.app_version = app_version
        self.timeout = timeout
        self.api_token = api_token
        self.session = requests.Session()

    @classmethod
    def new_session(
        cls,
        uuid: str,
        ad_uid: str,
        app_version: str = "4.7.0",
        timeout: float = 15.0,
    ) -> "YoshinoyaAPI":
        api = cls(uuid=uuid, ad_uid=ad_uid, app_version=app_version, timeout=timeout)
        api.get_account()
        return api

    def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str],
        params: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
        data: Optional[dict[str, Any]] = None,
    ) -> Any:
        url = self.BASE + path
        resp = self.session.request(
            method, url, headers=headers, params=params,
            json=json_body, data=data, timeout=self.timeout,
        )
        if resp.status_code >= 400:
            raise YoshinoyaAPIError(resp.status_code, resp.reason, resp.text)
        ctype = resp.headers.get("content-type", "")
        if "application/json" in ctype:
            return resp.json()
        return resp.text

    def get_feeds(self, page: int = 0) -> dict[str, Any]:
        if self.api_token is None:
            self.get_account()
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "x-api-token": self.api_token,
            "accept-encoding": "gzip",
        }
        return self._request("GET", "/api/feeds", headers=headers, params={"p": page})

    def get_coupons(self) -> dict[str, Any]:
        if self.api_token is None:
            self.get_account()
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "x-api-token": self.api_token,
            "accept-encoding": "gzip",
        }
        return self._request("GET", "/api/coupons", headers=headers)

    def get_menus(self, category_id: int) -> dict[str, Any]:
        if self.api_token is None:
            self.get_account()
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "x-api-token": self.api_token,
            "accept-encoding": "gzip",
        }
        return self._request(
            "GET", "/api/menus", headers=headers,
            params={"category_id": category_id},
        )

    def get_all_menus(self) -> dict[int, list[dict[str, Any]]]:
        out: dict[int, list[dict[str, Any]]] = {}
        for cid in MENU_CATEGORIES:
            try:
                out[cid] = self.get_menus(cid).get("menus", [])
            except YoshinoyaAPIError:
                out[cid] = []
        return out

    def get_stores(self) -> dict[str, Any]:
        if self.api_token is None:
            self.get_account()
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "x-api-token": self.api_token,
            "accept-encoding": "gzip",
        }
        return self._request("GET", "/api/stores", headers=headers)

    def get_account(
        self,
        *,
        uuid: Optional[str] = None,
        ad_uid: Optional[str] = None,
        auth_token: Optional[str] = None,
    ) -> dict[str, Any]:
        uuid = uuid or self.uuid
        ad_uid = ad_uid or self.ad_uid
        auth_token = auth_token or self.auth_token
        if not (uuid and ad_uid and auth_token):
            raise ValueError("uuid / ad_uid / auth_token が必要です")
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "accept-encoding": "gzip",
        }
        data = self._request(
            "GET", "/api/account", headers=headers,
            params={"uuid": uuid, "ad_uid": ad_uid, "auth_token": auth_token},
        )
        if isinstance(data, dict) and data.get("api_token"):
            self.api_token = data["api_token"]
            self.session.cookies.set("http_token", self.api_token)
            self.session.cookies.set("http_x_app_version", self.app_version)
        return data

    def update_account(
        self,
        *,
        auth_token: Optional[str] = None,
        uuid: Optional[str] = None,
        birthday: Optional[str] = None,
        gender: Optional[int] = None,
        postal_code: Optional[str] = None,
    ) -> dict[str, Any]:
        auth_token = auth_token or self.auth_token
        uuid = uuid or self.uuid
        if not (auth_token and uuid):
            raise ValueError("auth_token / uuid が必要です")
        body: dict[str, Any] = {"auth_token": auth_token, "uuid": uuid}
        if birthday is not None:
            body["birthday"] = birthday
        if gender is not None:
            body["gender"] = gender
        if postal_code is not None:
            body["postal_code"] = postal_code
        headers = {
            "x-app-version": self.app_version,
            "user-agent": "ANDROID/12/Pixel 6 Pro/ysn_app",
            "content-type": "application/json; charset=UTF-8",
            "accept-encoding": "gzip",
        }
        return self._request("PUT", "/api/account", headers=headers, json_body=body)

    def get_eula(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request("GET", "/yos/eula", headers=headers)

    def fetch_auth_token(self) -> dict[str, Any]:
        return self.get_account()

    def get_migration_code_form(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request("GET", "/yos/migrations/codes/new", headers=headers)

    def create_migration_code(
        self, password: str, password_confirmation: Optional[str] = None
    ) -> str:
        html = self.get_migration_code_form()
        csrf = _extract_csrf_token(html)
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        data = {
            "utf8": "✓",
            "authenticity_token": csrf,
            "password": password,
            "password_confirmation": password_confirmation or password,
            "commit": "パスワード設定",
        }
        return self._request("POST", "/yos/migrations/codes", headers=headers, data=data)

    def get_migration_code(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request("GET", "/yos/migrations/codes", headers=headers)

    def get_code_notification_form(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request("GET", "/yos/migrations/code_notifications/new", headers=headers)

    def send_migration_code_email(self, email: str) -> str:
        html = self.get_code_notification_form()
        csrf = _extract_csrf_token(html)
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        data = {
            "utf8": "✓",
            "authenticity_token": csrf,
            "email": email,
            "commit": "引き継ぎコード送信",
        }
        return self._request(
            "POST", "/yos/migrations/code_notifications", headers=headers, data=data
        )

    def get_code_notification_completed(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request(
            "GET", "/yos/migrations/code_notifications/completed", headers=headers
        )

    def get_take_over_form(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request("GET", "/yos/migrations/take_overs/new", headers=headers)

    def take_over(self, code: str, password: str) -> str:
        html = self.get_take_over_form()
        csrf = _extract_csrf_token(html)
        code = code.replace("-", "").lower()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        data = {
            "utf8": "✓",
            "authenticity_token": csrf,
            "code": code,
            "password": password,
            "commit": "引き継ぐ",
        }
        return self._request("POST", "/yos/migrations/take_overs", headers=headers, data=data)

    def get_take_over_completed(self) -> str:
        if self.api_token is None:
            self.get_account()
        headers = {
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6 Pro Build/SP1A.210812.016.C2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/104.0.5112.69 Mobile Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "from-app": "1",
            "x-ysn-app": "android",
            "x-app-version": self.app_version,
            "token": self.api_token,
            "content-type": "application/x-www-form-urlencoded",
            "x-requested-with": "com.yoshinoya.android.yoshinoya_official",
            "sec-fetch-site": "none",
            "sec-fetch-mode": "navigate",
            "sec-fetch-user": "?1",
            "sec-fetch-dest": "document",
            "accept-encoding": "gzip, deflate",
            "accept-language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        }
        return self._request(
            "GET", "/yos/migrations/take_overs/completed", headers=headers
        )


def summarize_menu(menu: dict[str, Any]) -> dict[str, Any]:
    sizes = []
    for row in menu.get("formatted_text", []):
        label, price, kcal = (row + ["", "", ""])[:3]
        sizes.append({"size": label or "単一", "price": price, "kcal": kcal or None})
    return {
        "id": menu.get("id"),
        "name": menu.get("name"),
        "price": menu.get("price"),
        "sizes": sizes,
        "eatin": menu.get("menu_option", {}).get("eatin"),
        "takeout": menu.get("menu_option", {}).get("takeout"),
        "categories": [c["app_menu_category_name"] for c in menu.get("categories", [])],
        "image_url": menu.get("image_url"),
        "description": menu.get("description"),
        "takeout_prices": menu.get("takeout_price_list", []),
    }


def summarize_coupon(coupon: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": coupon.get("id"),
        "name": coupon.get("name"),
        "no": coupon.get("no"),
        "barcode_value": coupon_barcode_value(coupon),
        "discount": coupon.get("price_to"),
        "desc": coupon.get("desc"),
        "image_url": coupon.get("image_url"),
    }