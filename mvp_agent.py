#!/usr/bin/env python3
"""綠氫工廠營運智能體 MVP（模擬數據版）

閉環：感知（模擬電價/出力）→ 規劃（逐小時排程）→ 核算（LCOH/減排）
     → 安全監測（感測模擬+警報分級）→ 反思（預測vs實際偏差）→ 日報+執行日誌

用法：python3 mvp_agent.py [--target-kg 300] [--seed 12]
輸出：daily_report.md、execution_log.json（同目錄）
所有數據為模擬，僅供比賽原型示範，唔係真實廠房數據。
"""
import argparse, json, math, random
from pathlib import Path

# --- 廠房參數（示範值，簡報時可改）---
RATED_MW = 1.0            # 電解槽額定功率
KWH_PER_KG = 50.0         # 系統耗電量（含輔機）
MIN_LOAD = 0.20           # 最低負載比例（低過就停機）
CAPEX_USD = 1_200_000     # 1MW 系統總投資（示範）
LIFE_YEARS, OPEX_RATE = 20, 0.03
GREY_H2_KGCO2_PER_KG = 10.0   # 灰氫（SMR）排放基準
GRID_KGCO2_PER_KWH = 0.45     # 電網電排放因子（示範）

def simulate_day(rng):
    """模擬 24 小時電價 (USD/kWh) 同再生能源出力比例。"""
    hours = []
    for h in range(24):
        # 電價：夜間平、晚高峰貴（典型鴨子曲線反轉）
        base = 0.045 + 0.035 * math.exp(-((h - 19) ** 2) / 8) \
                    - 0.020 * math.exp(-((h - 13) ** 2) / 10)
        price = max(0.015, base + rng.uniform(-0.006, 0.006))
        solar = max(0.0, math.sin(math.pi * (h - 6) / 12)) if 6 <= h <= 18 else 0.0
        renewable = min(1.0, solar * rng.uniform(0.85, 1.05) + rng.uniform(0.15, 0.35))  # 太陽能+風電
        hours.append({"hour": h, "price": round(price, 4),
                      "renewable_share": round(renewable, 3)})
    return hours

def plan(hours, target_kg):
    """貪心排程：由最平嘅鐘開始開機，直到達產量目標（受最低負載約束）。"""
    need_kwh = target_kg * KWH_PER_KG
    schedule = {x["hour"]: 0.0 for x in hours}
    # 成本分數 = 電價 + 碳價(US$50/噸) × 電網排放，避免「平但污糟」嘅時段
    score = lambda x: x["price"] + 0.05 * GRID_KGCO2_PER_KWH * (1 - x["renewable_share"])
    for x in sorted(hours, key=score):
        if need_kwh <= 0:
            break
        take = min(RATED_MW * 1000, need_kwh)
        if take < MIN_LOAD * RATED_MW * 1000 and need_kwh > 0:
            take = MIN_LOAD * RATED_MW * 1000  # 唔好低負載運行，寧願超產少少
        schedule[x["hour"]] = take / 1000  # MW
        need_kwh -= take
    return schedule

def account(hours, schedule):
    elec_kwh = sum(schedule[x["hour"]] * 1000 for x in hours)
    kg = elec_kwh / KWH_PER_KG
    elec_cost = sum(schedule[x["hour"]] * 1000 * x["price"] for x in hours)
    grid_kwh = sum(schedule[x["hour"]] * 1000 * (1 - x["renewable_share"]) for x in hours)
    co2 = grid_kwh * GRID_KGCO2_PER_KWH
    annualised = CAPEX_USD * (1 / LIFE_YEARS + OPEX_RATE) / 365  # 每日資本+運維攤分
    lcoh = (elec_cost + annualised) / kg if kg else float("inf")
    return {"kg": kg, "elec_kwh": elec_kwh, "elec_cost": elec_cost,
            "avg_price": elec_cost / elec_kwh if elec_kwh else 0,
            "co2_kg": co2, "avoided_kg": kg * GREY_H2_KGCO2_PER_KG - co2,
            "lcoh": lcoh, "elec_share": elec_cost / (elec_cost + annualised)}

def safety_check(rng, schedule):
    """感測模擬：儲罐壓力/溫度/氫氣探測，警報分級（停機要人在迴路）。"""
    alerts = []
    pressure = 28.0  # bar，隨產氫上升
    for h in range(24):
        pressure += schedule[h] * 0.9 - 0.55  # 產出入罐 − 外送
        temp = 62 + schedule[h] * 14 + rng.uniform(-2, 2)
        leak_ppm = rng.uniform(0, 180) + (900 if h == 15 else 0)  # 15:00 注入異常示範
        if leak_ppm > 1000:
            alerts.append({"hour": h, "level": "警告", "sensor": "氫氣探測器",
                           "reading": f"{leak_ppm:.0f} ppm",
                           "action": "通知營運者檢查閥門接頭；未達停機閾值（4000 ppm），持續追蹤"})
        if pressure > 35:
            alerts.append({"hour": h, "level": "提示", "sensor": "儲罐壓力",
                           "reading": f"{pressure:.1f} bar",
                           "action": "建議提前外送或降載"})
        if temp > 80:
            alerts.append({"hour": h, "level": "警告", "sensor": "電解槽溫度",
                           "reading": f"{temp:.0f} °C", "action": "檢查冷卻水泵同換熱器"})
    return alerts

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-kg", type=float, default=300)
    ap.add_argument("--seed", type=int, default=12)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    log = []

    hours = simulate_day(rng)
    log.append({"step": "感知", "detail": "擷取未來24小時模擬電價與再生能源出力預測",
                "price_range_usd_kwh": [min(x["price"] for x in hours),
                                        max(x["price"] for x in hours)]})

    schedule = plan(hours, args.target_kg)
    on_hours = [h for h, mw in schedule.items() if mw > 0]
    log.append({"step": "規劃", "detail": f"目標 {args.target_kg:.0f} kg，排程開機 {len(on_hours)} 小時",
                "on_hours": sorted(on_hours)})

    smart = account(hours, schedule)
    flat_mw = min(RATED_MW, args.target_kg * KWH_PER_KG / 24 / 1000)
    naive = account(hours, {h: flat_mw for h in range(24)})
    log.append({"step": "核算", "detail": "LCOH 與碳減排（對比灰氫基準）",
                "smart_lcoh_usd_kg": round(smart["lcoh"], 2),
                "naive_lcoh_usd_kg": round(naive["lcoh"], 2)})

    alerts = safety_check(rng, schedule)
    log.append({"step": "安全監測", "detail": f"產生 {len(alerts)} 宗警報（停機建議須人在迴路確認）",
                "alerts": alerts})

    # 反思：模擬實際效率偏差 −2%，修正明日假設
    actual_kg = smart["kg"] * 0.98
    log.append({"step": "反思", "detail": f"實際產量 {actual_kg:.1f} kg，較預測低 2.0%，"
                "明日耗電假設由 50.0 上調至 51.0 kWh/kg"})

    saving = (1 - smart["lcoh"] / naive["lcoh"]) * 100
    rows = "\n".join(
        f"| {x['hour']:02d}:00 | {x['price']:.3f} | {x['renewable_share']*100:.0f}% "
        f"| {schedule[x['hour']]:.2f} |" for x in hours)
    alert_txt = "\n".join(f"- {a['hour']:02d}:00 [{a['level']}] {a['sensor']} "
                          f"{a['reading']} → {a['action']}" for a in alerts) or "- 無警報"
    report = f"""# 綠氫工廠營運智能體 — 日報（模擬示範）

## 今日成績
- 產氫：**{smart['kg']:.0f} kg**（目標 {args.target_kg:.0f} kg，開機 {len(on_hours)} 小時）
- 平均電價：US${smart['avg_price']:.3f}/kWh（全日均價 US${sum(x['price'] for x in hours)/24:.3f}）
- **LCOH：US${smart['lcoh']:.2f}/kg**，比「全日均勻開機」US${naive['lcoh']:.2f}/kg 平 {saving:.1f}%
- 電費佔 LCOH {smart['elec_share']*100:.0f}%——印證核心論點：AI 嘅價值係將貴嘅電用喺啱嘅時間
- 碳減排：對比灰氫少排 **{smart['avoided_kg']:.0f} kg CO₂**（本身排放 {smart['co2_kg']:.0f} kg）

## 逐小時排程
| 時間 | 電價 US$/kWh | 再生能源佔比 | 電解槽 MW |
|---|---|---|---|
{rows}

## 安全警報
{alert_txt}

## 反思與明日建議
- 實際產量較預測低 2.0%，明日耗電假設上調至 51.0 kWh/kg
- 警報已開追蹤，未處理事項明日日報繼續跟進（任務閉環）
"""
    here = Path(__file__).parent
    (here / "daily_report.md").write_text(report, encoding="utf-8")
    (here / "execution_log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(report)
    print("已寫入 daily_report.md 同 execution_log.json")

if __name__ == "__main__":
    main()
