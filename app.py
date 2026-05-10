"""Demo Streamlit ColdMind untuk operasional gudang."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from demo_app.certificate import generate_certificate, render_certificate_html
from demo_app.coldmind_engine import ColdMindEngine
from demo_app.dummy_warehouse import WarehouseState


st.set_page_config(page_title="ColdMind", page_icon="🏭", layout="wide")


def inject_styles():
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 0.5rem !important;
            padding-bottom: 0.5rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            max-width: 1400px !important;
        }
        .hero {
            background: linear-gradient(135deg, #001a4d 0%, #003d99 40%, #0f766e 100%);
            color: white;
            border-radius: 28px;
            padding: 36px 32px 28px 32px;
            box-shadow: 0 24px 48px rgba(0, 26, 77, 0.35), inset 0 1px 0 rgba(255,255,255,0.1);
            margin-bottom: 24px;
            position: relative;
            overflow: hidden;
        }
        .hero::before {
            content: '';
            position: absolute;
            top: -50%;
            right: -20%;
            width: 300px;
            height: 300px;
            background: radial-gradient(circle, rgba(15,118,110,0.2) 0%, transparent 70%);
            pointer-events: none;
        }
        .hero h1 {
            margin: 0;
            font-size: 48px;
            line-height: 1.1;
            font-weight: 900;
            position: relative;
            z-index: 1;
        }
        .hero p {
            margin: 12px 0 0 0;
            opacity: 0.92;
            font-size: 14px;
            position: relative;
            z-index: 1;
        }
        .kpi-card {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border: 1.5px solid rgba(15, 23, 42, 0.08);
            border-radius: 16px;
            padding: 14px 16px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
            transition: all 0.2s ease;
            position: relative;
        }
        .kpi-card:hover {
            border-color: rgba(15, 23, 42, 0.16);
            box-shadow: 0 16px 40px rgba(15, 23, 42, 0.12);
            transform: translateY(-2px);
        }
        .kpi-icon {
            font-size: 32px;
            margin-bottom: 8px;
        }
        .kpi-label {
            color: #64748b;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-weight: 800;
            margin-bottom: 4px;
        }
        .kpi-value {
            font-size: 28px;
            font-weight: 900;
            margin-top: 2px;
            color: #0f172a;
            line-height: 1;
        }
        .kpi-sub {
            color: #64748b;
            font-size: 12px;
            margin-top: 6px;
            line-height: 1.4;
        }
        .zone-card {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border: 1px solid rgba(15, 23, 42, 0.06);
            border-radius: 16px;
            padding: 12px 14px;
            margin-bottom: 10px;
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06);
            transition: all 0.18s ease;
        }
        .zone-card:hover {
            border-color: rgba(15, 23, 42, 0.16);
            box-shadow: 0 16px 40px rgba(15, 23, 42, 0.1);
        }
        .zone-name {
            font-size: 16px;
            font-weight: 900;
            margin-bottom: 6px;
            color: #0f172a;
        }
        .zone-meta {
            color: #64748b;
            font-size: 12px;
            margin-bottom: 10px;
            font-weight: 500;
        }
        .badge-ok, .badge-warning, .badge-critical, .badge-info, .badge-purple {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 11px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-right: 6px;
            margin-bottom: 4px;
        }
        .badge-ok { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
        .badge-warning { background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; }
        .badge-critical { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }
        .badge-info { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
        .badge-purple { background: #f3e8ff; color: #7e22ce; border: 1px solid #e9d5ff; }
        .feed-item {
            display: flex;
            gap: 12px;
            align-items: flex-start;
            padding: 14px 16px;
            border: 1.5px solid rgba(15, 23, 42, 0.08);
            border-radius: 18px;
            margin-bottom: 12px;
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            transition: all 0.2s ease;
        }
        .feed-item:hover {
            border-color: rgba(15, 23, 42, 0.16);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
        }
        .feed-dot {
            width: 14px;
            height: 14px;
            border-radius: 50%;
            margin-top: 2px;
            flex: 0 0 auto;
            box-shadow: 0 2px 8px currentColor;
            opacity: 0.8;
        }
        .dot-green { background: #22c55e; }
        .dot-yellow { background: #f59e0b; }
        .dot-red { background: #ef4444; }
        .dot-purple { background: #8b5cf6; }
        .feed-time { font-size: 12px; color: #94a3b8; font-weight: 600; }
        .feed-msg { font-size: 13px; color: #0f172a; margin-top: 3px; font-weight: 500; line-height: 1.5; }
        .feed-tag {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 6px;
            background: #f1f5f9;
            color: #334155;
            font-size: 10px;
            font-weight: 800;
            margin-top: 8px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            border: 1px solid #cbd5e1;
        }
        .alert-box {
            background: linear-gradient(135deg, #fef2f2 0%, #fff1f2 100%);
            border: 1.5px solid #fca5a5;
            color: #7f1d1d;
            border-radius: 20px;
            padding: 20px 22px;
            margin-bottom: 20px;
            box-shadow: 0 10px 28px rgba(220, 38, 38, 0.08);
        }
        .subtle-card {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border-radius: 20px;
            padding: 20px;
            border: 1.5px solid rgba(15, 23, 42, 0.08);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04);
            transition: all 0.3s ease;
        }
        .subtle-card:hover {
            border-color: rgba(15, 23, 42, 0.14);
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
        }
        .story-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 16px;
            margin: 12px 0 8px 0;
        }
        @media (max-width: 1400px) {
            .story-grid { grid-template-columns: repeat(2, 1fr); }
        }
        @media (max-width: 900px) {
            .story-grid { grid-template-columns: 1fr; }
        }
        .story-card {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border: 1.5px solid rgba(15, 23, 42, 0.08);
            border-radius: 24px;
            padding: 24px;
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.06);
            transition: all 0.3s ease;
        }
        .story-card:hover {
            border-color: rgba(15, 23, 42, 0.16);
            box-shadow: 0 16px 40px rgba(15, 23, 42, 0.1);
            transform: translateY(-2px);
        }
        .story-title {
            font-size: 24px;
            font-weight: 900;
            color: #0f172a;
            margin-bottom: 10px;
            line-height: 1.3;
        }
        .story-sub {
            color: #64748b;
            font-size: 14px;
            margin-bottom: 14px;
            font-weight: 500;
        }
        .story-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 14px;
        }
        .story-pill {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 8px;
            background: linear-gradient(180deg, #e2e8f0 0%, #cbd5e1 100%);
            color: #0f172a;
            font-size: 11px;
            font-weight: 800;
            border: 1px solid #bfdbfe;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .story-block {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin-top: 12px;
        }
        .story-compare {
            background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
            border-radius: 16px;
            padding: 16px;
            border: 1.5px solid #cbd5e1;
        }
        .story-label {
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            color: #64748b;
            margin-bottom: 8px;
            font-weight: 900;
        }
        .story-text {
            color: #0f172a;
            font-size: 13px;
            line-height: 1.6;
            font-weight: 500;
        }
        .rack-card {
            background: linear-gradient(135deg, #eff6ff 0%, #e0f2fe 100%);
            border: 1.5px solid #7dd3fc;
            border-radius: 20px;
            padding: 18px;
            margin-top: 14px;
            box-shadow: 0 8px 24px rgba(6, 182, 212, 0.08);
        }
        .rack-code {
            font-size: 32px;
            font-weight: 900;
            color: #0284c7;
            margin: 10px 0;
            text-shadow: 0 2px 4px rgba(2, 132, 199, 0.1);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def money_to_juta(value: float) -> str:
    return f"Rp {value / 1_000_000:.1f} juta"


def format_countdown(hours: float) -> str:
    if hours <= 0:
        return "expired"
    if hours < 1:
        return f"{int(round(hours * 60))} menit"
    return f"{hours:.1f} jam"


def status_badge(status: str) -> str:
    status = str(status).upper()
    if status == "OK":
        return "badge-ok"
    if status == "WARNING":
        return "badge-warning"
    if status == "CRITICAL":
        return "badge-critical"
    return "badge-info"


def tone_to_dot(tone: str) -> str:
    tone = (tone or "").lower()
    if tone in {"red", "critical"}:
        return "dot-red"
    if tone in {"orange", "yellow", "warning"}:
        return "dot-yellow"
    if tone in {"purple"}:
        return "dot-purple"
    return "dot-green"


def init_state() -> None:
    if "warehouse_state" not in st.session_state:
        st.session_state.warehouse_state = WarehouseState()
    if "coldmind_engine" not in st.session_state:
        st.session_state.coldmind_engine = ColdMindEngine(st.session_state.warehouse_state)
    if "feed_log" not in st.session_state:
        st.session_state.feed_log = []
    if "sim_time" not in st.session_state:
        st.session_state.sim_time = st.session_state.warehouse_state.sim_time
    if "scenario" not in st.session_state:
        st.session_state.scenario = "normal"
    if "scenario_picker" not in st.session_state:
        st.session_state.scenario_picker = "Normal"
    if "speed_factor" not in st.session_state:
        st.session_state.speed_factor = 1
    if "saved_kg_week" not in st.session_state:
        st.session_state.saved_kg_week = 1280.0
    if "value_terjaga_rp" not in st.session_state:
        st.session_state.value_terjaga_rp = 385_000_000
    if "history_rows" not in st.session_state:
        st.session_state.history_rows = []
    if "last_feed_refresh" not in st.session_state:
        st.session_state.last_feed_refresh = time.time()
    if "auto_refresh_feed" not in st.session_state:
        st.session_state.auto_refresh_feed = True
    if "generated_certificates" not in st.session_state:
        st.session_state.generated_certificates = {}
    if "last_story_update" not in st.session_state:
        st.session_state.last_story_update = time.time()
    if "is_live_mode" not in st.session_state:
        st.session_state.is_live_mode = True


def append_feed(tag: str, message: str, tone: str = "green") -> None:
    st.session_state.feed_log.append(
        {
            "timestamp": st.session_state.sim_time.isoformat(timespec="seconds"),
            "tag": tag,
            "message": message,
            "tone": tone,
        }
    )
    st.session_state.feed_log = st.session_state.feed_log[-120:]


def snapshot_history() -> pd.DataFrame:
    if not st.session_state.history_rows:
        return pd.DataFrame(columns=["timestamp", "zone_id", "temperature", "humidity", "risk_score", "status", "source"])
    return pd.DataFrame(st.session_state.history_rows)


def apply_scenario_if_requested() -> None:
    selected = st.session_state.scenario_picker
    if st.session_state.get("apply_scenario_now"):
        mapping = {
            "Normal": "normal",
            "Suhu Naik": "suhu_naik",
            "Truk Terlambat": "truk_terlambat",
            "Expired Alert": "expired_alert",
        }
        scenario_key = mapping.get(selected, "normal")
        result = st.session_state.warehouse_state.inject_scenario(scenario_key)
        st.session_state.scenario = scenario_key
        append_feed("ALERT", result.get("message", "Skenario diterapkan."), "orange")
        st.session_state.apply_scenario_now = False


def advance_simulation() -> None:
    tick_minutes = max(1, int(st.session_state.speed_factor))
    st.session_state.warehouse_state.tick(minutes=tick_minutes)
    st.session_state.sim_time = st.session_state.warehouse_state.sim_time
    # Keep live refresh cadence stable after story removal
    st.session_state.last_story_update = time.time()

    # Ambil pesan IoT otomatis dari simulator
    pending_iot = getattr(st.session_state.warehouse_state, "_pending_iot_messages", [])
    for msg in pending_iot:
        tone = "red" if any(k in msg.lower() for k in ["kritis", "gagal", "lonjakan"]) else "yellow"
        append_feed("IoT SENSOR", msg, tone)
    st.session_state.warehouse_state._pending_iot_messages = []

    for zone_id in st.session_state.warehouse_state.zones:
        zone_status = st.session_state.warehouse_state.get_zone_status(zone_id)
        target_temp = _safe_float(zone_status.get("target_temp", 0.0))
        temp = _safe_float(zone_status.get("temperature", 0.0))
        humidity = _safe_float(zone_status.get("humidity", 0.0))
        zone_cumulative_heat = max(0.0, temp - target_temp) * 6.0 + max(0.0, humidity - 65.0) * 0.15
        trend = temp - target_temp
        risk = st.session_state.coldmind_engine.predict_risk(
            zone_id=zone_id,
            temp=temp,
            humidity=humidity,
            trend=trend,
            cumulative_heat=zone_cumulative_heat,
        )

        # Rekam histori untuk insight dan certificate
        st.session_state.history_rows.append(
            {
                "timestamp": st.session_state.sim_time.isoformat(timespec="seconds"),
                "zone_id": zone_id,
                "temperature": _safe_float(zone_status.get("temperature", 0.0)),
                "humidity": _safe_float(zone_status.get("humidity", 0.0)),
                "risk_score": _safe_float(risk["risk_score"], 0.0),
                "status": zone_status.get("status", "OK"),
                "source": risk["source"],
            }
        )

        if risk["source"] == "model":
            append_feed(
                "AI DECISION",
                f"{zone_status['label']} dianalisis oleh model: risk {risk['risk_score']:.2f}, safe {risk['safe_hours']:.1f} jam.",
                "purple",
            )
        else:
            append_feed(
                "AI DECISION",
                f"{zone_status['label']} dianalisis oleh rules: risk {risk['risk_score']:.2f}, safe {risk['safe_hours']:.1f} jam.",
                "purple",
            )

    alerts = st.session_state.warehouse_state.get_all_alerts()
    if alerts:
        top_alert = alerts[0]
        append_feed("ALERT", top_alert["message"], "red" if top_alert["level"] in {"HIGH", "CRITICAL"} else "yellow")
    else:
        append_feed("RESOLVED", "Seluruh zona berada dalam kondisi terkendali.", "green")

    if st.session_state.warehouse_state.scenario == "normal":
        safe_products = [p for p in st.session_state.warehouse_state.products.values() if p.status == "NORMAL"]
        safe_weight = sum(p.weight_kg for p in safe_products)
        safe_value = int(sum(p.weight_kg * int(getattr(p, "price_per_kg", 50000) or 50000) for p in safe_products))
        st.session_state.saved_kg_week = max(st.session_state.saved_kg_week, round(safe_weight, 1))
        st.session_state.value_terjaga_rp = max(st.session_state.value_terjaga_rp, safe_value)


def _compute_auto_insights(history_df: pd.DataFrame) -> list:
    """Hitung insight otomatis dari data histori simulasi.

    Returns list of dicts with keys: judul, deskripsi, saving, rekomendasi, confidence (0–100), is_live (bool).
    """
    insights: list = []
    if history_df.empty or len(history_df) < 10:
        return insights

    # Insight 1: zona dengan risk tertinggi rata-rata
    try:
        zone_risk = history_df.groupby("zone_id")["risk_score"].mean()
        worst_zone = zone_risk.idxmax()
        worst_score = float(zone_risk.max())
        if worst_score > 0.4:
            insights.append({
                "judul": f"🔴 {worst_zone} — Zona Paling Berisiko Saat Ini",
                "deskripsi": f"Rata-rata risk score {worst_zone} mencapai {worst_score:.2f} (skala 0–1). Zona ini membutuhkan perhatian lebih.",
                "saving": f"Rp {worst_score * 15:.1f} juta",
                "rekomendasi": f"Naikkan frekuensi inspeksi {worst_zone}. Cek seal pintu dan kondisi kompresor.",
                "confidence": int(min(99, 60 + worst_score * 60)),
                "is_live": True,
            })
    except Exception:
        pass

    # Insight 2: deteksi excursion berulang
    try:
        critical_count = int(len(history_df[history_df["status"].isin(["CRITICAL", "WARNING"])]))
        total = int(len(history_df))
        ratio = (critical_count / total) if total > 0 else 0.0
        if ratio > 0.15:
            insights.append({
                "judul": f"⚡ {critical_count} Kejadian Anomali Terdeteksi dalam Sesi Ini",
                "deskripsi": f"{ratio*100:.0f}% dari seluruh pembacaan sensor WARNING/CRITICAL — di atas normal (<5%).",
                "saving": f"Rp {critical_count * 0.8:.1f} juta",
                "rekomendasi": "Audit insulasi dinding, seal pintu, dan sistem pendingin. Jadwalkan maintenance preventif.",
                "confidence": int(min(97, 55 + ratio * 100)),
                "is_live": True,
            })
    except Exception:
        pass

    return insights


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def render_header() -> None:
    live_indicator = "🔴 LIVE" if st.session_state.is_live_mode else "⏸️ PAUSED"
    st.markdown(
        f"""
        <div class="hero">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div>
                    <h1>ColdMind — AI Operasional Gudang</h1>
                    <p>Model lama dari artifacts/ dipakai langsung untuk prediksi spoilage, safe window, dan alert gudang | {st.session_state.sim_time.strftime('%d %b %Y %H:%M')}</p>
                </div>
                <div style="text-align: right; font-size: 18px; font-weight: 900;">{live_indicator}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _zone_model_summary(zone_id: str) -> dict:
    zone = st.session_state.warehouse_state.get_zone_status(zone_id)
    risk = st.session_state.coldmind_engine.predict_risk(
        zone_id=zone_id,
        temp=_safe_float(zone.get("temperature", 0.0)),
        humidity=_safe_float(zone.get("humidity", 0.0)),
        trend=_safe_float(zone.get("temperature", 0.0)) - _safe_float(zone.get("target_temp", 0.0)),
        cumulative_heat=max(0.0, _safe_float(zone.get("temperature", 0.0)) - _safe_float(zone.get("target_temp", 0.0))) * 6.0,
    )
    return {"zone": zone, "risk": risk}


def render_kpis() -> None:
    utilization = st.session_state.warehouse_state.get_utilization()
    alerts = st.session_state.warehouse_state.get_all_alerts()
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    with kpi1:
        st.markdown(
            f"<div class='kpi-card'><div class='kpi-icon'>📦</div><div class='kpi-label'>Utilisasi Gudang</div><div class='kpi-value'>{utilization:.1f}%</div><div class='kpi-sub'>Kapasitas terserap</div></div>",
            unsafe_allow_html=True,
        )
    with kpi2:
        alert_icon = "⚠️" if len(alerts) > 0 else "✅"
        st.markdown(
            f"<div class='kpi-card'><div class='kpi-icon'>{alert_icon}</div><div class='kpi-label'>Alert Aktif</div><div class='kpi-value'>{len(alerts)}</div><div class='kpi-sub'>Zona butuh atasi</div></div>",
            unsafe_allow_html=True,
        )
    with kpi3:
        st.markdown(
            f"<div class='kpi-card'><div class='kpi-icon'>✅</div><div class='kpi-label'>Produk Terselamatkan</div><div class='kpi-value'>{st.session_state.saved_kg_week:.0f} kg</div><div class='kpi-sub'>Minggu ini aman</div></div>",
            unsafe_allow_html=True,
        )
    with kpi4:
        st.markdown(
            f"<div class='kpi-card'><div class='kpi-icon'>💰</div><div class='kpi-label'>Nilai Terjaga</div><div class='kpi-value'>{money_to_juta(float(st.session_state.value_terjaga_rp))}</div><div class='kpi-sub'>Stok dalam batas aman</div></div>",
            unsafe_allow_html=True,
        )


def render_fifo_tab() -> None:
    st.subheader("🎯 FIFO Picker Assistant")
    # Input mode: Dropdown (recommended) or Ketik manual
    input_mode = st.radio("Mode input", ["Dropdown", "Ketik"], index=0, key="fifo_input_mode")

    pick_query = ""
    if input_mode == "Dropdown":
        products = st.session_state.warehouse_state.products
        if products:
            names = sorted({p.name for p in products.values()})
            racks = sorted({p.rack for p in products.values()})
            batches = sorted(products.keys())
            options_map = {}
            # for b in batches:
            #     options_map[f"Batch • {b}"] = b
            for n in names:
                options_map[f"Nama • {n}"] = n
            # for r in racks:
            #     options_map[f"Rak • {r}"] = r
            option_labels = list(options_map.keys())
            default_index = 0 if option_labels else None
            selected_label = st.selectbox(
                "Daftar Nama Produk",
                option_labels,
                index=default_index if default_index is not None else 0,
                key="fifo_select_label",
            ) if option_labels else None
            if selected_label:
                pick_query = options_map[selected_label]
        else:
            st.info("📦 Belum ada data produk untuk ditampilkan.")
            pick_query = ""
    else:
        pick_query = st.text_input("Cari barang / rak", value="Susu", placeholder="Contoh: Susu, AY-2291, A28")

    pick_result = st.session_state.warehouse_state.recommend_pick(pick_query)
    if pick_result:
        st.markdown(
            f"""
            <div class="rack-card">
                <div class="story-label">✨ Rekomendasi AI</div>
                <div class="rack-code">Rak {pick_result['rack']}</div>
                <div class="story-text"><strong>{pick_result['name']}</strong> batch <strong>{pick_result['batch']}</strong> harus diambil duluan.</div>
                <div class="story-text">⏰ Sisa umur aman: <strong>{pick_result['expired_hours']:.1f} jam</strong></div>
                <div class="story-text">📝 {pick_result['reason']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info("💡 Pilih dari daftar atau ketik manual untuk melihat rak prioritas FIFO.")


def render_alert_banner() -> None:
    alerts = st.session_state.warehouse_state.get_all_alerts()
    if not alerts:
        return
    top = alerts[0]
    auto_actions = "\n".join(f"• {action}" for action in top.get("auto_actions", []))

    # Card container with button inside the same card, using a form to avoid duplicate-key issues
    card = st.container(border=True)
    with card:
        # Create a stable alert id: prefer product-specific when present
        alert_id = (
            (f"product:{top['products'][0]}" if top.get("products") else None)
            or f"zone:{top.get('zone_id', 'unknown')}"
        )
        with st.form(f"resolve_form_{alert_id}"):
            left, right = st.columns([0.82, 0.18])
            with left:
                st.markdown(
                    f"""
                    <div style="font-weight:900; font-size:18px; margin-bottom:6px;">🚨 ALERT — {top.get('level', 'MED')}</div>
                    <div style="margin-bottom:10px; line-height:1.6;">{top.get('message', '')}</div>
                    <div style="font-size:13px; font-weight:600;">
                        <strong>⚡ Tindakan otomatis:</strong><br/>
                        {auto_actions}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with right:
                submitted = st.form_submit_button("✅ Resolve", use_container_width=True)
            if submitted:
                # Create or update active_alerts
                if not hasattr(st.session_state.warehouse_state, 'active_alerts'):
                    st.session_state.warehouse_state.active_alerts = {}
                st.session_state.warehouse_state.active_alerts[alert_id] = {
                    "id": alert_id,
                    "zone_id": top.get("zone_id"),
                    "message": top.get("message"),
                    "level": top.get("level"),
                    "status": "resolved",
                    "resolved_at": datetime.now().isoformat(timespec="seconds"),
                }
                st.session_state.warehouse_state._save_products_to_json()
                # Add to live feed
                append_feed("RESOLVED", f"{top.get('zone_label', top.get('zone_id'))}: {top.get('message')} — ditandai selesai.", "green")
                st.success("✅ Alert berhasil di-resolve!")
                st.rerun()


def render_zone_card(zone_id: str) -> None:
    zone = st.session_state.warehouse_state.get_zone_status(zone_id)
    products_html = []
    for product in zone["products"]:
        products_html.append(
            f"<li><span style='color:#0f172a; font-weight:700;'>{product['batch']}</span> — {product['name']} • {product['weight_kg']:.0f}kg • ⏰ {format_countdown(product['expired_hours'])}</li>"
        )
    products_html = "".join(products_html) or "<li style='color:#94a3b8;'>📦 Tidak ada produk</li>"
    badge_class = status_badge(zone["status"])
    st.markdown(
        f"""
        <div class="zone-card">
            <div class="zone-name">📍 {zone['label']}</div>
            <div class="zone-meta">Target {int(round(zone['target_temp']))} derajat celcius +- {int(round(zone['tolerance']))}</div>
            <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:14px; align-items:center;">
                <span class="{badge_class}">{zone['status']}</span>
                <span class="badge-info">🌡️ {zone['temperature']:.1f}°C</span>
                <span class="badge-purple">💧 {zone['humidity']:.0f}%</span>
                <span class="badge-info">📦 {len(zone['products'])} item</span>
            </div>
            <div style="background:#f8fafc; border-radius:14px; padding:12px; border:1px solid #e2e8f0;">
                <ul style="padding-left:18px; margin:0; color:#0f172a; font-size:13px; line-height:1.6;">{products_html}</ul>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_live_feed_tab() -> None:
    st.subheader("📡 Live AI Feed")
    col1, col2 = st.columns([1, 2])
    with col1:
        # Streamlit syncs session_state via key; no manual assignment needed
        st.checkbox("Auto-refresh", key="auto_refresh_feed")
    with col2:
        st.caption("Feed terbaru di atas • Update tiap 4 detik")

    feed_container = st.container(height=500, border=True)
    
    with feed_container:
        for entry in reversed(st.session_state.feed_log[-40:]):
            dot_class = tone_to_dot(entry.get("tone", "green"))
            st.markdown(
                f"""
                <div class="feed-item">
                    <div class="feed-dot {dot_class}"></div>
                    <div style="flex-grow:1;">
                        <div class="feed-time">{entry.get('timestamp', '')}</div>
                        <div class="feed-msg">{entry.get('message', '')}</div>
                        <div class="feed-tag">{entry.get('tag', 'INFO')}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Auto-refresh ONLY inside this tab
    if st.session_state.is_live_mode and st.session_state.auto_refresh_feed:
        st.session_state.last_feed_refresh = time.time()
        time.sleep(3.5)
        st.rerun()


def build_certificate_history(zone_id: str) -> list:
    history_df = snapshot_history()
    if history_df.empty:
        return []
    zone_history = history_df[history_df["zone_id"] == zone_id].tail(16)
    history = []
    for _, row in zone_history.iterrows():
        history.append(
            {
                "time": row["timestamp"],
                "event": f"{row['zone_id']} • {row['status']}",
                "temp": row["temperature"],
                "status": row["status"],
            }
        )
    return history


def render_scan_tab() -> None:
    st.subheader("🔍 Scan Produk & Sertifikat Digital")
    st.caption("Masukkan batch ID untuk generate sertifikat cold chain.")

    # 1) Chips of available batches
    available_batches = list(st.session_state.warehouse_state.products.keys())
    if available_batches:
        st.markdown("**Batch tersedia — klik untuk isi otomatis:**")
        cols = st.columns(min(len(available_batches), 5))
        for i, b in enumerate(available_batches[:5]):
            with cols[i]:
                if st.button(b, key=f"chip_{b}", use_container_width=True):
                    st.session_state["scan_batch_input"] = b

    # 2) Text input with default = saved value or first available (avoid policy conflict)
    default_batch = st.session_state.get("scan_batch_input", (available_batches[0] if available_batches else ""))
    col1, col2 = st.columns([3, 1])
    with col1:
        if "scan_batch_input" in st.session_state:
            batch_id = st.text_input("Batch ID", key="scan_batch_input", placeholder="Contoh: AY-2291")
        else:
            batch_id = st.text_input("Batch ID", value=default_batch, key="scan_batch_input", placeholder="Contoh: AY-2291")
    with col2:
        submit = st.button("🔍 Generate Sertifikat", type="primary", use_container_width=True)

    # 3) If not clicked yet → auto-preview first valid batch to avoid empty tab
    if not submit:
        products = st.session_state.warehouse_state.products
        if batch_id and batch_id in products:
            if batch_id not in st.session_state.generated_certificates:
                try:
                    product = products[batch_id]
                    zone_history = build_certificate_history(product.zone)
                    cert = generate_certificate(batch_id, st.session_state.warehouse_state, zone_history)
                    st.session_state.generated_certificates[batch_id] = cert
                    st.caption(f"ℹ️ Menampilkan pratinjau sertifikat untuk batch {batch_id}.")
                except Exception:
                    st.info("👆 Klik tombol Generate Sertifikat untuk membuat sertifikat batch terpilih.")
                    return
        else:
            st.info("👆 Pilih batch yang valid atau tambahkan produk terlebih dahulu, lalu klik Generate Sertifikat.")
            return

    # 4) Validate batch exists
    if batch_id not in st.session_state.warehouse_state.products:
        st.error(f"❌ Batch **{batch_id}** tidak ditemukan.\n\n💡 Tersedia: {', '.join(available_batches)}")
        return

    # 5) Build history and generate certificate
    try:
        product = st.session_state.warehouse_state.products[batch_id]
        zone_history = build_certificate_history(product.zone)
        cert = generate_certificate(batch_id, st.session_state.warehouse_state, zone_history)
        st.session_state.generated_certificates[batch_id] = cert
    except Exception as e:
        st.error(f"⚠️ Gagal membuat sertifikat: {e}")
        return

    # 6) Success confirmation
    st.success(f"✅ Sertifikat **{batch_id}** berhasil digenerate!")

    # 7) Render certificate HTML (fallback to JSON when needed)
    cert = st.session_state.generated_certificates.get(batch_id)
    try:
        # Use components.html to ensure full HTML rendering in all Streamlit versions
        components.html(render_certificate_html(cert), height=560, scrolling=True)
    except Exception:
        st.json(cert)

    # 8) Chain metrics
    cs = cert.get("chain_summary", {})
    ra = cert.get("risk_assessment", {})
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Min Suhu", f"{cs.get('min_temp', 0):.1f}°C")
    with m2:
        st.metric("Max Suhu", f"{cs.get('max_temp', 0):.1f}°C")
    with m3:
        st.metric("Excursion", f"{cs.get('excursion_count', 0)}x ({cs.get('excursion_total_minutes', 0)} mnt)")
    with m4:
        st.metric("Sisa Aman", f"{ra.get('estimated_safe_hours_remaining', 0):.1f} jam")

    # 9) Compliance banner
    compliance = cs.get("compliance_status", "COMPLIANT")
    compliance_color = "#15803d" if compliance == "COMPLIANT" else "#b91c1c"
    st.markdown(
        f"<div style='margin-top:8px; padding:10px 14px; border-radius:12px; background:#f0f9ff; "
        f"border-left:4px solid {compliance_color}; font-weight:700; color:{compliance_color};'>"
        f"Status: {compliance} — {ra.get('recommendation', '-')}</div>",
        unsafe_allow_html=True,
    )

    # 10) Temperature timeline chart
    st.markdown("### 📈 Grafik Perjalanan Suhu")
    timeline = cert.get("timeline", [])
    if timeline:
        chart_df = pd.DataFrame({"Suhu (°C)": [t.get("temp", 0.0) for t in timeline]}, index=range(len(timeline)))
        st.line_chart(chart_df, use_container_width=True, height=200)
    else:
        st.info("📊 Belum ada data histori suhu untuk batch ini.")

    # 11) Timeline list removed (redundant with chart for this demo)

    # 12) QR data preview
    qr_data = cert.get("qr_data", "")
    if qr_data:
        st.markdown("### 📱 QR Data (simulasi)")
        st.code(qr_data, language="text")


def render_insight_tab() -> None:
    st.subheader("💡 Insight Tersembunyi & Rekomendasi")
    st.caption("Pola dan insight dari histori operasional untuk optimasi gudang.")

    history_df = snapshot_history()
    auto_insights = _compute_auto_insights(history_df)

    hardcoded = [
        {
            "judul": "📈 Pola suhu naik berulang tiap pagi",
            "deskripsi": "Suhu Zona A naik 0.8–1.4°C setiap 07:00–08:30. Korelasi: pintu staging dibuka saat shift change + truk pagi.",
            "saving": "Rp 18.0 juta",
            "rekomendasi": "Stagger penerimaan: beku 07:00, kering 08:30. Pisahkan alur staging-zona dingin.",
            "confidence": 87,
            "is_live": False,
        },
        {
            "judul": "🚚 Bottleneck dok muat setiap Jumat 14:00–15:30",
            "deskripsi": "Reject rate naik 34% Jumat sore. Penyebab: shift overlap + supplier terlambat + angin barat.",
            "saving": "Rp 26.5 juta",
            "rekomendasi": "Tambah 1 operator Jumat sore. Pasang door-stopper. Pindah jadwal supplier ke Kamis.",
            "confidence": 92,
            "is_live": False,
        },
        {
            "judul": "⏰ Batch expired lolos tanpa reminder otomatis",
            "deskripsi": "12 batch/30 hari terakhir expired tertinggal di gudang karena tak masuk antrian FIFO.",
            "saving": "Rp 12.4 juta",
            "rekomendasi": "Alert otomatis 36 jam sebelum expired. Flag saat <24 jam. Wajib scan sebelum pindah zona.",
            "confidence": 95,
            "is_live": False,
        },
    ]

    all_insights = auto_insights + hardcoded

    for i, item in enumerate(all_insights, 1):
        confidence = int(item.get("confidence", 80))
        conf_color = "#15803d" if confidence >= 90 else ("#b45309" if confidence >= 75 else "#b91c1c")
        live_badge = (
            "&nbsp;&nbsp;<span style='background:#dbeafe;color:#1e40af;padding:2px 8px; border-radius:6px;font-size:10px;'>LIVE</span>"
            if item.get("is_live") else ""
        )
        st.markdown(
            f"""
            <div class="subtle-card" style="margin-bottom:16px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.12em; color:#64748b; font-weight:900;">
                        💡 INSIGHT #{i} {live_badge}
                    </div>
                    <div style="font-size:11px; font-weight:800; color:{conf_color};">Confidence: {confidence}%</div>
                </div>
                <h3 style="margin:0 0 10px 0; font-size:17px; color:#0f172a;">{item['judul']}</h3>
                <p style="margin:0 0 10px 0; color:#334155; line-height:1.6; font-size:13px;">{item['deskripsi']}</p>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:8px;">
                    <div style="background:#f0fdf4; border-radius:10px; padding:10px 12px; border-left:3px solid #22c55e;">
                        <div style="font-size:10px; color:#64748b; font-weight:900; margin-bottom:4px;">💰 POTENSI PENGHEMATAN</div>
                        <div style="font-size:15px; font-weight:900; color:#15803d;">{item['saving']}/bln</div>
                    </div>
                    <div style="background:#eff6ff; border-radius:10px; padding:10px 12px; border-left:3px solid #3b82f6;">
                        <div style="font-size:10px; color:#64748b; font-weight:900; margin-bottom:4px;">🎯 REKOMENDASI</div>
                        <div style="font-size:12px; color:#1e40af; line-height:1.5;">{item['rekomendasi']}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if not history_df.empty and len(history_df) >= 5:
        st.markdown("---")
        st.markdown("### 📊 Histori Risk Score per Zona (simulasi live)")
        pivot = history_df.pivot_table(index="timestamp", columns="zone_id", values="risk_score", aggfunc="mean")
        st.line_chart(pivot, use_container_width=True, height=220)


def render_map_tab() -> None:
    render_alert_banner()

    cold = _zone_model_summary("A_dingin")
    dry = _zone_model_summary("D_kering")
    stage = st.session_state.warehouse_state.get_zone_status("staging")
    dock_options = st.session_state.coldmind_engine.generate_decision_options("dok muat")
    dock_rec = dock_options[0]["option_name"] if dock_options else "Prioritaskan suhu-sensitif"
    susu_pick = st.session_state.warehouse_state.recommend_pick("Susu") or {}

    # 4 cards 1 row — HTML grid untuk kontrol penuh
    st.markdown(
        f"""
    <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:20px;">
      <div class="kpi-card" style="padding:14px 16px;">
        <div class="kpi-label">❄️ Zona Dingin</div>
        <div style="font-size:15px; font-weight:800; margin:6px 0 4px; color:#0f172a;">
          {cold['zone']['label']}
        </div>
        <div style="font-size:13px; font-weight:700; color:#0f172a;">
          Risk: {cold['risk']['risk_score']:.2f} · {cold['risk']['source']}
        </div>
        <div style="font-size:12px; color:#64748b; margin-top:4px;">
          Safe: {cold['risk']['safe_hours']:.1f} jam
        </div>
      </div>
      <div class="kpi-card" style="padding:14px 16px;">
        <div class="kpi-label">📦 Zona Kering</div>
        <div style="font-size:15px; font-weight:800; margin:6px 0 4px; color:#0f172a;">
          {dry['zone']['label']}
        </div>
        <div style="font-size:13px; font-weight:700; color:#0f172a;">FIFO aktif · Slot aman</div>
        <div style="font-size:12px; color:#64748b; margin-top:4px;">
          Batch: {susu_pick.get('batch', '-')}
        </div>
      </div>
      <div class="kpi-card" style="padding:14px 16px;">
        <div class="kpi-label">⚠️ Staging Area</div>
        <div style="font-size:15px; font-weight:800; margin:6px 0 4px; color:#0f172a;">
          {stage['label']}
        </div>
        <div style="font-size:13px; font-weight:700; color:#0f172a;">
          Suhu: {stage['temperature']:.1f}°C · Target {stage['target_temp']:.1f}°C
        </div>
        <div style="font-size:12px; color:#64748b; margin-top:4px;">Status: {stage['status']}</div>
      </div>
      <div class="kpi-card" style="padding:14px 16px;">
        <div class="kpi-label">🚚 Dok Muat</div>
        <div style="font-size:15px; font-weight:800; margin:6px 0 4px; color:#0f172a;">
          Smart Scheduling
        </div>
        <div style="font-size:13px; font-weight:700; color:#0f172a; white-space:normal; word-break:break-word;">
          {dock_rec}
        </div>
        <div style="font-size:12px; color:#64748b; margin-top:4px;">Prioritas: suhu-sensitif</div>
      </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # Zone cards — 2 kolom
    left_col, right_col = st.columns(2, gap="large")
    zone_ids = list(st.session_state.warehouse_state.zones.keys())
    for index, zone_id in enumerate(zone_ids):
        with left_col if index % 2 == 0 else right_col:
            render_zone_card(zone_id)

    # Inventory table tetap di bawah (kode asli dipertahankan)
    st.markdown("---")
    st.markdown("### 📊 Inventori Produk Lengkap")

    inventory_data = []
    for batch_id, product in st.session_state.warehouse_state.products.items():
        inventory_data.append(
            {
                "Batch": batch_id,
                "Nama": product.name,
                "Zone": st.session_state.warehouse_state.zones[product.zone]["label"],
                "Rak": product.rack,
                "Berat (kg)": f"{product.weight_kg:.1f}",
                "Expired (jam)": f"{product.expired_hours:.1f}",
                "Status": product.status,
            }
        )

    if inventory_data:
        df = pd.DataFrame(inventory_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Quick actions
        st.markdown("#### 🛠️ Aksi Cepat")
        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            all_batches = list(st.session_state.warehouse_state.products.keys())
            batch_to_move = st.selectbox(
                "Pilih Batch",
                all_batches if all_batches else [],
                key="move_batch",
            )
        with col2:
            zone_options = list(st.session_state.warehouse_state.zones.keys())
            to_zone = st.selectbox("Ke Zona", zone_options, key="move_to_zone") if batch_to_move else None
        with col3:
            default_rack = (
                st.session_state.warehouse_state.products[batch_to_move].rack if batch_to_move else ""
            )
            new_rack = st.text_input("Rak Baru", value=default_rack, key="move_new_rack")

        mv_col1, mv_col2 = st.columns([0.2, 0.8])
        with mv_col1:
            if st.button("📍 Pindahkan", key="btn_move", use_container_width=True, disabled=not batch_to_move):
                result = st.session_state.warehouse_state.move_product(batch_to_move, to_zone=to_zone, new_rack=new_rack)
                if result.get("status") == "ok":
                    st.success(result.get("message", "Dipindahkan"))
                    st.rerun()
                else:
                    st.error(result.get("message", "Gagal memindahkan"))
    else:
        st.info("📦 Tidak ada produk di gudang. Tambahkan produk melalui sidebar!")


def sidebar_controls() -> None:
    st.sidebar.markdown("# 🏭 ColdMind v1.0")
    st.sidebar.success("✅ Sistem Aktif")
    st.sidebar.markdown("---")
    
    # Live Mode Toggle
    st.sidebar.markdown("### 🔴 Mode Live")
    is_live = st.sidebar.checkbox("Auto-refresh update real-time setiap 3 detik", value=st.session_state.is_live_mode, key="live_mode_toggle")
    st.session_state.is_live_mode = is_live
    if is_live:
        st.sidebar.caption("Rekomendasi update real-time")
    else:
        st.sidebar.caption("Manual refresh (F5)")
    st.sidebar.markdown("---")
    
    st.sidebar.markdown("### 🎬 Inject Skenario")
    st.sidebar.radio(
        "Pilih skenario",
        ["Normal", "Suhu Naik", "Truk Terlambat", "Expired Alert"],
        key="scenario_picker",
        label_visibility="collapsed",
    )
    col1, col2 = st.sidebar.columns([1, 1])
    with col1:
        st.button("▶️ Terapkan", on_click=lambda: st.session_state.__setitem__("apply_scenario_now", True), use_container_width=True)
    st.sidebar.markdown("### ⚡ Kecepatan")
    # Use Session State default; do not pass a value param for an existing key
    st.sidebar.slider("Kecepatan", 1, 5, step=1, key="speed_factor", format="%dx", label_visibility="collapsed")
    st.sidebar.markdown("---")
    
    # Product Management
    st.sidebar.markdown("### 📦 Manajemen Produk")
    with st.sidebar.expander("➕ Tambah Produk", expanded=False):
        zone_select = st.selectbox("Pilih Zone", ["A_dingin", "B_beku", "C_farmasi", "D_kering", "staging"], key="add_zone")
        batch_input = st.text_input("Batch ID (cth: AY-2293)", key="add_batch")
        name_input = st.text_input("Nama Produk (cth: Ayam Beku)", key="add_name")
        weight_input = st.number_input("Berat (kg)", min_value=0.1, value=50.0, key="add_weight")
        expired_input = st.number_input("Expired (jam)", min_value=1, value=72, key="add_expired")
        rack_input = st.text_input("Rak (cth: A01)", value="A01", key="add_rack")
        price_input = st.number_input("Harga/kg (Rp)", min_value=1000, value=50000, step=1000, key="add_price")
        
        if st.button("✅ Tambah", key="btn_add_product", use_container_width=True):
            if batch_input and name_input:
                result = st.session_state.warehouse_state.add_product(
                    zone_select, batch_input, name_input, weight_input, float(expired_input), rack_input, int(price_input)
                )
                if result["status"] == "ok":
                    st.success(result["message"])
                    st.rerun()
                else:
                    st.error(result["message"])
            else:
                st.warning("Batch ID dan Nama Produk harus diisi!")
    
    with st.sidebar.expander("❌ Hapus Produk", expanded=False):
        all_batches = list(st.session_state.warehouse_state.products.keys())
        if all_batches:
            batch_to_remove = st.selectbox("Pilih Batch untuk dihapus", all_batches, key="remove_batch")
            if st.button("🗑️ Hapus", key="btn_remove_product", use_container_width=True):
                result = st.session_state.warehouse_state.remove_product(batch_to_remove)
                if result["status"] == "ok":
                    st.success(result["message"])
                    st.rerun()
                else:
                    st.error(result["message"])
        else:
            st.info("Tidak ada produk di gudang")
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ℹ️ Info Teknis")
    st.sidebar.write("🤖 Model: Hybrid LSTM+Transformer")
    st.sidebar.write("📊 Data: Sintetis + Rule-based")
    st.sidebar.write("📦 Versi: Demo 1.0")


def main() -> None:
    inject_styles()
    init_state()
    sidebar_controls()
    apply_scenario_if_requested()
    advance_simulation()

    render_header()
    render_kpis()

    tab_map, tab_fifo, tab_feed, tab_scan, tab_insight = st.tabs(["Peta Gudang", "FIFO Picker Assistant", "Live AI Feed", "Scan Produk", "Insight Tersembunyi"])

    with tab_map:
        render_map_tab()

    with tab_fifo:
        render_fifo_tab()

    # Render content tabs before Live Feed so feed's rerun doesn't interrupt them
    with tab_scan:
        try:
            render_scan_tab()
        except Exception as e:
            import traceback
            st.error(f"ERROR in render_scan_tab: {e}")
            st.code(traceback.format_exc())

    with tab_insight:
        try:
            render_insight_tab()
        except Exception as e:
            import traceback
            st.error(f"ERROR in render_insight_tab: {e}")
            st.code(traceback.format_exc())

    # Place Live Feed last; its scoped auto-refresh may trigger st.rerun()
    with tab_feed:
        render_live_feed_tab()
    
    # Global auto-refresh removed; refresh scoped to Live AI Feed tab only


if __name__ == "__main__":
    main()
