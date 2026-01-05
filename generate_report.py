import datetime
from weasyprint import HTML, CSS
import jinja2

def generate_pdf_report(data):
    """
    Generates a PDF report from judgment data using WeasyPrint.
    """
    # --- 1. HTML Template ---
    # This template is self-contained with CSS.
    template_str = """
    <!DOCTYPE html>
    <html lang="ja">
    <head>
        <meta charset="UTF-8">
        <title>Regulatory Judgment Report</title>
        <style>
            @page {
                size: A4;
                margin: 1.5cm;
            }
            body {
                font-family: 'Helvetica', 'Arial', 'Hiragino Kaku Gothic ProN', 'Meiryo', sans-serif;
                font-size: 10pt;
                line-height: 1.6;
                color: #333;
            }
            h1, h2, h3, h4 {
                font-family: 'Helvetica Neue', 'Arial Black', sans-serif;
                color: #1a2b48;
                margin-bottom: 0.5em;
                font-weight: bold;
            }
            h1 { font-size: 24pt; text-align: center; border-bottom: 2px solid #1a2b48; padding-bottom: 10px; margin-bottom: 20px; }
            h2 { font-size: 16pt; border-bottom: 1px solid #ccc; padding-bottom: 5px; margin-top: 25px; }
            h3 { font-size: 12pt; color: #2c3e50; }
            
            .section {
                margin-bottom: 20px;
                padding: 15px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                background-color: #f9f9f9;
            }
            .section.english { background-color: #f0f4f8; }

            .meta-info {
                text-align: right;
                color: #777;
                font-size: 9pt;
                margin-bottom: 20px;
            }

            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
            }
            th, td {
                border: 1px solid #ccc;
                padding: 8px 10px;
                text-align: left;
                vertical-align: top;
            }
            th {
                background-color: #e9ecef;
                font-weight: bold;
            }
            
            .status { font-weight: bold; }
            .status.ok { color: #27ae60; }
            .status.ng { color: #c0392b; }
            .status.warn { color: #f39c12; }

            .label {
                display: inline-block;
                font-size: 8pt;
                font-weight: bold;
                color: white;
                padding: 2px 8px;
                border-radius: 4px;
                margin-right: 5px;
            }
            .label-en { background-color: #3498db; }
            .label-jp { background-color: #2ecc71; }
        </style>
    </head>
    <body>
        <div class="meta-info">
            Report Generated: {{ generated_at }}
        </div>

        <h1>Regulatory Judgment Report</h1>

        <!-- ==================== For Authorities (English) ==================== -->
        <div class="section english">
            <h2><span class="label label-en">For Authorities</span></h2>
            <h3>Overall Judgment</h3>
            <p>
                <strong>Status:</strong> 
                <span class="status {{ data.overall_status_en.lower() }}">
                    {{ data.overall_status_en }}
                </span>
            </p>
            
            <h3>Summary of Findings</h3>
            <table>
                <thead>
                    <tr>
                        <th>Ingredient (as labeled)</th>
                        <th>Standardized Name (EN)</th>
                        <th>Status</th>
                        <th>Legal Basis / Reference</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in data.results %}
                    <tr>
                        <td>{{ item.name }}</td>
                        <td>{{ item.en_name }}</td>
                        <td class="status {{ item.status.lower() }}">{{ item.status }}</td>
                        <td>{{ item.basis_en }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <!-- ==================== For Internal Use (Japanese) ==================== -->
        <div class="section">
            <h2><span class="label label-jp">社内確認用</span></h2>
            <h3>総合判定</h3>
            <p>
                <strong>ステータス:</strong> 
                <span class="status {{ data.overall_status_en.lower() }}">
                    {{ data.overall_status_jp }}
                </span>
            </p>
            
            <h3>判定詳細と社内向けナレッジ</h3>
            <table>
                <thead>
                    <tr>
                        <th style="width:20%;">入力原料</th>
                        <th style="width:15%;">判定</th>
                        <th>理由・代替案・ナレッジ</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in data.results %}
                    <tr>
                        <td>{{ item.name }}</td>
                        <td class="status {{ item.status.lower() }}">{{ item.status_jp }}</td>
                        <td>
                            <strong>理由:</strong> {{ item.reason_jp }}<br>
                            {% if item.alternative_jp %}
                                <strong>代替案:</strong> {{ item.alternative_jp }}
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

    </body>
    </html>
    """

    # --- 2. Render HTML with data ---
    env = jinja2.Environment(loader=jinja2.BaseLoader())
    template = env.from_string(template_str)
    html_string = template.render(data=data, generated_at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # --- 3. Convert HTML to PDF ---
    output_filename = "regulatory_report.pdf"
    HTML(string=html_string).write_pdf(output_filename)
    
    print(f"Successfully generated PDF report: '{output_filename}'")


if __name__ == "__main__":
    # --- Dummy Data for PoC ---
    # This data would normally come from the actual judgment engine.
    dummy_judgment_data = {
        "overall_status_en": "NON-COMPLIANT",
        "overall_status_jp": "NG（要確認）",
        "results": [
            {
                "name": "食用赤色102号",
                "en_name": "Ponceau 4R",
                "status": "NG",
                "status_jp": "不可",
                "basis_en": "Not permitted for use in confectionery in US FDA 21 CFR Part 74.",
                "reason_jp": "米国では菓子への使用が認められていない着色料です。",
                "alternative_jp": "代替として 'Allura Red AC' (食用赤色40号) の使用を検討してください。"
            },
            {
                "name": "ソルビン酸K",
                "en_name": "Potassium Sorbate",
                "status": "OK",
                "status_jp": "使用可",
                "basis_en": "Permitted as a preservative under FDA 21 CFR 182.3640.",
                "reason_jp": "保存料としてFDAに認可されています。",
                "alternative_jp": ""
            },
            {
                "name": "でん粉",
                "en_name": "Starch",
                "status": "OK",
                "status_jp": "使用可",
                "basis_en": "Generally Recognized As Safe (GRAS).",
                "reason_jp": "一般的に安全と認められる食品です。",
                "alternative_jp": ""
            }
        ]
    }

    generate_pdf_report(dummy_judgment_data)
