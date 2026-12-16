from flask import Flask, render_template, request, jsonify
from threading import Lock
from datetime import datetime
import uuid

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-before-deployment"

# Demo-only in-memory data. No third-party credentials or platform automation.
accounts = {}
lock = Lock()
events = []

def log(message):
    events.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "message": message})
    del events[30:]

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/state")
def state():
    with lock:
        items = list(accounts.values())
        return jsonify({
            "accounts": items,
            "stats": {
                "total": len(items),
                "running": sum(1 for a in items if a["running"]),
                "stopped": sum(1 for a in items if not a["running"])
            },
            "events": events
        })

@app.post("/api/accounts")
def add_account():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lstrip("@")
    target = (data.get("target") or "").strip().lstrip("@")
    if not username:
        return jsonify(error="اسم الحساب مطلوب"), 400
    with lock:
        if username.lower() in accounts:
            return jsonify(error="الحساب موجود بالفعل"), 409
        account = {
            "id": str(uuid.uuid4()),
            "username": username,
            "target": target or "غير محدد",
            "running": False,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        accounts[username.lower()] = account
        log(f"تمت إضافة الحساب @{username}")
        return jsonify(account), 201

@app.post("/api/accounts/<account_id>/toggle")
def toggle_account(account_id):
    with lock:
        for account in accounts.values():
            if account["id"] == account_id:
                account["running"] = not account["running"]
                log(("بدأت متابعة" if account["running"] else "تم إيقاف") + f" الحساب @{account['username']}")
                return jsonify(account)
    return jsonify(error="الحساب غير موجود"), 404

@app.delete("/api/accounts/<account_id>")
def delete_account(account_id):
    with lock:
        for key, account in list(accounts.items()):
            if account["id"] == account_id:
                del accounts[key]
                log(f"تم حذف الحساب @{account['username']}")
                return jsonify(ok=True)
    return jsonify(error="الحساب غير موجود"), 404

@app.post("/api/stop-all")
def stop_all():
    with lock:
        for account in accounts.values():
            account["running"] = False
        log("تم إيقاف جميع الحسابات")
    return jsonify(ok=True)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
