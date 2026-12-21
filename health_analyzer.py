"""
個人作息與健康指標分析儀
------------------------------------------------
功能：
  1. 讀取 CSV 紀錄（睡眠時數、步數、喝水量、體重）
  2. 計算 BMI 與基礎代謝率（BMR，Mifflin-St Jeor 公式）
  3. 用 matplotlib 繪製一週趨勢圖
  4. 根據數據自動給出健康建議

使用方式：
  python health_analyzer.py
  執行後依提示輸入：
    (1) 基本資料：姓名、性別、年齡、身高
    (2) 選擇資料來源：
        1. 從 CSV 檔自動帶入
        2. 手動逐日輸入（可選擇存成 CSV，下次直接讀取）
        3. 產生隨機範例資料（展示用）

CSV 格式（第一列為欄位名稱）：
  date,sleep_hours,steps,water_ml,weight_kg
  2026-12-14,6.5,5200,1500,68.2

需要套件：matplotlib  （安裝：pip install matplotlib）
"""

import csv
import os
import random
from datetime import date, timedelta

import matplotlib.pyplot as plt

# ================= 使用者基本資料（執行時由使用者輸入） =================
USER = {}   # 會存入 name, sex ("male"/"female"), age, height_cm

# ================= 健康建議的標準值 =================
SLEEP_MIN, SLEEP_MAX = 7, 9   # 成人建議睡眠 7~9 小時
STEPS_GOAL = 8000             # 每日步數目標
WATER_PER_KG = 30             # 每公斤體重約需 30 ml 水


# ---------------- 0. 輸入工具 ----------------
def ask_number(prompt, low, high, is_int=False):
    """反覆詢問直到使用者輸入 low~high 之間的數字。"""
    while True:
        text = input(prompt).strip()
        try:
            value = int(text) if is_int else float(text)
        except ValueError:
            print(f"  ⚠ 請輸入{'整數' if is_int else '數字'}！")
            continue
        if low <= value <= high:
            return value
        print(f"  ⚠ 請輸入 {low} ~ {high} 之間的數值！")


def ask_choice(prompt, options):
    """反覆詢問直到使用者輸入 options 裡的其中一個。"""
    while True:
        text = input(prompt).strip().lower()
        if text in options:
            return text
        print(f"  ⚠ 請輸入 {' / '.join(options)} 其中之一！")


def ask_user_info():
    """詢問使用者基本資料，存進全域變數 USER。"""
    print("\n【請輸入基本資料】")
    USER["name"] = input("姓名：").strip() or "使用者"
    sex = ask_choice("性別（男 / 女）：", ["男", "女", "m", "f"])
    USER["sex"] = "male" if sex in ("男", "m") else "female"
    USER["age"] = ask_number("年齡（歲）：", 5, 120, is_int=True)
    USER["height_cm"] = ask_number("身高（公分）：", 80, 250)


def manual_input():
    """讓使用者逐日手動輸入資料，回傳 records。"""
    days = ask_number("\n要輸入幾天的資料？（1~31，建議 7）：", 1, 31, is_int=True)
    start = date.today() - timedelta(days=days - 1)
    records = []
    for i in range(days):
        d = (start + timedelta(days=i)).isoformat()
        print(f"\n--- 第 {i + 1} 天（{d}）---")
        records.append({
            "date": d,
            "sleep": ask_number("  睡眠時數（小時）：", 0, 24),
            "steps": ask_number("  步數：", 0, 100000, is_int=True),
            "water": ask_number("  喝水量（ml）：", 0, 10000),
            "weight": ask_number("  體重（kg）：", 20, 300),
        })
    return records


def save_csv(records, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "sleep_hours", "steps", "water_ml", "weight_kg"])
        for r in records:
            writer.writerow([r["date"], r["sleep"], r["steps"], r["water"], r["weight"]])
    print(f"資料已存成 {path}，下次可以選「從 CSV 帶入」直接讀取。")


# ---------------- 1. 讀取 / 產生資料 ----------------
def generate_demo_csv(path, days=7):
    """產生一週隨機範例資料，方便沒有真實紀錄時測試。"""
    start = date.today() - timedelta(days=days)
    weight = 68.0
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "sleep_hours", "steps", "water_ml", "weight_kg"])
        for i in range(days):
            weight += random.uniform(-0.3, 0.3)
            writer.writerow([
                (start + timedelta(days=i)).isoformat(),
                round(random.uniform(5, 9), 1),
                random.randint(3000, 12000),
                random.randrange(1000, 2600, 100),
                round(weight, 1),
            ])
    print(f"已產生範例資料：{path}")


def load_csv(path):
    """讀取 CSV，回傳一個 list，每筆是一天的 dict。"""
    records = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                records.append({
                    "date": row["date"],
                    "sleep": float(row["sleep_hours"]),
                    "steps": int(float(row["steps"])),
                    "water": float(row["water_ml"]),
                    "weight": float(row["weight_kg"]),
                })
            except (KeyError, ValueError) as e:
                print(f"略過格式錯誤的資料列：{row}（{e}）")
    return records


# ---------------- 2. 健康指標計算 ----------------
def calc_bmi(weight_kg, height_cm):
    h = height_cm / 100
    return weight_kg / (h * h)


def bmi_level(bmi):
    """依衛福部國健署標準分類。"""
    if bmi < 18.5:
        return "體重過輕"
    elif bmi < 24:
        return "健康體位"
    elif bmi < 27:
        return "過重"
    else:
        return "肥胖"


def calc_bmr(weight_kg, height_cm, age, sex):
    """Mifflin-St Jeor 公式。"""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if sex == "male" else base - 161


def average(values):
    return sum(values) / len(values) if values else 0


# ---------------- 3. 繪製趨勢圖 ----------------
def setup_chinese_font():
    """讓 matplotlib 能顯示中文（Windows / macOS / Linux 常見字型）。"""
    plt.rcParams["font.sans-serif"] = [
        "Microsoft JhengHei", "PingFang TC", "Heiti TC",
        "Noto Sans CJK TC", "Arial Unicode MS", "sans-serif",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def plot_trends(records, water_goal, out_path="health_trend.png"):
    setup_chinese_font()
    days = [r["date"][5:] for r in records]   # 只顯示 MM-DD

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(f"{USER['name']} 的一週健康趨勢", fontsize=16)

    # 睡眠
    ax = axes[0][0]
    ax.plot(days, [r["sleep"] for r in records], marker="o", color="#4C72B0")
    ax.axhspan(SLEEP_MIN, SLEEP_MAX, color="green", alpha=0.1, label="建議範圍 7~9 小時")
    ax.set_title("睡眠時數")
    ax.set_ylabel("小時")
    ax.legend()

    # 步數
    ax = axes[0][1]
    steps = [r["steps"] for r in records]
    colors = ["#55A868" if s >= STEPS_GOAL else "#C44E52" for s in steps]
    ax.bar(days, steps, color=colors)
    ax.axhline(STEPS_GOAL, color="gray", linestyle="--", label=f"目標 {STEPS_GOAL} 步")
    ax.set_title("每日步數（綠色＝達標）")
    ax.set_ylabel("步")
    ax.legend()

    # 喝水量
    ax = axes[1][0]
    ax.plot(days, [r["water"] for r in records], marker="s", color="#1f9ed1")
    ax.axhline(water_goal, color="gray", linestyle="--", label=f"建議 {water_goal:.0f} ml")
    ax.set_title("喝水量")
    ax.set_ylabel("毫升 (ml)")
    ax.legend()

    # BMI
    ax = axes[1][1]
    bmis = [calc_bmi(r["weight"], USER["height_cm"]) for r in records]
    ax.plot(days, bmis, marker="^", color="#8172B2")
    ax.axhspan(18.5, 24, color="green", alpha=0.1, label="健康範圍 18.5~24")
    ax.set_title("BMI 變化")
    ax.legend()

    for ax in axes.flat:
        ax.tick_params(axis="x", rotation=30)
        ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    print(f"\n趨勢圖已儲存：{out_path}")
    plt.show()


# ---------------- 4. 自動健康建議 ----------------
def give_advice(avg_sleep, avg_steps, avg_water, water_goal, bmi, records):
    tips = []

    # 睡眠
    if avg_sleep < SLEEP_MIN:
        tips.append(f"😴 平均睡眠 {avg_sleep:.1f} 小時，低於建議的 7 小時，試著提早上床、睡前少滑手機。")
    elif avg_sleep > SLEEP_MAX:
        tips.append(f"😴 平均睡眠 {avg_sleep:.1f} 小時偏多，可留意作息是否規律。")
    else:
        tips.append(f"✅ 平均睡眠 {avg_sleep:.1f} 小時，睡眠充足，請保持！")

    sleeps = [r["sleep"] for r in records]
    if max(sleeps) - min(sleeps) >= 3:
        tips.append("⏰ 一週內睡眠時數差距超過 3 小時，作息不太規律，建議固定起床時間。")

    # 步數
    reached = sum(1 for r in records if r["steps"] >= STEPS_GOAL)
    if avg_steps < 5000:
        tips.append(f"🚶 平均每天 {avg_steps:.0f} 步，活動量偏低，可以多走樓梯或飯後散步。")
    elif avg_steps < STEPS_GOAL:
        tips.append(f"🚶 平均每天 {avg_steps:.0f} 步，再多走一點就能達到 {STEPS_GOAL} 步目標！")
    else:
        tips.append(f"✅ 平均每天 {avg_steps:.0f} 步，運動量很棒！")
    tips.append(f"   這段期間有 {reached}/{len(records)} 天步數達標。")

    # 喝水
    if avg_water < water_goal:
        tips.append(f"💧 平均喝水 {avg_water:.0f} ml，少於建議的 {water_goal:.0f} ml，可隨身帶水瓶。")
    else:
        tips.append(f"✅ 平均喝水 {avg_water:.0f} ml，水分補充足夠！")

    # BMI
    level = bmi_level(bmi)
    if level == "體重過輕":
        tips.append("🍱 BMI 偏低，建議均衡飲食、適量增加蛋白質攝取。")
    elif level in ("過重", "肥胖"):
        tips.append("🥗 BMI 偏高，建議控制熱量並增加有氧運動。")
    else:
        tips.append("✅ BMI 在健康範圍內，繼續保持！")

    return tips


# ---------------- 主程式 ----------------
def get_records():
    """詢問資料來源，回傳 records。"""
    print("\n【請選擇資料來源】")
    print("  1. 從 CSV 檔自動帶入")
    print("  2. 手動逐日輸入")
    print("  3. 產生隨機範例資料（展示用）")
    choice = ask_choice("請輸入 1 / 2 / 3：", ["1", "2", "3"])

    if choice == "1":
        while True:
            path = input("CSV 檔名（直接按 Enter 使用 health_data.csv）：").strip().strip('"')
            path = path or "health_data.csv"
            if os.path.exists(path):
                return load_csv(path)
            print(f"  ⚠ 找不到 {path}，請確認檔名與位置（要和程式放同一個資料夾）。")

    if choice == "2":
        records = manual_input()
        if ask_choice("\n要把這些資料存成 CSV 嗎？（y / n）：", ["y", "n"]) == "y":
            name = input("存檔名稱（直接按 Enter 使用 my_health.csv）：").strip()
            save_csv(records, name or "my_health.csv")
        return records

    generate_demo_csv("demo_data.csv")
    return load_csv("demo_data.csv")


def main():
    print("=" * 45)
    print("      個人作息與健康指標分析儀")
    print("=" * 45)
    ask_user_info()

    records = get_records()
    if not records:
        print("沒有可用的資料，程式結束。")
        return

    print()
    latest_weight = records[-1]["weight"]
    bmi = calc_bmi(latest_weight, USER["height_cm"])
    bmr = calc_bmr(latest_weight, USER["height_cm"], USER["age"], USER["sex"])
    water_goal = latest_weight * WATER_PER_KG

    avg_sleep = average([r["sleep"] for r in records])
    avg_steps = average([r["steps"] for r in records])
    avg_water = average([r["water"] for r in records])

    print("=" * 45)
    print(f"  {USER['name']} 的健康分析報告（{records[0]['date']} ~ {records[-1]['date']}）")
    print("=" * 45)
    print(f"身高 {USER['height_cm']:g} cm／最新體重 {latest_weight} kg／{USER['age']} 歲")
    print(f"BMI        : {bmi:.1f}（{bmi_level(bmi)}）")
    print(f"基礎代謝率 : {bmr:.0f} 大卡/天")
    print(f"平均睡眠   : {avg_sleep:.1f} 小時")
    print(f"平均步數   : {avg_steps:.0f} 步")
    print(f"平均喝水   : {avg_water:.0f} ml（建議 {water_goal:.0f} ml）")

    print("\n【健康建議】")
    for tip in give_advice(avg_sleep, avg_steps, avg_water, water_goal, bmi, records):
        print(tip)

    plot_trends(records, water_goal)


if __name__ == "__main__":
    main()
