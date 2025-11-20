import os, logging, psycopg2
from flask import Flask, request, jsonify
from datetime import datetime
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)

DATABASE_URL = os.getenv("DATABASE_URL")

def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL)
    return conn

# -------------------- /api/facturacion --------------------
@app.route("/api/billing", methods=["POST", "OPTIONS"])
def api_billing():
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    try:
        payload = request.get_json(silent=True) or {}
    except Exception:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    # Datos automáticos
    ts = datetime.utcnow().isoformat() + "Z"
    ip = request.headers.get("x-forwarded-for", request.remote_addr)

    # Extraer datos (mismas variables que tu código original)
    data_rfc = str(payload.get("rfc", "")).strip().upper()
    data_correo = str(payload.get("correo_electronico", "")).strip()
    data_cp = str(payload.get("codigo_postal", "")).strip()
    data_uso = str(payload.get("usoCFDI", "")).strip()
    data_razon = str(payload.get("razon_social", "")).strip()
    data_regimen = str(payload.get("regimen_fiscal", "")).strip()
    data_forma = str(payload.get("forma_pago", "")).strip()

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # NOTA: En Postgres usamos %s en lugar de ?
        query = '''
            INSERT INTO facturacion 
            (ts, ip, rfc, correo_electronico, codigo_postal, usoCFDI, razon_social, regimen_fiscal, forma_pago)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
        '''
        
        cursor.execute(query, (
            ts, ip, data_rfc, data_correo, data_cp, 
            data_uso, data_razon, data_regimen, data_forma
        ))
        
        record_id = cursor.fetchone()[0] # Obtenemos el ID generado
        conn.commit()
        cursor.close()
        conn.close()
        
        rec = payload
        rec['ts'] = ts
        
        return jsonify({
            "ok": True,
            "saved_to": "Supabase",
            "id": record_id,
            "last_record": rec
        }), 200

    except Exception as e:
        app.logger.error(f"Error DB: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500
    
# -------------------- Health --------------------
@app.get("/health")
def health():
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return jsonify({"status": "ok", "db": "connected to Supabase"}), 200
    except Exception as e:
        return jsonify({"status": "error", "details": str(e)}), 500

# -------------------- Main --------------------
if __name__ == "__main__":
    from  dotenv import load_dotenv
    load_dotenv()
    app.run(debug=True, port=9000)
