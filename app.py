import io
import math
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_file
from fpdf import FPDF

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
DB_NAME = "hazards.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hazards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            hazard_type TEXT NOT NULL,
            severity INTEGER NOT NULL,
            traffic TEXT NOT NULL,
            weather TEXT NOT NULL,
            notes TEXT,
            risk_score INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            safety_action TEXT NOT NULL,
            recommendation TEXT,
            status TEXT DEFAULT 'Open',
            created_at TEXT NOT NULL
        )
    """)

    # Auto-migrate any missing columns from an older hazards.db schema
    existing_cols = [
        row["name"] for row in conn.execute("PRAGMA table_info(hazards)").fetchall()
    ]
    required_cols = {
        "notes": "TEXT DEFAULT ''",
        "safety_action": "TEXT DEFAULT 'PRIORITY MAINTENANCE: Schedule inspection and deploy warning signage.'",
        "recommendation": "TEXT DEFAULT 'PRIORITY MAINTENANCE: Schedule inspection and deploy warning signage.'",
        "status": "TEXT DEFAULT 'Open'",
        "created_at": "TEXT DEFAULT '2026-11-18 09:00'",
        "traffic": "TEXT DEFAULT 'Medium'",
        "weather": "TEXT DEFAULT 'Clear'",
    }
    for col_name, col_def in required_cols.items():
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE hazards ADD COLUMN {col_name} {col_def}")

    if "recommended_action" in existing_cols:
        conn.execute(
            "UPDATE hazards SET safety_action = recommended_action WHERE safety_action IS NULL OR safety_action = ''"
        )
    elif "action" in existing_cols:
        conn.execute(
            "UPDATE hazards SET safety_action = action WHERE safety_action IS NULL OR safety_action = ''"
        )

    # Seed initial sample records if database is empty
    count = conn.execute("SELECT COUNT(*) FROM hazards").fetchone()[0]
    if count == 0:
        samples = [
            (
                "Silk Board Junction",
                12.9177,
                77.6238,
                "Waterlogging",
                4,
                "High",
                "Rain",
                "Heavy water accumulation near flyover ramp",
                83,
                "High",
                "URGENT DISPATCH: Deploy storm-water pumping unit immediately; divert low-clearance vehicles and place reflective flood depth markers.",
                "URGENT DISPATCH: Deploy storm-water pumping unit immediately.",
                "Open",
                "2026-11-14 15:45",
            ),
            (
                "Outer ring road",
                12.9352,
                77.6245,
                "Broken Signal",
                2,
                "Low",
                "Clear",
                "Signal flickering at pedestrian crossing",
                30,
                "Low",
                "ROUTINE MONITORING: Log for periodic road maintenance. Deploy traffic police for manual junction control; log urgent repair ticket with signal maintenance.",
                "ROUTINE MONITORING: Log for periodic road maintenance.",
                "Open",
                "2026-11-14 16:32",
            ),
            (
                "Baglur Cross",
                13.1285,
                77.6254,
                "Landslide",
                3,
                "Medium",
                "Fog",
                "Loose soil and rocks along service lane",
                70,
                "High",
                "URGENT DISPATCH: Alert traffic control room and restrict heavy vehicles. Close affected lane immediately; dispatch JCB clearance crew and inspect slope stability.",
                "URGENT DISPATCH: Alert traffic control room and restrict heavy vehicles.",
                "Open",
                "2026-11-14 18:24",
            ),
            (
                "Bengaluru",
                12.9716,
                77.5946,
                "Pothole",
                3,
                "Medium",
                "Clear",
                "Deep crater on left lane",
                50,
                "Medium",
                "PRIORITY MAINTENANCE: Schedule inspection within 24 hours. Reduce speed below 30 km/h; deploy reflective warning cones and schedule cold-mix asphalt patching.",
                "PRIORITY MAINTENANCE: Schedule inspection within 24 hours.",
                "Open",
                "2026-11-14 18:29",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO hazards (location, latitude, longitude, hazard_type, severity, traffic, weather, notes, risk_score, risk_level, safety_action, recommendation, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            samples,
        )
    conn.commit()
    conn.close()


def calculate_risk(hazard_type, severity, traffic, weather):
    score = severity * 10

    type_weights = {
        "Landslide": 20,
        "Waterlogging": 18,
        "Oil Spill": 18,
        "Damaged Road": 15,
        "Pothole": 10,
        "Broken Signal": 10,
        "Road Construction": 12,
        "Sharp Curve": 12,
        "Poor Visibility": 10,
        "Missing Sign": 8,
    }
    score += type_weights.get(hazard_type, 10)

    traffic_weights = {"Low": 0, "Medium": 8, "High": 15}
    score += traffic_weights.get(traffic, 5)

    weather_weights = {"Clear": 0, "Rain": 10, "Fog": 12}
    score += weather_weights.get(weather, 0)

    score = min(100, max(5, score))

    if score >= 70:
        level = "High"
    elif score >= 40:
        level = "Medium"
    else:
        level = "Low"

    actions = {
        "Waterlogging": "URGENT DISPATCH: Deploy storm-water pumping unit; divert two-wheelers and install flood-level barricades.",
        "Landslide": "URGENT DISPATCH: Close affected lane immediately; dispatch JCB clearance crew and inspect slope stability.",
        "Pothole": "PRIORITY MAINTENANCE: Schedule inspection within 24 hours. Reduce speed below 30 km/h; deploy warning cones and cold-mix asphalt patching.",
        "Broken Signal": "TRAFFIC CONTROL: Deploy traffic police for manual junction control; log urgent repair ticket with signal maintenance.",
        "Oil Spill": "HAZMAT CLEANUP: Spread absorbent sand immediately; cordon off slippery stretch and warn approaching motorists.",
        "Road Construction": "WORKZONE SAFETY: Install high-visibility reflective barricades, solar blinkers, and advance diversion signage.",
    }
    action = actions.get(
        hazard_type,
        "SAFETY INTERVENTION: Place advance reflective warning signage and schedule civil engineering inspection.",
    )
    if weather in ("Rain", "Fog"):
        action += f" Extra caution advised due to {weather.lower()} conditions reducing braking traction and visibility."

    return score, level, action


def haversine_meters(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ---------------- ADMIN & CORE ROUTES ----------------


@app.route("/")
def dashboard():
    conn = get_db_connection()
    hazards = conn.execute("SELECT * FROM hazards ORDER BY id DESC").fetchall()
    conn.close()

    total = len(hazards)
    high = sum(1 for h in hazards if h["risk_level"] == "High")
    medium = sum(1 for h in hazards if h["risk_level"] == "Medium")
    low = sum(1 for h in hazards if h["risk_level"] == "Low")

    stats = {
        "total": total,
        "high": high,
        "medium": medium,
        "low": low,
    }

    recent = hazards[:6]

    return render_template(
        "dashboard.html",
        hazards=recent,
        recent_hazards=recent,
        stats=stats,
        total=total,
        high=high,
        medium=medium,
        low=low,
    )


@app.route("/add", methods=["GET", "POST"])
def add_hazard():
    if request.method == "POST":
        location = request.form.get("location", "Bengaluru").strip()
        latitude = float(request.form.get("latitude", 12.9716))
        longitude = float(request.form.get("longitude", 77.5946))
        hazard_type = request.form.get("hazard_type", "Pothole")
        severity = int(request.form.get("severity", 3))
        traffic = request.form.get("traffic", "Medium")
        weather = request.form.get("weather", "Clear")
        notes = request.form.get("notes", "").strip()

        if "Pothole" in hazard_type:
            hazard_type = "Pothole"

        risk_score, risk_level, safety_action = calculate_risk(
            hazard_type, severity, traffic, weather
        )
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO hazards (location, latitude, longitude, hazard_type, severity, traffic, weather, notes, risk_score, risk_level, safety_action, recommendation, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?)
        """,
            (
                location,
                latitude,
                longitude,
                hazard_type,
                severity,
                traffic,
                weather,
                notes,
                risk_score,
                risk_level,
                safety_action,
                safety_action,
                created_at,
            ),
        )
        conn.commit()
        conn.close()

        if request.referrer and "/commuter" in request.referrer:
            return redirect(url_for("commuter_portal"))
        return redirect(url_for("records"))

    return render_template("add_hazard.html")


@app.route("/records")
def records():
    q = request.args.get("q", "").strip().lower()
    level = request.args.get("level", "All")

    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM hazards ORDER BY id DESC").fetchall()
    conn.close()

    filtered = []
    for r in rows:
        if level != "All" and r["risk_level"] != level:
            continue
        if q and (
            q not in r["location"].lower() and q not in r["hazard_type"].lower()
        ):
            continue
        filtered.append(r)

    return render_template(
        "records.html", hazards=filtered, current_level=level, query=q
    )


@app.route("/resolve/<int:hazard_id>", methods=["GET", "POST"])
@app.route("/toggle-status/<int:hazard_id>", methods=["GET", "POST"])
def toggle_resolve(hazard_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT status FROM hazards WHERE id = ?", (hazard_id,)
    ).fetchone()
    if row:
        new_status = "Resolved" if row["status"] == "Open" else "Open"
        conn.execute(
            "UPDATE hazards SET status = ? WHERE id = ?",
            (new_status, hazard_id),
        )
        conn.commit()
    conn.close()
    return redirect(url_for("records"))


@app.route("/delete/<int:hazard_id>", methods=["GET", "POST"])
def delete_hazard(hazard_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM hazards WHERE id = ?", (hazard_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("records"))


@app.route("/risk-analysis")
def risk_analysis():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM hazards").fetchall()
    conn.close()

    hazards = [dict(r) for r in rows]
    total = len(hazards)
    high = sum(1 for h in hazards if h["risk_level"] == "High")
    medium = sum(1 for h in hazards if h["risk_level"] == "Medium")
    low = sum(1 for h in hazards if h["risk_level"] == "Low")

    stats = {
        "total": total,
        "high": high,
        "medium": medium,
        "low": low,
    }

    type_counts_dict = {}
    for h in hazards:
        t = h["hazard_type"]
        type_counts_dict[t] = type_counts_dict.get(t, 0) + 1

    type_labels = list(type_counts_dict.keys())
    type_counts = list(type_counts_dict.values())

    return render_template(
        "risk_analysis.html",
        hazards=hazards,
        stats=stats,
        total=total,
        high=high,
        medium=medium,
        low=low,
        type_labels=type_labels,
        type_counts=type_counts,
    )


@app.route("/recommendations")
def recommendations():
    conn = get_db_connection()
    hazards = conn.execute(
        "SELECT * FROM hazards WHERE status = 'Open' ORDER BY risk_score DESC"
    ).fetchall()
    conn.close()
    return render_template("recommendations.html", hazards=hazards)


@app.route("/map-view")
def map_view():
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM hazards WHERE status = 'Open'"
    ).fetchall()
    conn.close()
    map_hazards = [dict(r) for r in rows]
    return render_template("map_view.html", map_hazards=map_hazards)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/profile")
def profile():
    return render_template("profile.html")


@app.route("/export-pdf")
def export_pdf():
    conn = get_db_connection()
    hazards = conn.execute(
        "SELECT * FROM hazards ORDER BY risk_score DESC"
    ).fetchall()
    conn.close()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(
        0,
        10,
        "Road Hazard Risk Assessment - Compliance Report",
        ln=True,
        align="C",
    )
    pdf.set_font("Arial", "", 10)
    pdf.cell(
        0,
        8,
        f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        ln=True,
        align="C",
    )
    pdf.ln(6)

    for h in hazards:
        pdf.set_font("Arial", "B", 11)
        pdf.cell(
            0,
            8,
            f"#{h['id']} - {h['location']} ({h['hazard_type']}) | Score: {h['risk_score']}/100 [{h['risk_level']} Risk] - {h['status']}",
            ln=True,
        )
        pdf.set_font("Arial", "", 9)
        pdf.cell(
            0,
            6,
            f"Coords: ({h['latitude']}, {h['longitude']}) | Severity: {h['severity']}/5 | Traffic: {h['traffic']} | Weather: {h['weather']}",
            ln=True,
        )
        pdf.multi_cell(0, 6, f"Safety Action: {h['safety_action']}")
        pdf.ln(3)

    pdf_bytes = pdf.output(dest="S").encode("latin-1")
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="Road_Hazard_Compliance_Report.pdf",
    )


# ---------------- COMMUTER & CITIZEN SAFETY ROUTES ----------------


@app.route("/commuter")
def commuter_portal():
    conn = get_db_connection()
    hazards = conn.execute(
        "SELECT * FROM hazards WHERE status = 'Open' ORDER BY risk_score DESC"
    ).fetchall()
    conn.close()
    return render_template("commuter.html", hazards=[dict(h) for h in hazards])


@app.route("/api/proximity-check")
def proximity_check():
    try:
        user_lat = float(request.args.get("lat"))
        user_lng = float(request.args.get("lng"))
        radius = float(request.args.get("radius", 500))
    except (TypeError, ValueError):
        return {"alerts": []}

    conn = get_db_connection()
    open_hazards = conn.execute(
        "SELECT * FROM hazards WHERE status = 'Open'"
    ).fetchall()
    conn.close()

    alerts = []
    for h in open_hazards:
        dist = haversine_meters(
            user_lat, user_lng, float(h["latitude"]), float(h["longitude"])
        )
        if dist <= radius:
            alerts.append({
                "id": h["id"],
                "location": h["location"],
                "hazard_type": h["hazard_type"],
                "risk_score": h["risk_score"],
                "risk_level": h["risk_level"],
                "safety_action": h["safety_action"],
                "distance_m": round(dist),
            })
    alerts.sort(key=lambda x: x["distance_m"])
    return {"alerts": alerts}


@app.route("/api/update-hazard-weather/<int:hazard_id>/<condition>")
def update_hazard_weather(hazard_id, condition):
    if condition not in ["Clear", "Rain", "Fog"]:
        return {"status": "error", "message": "Invalid weather condition"}

    conn = get_db_connection()
    h = conn.execute("SELECT * FROM hazards WHERE id = ?", (hazard_id,)).fetchone()
    if h:
        new_score, new_level, new_action = calculate_risk(
            h["hazard_type"], h["severity"], h["traffic"], condition
        )
        conn.execute(
            """
            UPDATE hazards 
            SET weather = ?, risk_score = ?, risk_level = ?, safety_action = ?
            WHERE id = ?
        """,
            (condition, new_score, new_level, new_action, hazard_id),
        )
        conn.commit()
    conn.close()
    return redirect(url_for("commuter_portal"))


init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5001)