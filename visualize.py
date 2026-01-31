import json
import pandas as pd
import matplotlib.pyplot as plt
import os

# ===== 1. 读取 JSON =====
json_path = "achievement-archive/2026-01-31/001.json"

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)
os.makedirs("output", exist_ok=True)
behavior = data["behavior"]
ai = data["aiResult"]

# ===== 2. 构建页面行为 DataFrame =====
page_rows = []

for page, stats in behavior["sourceStats"].items():
    page_rows.append({
        "page": page,
        "duration": stats["duration"],
        "clicks": stats["clicks"]
    })

df_pages = pd.DataFrame(page_rows)

# ===== 3. 图表 1：页面点击数（行为 → 意图强度） =====
plt.figure(figsize=(8, 4))
plt.barh(df_pages["page"], df_pages["clicks"])
plt.title("Page Click Distribution (Intent Strength)")
plt.xlabel("Clicks")
plt.tight_layout()
plt.savefig("output/01_clicks_by_page.png")
plt.close()

# ===== 4. 图表 2：页面停留时间占比（行为 → 专注度） =====
plt.figure(figsize=(6, 6))
plt.pie(
    df_pages["duration"],
    labels=df_pages["page"],
    autopct="%1.1f%%",
    startangle=90
)
plt.title("Time Allocation Across Pages")
plt.savefig("output/02_time_share.png")
plt.close()

# ===== 5. 图表 3：点击 vs 时间（行为语义映射） =====
plt.figure(figsize=(6, 5))
plt.scatter(df_pages["duration"], df_pages["clicks"])

for _, row in df_pages.iterrows():
    plt.text(row["duration"], row["clicks"], row["page"])

plt.xlabel("Duration")
plt.ylabel("Clicks")
plt.title("Behavior Pattern: Duration vs Clicks")
plt.tight_layout()
plt.savefig("output/03_duration_vs_clicks.png")
plt.close()

# ===== 6. 图表 4：AI 成就解释卡（文本型可视化） =====
plt.figure(figsize=(8, 4))
plt.axis("off")

text = f"""
Achievement Title:
{ai["title"]}

Description:
{ai["description"]}

Rarity:
{ai["rarity"]}

Reasoning Summary:
- Long continuous engagement
- High intentional interaction
- Focused page distribution
"""

plt.text(0.05, 0.5, text, fontsize=12, va="center")
plt.title("AI Achievement Explanation")
plt.savefig("output/04_achievement_explanation.png")
plt.close()

print("Visualization generated.")
