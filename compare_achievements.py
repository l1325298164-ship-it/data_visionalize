import os
import json
import glob
import pandas as pd
import matplotlib.pyplot as plt

DATA_DIR = "achievement-archive/2026-01-31"
OUT_DIR = "output"
os.makedirs(OUT_DIR, exist_ok=True)

def safe_get(d, *keys, default=None):
    cur = d
    for k in keys:
        if cur is None or k not in cur:
            return default
        cur = cur[k]
    return cur

def compute_page_entropy(page_dict):
    # page_dict: {page: value}
    if not page_dict:
        return 0.0
    s = sum(page_dict.values())
    if s <= 0:
        return 0.0
    import math
    ent = 0.0
    for v in page_dict.values():
        p = v / s
        if p > 0:
            ent -= p * math.log(p, 2)
    return ent

def load_one_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    sample_id = str(safe_get(data, "id", default=os.path.splitext(os.path.basename(path))[0]))

    behavior = safe_get(data, "behavior", default={})
    ai = safe_get(data, "aiResult", default={})

    duration = safe_get(behavior, "duration", default=0)
    clicks = safe_get(behavior, "clicks", default=0)
    scroll = safe_get(behavior, "scroll", default=0)

    page_clicks = safe_get(behavior, "pageStats", default={}) or {}

    # sourceStats 里有每个页面的 duration/clicks
    source_stats = safe_get(behavior, "sourceStats", default={}) or {}
    page_time = {}
    page_clicks_from_source = {}
    for page, st in source_stats.items():
        page_time[page] = safe_get(st, "duration", default=0) or 0
        page_clicks_from_source[page] = safe_get(st, "clicks", default=0) or 0

    # 选择优先级：pageStats 有就用 pageStats（更直接），否则用 sourceStats clicks
    use_page_clicks = page_clicks if page_clicks else page_clicks_from_source

    # 集中度指标：最大页面占比 + 熵（越低越集中）
    total_clicks_pages = sum(use_page_clicks.values()) if use_page_clicks else 0
    if total_clicks_pages > 0:
        top_page = max(use_page_clicks, key=use_page_clicks.get)
        top_click_share = use_page_clicks[top_page] / total_clicks_pages
    else:
        top_page = None
        top_click_share = 0.0

    click_entropy = compute_page_entropy(use_page_clicks)
    time_entropy = compute_page_entropy(page_time)

    row = {
        "sample": sample_id,
        "duration": duration,
        "clicks": clicks,
        "scroll": scroll,
        "top_page": top_page or "",
        "top_click_share": top_click_share,
        "click_entropy": click_entropy,
        "time_entropy": time_entropy,
        "ai_title": safe_get(ai, "title", default=""),
        "ai_rarity": safe_get(ai, "rarity", default=""),
        "ai_description": safe_get(ai, "description", default=""),
        "ai_icon": safe_get(ai, "icon", default=""),
        "ai_color": safe_get(ai, "color", default=""),
    }
    return row, use_page_clicks, page_time

# ===== 1) 读取所有 JSON =====
json_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.json")))
if not json_files:
    raise FileNotFoundError(f"No json files found in: {DATA_DIR}")

rows = []
clicks_maps = {}  # sample -> {page: clicks}
time_maps = {}    # sample -> {page: duration}

all_pages = set()

for fp in json_files:
    row, page_clicks_map, page_time_map = load_one_json(fp)
    rows.append(row)
    clicks_maps[row["sample"]] = page_clicks_map
    time_maps[row["sample"]] = page_time_map
    all_pages.update(page_clicks_map.keys())
    all_pages.update(page_time_map.keys())

df = pd.DataFrame(rows).sort_values("sample")

# 统一页面顺序：按总点击从高到低
page_total_clicks = {p: 0 for p in all_pages}
for s in df["sample"]:
    for p, v in clicks_maps[s].items():
        page_total_clicks[p] = page_total_clicks.get(p, 0) + (v or 0)
pages_sorted = sorted(all_pages, key=lambda p: page_total_clicks.get(p, 0), reverse=True)

# ===== 2) 图：KPI 横向对比 =====
plt.figure(figsize=(10, 5))
x = range(len(df))
plt.bar([i - 0.25 for i in x], df["duration"], width=0.25, label="duration")
plt.bar([i for i in x], df["clicks"], width=0.25, label="clicks")
plt.bar([i + 0.25 for i in x], df["scroll"], width=0.25, label="scroll")
plt.xticks(list(x), df["sample"])
plt.title("KPI Compare Across Samples")
plt.xlabel("sample")
plt.ylabel("value")
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "01_kpi_compare.png"))
plt.close()

# ===== 3) 图：页面点击分布（堆叠横条） =====
clicks_df = pd.DataFrame(
    [{ "sample": s, **{p: clicks_maps[s].get(p, 0) for p in pages_sorted} } for s in df["sample"]]
).set_index("sample")

plt.figure(figsize=(12, max(4, 0.6 * len(clicks_df))))
left = [0] * len(clicks_df)
for p in pages_sorted:
    vals = clicks_df[p].values
    plt.barh(clicks_df.index, vals, left=left, label=p)
    left = [l + v for l, v in zip(left, vals)]
plt.title("Clicks by Page (Stacked) — Cross-sample Compare")
plt.xlabel("clicks")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "02_clicks_by_page_compare.png"))
plt.close()

# ===== 4) 图：页面停留时间分布（堆叠横条） =====
time_df = pd.DataFrame(
    [{ "sample": s, **{p: time_maps[s].get(p, 0) for p in pages_sorted} } for s in df["sample"]]
).set_index("sample")

plt.figure(figsize=(12, max(4, 0.6 * len(time_df))))
left = [0] * len(time_df)
for p in pages_sorted:
    vals = time_df[p].values
    plt.barh(time_df.index, vals, left=left, label=p)
    left = [l + v for l, v in zip(left, vals)]
plt.title("Time by Page (Stacked) — Cross-sample Compare")
plt.xlabel("duration")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "03_time_by_page_compare.png"))
plt.close()
# ===== 5) 导出 AI 结果 + 行为指标（结构化表格） =====
table_cols = [
    "sample",
    "duration",
    "clicks",
    "scroll",
    "top_page",
    "top_click_share",
    "click_entropy",
    "ai_title",
    "ai_rarity",
    "ai_description"
]

table_df = df[table_cols].copy()

# 格式化数值，方便人读
table_df["top_click_share"] = (table_df["top_click_share"] * 100).round(1)
table_df["click_entropy"] = table_df["click_entropy"].round(2)

# ===== 5.1 导出 Excel =====
excel_path = os.path.join(OUT_DIR, "ai_result_table.xlsx")
with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    table_df.to_excel(writer, index=False, sheet_name="AI_Result_Compare")

# ===== 5.2 导出 Markdown =====
md_path = os.path.join(OUT_DIR, "ai_result_table.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("# AI Result Comparison (Cross-sample)\n\n")
    f.write(table_df.to_markdown(index=False))

print(f"Table exported:\n- {excel_path}\n- {md_path}")


print(f"Done. Generated images in: {OUT_DIR}")
excel_path = os.path.join(OUT_DIR, "behavior_compare.xlsx")

with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    # ===== Sheet 1: KPI 总览（01 图对应）=====
    kpi_df = df[["sample", "duration", "clicks", "scroll"]].copy()
    kpi_df.to_excel(writer, index=False, sheet_name="kpi_overview")

    # ===== Sheet 2: 页面点击分布（02 图对应）=====
    clicks_df.reset_index().to_excel(
        writer,
        index=False,
        sheet_name="clicks_by_page"
    )

    # ===== Sheet 3: 页面停留时间分布（03 图对应）=====
    time_df.reset_index().to_excel(
        writer,
        index=False,
        sheet_name="time_by_page"
    )

    # ===== Sheet 4: AI 结果解释表 =====
    table_df.to_excel(
        writer,
        index=False,
        sheet_name="ai_result"
    )

print(f"Behavior comparison Excel exported: {excel_path}")
