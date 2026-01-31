import os
import pandas as pd

OUT_DIR = "output_html"          # HTML 输出目录
DATA_TABLE_DIR = "output"        # Excel / MD 来源目录
ARCHIVE_DIR = "achievement-archive/2026-01-31"

os.makedirs(OUT_DIR, exist_ok=True)

HTML_PATH = os.path.join(OUT_DIR, "report.html")

# ===== 读取你已经导出的表（优先 Excel）=====
XLSX_PATH = os.path.join(DATA_TABLE_DIR, "ai_result_table.xlsx")
df = pd.read_excel(XLSX_PATH)

def norm_sample_id(s):
    try:
        return f"{int(s):03d}"
    except:
        return str(s)

def find_sample_image(sample):
    sid = norm_sample_id(sample)
    png = os.path.join(ARCHIVE_DIR, f"{sid}.png")
    if os.path.exists(png):
        return os.path.relpath(png, OUT_DIR).replace("\\", "/")
    return None

# ===== 给表格补 Image 列 =====
img_cells = []
for s in df["sample"]:
    img_path = find_sample_image(s)
    if img_path:
        img_cells.append(
            f'<img src="{img_path}" '
            f'style="height:72px;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.15)">'
        )
    else:
        img_cells.append("")

df.insert(0, "image", img_cells)

# ===== 生成 HTML =====
table_html = df.to_html(index=False, escape=False)

html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>Achievement AI Report</title>
<style>
body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto;
    background: #0f1220;
    color: #e6e6eb;
    padding: 24px;
}}
h1 {{ margin-bottom: 12px; }}
table {{
    border-collapse: collapse;
    width: 100%;
    background: #161a2e;
}}
th, td {{
    border: 1px solid #2a2f55;
    padding: 8px 10px;
    vertical-align: middle;
}}
th {{ background: #1e2342; }}
tr:nth-child(even) {{ background: #14182b; }}
</style>
</head>
<body>

<h1>🏆 Achievement AI Comparison</h1>
<p>Data source: <code>{ARCHIVE_DIR}</code></p>

{table_html}

</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print(f"HTML generated: {HTML_PATH}")
