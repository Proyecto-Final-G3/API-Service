
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
import os, psycopg2, csv, io
from fastapi.responses import Response

def get_conn():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST','db_api'),
        dbname=os.environ.get('DB_NAME','apidb'),
        user=os.environ.get('DB_USER','apiuser'),
        password=os.environ.get('DB_PASS','apipass')
    )

app = FastAPI(title='API Finanzas')

class TxIn(BaseModel):
    user: str
    date: str
    type: str
    category: str
    amount: float
    description: str = ''

@app.post('/transactions', status_code=201)
def create_transaction(tx: TxIn):
    conn = get_conn(); cur = conn.cursor()
    cur.execute('INSERT INTO transactions ("user", date, type, category, amount, description) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id', 
                (tx.user, tx.date, tx.type, tx.category, tx.amount, tx.description))
    new_id = cur.fetchone()[0]
    conn.commit(); cur.close(); conn.close()
    return {'id': new_id}

@app.get('/transactions')
def list_transactions(user: str):
    conn = get_conn(); cur = conn.cursor()
    cur.execute('SELECT id, date, type, category, amount, description FROM transactions WHERE "user"=%s ORDER BY date DESC LIMIT 100', (user,))
    rows = cur.fetchall(); cur.close(); conn.close()
    results = []
    for r in rows:
        results.append({'id': r[0], 'date': r[1].isoformat(), 'type': r[2], 'category': r[3], 'amount': float(r[4]), 'description': r[5]})
    return results

@app.get('/summary')
def summary(user: str, year: int = None, month: int = None):
    conn = get_conn(); cur = conn.cursor()
    q = 'SELECT type, category, SUM(amount) FROM transactions WHERE "user"=%s'
    params = [user]
    if year and month:
        q += ' AND EXTRACT(YEAR FROM date)=%s AND EXTRACT(MONTH FROM date)=%s'
        params += [year, month]
    q += ' GROUP BY type, category'
    cur.execute(q, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    income_total = 0; expense_total = 0; by_cat = {}
    for t, cat, s in rows:
        if t=='income': income_total += float(s)
        else: expense_total += float(s)
        by_cat.setdefault(cat, 0); by_cat[cat] += float(s)
    by_category = [{'category': k, 'total': v} for k,v in by_cat.items()]
    return {'income_total': income_total, 'expense_total': expense_total, 'by_category': by_category}

@app.get('/export')
def export_csv(user: str):
    conn = get_conn(); cur = conn.cursor()
    cur.execute('SELECT date, type, category, amount, description FROM transactions WHERE "user"=%s ORDER BY date DESC', (user,))
    rows = cur.fetchall(); cur.close(); conn.close()
    si = io.StringIO(); cw = csv.writer(si)
    cw.writerow(['date','type','category','amount','description'])
    for r in rows:
        cw.writerow([r[0].isoformat(), r[1], r[2], float(r[3]), r[4]])
    si.seek(0)
    return Response(content=si.getvalue(), media_type='text/csv', headers={'Content-Disposition':'attachment; filename="transactions.csv"'})

@app.delete("/reset")
def reset(user: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('DELETE FROM transactions WHERE "user"=%s', (user,))
    conn.commit()
    cur.close()
    conn.close()
    return {"status": "ok"}

@app.put("/transactions/{id}")
def update_transaction(id: int, tx: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE transactions 
        SET date=%s, type=%s, category=%s, amount=%s, description=%s
        WHERE id=%s
    """, (
        tx["date"],
        tx["type"],
        tx["category"],
        tx["amount"],
        tx["description"],
        id
    ))
    conn.commit()
    cur.close()
    conn.close()
    return {"status": "updated"}
