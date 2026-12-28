#!/usr/bin/env python3
"""
台股籌碼戰情室 - 盤後主動推播腳本 (純 Python 3 標準函式庫)
支援三種可選通道（於 GitHub Repo Secrets 設定任一即可自動發送，未設定則安靜略過）：
  1. Telegram Bot: TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
  2. Discord Webhook: DISCORD_WEBHOOK_URL
  3. Email (Gmail SMTP): SMTP_USER + SMTP_PASS + NOTIFY_EMAIL (選填 SMTP_HOST / SMTP_PORT)
可選 Repo Variable：
  - WATCHLIST_CODES: 逗號分隔之自選股代號（例如 "2330,2451,3036,6446"）
  - DASHBOARD_URL: 儀表板固定網址（預設 https://whhsieh452.github.io/tw-chip-warroom/）
"""
import json
import os
import smtplib
import ssl
import urllib.parse
import urllib.request
from email.mime.text import MIMEText
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data.json"


def build_digest(data: dict) -> tuple[str, str]:
    dt = data.get("date", "")
    updated = data.get("updatedAt", dt)
    taiex = data.get("taiexClose", 0)
    chg = data.get("taiexChg", 0)
    chg_pct = data.get("taiexChgPct", 0)
    val_yi = data.get("todayValYi", 0)
    sent = data.get("sentiment", {})
    mr = sent.get("macroRegime", {})
    score = mr.get("score", "--")
    tier = mr.get("tier", "")
    alloc = mr.get("alloc", "")
    stocks = data.get("stocks", {})

    # Top 5 Resonance (excluding ETF rebalance noise if possible, fallback to top 5)
    res_codes = data.get("resonanceCodes", [])
    top_res = [stocks[c] for c in res_codes if c in stocks][:5]

    # Watchlist alert radar
    wl_raw = os.environ.get("WATCHLIST_CODES", "").strip()
    wl_codes = [c.strip() for c in wl_raw.split(",") if c.strip()]
    wl_alerts = []
    for c in wl_codes:
        s = stocks.get(c)
        if not s:
            continue
        flags = []
        if s.get("isPunish"):
            flags.append("🔒處置")
        elif s.get("isNotice"):
            flags.append("⚠️注意")
        if s.get("dayTradePct") is not None and s["dayTradePct"] >= 60:
            flags.append(f"🔥當沖{s['dayTradePct']:.0f}%")
        if s.get("ma20Bias") is not None and s["ma20Bias"] < 0:
            flags.append(f"📉破月線({s['ma20Bias']:+.1f}%)")
        if s.get("isEtfRebal"):
            flags.append("🔄ETF換股")
        if s.get("mChg", 0) > 200 and (s.get("f1dLots", 0) + s.get("t1dLots", 0)) < -500:
            flags.append("🚨資增法人賣")
        if flags or abs(s.get("chgPct", 0)) >= 4.0:
            wl_alerts.append(
                f"• {c} {s['name']} {s['close']} ({s['chgPct']:+.2f}%) {' '.join(flags)}"
            )

    url = os.environ.get("DASHBOARD_URL", "https://whhsieh452.github.io/tw-chip-warroom/").strip()
    subject = f"📊 台股籌碼戰情室 {dt}｜多空溫度 {score}/100 ({tier})"

    lines = [
        f"📊 【台股籌碼戰情室】{dt} 盤後快報",
        f"加權指數：{taiex:,.2f} ({chg:+.2f} / {chg_pct:+.2f}%)｜成交值：{val_yi:,.1f} 億",
        f"多空溫度：{score}/100（{tier}｜建議持股 {alloc}）",
        f"VIX：{sent.get('vix', '--')}｜P/C：{sent.get('pcRatio', '--')}%｜外資期貨 OI：{sent.get('foreignFuturesOi', 0):+,d} 口",
        "",
        "✨ 今日高共振精選 Top 5：",
    ]
    for s in top_res:
        tag = " 🔄ETF換股" if s.get("isEtfRebal") else ""
        lines.append(
            f"• {s['code']} {s['name']} ({s.get('signalCount', 0)}訊號) 收 {s['close']} ({s['chgPct']:+.2f}%){tag}"
        )

    if wl_codes:
        lines.append("")
        if wl_alerts:
            lines.append("🔔 自選股盤後異常預警：")
            lines.extend(wl_alerts)
        else:
            lines.append(f"✅ 自選股（{len(wl_codes)} 檔）今日無重大風控異常。")

    lines.extend(["", f"🔗 完整儀表板：{url}", f"🕒 更新時間：{updated}"])
    return subject, "\n".join(lines)


def send_telegram(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Telegram sent:", resp.status)


def send_discord(text: str) -> None:
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        return
    body = json.dumps({"content": text}).encode("utf-8")
    req = urllib.request.Request(
        webhook, data=body, headers={"Content-Type": "application/json", "User-Agent": "TW-Chip-WarRoom/2.0"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Discord sent:", resp.status)


def send_email(subject: str, text: str) -> None:
    user = os.environ.get("SMTP_USER", "").strip()
    pwd = os.environ.get("SMTP_PASS", "").strip()
    to_addr = os.environ.get("NOTIFY_EMAIL", "").strip() or user
    if not user or not pwd or not to_addr:
        return
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
    port = int(os.environ.get("SMTP_PORT", "465").strip() or "465")
    msg = MIMEText(text, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as srv:
        srv.login(user, pwd)
        srv.sendmail(user, [a.strip() for a in to_addr.split(",") if a.strip()], msg.as_string())
    print("Email sent to:", to_addr)


def main() -> None:
    if not DATA_PATH.exists():
        print("data.json not found, skipping notification.")
        return
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    subject, text = build_digest(data)
    print(text)
    for fn, args in [(send_telegram, (text,)), (send_discord, (text,)), (send_email, (subject, text))]:
        try:
            fn(*args)
        except Exception as exc:
            print(f"[WARN] {fn.__name__} failed: {exc}")


if __name__ == "__main__":
    main()
