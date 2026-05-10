"""Generator sertifikat digital cold chain untuk demo ColdMind."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json
import random
from typing import Dict, List
import urllib.parse


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def _generate_certificate_id() -> str:
    today = datetime.now().strftime("%Y%m%d")
    suffix = f"{random.randint(0, 99999):05d}"
    return f"CERT-{today}-{suffix}"


def _normalize_history(history: List[dict]) -> List[dict]:
    timeline = []
    for item in history or []:
        timestamp = item.get("timestamp") or item.get("time") or datetime.now().isoformat()
        timeline.append(
            {
                "time": str(timestamp),
                "event": str(item.get("event") or item.get("message") or item.get("status") or "Observasi rutin"),
                "temp": _safe_float(item.get("temp", item.get("temperature", 0.0))),
                "status": str(item.get("status") or item.get("level") or "INFO"),
            }
        )
    return timeline


def generate_certificate(batch_id: str, warehouse_state, history: list) -> dict:
    """Generate sertifikat digital cold chain untuk satu batch produk."""

    product = None
    if hasattr(warehouse_state, "products"):
        product = warehouse_state.products.get(batch_id)

    if product is None:
        for candidate in getattr(warehouse_state, "products", {}).values():
            if getattr(candidate, "batch", None) == batch_id:
                product = candidate
                break

    if product is None:
        raise ValueError(f"Batch {batch_id} tidak ditemukan di gudang.")

    zone = getattr(warehouse_state, "zones", {}).get(getattr(product, "zone", "staging"), {})
    temperature = _safe_float(zone.get("temperature", 0.0))
    target_temp = _safe_float(zone.get("target_temp", 0.0))
    tolerance = max(0.5, _safe_float(zone.get("tolerance", 3.0), 3.0))

    normalized_history = _normalize_history(history)
    temps = [row["temp"] for row in normalized_history if row["temp"] is not None]
    if not temps:
        temps = [temperature, temperature + 0.3, temperature - 0.2, temperature + 0.1]

    excursion_count = sum(1 for temp in temps if abs(temp - target_temp) > tolerance)
    excursion_total_minutes = int(excursion_count * 18)
    total_duration_hours = round(max(1.0, len(temps) * 1.0), 1)
    min_temp = round(min(temps), 1)
    max_temp = round(max(temps), 1)
    avg_temp = round(sum(temps) / len(temps), 1)

    if excursion_count == 0:
        compliance_status = "COMPLIANT"
    elif excursion_count <= 2:
        compliance_status = "MINOR_EXCURSION"
    elif excursion_count <= 5:
        compliance_status = "MAJOR_EXCURSION"
    else:
        compliance_status = "FAILED"

    final_risk_score = min(1.0, max(0.0, (abs(avg_temp - target_temp) / max(1.0, tolerance)) * 0.3 + excursion_count * 0.08))
    estimated_safe_hours_remaining = max(0.0, float(getattr(product, "expired_hours", 0.0)) - excursion_count * 0.75)
    if compliance_status == "COMPLIANT":
        recommendation = "Batch layak dilanjutkan sesuai prosedur cold chain normal."
    elif compliance_status == "MINOR_EXCURSION":
        recommendation = "Batch aman bersyarat, lakukan monitoring lebih rapat dan simpan bukti audit."
    elif compliance_status == "MAJOR_EXCURSION":
        recommendation = "Batch perlu inspeksi supervisor sebelum dipindahkan ke tahap berikutnya."
    else:
        recommendation = "Batch tidak direkomendasikan untuk distribusi sebelum evaluasi ulang." 

    if not normalized_history:
        normalized_history = [
            {"time": datetime.now().isoformat(timespec="seconds"), "event": "Sertifikat dibuat", "temp": avg_temp, "status": compliance_status}
        ]

    cert_dict = {
        "batch_id": batch_id,
        "product_name": getattr(product, "name", "Unknown"),
        "certificate_id": _generate_certificate_id(),
        "issued_at": datetime.now().isoformat(timespec="seconds"),
        "chain_summary": {
            "total_duration_hours": total_duration_hours,
            "min_temp": min_temp,
            "max_temp": max_temp,
            "avg_temp": avg_temp,
            "excursion_count": int(excursion_count),
            "excursion_total_minutes": int(excursion_total_minutes),
            "compliance_status": compliance_status,
        },
        "timeline": normalized_history[-12:],
        "risk_assessment": {
            "final_risk_score": round(float(final_risk_score), 3),
            "estimated_safe_hours_remaining": round(float(estimated_safe_hours_remaining), 1),
            "recommendation": recommendation,
        },
        "qr_data": json.dumps(
            {
                "certificate_id": None,  # diisi setelah dict final terbentuk
                "batch_id": batch_id,
                "product_name": getattr(product, "name", "Unknown"),
                "status": compliance_status,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
    }

    qr_payload = json.loads(cert_dict["qr_data"])
    qr_payload["certificate_id"] = cert_dict["certificate_id"]
    cert_dict["qr_data"] = json.dumps(qr_payload, ensure_ascii=False, separators=(",", ":"))
    return cert_dict


def render_certificate_html(cert_dict) -> str:
    """Render sertifikat dalam bentuk HTML card yang siap ditampilkan di Streamlit."""

    summary = cert_dict.get("chain_summary", {})
    risk = cert_dict.get("risk_assessment", {})
    timeline = cert_dict.get("timeline", [])

    status_color = {
        "COMPLIANT": "#0f766e",
        "MINOR_EXCURSION": "#b45309",
        "MAJOR_EXCURSION": "#c2410c",
        "FAILED": "#991b1b",
    }.get(summary.get("compliance_status", "COMPLIANT"), "#0f766e")

    timeline_rows = "".join(
        f"<tr><td>{row.get('time', '')}</td><td>{row.get('event', '')}</td><td>{_safe_float(row.get('temp', 0.0)):.1f}°C</td><td>{row.get('status', '')}</td></tr>"
        for row in timeline
    ) or "<tr><td colspan='4'>Tidak ada riwayat tambahan</td></tr>"

    cid = cert_dict.get("certificate_id", "CERT")
    qr_btn_id = f"qrBtn_{cid}"
    qr_modal_id = f"qrModal_{cid}"
    qr_code_id = f"qrCode_{cid}"
    bc_btn_id = f"bcBtn_{cid}"
    bc_modal_id = f"bcModal_{cid}"

    qr_url = "https://quickchart.io/qr?text=" + urllib.parse.quote(cert_dict.get('qr_data', '')) + "&size=220&margin=2"

    return f"""
    <div style="
        border: 1px solid rgba(15, 23, 42, 0.12);
        border-radius: 20px;
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        box-shadow: 0 12px 40px rgba(15, 23, 42, 0.12);
        padding: 24px;
        color: #0f172a;
        font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, 'Noto Sans', 'Liberation Sans', sans-serif;
    ">
        <div style="display:flex; justify-content:space-between; gap:16px; align-items:flex-start; flex-wrap:wrap;">
            <div>
                <div style="font-size:12px; text-transform:uppercase; letter-spacing:0.12em; color:#64748b;">Digital Cold Chain Certificate</div>
                <h2 style="margin:6px 0 4px 0; font-size:28px;">{cert_dict.get('product_name', 'Unknown')}</h2>
                <div style="color:#475569; font-size:15px;">Batch <strong>{cert_dict.get('batch_id', '')}</strong> • ID <strong>{cert_dict.get('certificate_id', '')}</strong></div>
            </div>
            <div style="padding:12px 16px; border-radius:16px; background:{status_color}; color:white; font-weight:700; font-size:14px;">
                {summary.get('compliance_status', 'COMPLIANT')}
            </div>
        </div>

        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:12px; margin-top:18px;">
            <div style="background:#f8fafc; border-radius:16px; padding:14px; border:1px solid #e2e8f0;"><div style="color:#64748b; font-size:12px;">Durasi</div><div style="font-size:22px; font-weight:700;">{summary.get('total_duration_hours', 0):.1f} jam</div></div>
            <div style="background:#f8fafc; border-radius:16px; padding:14px; border:1px solid #e2e8f0;"><div style="color:#64748b; font-size:12px;">Min / Max</div><div style="font-size:22px; font-weight:700;">{summary.get('min_temp', 0):.1f}° / {summary.get('max_temp', 0):.1f}°</div></div>
            <div style="background:#f8fafc; border-radius:16px; padding:14px; border:1px solid #e2e8f0;"><div style="color:#64748b; font-size:12px;">Excursion</div><div style="font-size:22px; font-weight:700;">{summary.get('excursion_count', 0)}x</div></div>
            <div style="background:#f8fafc; border-radius:16px; padding:14px; border:1px solid #e2e8f0;"><div style="color:#64748b; font-size:12px;">Risk Akhir</div><div style="font-size:22px; font-weight:700;">{risk.get('final_risk_score', 0):.3f}</div></div>
        </div>

        <div style="margin-top:20px; padding:16px; border-radius:16px; background:#fff7ed; border:1px solid #fed7aa;">
            <div style="font-weight:700; color:#9a3412; margin-bottom:4px;">Rekomendasi</div>
            <div style="color:#7c2d12;">{risk.get('recommendation', '')}</div>
        </div>

        <div style="margin-top:16px; display:flex; gap:10px; flex-wrap:wrap;">
            <button id="{qr_btn_id}" style="background:#0ea5e9; color:white; font-weight:800; border:none; padding:10px 14px; border-radius:10px; cursor:pointer;">Tampilkan QR Sertifikat</button>
            <button id="{bc_btn_id}" style="background:#0ea5e9; color:white; font-weight:800; border:none; padding:10px 14px; border-radius:10px; cursor:pointer;">Tampilkan Barcode</button>
        </div>

        <div style="margin-top:20px;">
            <div style="font-weight:700; margin-bottom:10px;">Timeline Perjalanan Batch</div>
            <table style="width:100%; border-collapse:collapse; font-size:13px;">
                <thead>
                    <tr style="text-align:left; color:#64748b; border-bottom:1px solid #e2e8f0;">
                        <th style="padding:10px 8px;">Waktu</th>
                        <th style="padding:10px 8px;">Event</th>
                        <th style="padding:10px 8px;">Suhu</th>
                        <th style="padding:10px 8px;">Status</th>
                    </tr>
                </thead>
                <tbody>
                    {timeline_rows}
                </tbody>
            </table>
        </div>

        <!-- Lightweight modal for QR preview -->
        <div id="qrWrap_{cid}">
            <input type="checkbox" id="qrToggle_{cid}" style="display:none;" />
            <div id="{qr_modal_id}" style="display:none; position:fixed; inset:0; background:rgba(2,6,23,0.55); z-index:9999; align-items:center; justify-content:center;">
            <div style="background:white; border-radius:16px; padding:18px; width:min(92vw, 420px); box-shadow:0 20px 60px rgba(2,6,23,0.35); text-align:center;">
                <div style="font-weight:900; font-size:16px; margin-bottom:6px; color:#0f172a;">QR Sertifikat</div>
                <div style="display:inline-block; padding:8px; border:1px solid #e2e8f0; border-radius:12px;">
                    <img src="{qr_url}" alt="QR" style="width:220px; height:220px; display:block;" />
                </div>
                <div style="margin-top:12px; color:#64748b; font-size:12px; word-break:break-all;">{cert_dict.get('qr_data', '')}</div>
                <div style="margin-top:12px;">
                    <label for="qrToggle_{cid}" style="background:#334155; color:white; font-weight:800; border:none; padding:8px 12px; border-radius:10px; cursor:pointer;">Tutup</label>
                </div>
            </div>
        </div>

        <div id="bcWrap_{cid}">
            <input type="checkbox" id="bcToggle_{cid}" style="display:none;" />
            <div id="{bc_modal_id}" style="display:none; position:fixed; inset:0; background:rgba(2,6,23,0.55); z-index:9999; align-items:center; justify-content:center;">
            <div style="background:white; border-radius:16px; padding:18px; width:min(92vw, 520px); box-shadow:0 20px 60px rgba(2,6,23,0.35); text-align:center;">
                <div style="font-weight:900; font-size:16px; margin-bottom:6px; color:#0f172a;">Barcode Sertifikat (Code 128)</div>
                <div style="display:inline-block; padding:12px; border:1px solid #e2e8f0; border-radius:12px; background:#ffffff;">
                    <img src="https://bwipjs-api.metafloor.com/?bcid=code128&text={{{{cid}}}}&scale=3&includetext&background=ffffff" alt="Barcode" style="max-width:460px; width:100%; height:auto; display:block;" />
                </div>
                <div style="margin-top:12px; color:#64748b; font-size:12px;">{{cid}}</div>
                <div style="margin-top:12px;">
                    <label for="bcToggle_{cid}" style="background:#334155; color:white; font-weight:800; border:none; padding:8px 12px; border-radius:10px; cursor:pointer;">Tutup</label>
                </div>
            </div>
            </div>
        </div>

        <script>
            (function(){{
                var qbtn = document.getElementById('{qr_btn_id}');
                var qmodal = document.getElementById('{qr_modal_id}');
                var qtoggle = document.getElementById('qrToggle_{cid}');
                if (qbtn && qmodal && qtoggle){{
                    qbtn.addEventListener('click', function(){{ qtoggle.checked = true; qmodal.style.display='flex'; }});
                    qmodal.addEventListener('click', function(e){{ if (e.target === qmodal) {{ qtoggle.checked = false; qmodal.style.display='none'; }} }});
                    qtoggle.addEventListener('change', function(){{ qmodal.style.display = qtoggle.checked ? 'flex' : 'none'; }});
                }}

                var bbtn = document.getElementById('{bc_btn_id}');
                var bmodal = document.getElementById('{bc_modal_id}');
                var btoggle = document.getElementById('bcToggle_{cid}');
                if (bbtn && bmodal && btoggle){{
                    bbtn.addEventListener('click', function(){{ btoggle.checked = true; bmodal.style.display='flex'; }});
                    bmodal.addEventListener('click', function(e){{ if (e.target === bmodal) {{ btoggle.checked = false; bmodal.style.display='none'; }} }});
                    btoggle.addEventListener('change', function(){{ bmodal.style.display = btoggle.checked ? 'flex' : 'none'; }});
                }}
            }})();
        </script>
    </div>
    """
