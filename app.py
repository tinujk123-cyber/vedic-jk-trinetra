"""
VEDIC - JK TRINETRA & JK ASTRO OUTLOOK
Unified Mobile-Ready Streamlit Application for Hugging Face Spaces & Android.
"""

import datetime
import hmac
import math
import os
import sys
import tempfile
import time
import zipfile

os.environ.setdefault("TZ", "Asia/Kolkata")
if hasattr(time, "tzset"):
    time.tzset()

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _resolve_runtime_dir() -> str:
    """Use BASE_DIR when unzipped locally, or extract vedic_app_bundle.zip into a writable temp dir."""
    if os.path.exists(os.path.join(BASE_DIR, "trinetra_engine.py")) and os.path.exists(
        os.path.join(BASE_DIR, "jk_astro_outlook")
    ):
        return BASE_DIR

    bundle_path = os.path.join(BASE_DIR, "vedic_app_bundle.zip")
    target_dir = os.path.join(tempfile.gettempdir(), "vedic_app_runtime")
    if os.path.exists(bundle_path):
        import hashlib
        h = hashlib.sha256()
        with open(bundle_path, "rb") as bf:
            for chunk in iter(lambda: bf.read(65536), b""):
                h.update(chunk)
        zip_sig = h.hexdigest()[:12]
        marker = os.path.join(target_dir, f".extracted_{zip_sig}")
        if not os.path.exists(marker):
            os.makedirs(target_dir, exist_ok=True)
            with zipfile.ZipFile(bundle_path, "r") as zf:
                zf.extractall(target_dir)
            with open(marker, "w", encoding="utf-8") as f:
                f.write(zip_sig)
    return target_dir


RUNTIME_DIR = _resolve_runtime_dir()
ASTRO_DIR = os.path.join(RUNTIME_DIR, "jk_astro_outlook")

if RUNTIME_DIR not in sys.path:
    sys.path.insert(0, RUNTIME_DIR)

st.set_page_config(
    page_title="VEDIC — JK Trinetra & Astro Outlook",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="auto",
)

# ─── MOBILE-FRIENDLY DARK THEME CSS ──────────────────────────────────────────
st.markdown(
    """
<style>
    .trinetra-banner {
        padding: 16px 20px;
        border-radius: 12px;
        margin-bottom: 14px;
        border: 2px solid #334155;
        background-color: #0F172A;
    }
    .trinetra-card {
        padding: 14px 16px;
        border-radius: 10px;
        border: 1px solid #334155;
        background-color: #1E293B;
        margin-bottom: 10px;
    }
    .trinetra-buy { border-color: #00FF88 !important; }
    .trinetra-sell { border-color: #FF4466 !important; }
    .trinetra-neutral { border-color: #FFA500 !important; }
    .trinetra-gold { border-color: #FFD700 !important; }
    .badge-buy { color: #00FF88; font-weight: 700; }
    .badge-sell { color: #FF4466; font-weight: 700; }
    .badge-neutral { color: #FFA500; font-weight: 700; }
    .badge-gold { color: #FFD700; font-weight: 700; }
</style>
""",
    unsafe_allow_html=True,
)


def _get_active_password() -> str:
    """Return active password (session reset override or APP_PASSWORD secret)."""
    override = st.session_state.get("password_override", "").strip()
    if override:
        return override
    return os.environ.get("APP_PASSWORD", "").strip()


def _send_password_to_telegram(password_val: str) -> tuple[bool, str]:
    """Send current access password privately to the owner's Telegram chat."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False, "Telegram secrets (`TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`) are not configured."

    last_sent = st.session_state.get("last_pw_telegram_ts", 0.0)
    wait_sec = int(60 - (time.time() - last_sent))
    if wait_sec > 0:
        return False, f"Please wait {wait_sec}s before requesting another Telegram message."

    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": f"🔑 VEDIC - JK TRINETRA Password Retrieval\n\nYour current access password is:\n`{password_val}`",
                "parse_mode": "Markdown",
            },
            timeout=10,
        )
        if resp.status_code == 200 and resp.json().get("ok"):
            st.session_state["last_pw_telegram_ts"] = time.time()
            return True, "✅ Password sent privately to your Telegram!"
        return False, f"Telegram API returned status {resp.status_code}."
    except Exception as exc:
        return False, f"Failed to send Telegram message: {exc}"


def check_password_gate() -> bool:
    """Protect the Space with APP_PASSWORD when configured; open directly if unset."""
    expected_pw = _get_active_password()

    if not expected_pw:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.markdown("## 🔒 VEDIC - JK TRINETRA")
    st.caption("Protected workspace. Enter your access password to continue.")

    failed_attempts = st.session_state.get("failed_login_attempts", 0)

    with st.form("login_form"):
        entered = st.text_input("Access Password", type="password", placeholder="Enter password...")
        submitted = st.form_submit_button("🔓 Unlock App", type="primary", use_container_width=True)
        if submitted:
            if hmac.compare_digest(entered, expected_pw):
                st.session_state["authenticated"] = True
                st.session_state["failed_login_attempts"] = 0
                st.rerun()
            else:
                failed_attempts += 1
                st.session_state["failed_login_attempts"] = failed_attempts
                if failed_attempts >= 5:
                    time.sleep(2)
                st.error("❌ Incorrect password.")

    with st.expander("🔑 Forgot / Retrieve Password"):
        st.caption("Choose a verified owner recovery method below:")

        # Method 1: Send privately to Telegram
        has_telegram = bool(
            os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
            and os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        )
        st.markdown("**Option 1: Retrieve via Telegram (Private)**")
        if has_telegram:
            if st.button("📲 Send Password to My Telegram", use_container_width=True):
                ok, msg = _send_password_to_telegram(expected_pw)
                if ok:
                    st.success(msg)
                else:
                    st.warning(msg)
        else:
            st.caption("Configure `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` in Space Secrets to receive your password on Telegram.")

        st.markdown("---")

        # Method 2: Recovery Key to retrieve or reset password
        recovery_key = os.environ.get("RECOVERY_KEY", "").strip()
        st.markdown("**Option 2: Retrieve / Reset Using Recovery Key**")
        if recovery_key:
            with st.form("recovery_form"):
                entered_key = st.text_input("Enter Recovery Key", type="password")
                new_pw = st.text_input(
                    "Optional: Set New Password (for current session)",
                    type="password",
                    placeholder="Leave blank just to view current password",
                )
                recover_btn = st.form_submit_button("🔍 Retrieve / Reset Password", use_container_width=True)
                if recover_btn:
                    if hmac.compare_digest(entered_key.strip(), recovery_key):
                        if new_pw.strip():
                            st.session_state["password_override"] = new_pw.strip()
                            st.success(
                                "✅ Session password updated! Also update `APP_PASSWORD` in Hugging Face Space Secrets so it stays saved after restarts."
                            )
                        else:
                            st.success(f"🔑 Your current password is: `{expected_pw}`")
                    else:
                        time.sleep(1)
                        st.error("❌ Invalid Recovery Key.")
        else:
            st.caption("Add a `RECOVERY_KEY` secret in Hugging Face Space Settings to enable on-screen password retrieval/reset.")

        st.markdown("---")
        st.caption(
            "**Option 3 (Hugging Face Owner):** Go to **Your Space → Settings → Variables and secrets** "
            "to update or replace `APP_PASSWORD` anytime."
        )

    return False


@st.cache_resource
def get_trinetra_engine():
    from trinetra_engine import TrinetraEngine
    return TrinetraEngine()


@st.cache_resource
def get_trinetra_catalog():
    from trinetra_config import FNO_STOCKS, NIFTY_200, SECTOR_MAP
    try:
        from stock_models import JK_ASTRO_MODELS
    except Exception:
        JK_ASTRO_MODELS = {}
    unified = sorted(set(FNO_STOCKS) | set(NIFTY_200))
    return unified, SECTOR_MAP, JK_ASTRO_MODELS


@st.cache_resource
def init_astro_outlook_db():
    if ASTRO_DIR not in sys.path:
        sys.path.insert(0, ASTRO_DIR)
    from database.database import init_db
    from database.sector_reference_charts import seed_sector_charts
    from database.stock_reference_charts import seed_stock_charts

    init_db()
    seed_sector_charts()
    seed_stock_charts()
    return True


def select_nse_stock_widget(
    key_prefix: str,
    stock_universe: list,
    sector_map: dict = None,
    default_symbol: str = "RELIANCE",
) -> str:
    """
    Unified stock selector supporting:
    1) All F&O / Nifty 200 dropdown (with optional sector filter & lot size)
    2) Typing ANY NSE stock name or symbol across 2,641+ NSE equities
    """
    import nse_data

    mode = st.radio(
        "Stock Selection Mode",
        ["📋 All F&O Stocks", "🔍 Type Any NSE Stock (Name or Symbol)"],
        horizontal=True,
        key=f"{key_prefix}_mode",
    )

    if mode.startswith("🔍"):
        c_q, c_m = st.columns([1.2, 1.8])
        with c_q:
            q = st.text_input(
                "Type NSE Stock Name or Symbol",
                value=st.session_state.get(f"{key_prefix}_typed", default_symbol),
                placeholder="e.g. RELIANCE, TATA, SUZLON, ANANDRATHI, HYUNDAI",
                key=f"{key_prefix}_typed_input",
            ).strip()
        matches = nse_data.search_nse_stocks(q or default_symbol, fno_only=False, limit=30)
        with c_m:
            if matches:
                labels = [
                    f"{m['symbol']} — {m['name']} {'[F&O Lot ' + str(m['lot_size']) + ']' if m.get('is_fno') else '[NSE]'}"
                    for m in matches
                ]
                chosen_lbl = st.selectbox(
                    f"Select Matching NSE Stock ({len(matches)} matches)",
                    labels,
                    index=0,
                    key=f"{key_prefix}_match_select",
                )
                symbol = matches[labels.index(chosen_lbl)]["symbol"]
            else:
                symbol, _ = nse_data.resolve_nse_symbol(q or default_symbol)
                st.caption(f"Using custom NSE symbol: `{symbol}.NS`")
        return symbol

    # Mode 1: All F&O Stocks (with optional sector filter)
    fno_set = set(nse_data.get_fno_stocks_list() or stock_universe)
    base_pool = sorted(fno_set | set(stock_universe))
    if sector_map:
        all_sectors = ["ALL F&O STOCKS"] + list(sector_map.keys())
        col_sec, col_sym = st.columns([1, 1.4])
        with col_sec:
            selected_sector = st.selectbox("Sector Filter", all_sectors, key=f"{key_prefix}_sector")
        if selected_sector == "ALL F&O STOCKS":
            stock_choices = base_pool
        else:
            stock_choices = sorted(sector_map.get(selected_sector, base_pool))
        with col_sym:
            def_sym = st.session_state.get(f"{key_prefix}_symbol", default_symbol)
            if def_sym not in stock_choices:
                def_sym = stock_choices[0]
            symbol = st.selectbox(
                f"Select F&O Stock ({len(stock_choices)})",
                stock_choices,
                index=stock_choices.index(def_sym),
                key=f"{key_prefix}_stock_select",
            )
    else:
        def_sym = default_symbol if default_symbol in base_pool else base_pool[0]
        symbol = st.selectbox(
            f"Select F&O Stock ({len(base_pool)})",
            base_pool,
            index=base_pool.index(def_sym),
            key=f"{key_prefix}_stock_select",
        )

    eq_meta = nse_data.get_equity_meta(symbol)
    if eq_meta:
        lot_str = f" | F&O Lot: `{eq_meta['lot_size']}`" if eq_meta.get("is_fno") and eq_meta.get("lot_size") else ""
        st.caption(f"🏢 **{eq_meta['name']}**{lot_str}")
    return symbol


def calculate_trade_levels(symbol: str) -> dict:
    """Compute Gann Sq9 + Pivot/VWAP + SMC + RSI + ADX trade levels using live accurate NSE data."""
    from nse_data import fetch_live_market_data

    quote = fetch_live_market_data(symbol, period="1y")
    if not quote:
        raise ValueError(f"Could not fetch live NSE market data for '{symbol}'. Check the NSE symbol and retry.")

    h = quote.get("df")
    ltp = round(float(quote["price"]), 2)
    if h is None or h.empty or len(h) < 15:
        # Minimal fallback if stock just listed (< 15 days) or BhavCopy-only
        b_entry = round(ltp * 1.001, 2)
        b_sl = round(float(quote.get("low", ltp * 0.98)), 2)
        s_entry = round(ltp * 0.999, 2)
        s_sl = round(float(quote.get("high", ltp * 1.02)), 2)
        return {
            "symbol": quote["symbol"],
            "company_name": quote.get("company_name", quote["symbol"]),
            "current_price": ltp,
            "change": quote.get("change", 0.0),
            "change_pct": quote.get("change_pct", 0.0),
            "vwap": ltp,
            "pivot": ltp,
            "signal": "WAIT",
            "trend": "NEW LISTING",
            "smc": "NEUTRAL",
            "rsi": 50.0,
            "adx": 20.0,
            "buy_level": b_entry,
            "buy_sl": b_sl,
            "buy_tgt1": round((math.sqrt(b_entry) + 0.125) ** 2, 2),
            "buy_tgt2": round((math.sqrt(b_entry) + 0.250) ** 2, 2),
            "buy_tgt3": round((math.sqrt(b_entry) + 0.375) ** 2, 2),
            "sell_level": s_entry,
            "sell_sl": s_sl,
            "sell_tgt1": round((math.sqrt(s_entry) - 0.125) ** 2, 2),
            "sell_tgt2": round((math.sqrt(s_entry) - 0.250) ** 2, 2),
            "sell_tgt3": round((math.sqrt(s_entry) - 0.375) ** 2, 2),
            "smas": [ltp, ltp, ltp, ltp],
            "as_of": quote.get("as_of", ""),
            "source": quote.get("source", ""),
        }

    h = h.dropna(subset=["Close", "High", "Low"]).copy()

    d = h["Close"].diff()
    g = (d.where(d > 0, 0)).rolling(14).mean()
    l = (-d.where(d < 0, 0)).rolling(14).mean()
    h["RSI"] = 100 - (100 / (1 + (g / l.replace(0, np.nan))))
    rsi_raw = h["RSI"].iloc[-1]
    rsi_val = round(float(rsi_raw), 2) if pd.notna(rsi_raw) else 50.0

    v_avg = h["Volume"].rolling(10).mean().iloc[-1]
    v_now = h["Volume"].iloc[-1]
    pc = h["Close"].iloc[-1] - h["Close"].iloc[-2]
    if pc > 0 and v_now > v_avg:
        smc = "LONG BUILDUP"
    elif pc < 0 and v_now > v_avg:
        smc = "SHORT BUILDUP"
    elif pc > 0 and v_now < v_avg:
        smc = "SHORT COVERING"
    elif pc < 0 and v_now < v_avg:
        smc = "LONG UNWINDING"
    else:
        smc = "NEUTRAL"

    h["H-L"] = h["High"] - h["Low"]
    h["H-C"] = np.abs(h["High"] - h["Close"].shift(1))
    h["L-C"] = np.abs(h["Low"] - h["Close"].shift(1))
    h["TR"] = h[["H-L", "H-C", "L-C"]].max(axis=1)
    h["UM"] = h["High"] - h["High"].shift(1)
    h["DM"] = h["Low"].shift(1) - h["Low"]
    h["+DM"] = np.where((h["UM"] > h["DM"]) & (h["UM"] > 0), h["UM"], 0)
    h["-DM"] = np.where((h["DM"] > h["UM"]) & (h["DM"] > 0), h["DM"], 0)

    tr_s = h["TR"].rolling(14).mean().replace(0, np.nan)
    pdi = 100 * (h["+DM"].rolling(14).mean() / tr_s)
    mdi = 100 * (h["-DM"].rolling(14).mean() / tr_s)
    dx = 100 * np.abs(pdi - mdi) / (pdi + mdi).replace(0, np.nan)
    adx_raw = dx.rolling(14).mean().iloc[-1]
    adx_val = round(float(adx_raw), 2) if pd.notna(adx_raw) else 20.0

    sma10 = float(h["Close"].rolling(min(10, len(h))).mean().iloc[-1])
    sma20 = float(h["Close"].rolling(min(20, len(h))).mean().iloc[-1])
    sma50 = float(h["Close"].rolling(min(50, len(h))).mean().iloc[-1])
    sma200 = float(h["Close"].rolling(200).mean().iloc[-1]) if len(h) >= 200 else sma50

    pd_ = h.iloc[-2]
    td = h.iloc[-1]
    ltp = round(float(quote["price"]), 2)

    dp = float((pd_["High"] + pd_["Low"] + pd_["Close"]) / 3)
    vw = float((td["High"] + td["Low"] + ltp) / 3)

    trend = "SIDEWAYS"
    if ltp > sma50:
        trend = "BULLISH"
    elif ltp < sma50:
        trend = "BEARISH"

    sig = "WAIT"
    if ltp > dp and ltp > vw and ltp > float(pd_["Low"]):
        sig = "BUY"
    elif ltp < dp and ltp < vw and ltp < float(pd_["High"]):
        sig = "SELL"

    b_entry = round(dp * 1.001, 2)
    b_sl = round(float(pd_["Low"]), 2)
    targets_buy = [round((math.sqrt(b_entry) + (i * 0.125)) ** 2, 2) for i in range(1, 4)]

    s_entry = round(dp * 0.999, 2)
    s_sl = round(float(pd_["High"]), 2)
    targets_sell = [round((math.sqrt(s_entry) - (i * 0.125)) ** 2, 2) for i in range(1, 4)]

    return {
        "symbol": quote["symbol"],
        "company_name": quote.get("company_name", quote["symbol"]),
        "current_price": ltp,
        "change": quote.get("change", 0.0),
        "change_pct": quote.get("change_pct", 0.0),
        "vwap": round(vw, 2),
        "pivot": round(dp, 2),
        "signal": sig,
        "trend": trend,
        "smc": smc,
        "rsi": rsi_val,
        "adx": adx_val,
        "buy_level": b_entry,
        "buy_sl": b_sl,
        "buy_tgt1": targets_buy[0],
        "buy_tgt2": targets_buy[1],
        "buy_tgt3": targets_buy[2],
        "sell_level": s_entry,
        "sell_sl": s_sl,
        "sell_tgt1": targets_sell[0],
        "sell_tgt2": targets_sell[1],
        "sell_tgt3": targets_sell[2],
        "smas": [round(sma10, 2), round(sma20, 2), round(sma50, 2), round(sma200, 2)],
        "as_of": quote.get("as_of", ""),
        "source": quote.get("source", ""),
    }


def render_natal_summary(natal: dict):
    """Display Stock Birth Chart & Dasha summary."""
    if not natal:
        return
    st.markdown(
        f"""
        <div class="trinetra-card trinetra-gold">
            <div class="badge-gold">🪐 STOCK BIRTH CHART ({natal['inception_date']} — {natal['inception_type']})</div>
            <div style="margin-top:6px; font-size: 0.92rem; line-height: 1.55;">
                <b>Mumbai Lagna:</b> {natal['lagna']} (Lord: {natal['lagna_lord']}) &nbsp;|&nbsp;
                <b>Janma Rashi:</b> {natal['janma_rashi']} ({natal['janma_nak']})<br/>
                <b>Dasha:</b> {natal['mahadasha']} - {natal['antardasha']} &nbsp;|&nbsp;
                <b>Tara Bala:</b> {natal['tara_bala']} &nbsp;|&nbsp;
                <b>Chandra Bala:</b> House {natal['chandra_house']}<br/>
                <b>Jupiter Gochara:</b> House {natal['jup_house']} &nbsp;|&nbsp;
                <b>Saturn Gochara:</b> House {natal['sat_house']} &nbsp;|&nbsp;
                <b>Natal Impact:</b> {natal['natal_delta']:+d}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_trinetra_roadmap_tab(engine, nifty_200, sector_map):
    st.subheader("📊 Market Roadmap (Hybrid Astro + Technical)")

    symbol = select_nse_stock_widget(
        "roadmap",
        nifty_200,
        sector_map=sector_map,
        default_symbol=st.session_state.get("roadmap_symbol", "RELIANCE"),
    )
    st.session_state["roadmap_symbol"] = symbol

    col_opt, col_btn, col_ref = st.columns([1.3, 1.1, 0.9])
    with col_opt:
        include_tech = st.checkbox("Fetch Live Price & Technicals (NSE / Yahoo)", value=True, key="roadmap_include_tech")
    with col_btn:
        run_btn = st.button("🚀 Analyze Roadmap (90 Days)", type="primary", use_container_width=True)
    with col_ref:
        refresh_btn = st.button("🔄 Refresh Live Price", key="roadmap_refresh_price", use_container_width=True)

    if run_btn or refresh_btn or st.session_state.get("roadmap_auto_run") == symbol:
        st.session_state["roadmap_auto_run"] = None
        with st.spinner(f"Analyzing {symbol} (Vedic roadmap + live price)..."):
            tech_data = None
            if include_tech:
                try:
                    tech_data = engine.evaluate_technical_confirmation(symbol)
                except Exception as exc:
                    st.warning(f"Live price fetch unavailable ({exc}). Showing pure Vedic analysis.")
            roadmap = engine.predict_stock_roadmap(symbol, days_ahead=90, tech_data=tech_data)
            st.session_state["last_roadmap"] = roadmap
            st.session_state["last_price"] = tech_data

    roadmap = st.session_state.get("last_roadmap")
    price_data = st.session_state.get("last_price")
    if not roadmap or roadmap.get("symbol") != symbol:
        st.info(f"Tap **Analyze Roadmap (90 Days)** to view the live price and 90-day Vedic & Technical roadmap for **{symbol}**.")
        return

    status = roadmap["current_status"]
    color_cls = {"buy": "trinetra-buy", "sell": "trinetra-sell"}.get(status["color"], "trinetra-neutral")
    badge_cls = {"buy": "badge-buy", "sell": "badge-sell"}.get(status["color"], "badge-neutral")

    if price_data:
        chg = price_data.get("change_pct", 0.0)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Live Price", f"₹{price_data['price']:,.2f}", f"{chg:+.2f}%")
        m2.metric("Stock Astro", f"{roadmap['today_score']}/100")
        m3.metric("Sector Astro", f"{roadmap.get('sector_score', roadmap['today_score'])}/100")
        m4.metric("Hybrid Score", f"{roadmap.get('hybrid_score', roadmap['today_score'])}/100")
        if price_data.get("as_of"):
            st.caption(
                f"📡 **Price As Of:** `{price_data['as_of']}` | **Source:** `{price_data.get('source', 'Yahoo Finance')}` | "
                f"**Day Range:** `₹{price_data.get('low', '-')} – ₹{price_data.get('high', '-')}`"
            )
    else:
        m1, m2 = st.columns(2)
        m1.metric("Stock Astro Score", f"{roadmap['today_score']}/100")
        m2.metric("Sector Astro Score", f"{roadmap.get('sector_score', roadmap['today_score'])}/100")

    st.markdown(
        f"""
        <div class="trinetra-banner {color_cls}">
            <div style="font-size: 0.85rem; color: #94A3B8;">CURRENT STATUS — {roadmap['symbol']} ({roadmap['sector']})</div>
            <div class="{badge_cls}" style="font-size: 1.55rem; margin-top: 4px;">{status['icon']} {status['action']}</div>
            <div style="margin-top: 8px; font-size: 0.96rem;">{status['message']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if roadmap.get("active_risks"):
        st.error(
            f"⚠️ **Active Risks ({roadmap.get('position_size_hint', 'CAUTION')} size):** "
            + ", ".join(roadmap["active_risks"])
        )

    render_natal_summary(roadmap.get("natal_summary"))

    entry = roadmap.get("best_entry")
    exit_w = roadmap.get("best_exit")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        val = f"{entry['start'].strftime('%d %b')} – {entry['end'].strftime('%d %b')}" if entry else "No clear window"
        st.info(f"**🗓️ Best Entry Dates**\n\n{val}")
    with c2:
        if price_data:
            st.success(
                f"**🟢 Best Entry Level**\n\nBuy > {price_data.get('best_buy', '-')}  \n"
                f"SL: {price_data.get('stop_loss', '-')} | T1: {price_data.get('target_1', '-')}"
            )
        else:
            st.info("**🟢 Best Entry Level**\n\nEnable live price above")
    with c3:
        hold_txt = f"~{(exit_w['start'] - entry['start']).days} Days" if (entry and exit_w) else "-"
        st.info(f"**📦 Hold Period**\n\n{hold_txt}")
    with c4:
        val = f"{exit_w['start'].strftime('%d %b')} – {exit_w['end'].strftime('%d %b')}" if exit_w else "Wait..."
        st.warning(f"**🎯 Best Exit Dates**\n\n{val}")

    col_win1, col_win2 = st.columns(2)
    with col_win1:
        st.markdown("#### ✅ Best Buying Windows")
        if roadmap.get("favorable_windows"):
            for fw in roadmap["favorable_windows"][:5]:
                days_len = (fw["end"] - fw["start"]).days + 1
                st.success(
                    f"**{fw['start'].strftime('%d %b %Y')} → {fw['end'].strftime('%d %b %Y')}** "
                    f"({days_len}d | Peak Score: {fw['peak_score']})"
                )
        else:
            st.caption("No clear buying windows in range.")

    with col_win2:
        st.markdown("#### ⚠️ Danger Zones (Avoid Buying)")
        if roadmap.get("unfavorable_windows"):
            for uw in roadmap["unfavorable_windows"][:3]:
                days_len = (uw["end"] - uw["start"]).days + 1
                st.error(
                    f"**{uw['start'].strftime('%d %b %Y')} → {uw['end'].strftime('%d %b %Y')}** "
                    f"({days_len}d — protect capital)"
                )
        else:
            st.caption("No major danger windows detected.")

    if roadmap.get("timeline"):
        st.markdown("#### 📅 Weekly Outlook (Next 90 Days)")
        weeks = roadmap["timeline"][:13]
        labels = [f"{w['week_start'].strftime('%d %b')} - {w['week_end'].strftime('%d %b')}" for w in weeks]
        scores = [w["avg_score"] for w in weeks]
        colors = ["#00FF88" if w["color"] == "buy" else ("#FF4466" if w["color"] == "sell" else "#FFA500") for w in weeks]
        fig = go.Figure(
            go.Bar(
                x=labels,
                y=scores,
                marker_color=colors,
                text=[f"{w['avg_score']} ({w['outlook']})" for w in weeks],
                textposition="outside",
            )
        )
        fig.update_layout(
            template="plotly_dark",
            height=340,
            margin=dict(l=10, r=10, t=20, b=40),
            yaxis=dict(range=[0, 110], title="Astro Score"),
        )
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("📋 Week-by-Week Advice Details"):
            for w in weeks:
                st.markdown(
                    f"- **{w['week_start'].strftime('%d %b')} – {w['week_end'].strftime('%d %b')}** "
                    f"(`{w['avg_score']}/100` — {w['outlook']}): {w.get('advice', '')}"
                )

    st.markdown("#### 🤖 AI Trading Summary")
    st.info(roadmap["ai_summary"])

    # PDF Export & Telegram
    st.markdown("#### 📄 Report Actions")
    p_col1, p_col2 = st.columns(2)
    with p_col1:
        if st.button("📄 Generate Roadmap PDF", use_container_width=True):
            from trinetra_pdf import generate_roadmap_pdf
            pdf_path = generate_roadmap_pdf(roadmap, price_data)
            st.session_state["roadmap_pdf_path"] = pdf_path

        pdf_path = st.session_state.get("roadmap_pdf_path")
        if pdf_path and os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                st.download_button(
                    "⬇️ Download Roadmap PDF",
                    data=f.read(),
                    file_name=os.path.basename(pdf_path),
                    mime="application/pdf",
                    use_container_width=True,
                )

    with p_col2:
        if st.button("📤 Send Roadmap PDF to Telegram", use_container_width=True):
            from trinetra_pdf import generate_roadmap_pdf, send_via_telegram
            pdf_path = generate_roadmap_pdf(roadmap, price_data)
            ok = send_via_telegram(pdf_path, roadmap, price_data)
            if ok:
                st.success("✅ Sent to Telegram!")
            else:
                st.warning("⚠️ Telegram not sent. Set `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` in Space Secrets.")

    st.caption(
        "⚖️ DISCLAIMER: Educational & informational purposes only. JK Trinetra is NOT a SEBI-registered investment advisor."
    )


def render_trinetra_scanner_tab(engine, sector_map):
    st.subheader("🔍 Vedic Bulk Scanner")
    st.caption("Scans all sectors and stocks for today's astrological BUY (>= 60) or SELL (<= 40) signals.")

    b1, b2 = st.columns(2)
    scan_mode = None
    with b1:
        if st.button("🟢 Bulk Scan: BUY (>= 60)", use_container_width=True, type="primary"):
            scan_mode = "BUY"
    with b2:
        if st.button("🔴 Bulk Scan: SELL (<= 40)", use_container_width=True):
            scan_mode = "SELL"

    if scan_mode:
        today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        sectors = list(sector_map.keys())
        prog = st.progress(0)
        status_txt = st.empty()
        results = {}
        total_found = 0

        for idx, sector in enumerate(sectors):
            status_txt.text(f"Analyzing sector: {sector}...")
            prog.progress((idx + 1) / len(sectors))
            stocks = sector_map[sector]
            matched = []
            for sym in stocks:
                try:
                    sc = engine._daily_score(sym, today)
                    if (scan_mode == "BUY" and sc >= 60) or (scan_mode == "SELL" and sc <= 40):
                        matched.append((sym, sc))
                except Exception:
                    continue
            if matched:
                matched.sort(key=lambda x: x[1], reverse=(scan_mode == "BUY"))
                sec_sc, _ = engine.get_sector_score(sector, today)
                results[sector] = {"sector_score": sec_sc, "stocks": matched}
                total_found += len(matched)

        status_txt.empty()
        prog.empty()
        st.session_state["scanner_results"] = {"mode": scan_mode, "count": total_found, "data": results}

    scan_out = st.session_state.get("scanner_results")
    if scan_out:
        st.success(f"**{scan_out['mode']} Scan Complete:** Found **{scan_out['count']}** matching stocks.")
        for sector, info in scan_out["data"].items():
            with st.expander(f"{sector} — Sector Astro: {info['sector_score']}/100 ({len(info['stocks'])} stocks)", expanded=True):
                cols = st.columns(3)
                for i, (sym, sc) in enumerate(info["stocks"]):
                    with cols[i % 3]:
                        if st.button(f"{sym} ({sc})", key=f"scan_jump_{sector}_{sym}", use_container_width=True):
                            st.session_state["roadmap_mode"] = "📋 All F&O Stocks"
                            st.session_state["roadmap_sector"] = "ALL F&O STOCKS"
                            st.session_state["roadmap_stock_select"] = sym
                            st.session_state["roadmap_symbol"] = sym
                            st.session_state["roadmap_auto_run"] = sym
                            st.toast(f"Loaded {sym} in Market Roadmap tab!")


def render_trinetra_prediction_lab_tab(engine, nifty_200, jk_models):
    st.subheader("🧪 Vedic Prediction Lab (Pure Astrology + Live Price)")
    st.caption("Independent Stock Birth-Chart (Janma Kundali, Dasha, Gochara, Tara Bala) + Sector Mundane Transits for any NSE / F&O stock.")

    symbol = select_nse_stock_widget("pred_lab", nifty_200, sector_map=None, default_symbol="RELIANCE")
    days = st.select_slider("Timeframe (Days)", options=[7, 15, 30, 45, 60, 90, 180], value=30)

    c_go, c_ref = st.columns([2.2, 1])
    with c_go:
        go_btn = st.button("🚀 Generate Astro Forecast", type="primary", use_container_width=True)
    with c_ref:
        ref_btn = st.button("🔄 Refresh Live Price", key="pred_lab_refresh", use_container_width=True)

    if go_btn or ref_btn:
        with st.spinner(f"Aligning planets & fetching live price for {symbol}..."):
            tech_data = None
            try:
                tech_data = engine.evaluate_technical_confirmation(symbol)
            except Exception:
                pass
            r = engine.predict_stock_roadmap(symbol, days_ahead=days, tech_data=tech_data)
            st.session_state["pred_lab_result"] = r
            st.session_state["pred_lab_price"] = tech_data

    r = st.session_state.get("pred_lab_result")
    p = st.session_state.get("pred_lab_price")
    if not r or r.get("symbol") != symbol:
        st.info(f"Tap **Generate Astro Forecast** to compute the Vedic forecast & live price for **{symbol}**.")
        return

    model_info = jk_models.get(r["symbol"], {})
    conf = model_info.get("Confidence", "NATAL + SECTOR")
    if p:
        m0, m1, m2, m3 = st.columns(4)
        m0.metric("Live Price", f"₹{p['price']:,.2f}", f"{p.get('change_pct', 0.0):+.2f}%")
        m1.metric("Stock Astro Score", f"{r['today_score']}/100")
        m2.metric(f"Sector ({r['sector']})", f"{r.get('sector_score', r['today_score'])}/100")
        m3.metric("Ruler / Model", f"{r.get('ruler', '-')} | {conf}")
        if p.get("as_of"):
            st.caption(f"📡 **Price As Of:** `{p['as_of']}` via `{p.get('source', 'Yahoo Finance')}`")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Stock Astro Score", f"{r['today_score']}/100")
        m2.metric(f"Sector ({r['sector']})", f"{r.get('sector_score', r['today_score'])}/100")
        m3.metric("Ruler / Model", f"{r.get('ruler', '-')} | {conf}")

    active_risks = list(r.get("active_risks", []))
    if active_risks:
        st.error(f"⚠️ **Active Risks ({r.get('position_size_hint', 'CAUTION')} size):** {', '.join(active_risks)}")
    else:
        st.success("✅ **No Major Astro Risks:** Planets aligned for standard astrological strength.")

    render_natal_summary(r.get("natal_summary"))

    st.markdown("#### 🤖 JK Astro Roadmap Summary")
    st.info(r["ai_summary"])

    if r.get("reasons"):
        with st.expander("📜 Today's Vedic Factor Breakdown", expanded=True):
            for rs in r["reasons"]:
                st.markdown(f"- {rs}")

    w1, w2 = st.columns(2)
    with w1:
        st.markdown("#### 🟢 Buy Windows")
        if r.get("favorable_windows"):
            for w in r["favorable_windows"]:
                st.success(f"{w['start'].strftime('%d %b %Y')} – {w['end'].strftime('%d %b %Y')}")
        else:
            st.caption("None found in selected timeframe.")
    with w2:
        st.markdown("#### 🔴 Avoid / Exit Zones")
        if r.get("unfavorable_windows"):
            for w in r["unfavorable_windows"]:
                st.error(f"{w['start'].strftime('%d %b %Y')} – {w['end'].strftime('%d %b %Y')}")
        else:
            st.caption("None found in selected timeframe.")


def render_trinetra_trade_levels_tab(nifty_200):
    st.subheader("🎯 What To Do — Automated Trade Levels")
    st.caption("Gann Square of 9 + Pivot/VWAP + Smart Money Concept + RSI + ADX for all F&O & NSE stocks.")

    symbol = select_nse_stock_widget("tl", nifty_200, sector_map=None, default_symbol="RELIANCE")

    c_gen, c_ref = st.columns([2.2, 1])
    with c_gen:
        gen_btn = st.button("⚡ Generate Levels", type="primary", use_container_width=True)
    with c_ref:
        ref_btn = st.button("🔄 Refresh Live Price", key="tl_refresh_price", use_container_width=True)

    if gen_btn or ref_btn:
        with st.spinner(f"Fetching live NSE price & analyzing market structure for {symbol}..."):
            try:
                data = calculate_trade_levels(symbol)
                st.session_state["last_tl_data"] = data
            except Exception as exc:
                st.error(f"❌ Error calculating levels: {exc}")

    d = st.session_state.get("last_tl_data")
    if not d or d.get("symbol") != symbol:
        st.info(f"Tap **Generate Levels** to fetch the live price and Gann Sq9 trade levels for **{symbol}**.")
        return

    sig_cls = "trinetra-buy" if d["signal"] == "BUY" else ("trinetra-sell" if d["signal"] == "SELL" else "trinetra-neutral")
    badge_cls = "badge-buy" if d["signal"] == "BUY" else ("badge-sell" if d["signal"] == "SELL" else "badge-neutral")
    chg_pct = d.get("change_pct", 0.0)
    as_of_str = f" &nbsp;|&nbsp; As Of: {d['as_of']} ({d.get('source', '')})" if d.get("as_of") else ""
    st.markdown(
        f"""
        <div class="trinetra-banner {sig_cls}">
            <div style="font-size: 0.9rem; color: #94A3B8;">{d['symbol']} ({d.get('company_name', d['symbol'])}) &nbsp;|&nbsp; Pivot: {d['pivot']} &nbsp;|&nbsp; VWAP: {d['vwap']}{as_of_str}</div>
            <div class="{badge_cls}" style="font-size: 1.5rem; margin-top: 4px;">CMP: ₹{d['current_price']:,.2f} ({chg_pct:+.2f}%) &nbsp;|&nbsp; STATUS: {d['signal']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Trend (50 SMA)", d["trend"])
    m2.metric("Smart Money", d["smc"])
    m3.metric("RSI (14)", d["rsi"])
    m4.metric("ADX", d["adx"])

    c_buy, c_sell = st.columns(2)
    with c_buy:
        st.success(
            f"### 🟢 BUY SETUP\n"
            f"**BUY ABOVE:** `{d['buy_level']}` *(Price > Pivot & VWAP)*\n\n"
            f"- **Stop Loss:** `{d['buy_sl']}`\n"
            f"- **Target 1:** `{d['buy_tgt1']}`\n"
            f"- **Target 2:** `{d['buy_tgt2']}`\n"
            f"- **Target 3:** `{d['buy_tgt3']}`"
        )
    with c_sell:
        st.error(
            f"### 🔴 SELL SETUP\n"
            f"**SELL BELOW:** `{d['sell_level']}` *(Price < Pivot & VWAP)*\n\n"
            f"- **Stop Loss:** `{d['sell_sl']}`\n"
            f"- **Target 1:** `{d['sell_tgt1']}`\n"
            f"- **Target 2:** `{d['sell_tgt2']}`\n"
            f"- **Target 3:** `{d['sell_tgt3']}`"
        )

    p1, p2 = st.columns(2)
    with p1:
        if st.button("📄 Generate Trade Levels PDF", use_container_width=True):
            from trinetra_pdf import generate_trade_levels_pdf
            st.session_state["tl_pdf_path"] = generate_trade_levels_pdf(d)
        tl_pdf = st.session_state.get("tl_pdf_path")
        if tl_pdf and os.path.exists(tl_pdf):
            with open(tl_pdf, "rb") as f:
                st.download_button(
                    "⬇️ Download Levels PDF",
                    data=f.read(),
                    file_name=os.path.basename(tl_pdf),
                    mime="application/pdf",
                    use_container_width=True,
                )
    with p2:
        if st.button("📤 Send Levels PDF to Telegram", use_container_width=True):
            from trinetra_pdf import generate_trade_levels_pdf, send_trade_levels_telegram
            tl_pdf = generate_trade_levels_pdf(d)
            if send_trade_levels_telegram(tl_pdf, d):
                st.success("✅ Sent to Telegram!")
            else:
                st.warning("⚠️ Telegram not sent. Set `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` in Space Secrets.")

    st.caption("⚠️ DISCLAIMER: Mathematical levels (Gann Sq9). Markets are subject to risk. Trade responsibly.")


def render_jk_trinetra_suite():
    engine = get_trinetra_engine()
    nifty_200, sector_map, jk_models = get_trinetra_catalog()

    logo_path = os.path.join(RUNTIME_DIR, "trinetra_logo.png")
    hdr_col1, hdr_col2 = st.columns([0.12, 0.88])
    with hdr_col1:
        if os.path.exists(logo_path):
            st.image(logo_path, width=56)
    with hdr_col2:
        st.title("🔮 JK TRINETRA — Astro Trading Roadmap")
        st.caption(datetime.datetime.now().strftime("📅 %d %b %Y  |  %A  |  Mumbai IST"))

    tab_roadmap, tab_scanner, tab_lab, tab_levels = st.tabs(
        ["📊 Market Roadmap", "🔍 Vedic Bulk Scanner", "🧪 Prediction Lab", "🎯 What To Do"]
    )
    with tab_roadmap:
        render_trinetra_roadmap_tab(engine, nifty_200, sector_map)
    with tab_scanner:
        render_trinetra_scanner_tab(engine, sector_map)
    with tab_lab:
        render_trinetra_prediction_lab_tab(engine, nifty_200, jk_models)
    with tab_levels:
        render_trinetra_trade_levels_tab(nifty_200)


def render_jk_astro_outlook_suite():
    init_astro_outlook_db()

    from dashboard.refresh_component import render_sidebar_refresh
    from dashboard.main_dashboard import render_main_dashboard
    from dashboard.manual_predictor import render_manual_predictor_dashboard
    from dashboard.alert_dashboard import render_alert_dashboard
    from dashboard.saved_pdf_manager_dashboard import render_saved_pdf_manager_dashboard
    from dashboard.nifty_dashboard import render_nifty_dashboard
    from dashboard.sector_dashboard import render_sector_dashboard
    from dashboard.stock_dashboard import render_stock_dashboard
    from dashboard.reversal_calendar import render_reversal_calendar
    from dashboard.commodity_dashboard import render_commodity_dashboard
    from dashboard.planetary_dashboard import render_planetary_dashboard
    from dashboard.model_comparison import render_model_comparison_dashboard
    from dashboard.backtest_dashboard import render_backtest_dashboard
    from dashboard.settings_dashboard import render_settings_dashboard
    from dashboard.notes_dashboard import render_notes_dashboard
    from dashboard.prediction_lab import render_prediction_lab_dashboard

    st.sidebar.title("🪐 JK ASTRO OUTLOOK")
    st.sidebar.caption("Vedic Astrology Market Prediction System (Lahiri Sidereal / Medini Jyotish)")
    render_sidebar_refresh()
    st.sidebar.markdown("---")

    show_adv_views = st.session_state.get("show_advanced_astro_views", False)
    menu_options = [
        "1. Dashboard",
        "2. 🧪 PREDICTION LAB",
        "3. Manual Predictor & PDF Export",
        "4. 🔔 Planetary Alerts & Watchlist",
        "5. 📂 Saved PDF Reports Manager",
        "6. NIFTY Astrology",
        "7. Sector Astrology",
        "8. Stock Astrology",
        "9. BUY LOW / SELL HIGH Calendar",
        "10. Commodity Astrology",
        "11. Historical Backtesting",
        "12. Settings",
        "13. 📝 WRITE NOTES",
    ]
    if show_adv_views:
        menu_options.extend([
            "14. Planetary Positions",
            "15. Planetary Transit Calendar",
            "16. Model A vs Model B",
        ])

    choice = st.sidebar.radio("Navigation", menu_options, index=0)
    st.sidebar.markdown("---")
    st.sidebar.info(
        "**Fixed Parameters**:\n"
        "- Framework: Medini Jyotish\n"
        "- Zodiac: Sidereal\n"
        "- Ayanamsha: Lahiri\n"
        "- Location: Mumbai (IST)\n"
        "- Ephemeris: Swiss Ephemeris"
    )

    if "Dashboard" in choice and "PREDICTION" not in choice:
        render_main_dashboard()
    elif "PREDICTION LAB" in choice:
        render_prediction_lab_dashboard()
    elif "Manual Predictor" in choice:
        render_manual_predictor_dashboard()
    elif "Planetary Alerts" in choice:
        render_alert_dashboard()
    elif "Saved PDF" in choice:
        render_saved_pdf_manager_dashboard()
    elif "NIFTY" in choice:
        render_nifty_dashboard()
    elif "Sector" in choice:
        render_sector_dashboard()
    elif "Stock" in choice:
        render_stock_dashboard()
    elif "BUY LOW" in choice:
        render_reversal_calendar()
    elif "Commodity" in choice:
        render_commodity_dashboard()
    elif "Planetary Positions" in choice or "Planetary Transit" in choice:
        render_planetary_dashboard()
    elif "Model A vs Model B" in choice:
        render_model_comparison_dashboard()
    elif "Backtesting" in choice:
        render_backtest_dashboard()
    elif "Settings" in choice:
        render_settings_dashboard()
    elif "WRITE NOTES" in choice:
        render_notes_dashboard()


def main():
    if not check_password_gate():
        return

    st.sidebar.markdown("## 🧭 App Switcher")
    suite = st.sidebar.radio(
        "Choose Suite",
        [
            "🔮 JK TRINETRA (Roadmap & Scanner)",
            "🪐 JK ASTRO OUTLOOK (13+ Modules)",
        ],
        index=0,
    )

    if _get_active_password() and st.sidebar.button("🔒 Lock / Logout", use_container_width=True):
        st.session_state["authenticated"] = False
        st.rerun()

    st.sidebar.markdown("---")

    if "JK TRINETRA" in suite:
        render_jk_trinetra_suite()
    else:
        render_jk_astro_outlook_suite()


if __name__ == "__main__":
    main()
