from flask import Flask, request, redirect, url_for, render_template_string
import sqlite3
from datetime import date

app = Flask(__name__)
DB_NAME = "smarttrack.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('Income', 'Expense')),
                trans_date TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL UNIQUE,
                amount REAL NOT NULL
            )
        """)

        if db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0:
            demo = [
                ("Monthly Salary", "Salary", 50000, "Income", "2026-12-01"),
                ("Freelance Work", "Other Income", 10000, "Income", "2026-12-02"),
                ("House Rent", "Housing", 12000, "Expense", "2026-12-02"),
                ("Groceries", "Food", 4500, "Expense", "2026-12-03"),
                ("Electricity Bill", "Utilities", 1800, "Expense", "2026-12-03"),
                ("Travel", "Transport", 2200, "Expense", "2026-12-04"),
                ("Shopping", "Shopping", 3500, "Expense", "2026-12-04"),
            ]
            db.executemany("""
                INSERT INTO transactions(title, category, amount, kind, trans_date)
                VALUES (?, ?, ?, ?, ?)
            """, demo)

        if db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0] == 0:
            db.executemany(
                "INSERT INTO budgets(category, amount) VALUES (?, ?)",
                [("Food", 8000), ("Housing", 15000), ("Transport", 4000),
                 ("Shopping", 5000), ("Utilities", 3000)]
            )


PAGE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SmartTrack - Personal Finance</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root { --navy:#111827; --blue:#625cf5; --bg:#f5f7fb; --muted:#7b8496; }
* { box-sizing:border-box; }
body { margin:0; font-family:Arial,sans-serif; background:var(--bg); color:#20283a; }
.layout { display:flex; min-height:100vh; }
.sidebar { width:230px; background:var(--navy); color:white; padding:25px 17px; }
.brand { font-size:22px; font-weight:700; margin:0 0 35px 10px; }
.brand span { color:#8d88ff; }
.nav a { display:block; color:#c4cada; text-decoration:none; padding:13px 14px;
         border-radius:9px; margin:7px 0; }
.nav a.active,.nav a:hover { background:#343b55; color:white; }
main { flex:1; padding:30px; min-width:0; }
.top { display:flex; justify-content:space-between; align-items:center; margin-bottom:25px; }
h1 { font-size:26px; margin:0 0 7px; }
.sub { color:var(--muted); font-size:14px; }
.user { background:white; padding:10px 15px; border-radius:12px; }
.cards { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:16px; }
.card,.panel { background:white; border-radius:14px; padding:20px; box-shadow:0 3px 15px #1b2b4a0b; }
.card small { color:var(--muted); }
.amount { font-size:25px; font-weight:700; margin-top:13px; }
.income { color:#159b78; } .expense { color:#e05d67; }
.charts { display:grid; grid-template-columns:1.15fr 1fr; gap:17px; margin-top:20px; }
.panel h3 { margin:0 0 18px; font-size:16px; }
.chart-wrap { height:250px; position:relative; }
.bottom { display:grid; grid-template-columns:1.2fr 1fr; gap:17px; margin-top:20px; }
table { width:100%; border-collapse:collapse; font-size:14px; }
th,td { text-align:left; padding:12px 7px; border-bottom:1px solid #edf0f5; }
th { color:var(--muted); font-weight:600; }
.pill { padding:5px 9px; border-radius:20px; font-size:12px; background:#e8f7f1; color:#168664; }
.pill.out { background:#fff0f0; color:#d4515b; }
form { display:flex; flex-wrap:wrap; gap:10px; margin-bottom:18px; }
input,select { padding:11px; border:1px solid #dce1eb; border-radius:8px; min-width:120px; }
button,.btn { border:0; background:var(--blue); color:white; padding:11px 16px;
              border-radius:8px; cursor:pointer; text-decoration:none; }
.progress { height:9px; background:#edf0f5; border-radius:10px; overflow:hidden; margin:10px 0 5px; }
.progress div { height:100%; background:#625cf5; }
.budget-row { margin:15px 0; }
.empty { color:var(--muted); padding:15px 0; }
@media(max-width:900px) {
 .sidebar { width:180px; } .cards { grid-template-columns:repeat(2,1fr); }
 .charts,.bottom { grid-template-columns:1fr; }
}
@media(max-width:600px) {
 .layout { display:block; } .sidebar { width:100%; padding:12px; }
 .brand { margin:5px 8px 12px; } .nav { display:flex; overflow:auto; }
 .nav a { white-space:nowrap; margin:3px; padding:10px; }
 main { padding:18px; } .cards { grid-template-columns:1fr 1fr; gap:9px; }
 .card { padding:14px; } .amount { font-size:19px; }
 .top { align-items:flex-start; gap:10px; } .user { display:none; }
}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
  <div class="brand">Smart<span>Track</span></div>
  <nav class="nav">
    <a href="/" class="{{ 'active' if page=='Dashboard' else '' }}">▦ Dashboard</a>
    <a href="/transactions" class="{{ 'active' if page=='Transactions' else '' }}">⇄ Transactions</a>
    <a href="/budgets" class="{{ 'active' if page=='Budgets' else '' }}">▤ Budgets</a>
    <a href="/reports" class="{{ 'active' if page=='Reports' else '' }}">▥ Reports</a>
  </nav>
</aside>
<main>
  <div class="top">
    <div><h1>{{ page }}</h1><div class="sub">Manage and understand your personal finances</div></div>
    <div class="user">👤 My Account</div>
  </div>

  {% if page == 'Dashboard' %}
  <section class="cards">
    <div class="card"><small>Total Balance</small><div class="amount">₹{{ '%.2f'|format(balance) }}</div></div>
    <div class="card"><small>Total Income</small><div class="amount income">₹{{ '%.2f'|format(income) }}</div></div>
    <div class="card"><small>Total Expenses</small><div class="amount expense">₹{{ '%.2f'|format(expense) }}</div></div>
    <div class="card"><small>Savings Rate</small><div class="amount">{{ '%.1f'|format(savings_rate) }}%</div></div>
  </section>
  <section class="charts">
    <div class="panel"><h3>Income & Expense Overview</h3><div class="chart-wrap"><canvas id="barChart"></canvas></div></div>
    <div class="panel"><h3>Expense Categories</h3><div class="chart-wrap"><canvas id="pieChart"></canvas></div></div>
  </section>
  <section class="bottom">
    <div class="panel"><h3>Recent Transactions</h3>
      {% if transactions %}
      <table><tr><th>Title</th><th>Category</th><th>Amount</th><th>Type</th></tr>
      {% for t in transactions %}
      <tr><td>{{ t.title }}</td><td>{{ t.category }}</td>
      <td>₹{{ '%.2f'|format(t.amount) }}</td>
      <td><span class="pill {{ 'out' if t.kind=='Expense' else '' }}">{{ t.kind }}</span></td></tr>
      {% endfor %}</table>
      {% else %}<div class="empty">No transactions yet.</div>{% endif %}
    </div>
    <div class="panel"><h3>Budget Overview</h3>
      {% for b in budgets %}
      <div class="budget-row"><div>{{ b.category }} <span style="float:right">₹{{ '%.0f'|format(b.spent) }} / ₹{{ '%.0f'|format(b.amount) }}</span></div>
      <div class="progress"><div style="width:{{ b.percent }}%"></div></div></div>
      {% else %}<div class="empty">No budgets added.</div>{% endfor %}
    </div>
  </section>
  <script>
  const labels = {{ chart_labels|tojson }};
  new Chart(document.getElementById('barChart'), {
    type:'bar', data:{labels:['Income','Expenses'],datasets:[{data:[{{ income }},{{ expense }}],
    backgroundColor:['#22b89a','#f0a45d'],borderRadius:7}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}}}
  });
  new Chart(document.getElementById('pieChart'), {
    type:'doughnut', data:{labels:labels,datasets:[{data:{{ chart_values|tojson }},
    backgroundColor:['#625cf5','#20b89a','#f0a45d','#e36d82','#5aa5df','#a78bfa']}]},
    options:{responsive:true,maintainAspectRatio:false}
  });
  </script>

  {% elif page == 'Transactions' %}
  <div class="panel">
    <h3>Add a Transaction</h3>
    <form method="post" action="/add">
      <input name="title" placeholder="Description" required>
      <input name="category" placeholder="Category" required>
      <input name="amount" type="number" min="0.01" step="0.01" placeholder="Amount (₹)" required>
      <select name="kind"><option>Expense</option><option>Income</option></select>
      <input name="trans_date" type="date" value="{{ today }}" required>
      <button type="submit">Add Transaction</button>
    </form>
  </div>
  <div class="panel" style="margin-top:18px"><h3>All Transactions</h3>
  <table><tr><th>Date</th><th>Title</th><th>Category</th><th>Type</th><th>Amount</th></tr>
  {% for t in transactions %}
  <tr><td>{{ t.trans_date }}</td><td>{{ t.title }}</td><td>{{ t.category }}</td>
  <td>{{ t.kind }}</td><td>₹{{ '%.2f'|format(t.amount) }}</td></tr>
  {% else %}<tr><td colspan="5">No transactions found.</td></tr>{% endfor %}
  </table></div>

  {% elif page == 'Budgets' %}
  <div class="panel">
    <h3>Create or Update Budget</h3>
    <form method="post" action="/budget">
      <input name="category" placeholder="Category" required>
      <input name="amount" type="number" min="0.01" step="0.01" placeholder="Budget amount (₹)" required>
      <button type="submit">Save Budget</button>
    </form>
    {% for b in budgets %}
    <div class="budget-row"><b>{{ b.category }}</b>
      <span style="float:right">₹{{ '%.2f'|format(b.spent) }} spent of ₹{{ '%.2f'|format(b.amount) }}</span>
      <div class="progress"><div style="width:{{ b.percent }}%"></div></div>
    </div>
    {% else %}<div class="empty">No budgets added.</div>{% endfor %}
  </div>

  {% elif page == 'Reports' %}
  <div class="panel"><h3>Financial Summary</h3>
    <p>Total income: <b class="income">₹{{ '%.2f'|format(income) }}</b></p>
    <p>Total expenses: <b class="expense">₹{{ '%.2f'|format(expense) }}</b></p>
    <p>Net balance: <b>₹{{ '%.2f'|format(balance) }}</b></p>
    <p>Savings rate: <b>{{ '%.1f'|format(savings_rate) }}%</b></p>
  </div>
  <div class="panel" style="margin-top:18px"><h3>Category-wise Expenses</h3>
    <table><tr><th>Category</th><th>Total spent</th></tr>
    {% for c in category_report %}<tr><td>{{ c.category }}</td><td>₹{{ '%.2f'|format(c.total) }}</td></tr>
    {% else %}<tr><td colspan="2">No expenses recorded.</td></tr>{% endfor %}</table>
  </div>
  {% endif %}
</main>
</div>
</body>
</html>
"""


def dashboard_data():
    with get_db() as db:
        rows = db.execute("SELECT * FROM transactions ORDER BY trans_date DESC, id DESC").fetchall()
        income = sum(t["amount"] for t in rows if t["kind"] == "Income")
        expense = sum(t["amount"] for t in rows if t["kind"] == "Expense")
        balance = income - expense
        savings_rate = ((balance / income) * 100) if income else 0

        category_rows = db.execute("""
            SELECT category, SUM(amount) AS total
            FROM transactions WHERE kind='Expense'
            GROUP BY category ORDER BY total DESC
        """).fetchall()

        budget_rows = db.execute("SELECT * FROM budgets ORDER BY category").fetchall()
        budgets = []
        for b in budget_rows:
            spent_row = db.execute("""
                SELECT COALESCE(SUM(amount), 0) AS spent FROM transactions
                WHERE kind='Expense' AND category=?
            """, (b["category"],)).fetchone()
            spent = spent_row["spent"]
            percent = min(100, (spent / b["amount"] * 100)) if b["amount"] else 0
            budgets.append({
                "category": b["category"], "amount": b["amount"],
                "spent": spent, "percent": round(percent)
            })

    return {
        "transactions": rows, "income": income, "expense": expense,
        "balance": balance, "savings_rate": savings_rate,
        "category_report": category_rows, "budgets": budgets,
        "chart_labels": [r["category"] for r in category_rows],
        "chart_values": [r["total"] for r in category_rows]
    }


@app.route("/")
def dashboard():
    data = dashboard_data()
    data["transactions"] = data["transactions"][:5]
    return render_template_string(PAGE, page="Dashboard", **data)


@app.route("/transactions")
def transactions():
    data = dashboard_data()
    data["today"] = date.today().isoformat()
    return render_template_string(PAGE, page="Transactions", **data)


@app.route("/add", methods=["POST"])
def add_transaction():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    kind = request.form.get("kind", "Expense")
    trans_date = request.form.get("trans_date", date.today().isoformat())

    try:
        amount = float(request.form.get("amount", "0"))
        if not title or not category or amount <= 0 or kind not in ("Income", "Expense"):
            raise ValueError
    except ValueError:
        return "Please enter valid transaction details.", 400

    with get_db() as db:
        db.execute("""
            INSERT INTO transactions(title, category, amount, kind, trans_date)
            VALUES (?, ?, ?, ?, ?)
        """, (title, category, amount, kind, trans_date))
    return redirect(url_for("transactions"))


@app.route("/budgets", methods=["GET"])
def budgets_page():
    return render_template_string(PAGE, page="Budgets", **dashboard_data())


@app.route("/budget", methods=["POST"])
def save_budget():
    category = request.form.get("category", "").strip()
    try:
        amount = float(request.form.get("amount", "0"))
        if not category or amount <= 0:
            raise ValueError
    except ValueError:
        return "Please enter a valid category and budget amount.", 400

    with get_db() as db:
        db.execute("""
            INSERT INTO budgets(category, amount) VALUES (?, ?)
            ON CONFLICT(category) DO UPDATE SET amount=excluded.amount
        """, (category, amount))
    return redirect(url_for("budgets_page"))


@app.route("/reports")
def reports():
    return render_template_string(PAGE, page="Reports", **dashboard_data())


if __name__ == "__main__":
    init_db()
    print("SmartTrack is running at http://127.0.0.1:5000")
    app.run(debug=True)
