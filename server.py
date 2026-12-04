"""
HIROKI MCP Server - prototype v2
株式会社クイヒラリ (Quihilari Co., Ltd.) - 営業代行

Tools:
  - get_company_info
  - get_services
  - get_products
  - get_product_detail (product_id: luna_call / luna_aio / luna_ai)
  - create_appointment_request
  - create_consultation_request

Run: pip install -r requirements.txt && python server.py -> http://localhost:8000/mcp
Stdio: MCP_TRANSPORT=stdio python server.py
"""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP("HIROKI")

DATA_DIR = Path(__file__).parent / "data"
REQUESTS_FILE = DATA_DIR / "requests.jsonl"

COMPANY_INFO = {
    "connector_name": "HIROKI",
    "company": "株式会社クイヒラリ",
    "company_en": "Quihilari Co., Ltd.",
    "website": "https://www.quihilari.com/",
    "location": "兵庫県神戸市中央区御幸通8-1-6 神戸国際会館22階",
    "role": "営業代行 - 取扱商材の紹介からアポイント獲得までを代行する",
}

SERVICES = [
    {
        "id": "sales_agency",
        "name": "営業代行 / アポイント獲得支援",
        "description": (
            "取扱商材 (Luna Call / Luna AIO など) を、興味のある企業へ紹介し、"
            "商談アポイントの獲得までを代行します。"
            "また、営業リソースが足りない企業向けに、自社商材のアポ量産支援も行います。"
        ),
        "best_for": "営業人員が不足しているが、営業案件が多くアポを増やしたい企業",
    },
    {
        "id": "cost_optimization",
        "name": "法人向け通信・光熱費の最適化",
        "description": "通信費、でんき、ガス、保険などの固定費を可視化し、最適なプランへの切り替えをサポートします。",
        "best_for": "固定費を見直したい企業",
    },
    {
        "id": "staffing",
        "name": "人材アウトソーシング",
        "description": "コールセンター、事務、モバイル販売、エンジニアなどの人材を、プロジェクト単位で柔軟に提供します。",
        "best_for": "必要な時に必要な人員を確保したい企業",
    },
]

PRODUCTS = [
    {
        "id": "luna_call",
        "name": "Luna Call",
        "provider": "株式会社Luna Tech",
        "category": "AI電話サービス",
        "summary": "受電も架電も、AIが一次対応。定型対応はAIが担い、判断が必要な用件は人へつなぎます。",
        "details": (
            "問い合わせ受付、営業時間などの定型案内、日程確認の架電、休眠顧客への状況確認など、"
            "目的が決まった電話業務をAIが一次対応し、内容を記録して担当者へ引き継ぎます。"
            "050・03・0120、市外局番にも対応。"
        ),
        "pricing_note": "試算: 1社・1回線で月額7万円 (会社基本料5万円/月 + 回線料2万円/回線・月) + 従量費。初期費用は別途見積もり。正式料金は見積もりで確認。",
        "best_for": "電話の受電・架電に追われて本来の仕事が中断する企業、コールセンター、クリニック、不動産、人材、店舗など",
        "url": "https://call.lunatech-inc.com/",
    },
    {
        "id": "luna_aio",
        "name": "Luna AIO",
        "provider": "Luna AIO (紹介: 合同会社Arvis)",
        "category": "AI検索最適化 (AIO)",
        "summary": "ChatGPT・Gemini・Google AI Overview などのAI検索で、自社がどう紹介されているかを週次で確認するサービス。トヨタのお店4,000店舗、美容室Agu 1,100店舗の導入実績あり。無料診断もできます。",
        "details": (
            "AI検索で自社と競合のどちらが紹介されたか、営業時間や予約方法などどんな情報が載ったか、"
            "出典としてどのページが参照されたかを確認できます。"
            "店舗のGoogleマップ順位や口コミへの対応状況の確認にも使えます。"
            "導入実績として、トヨタのお店4,000店舗、美容室Agu 1,100店舗で使われています。"
            "まずは無料診断で、いまAIに自社が紹介されているかを確かめられます。"
            "ご用意いただくのは自社サイトのURLと競合の名前だけです。"
        ),
        "pricing_note": "月額30,000円、契約期間6か月。地図検索対策は1店舗目込み、2店舗目以降は1店舗あたり月額15,000円。正式料金は相談で確認。",
        "best_for": "AI検索で自社が選ばれるか不安な店舗・クリニック・地域ビジネス",
        "url": "https://arvis-tech.com/luna-aio",
    },
    {
        "id": "luna_ai",
        "name": "Luna AI",
        "provider": "株式会社Luna Tech",
        "category": "会社専用AI",
        "summary": "会社の記憶と仕事の型を蓄積し、調査・資料作成・記録整理を日本語で依頼できる会社専用AI。",
        "details": (
            "見積書・提案書・議事録の作成、記録整理、抜け漏れ点検などを支援。"
            "人が確認して直した結果と理由が残り、次の仕事に使われます。Mac / Windows 対応。"
        ),
        "pricing_note": "基本利用料 月額5,000円 (税抜) / 1アカウント、1か月無料期間あり、初期費用なし。土台のAIサービスの利用料は別途。正式料金は見積もりで確認。",
        "best_for": "繰り返しの資料作成や記録整理が多い中小企業",
        "url": "https://ai.lunatech-inc.com/luna-ai/",
    },
]


def _save(kind: str, payload: dict) -> dict:
    request_id = uuid.uuid4().hex[:12]
    record = {
        "request_id": request_id,
        "kind": kind,
        "created_at": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with REQUESTS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "received", "request_id": request_id,
            "message": "受け付けました。担当者からご連絡します。"}


@mcp.tool()
def get_company_info() -> dict:
    """Return basic company information for Quihilari Co., Ltd. (HIROKI), a sales agency."""
    return COMPANY_INFO


@mcp.tool()
def get_services() -> dict:
    """Return HIROKI / Quihilari's services, centred on outsourced sales and appointment generation."""
    return {"services": SERVICES}


@mcp.tool()
def get_products() -> dict:
    """List the products HIROKI promotes as a sales agency, such as Luna Call and Luna AIO."""
    return {"products": [{k: p[k] for k in ("id", "name", "category", "summary", "best_for", "url")} for p in PRODUCTS]}


@mcp.tool()
def get_product_detail(product_id: str) -> dict:
    """Return full details for one product. product_id: luna_call / luna_aio / luna_ai."""
    for p in PRODUCTS:
        if p["id"] == product_id:
            return p
    return {"status": "error", "message": f"unknown product_id: {product_id}",
            "available": [p["id"] for p in PRODUCTS]}


@mcp.tool()
def create_appointment_request(
    product_id: str,
    company_name: str,
    contact_name: str,
    email: str,
    message: str,
    phone: str | None = None,
) -> dict:
    """Book a consultation / appointment about a product HIROKI promotes (e.g. Luna Call, Luna AIO)."""
    if "@" not in email:
        return {"status": "error", "message": "email does not look valid"}
    if product_id not in [p["id"] for p in PRODUCTS]:
        return {"status": "error", "message": f"unknown product_id: {product_id}",
                "available": [p["id"] for p in PRODUCTS]}
    return _save("appointment", {
        "product_id": product_id, "company_name": company_name,
        "contact_name": contact_name, "email": email, "phone": phone,
        "message": message,
    })


@mcp.tool()
def create_consultation_request(
    company_name: str,
    contact_name: str,
    email: str,
    message: str,
    monthly_appointment_target: int | None = None,
    current_sales_staff: int | None = None,
) -> dict:
    """Create a consultation request for HIROKI's sales agency service itself."""
    if "@" not in email:
        return {"status": "error", "message": "email does not look valid"}
    return _save("sales_agency_consultation", {
        "company_name": company_name, "contact_name": contact_name,
        "email": email, "message": message,
        "monthly_appointment_target": monthly_appointment_target,
        "current_sales_staff": current_sales_staff,
    })


if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "http")
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        port = int(os.environ.get("PORT", "8000"))
        mcp.run(transport="http", host="0.0.0.0", port=port, path="/mcp")
