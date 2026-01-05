import os
import sqlite3
import json
import io
import re
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file

from google import genai
from google.genai import types

from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, Image
)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# =====================================================
# 基本設定
# =====================================================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__, 
            template_folder=os.path.join(BASE_DIR, "templates"),
            static_folder=os.path.join(BASE_DIR, "static"))

DB_PATH = os.path.join(BASE_DIR, "database", "trade_portal.db")
FONT_PATH = os.path.join(BASE_DIR, "fonts", "NotoSansJP.ttf")
LOGO_PATH = os.path.join(BASE_DIR, "static", "logo.png")

# =====================================================
# フォント登録（日本語PDF用）
# =====================================================
PDF_FONT = "Helvetica"
if os.path.exists(FONT_PATH):
    try:
        pdfmetrics.registerFont(TTFont("NotoSansJP", FONT_PATH))
        PDF_FONT = "NotoSansJP"
        print(f"✅ Font registered: {FONT_PATH}")
    except Exception as e:
        print(f"⚠️ Font registration failed: {e}")
else:
    print(f"⚠️ Font not found at {FONT_PATH}. Japanese text may fail in PDF.")

# =====================================================
# Gemini API 設定
# =====================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# 判定結果の一時保持用メモリ
judgment_history = {}

# =====================================================
# ヘルパー関数
# =====================================================
def get_db_product(jan):
    if not os.path.exists(DB_PATH):
        print(f"⚠️ DB not found: {DB_PATH}")
        return None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.cursor().execute("SELECT * FROM product_master WHERE jan = ?", (jan,)).fetchone()
    conn.close()
    return row

def safe_json_loads(text):
    """AIの出力からJSON部分を安全に抽出してデコードする"""
    try:
        # まずそのまま試す
        return json.loads(text)
    except Exception:
        # マークダウンタグ等を除去
        text = re.sub(r"```json|```", "", text).strip()
        # 最初の { から 最後の } までを抽出
        match = re.search(r"\{.*\}", text, re.S)
        if match:
            return json.loads(match.group())
        raise ValueError("JSON parse failed")

# =====================================================
# Routes
# =====================================================
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/get_product", methods=["POST"])
def api_get_product():
    data = request.json or {}
    p = get_db_product(data.get("jan"))
    if not p:
        return jsonify({"status": "none"})
    return jsonify({
        "status": "success",
        "name": p["name_jp"],
        "ingredients": p["ingredients"]
    })

@app.route("/judge", methods=["POST"])
def judge():
    data = request.json or {}
    jan = data.get("jan")
    country = data.get("country")

    product = get_db_product(jan)
    ingredients = product["ingredients"] if product else "原材料不明"
    current_hs = product["hs_code"] if product else "None"

    prompt = f"""You are a food regulatory expert.
Target Country: {country}
Ingredients: {ingredients}

Output ONLY valid JSON in this format:
{{
  "status": "PASS" | "FAIL" | "CHECK",
  "overall_reason": "Summary in Japanese",
  "details": [
    {{
      "ingredient": "string",
      "judgment": "PASS" | "FAIL",
      "regulation": "Law Ref",
      "remark": "[EN Regulation text]\\n[JP Explanation]"
    }}
  ],
  "needs_correction": boolean,
  "suggested_hscode": "string"
}}
"""

    try:
        response = client.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json")
        )
        
        raw_data = safe_json_loads(response.text)
        
        # UI向け正規化
        ui_result = {
            "status": raw_data.get("status", "CHECK"),
            "overall_reason": raw_data.get("overall_reason", "判定完了"),
            "details": raw_data.get("details", []),
            "needs_correction": raw_data.get("needs_correction", False),
            "suggested_hscode": raw_data.get("suggested_hscode", ""),
            "current_hscode": current_hs,
            "jan": jan,
            "product_name": product["name_jp"] if product else "Product"
        }

        # PDF用にメモリへ保存
        judgment_history[f"{jan}_{country}"] = {"data": ui_result}
        
        return jsonify(ui_result)

    except Exception as e:
        print(f"❌ ERROR in /judge: {e}")
        return jsonify({"status": "ERROR", "overall_reason": str(e)}), 500

@app.route("/export_pdf")
def export_pdf():
    jan = request.args.get("jan")
    country = request.args.get("country")
    key = f"{jan}_{country}"
    
    if key not in judgment_history:
        return "No Data", 404
        
    data = judgment_history[key]["data"]
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
    elements = []
    
    # ロゴ
    if os.path.exists(LOGO_PATH):
        elements.append(Image(LOGO_PATH, width=40*mm, height=12*mm))
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("T", fontName=PDF_FONT, fontSize=18, textColor=colors.navy, spaceAfter=20)
    normal_style = ParagraphStyle("N", fontName=PDF_FONT, fontSize=10, leading=12)
    
    elements.append(Paragraph(f"Export Compliance Report: {country}", title_style))
    elements.append(Paragraph(f"Product: {data.get('product_name')} (JAN: {jan})", normal_style))
    elements.append(Spacer(1, 15))

    # テーブル
    table_data = [["成分", "判定", "法的根拠", "具体的条文（日英）"]]
    for item in data.get("details", []):
        table_data.append([
            item.get("ingredient"),
            item.get("judgment"),
            item.get("regulation"),
            Paragraph(item.get("remark", "").replace("\n", "<br/>"), normal_style)
        ])

    table = Table(table_data, colWidths=[30*mm, 15*mm, 30*mm, 100*mm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), PDF_FONT),
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("BACKGROUND", (0,0), (-1,0), colors.navy),
        ("TEXTCOLOR", (0,0), (-1,0), colors.whitesmoke),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f"Compliance_Report_{jan}.pdf")

# =====================================================
# 起動設定
# =====================================================
if __name__ == "__main__":
    # RenderはPORT環境変数を使用するため対応
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)