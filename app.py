import os, secrets, joblib, mysql.connector
from functools import wraps
from flask import Flask, render_template, request, redirect, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
model = joblib.load("model.pkl")

def db(sql, args=(), one=False):
    con = mysql.connector.connect(
        host=os.getenv("DB_HOST", os.getenv("MYSQLHOST", "localhost")),
        port=int(os.getenv("DB_PORT", os.getenv("MYSQLPORT", "3306"))),
        user=os.getenv("DB_USER", os.getenv("MYSQLUSER", "root")),
        password=os.getenv("DB_PASSWORD", os.getenv("MYSQLPASSWORD", "")),
        database=os.getenv("DB_NAME", os.getenv("MYSQLDATABASE", "reviewsentry")),
    )
    cur = con.cursor(dictionary=True)
    cur.execute(sql, args)
    if cur.with_rows:
        rows = cur.fetchall()
        result = (rows[0] if rows else None) if one else rows
    else:
        con.commit()
        result = cur.lastrowid
    con.close()
    return result

@app.before_request
def csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400)

def login_required(f):
    @wraps(f)
    def wrap(*a, **k):
        return f(*a, **k) if "uid" in session else redirect("/login")
    return wrap

@app.route("/")
def index():
    return render_template("index.html", products=db("SELECT * FROM products"))

@app.route("/<any(login, register):mode>", methods=["GET", "POST"])
def auth(mode):
    if request.method == "POST":
        f = request.form
        user = db("SELECT * FROM users WHERE email=%s", (f["email"],), one=True)
        if mode == "register":
            if user:
                flash("That email is already registered.")
                return redirect("/register")
            db("INSERT INTO users(name,email,password_hash) VALUES(%s,%s,%s)",
               (f["name"], f["email"], generate_password_hash(f["password"])))
            flash("Account created. Log in now.")
            return redirect("/login")
        if user and check_password_hash(user["password_hash"], f["password"]):
            session.update(uid=user["user_id"], role=user["role"])
            return redirect("/")
        flash("Wrong email or password.")
    return render_template("auth.html", mode=mode)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

def alert(pid, rid, kind, text, severity):
    aid = db("INSERT INTO manipulation_alerts(product_id,alert_type,description,severity) VALUES(%s,%s,%s,%s)",
             (pid, kind, text, severity))
    db("INSERT INTO alert_reviews VALUES(%s,%s)", (aid, rid))

def analyse(pid, rid, text, rating):
    prob = float(model.predict_proba([text])[0][1])
    db("INSERT INTO detection_results(review_id,fake_probability,predicted_label,model_version) VALUES(%s,%s,%s,'tfidf-lr-1')",
       (rid, prob, "fake" if prob >= 0.5 else "genuine"))
    found = []
    if db("SELECT COUNT(*) n FROM reviews WHERE review_text=%s AND review_id<>%s", (text, rid), one=True)["n"]:
        found.append(("duplicate_text", "Same text already posted", "high"))
    if db("SELECT COUNT(*) n FROM reviews WHERE product_id=%s AND created_at>NOW()-INTERVAL 1 HOUR", (pid,), one=True)["n"] >= 5:
        found.append(("review_burst", "5 or more reviews within one hour", "medium"))
    if rating in (1, 5) and db("SELECT COUNT(*) n FROM reviews WHERE product_id=%s AND rating=%s AND created_at>NOW()-INTERVAL 1 DAY",
                               (pid, rating), one=True)["n"] >= 4:
        found.append(("rating_spike", f"Many {rating}-star ratings in 24 hours", "medium"))
    for a in found:
        alert(pid, rid, *a)
    status = "suspicious" if prob >= 0.5 or found else "genuine"
    db("UPDATE reviews SET status=%s WHERE review_id=%s", (status, rid))
    return status

@app.route("/product/<int:pid>", methods=["GET", "POST"])
def product(pid):
    item = db("SELECT * FROM products WHERE product_id=%s", (pid,), one=True) or abort(404)
    if request.method == "POST":
        if "uid" not in session:
            return redirect("/login")
        text = request.form["text"].strip()
        rating = request.form.get("rating", type=int)
        if not text or rating not in range(1, 6):
            flash("Write a review and pick a rating from 1 to 5.")
        else:
            rid = db("INSERT INTO reviews(user_id,product_id,rating,review_text,ip_address) VALUES(%s,%s,%s,%s,%s)",
                     (session["uid"], pid, rating, text, request.remote_addr))
            ok = analyse(pid, rid, text, rating) == "genuine"
            flash("Review published." if ok else "Review held for admin verification.")
        return redirect(f"/product/{pid}")
    reviews = db("SELECT r.*,u.name FROM reviews r JOIN users u USING(user_id) WHERE product_id=%s AND status='genuine' ORDER BY r.created_at DESC", (pid,))
    return render_template("product.html", item=item, reviews=reviews)

@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if session["role"] != "admin":
        abort(403)
    if request.method == "POST":
        rid, decision = request.form["review_id"], request.form["decision"]
        if decision not in ("approve", "reject"):
            abort(400)
        db("UPDATE reviews SET status=%s WHERE review_id=%s", ("genuine" if decision == "approve" else "fake", rid))
        db("INSERT INTO admin_actions(admin_id,review_id,decision) VALUES(%s,%s,%s)", (session["uid"], rid, decision))
        return redirect("/admin")
    queue = db("""SELECT r.review_id,r.review_text,r.rating,p.product_name,d.fake_probability,
        (SELECT GROUP_CONCAT(m.alert_type) FROM alert_reviews a JOIN manipulation_alerts m USING(alert_id)
         WHERE a.review_id=r.review_id) alerts
        FROM reviews r JOIN products p USING(product_id) JOIN detection_results d USING(review_id)
        WHERE r.status='suspicious' ORDER BY d.fake_probability DESC""")
    stats = db("SELECT status, COUNT(*) n FROM reviews GROUP BY status")
    return render_template("admin.html", queue=queue, stats=stats)

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
