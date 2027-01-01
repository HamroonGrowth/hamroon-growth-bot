import os, sqlite3, re, random
from datetime import datetime, date
from flask import Flask, request, jsonify, render_template

DB_PATH = os.getenv('HAMROON_DB', 'hamroon.db')
app = Flask(__name__)


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, topic TEXT,
            url TEXT, views INTEGER DEFAULT 0, likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0, subscribers INTEGER DEFAULT 0,
            posted_on TEXT, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        con.execute('''CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT, idea TEXT NOT NULL,
            status TEXT DEFAULT 'Idea', created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')


def clean(s, limit=500):
    return re.sub(r'\s+', ' ', (s or '').strip())[:limit]


def make_seo(topic, language='Roman English'):
    topic = clean(topic, 180) or 'Funny entertainment'
    hooks = [
        f"End tak dekho 😂 | {topic}",
        f"Ye twist expect nahi kiya hoga 🤣 | {topic}",
        f"Aisa bhi hota hai? 😭😂 | {topic}"
    ]
    title = random.choice(hooks)
    description = (f"{topic} 😂\n\nAgar video pasand aaye toh like, comment aur HAMROON ko subscribe karein.\n\n"
                   "PLAY. BEAT. IMAGINE.\n\n#Shorts #HAMROON #Comedy #Entertainment")
    tags = ['HAMROON', 'YouTube Shorts', 'comedy shorts', 'funny video', 'entertainment', 'viral comedy', 'shorts']
    return {'title': title[:100], 'description': description, 'hashtags': '#Shorts #HAMROON #Comedy #Entertainment', 'tags': ', '.join(tags)}


@app.get('/')
def dashboard():
    with db() as con:
        videos = con.execute('SELECT * FROM videos ORDER BY id DESC LIMIT 30').fetchall()
        ideas = con.execute('SELECT * FROM ideas ORDER BY id DESC LIMIT 20').fetchall()
        totals = con.execute('SELECT COALESCE(SUM(views),0) views, COALESCE(SUM(likes),0) likes, COALESCE(SUM(comments),0) comments, COALESCE(SUM(subscribers),0) subscribers FROM videos').fetchone()
    return render_template('index.html', videos=videos, ideas=ideas, totals=totals)


@app.post('/api/seo')
def seo():
    data = request.get_json(silent=True) or request.form
    return jsonify(make_seo(data.get('topic', ''), data.get('language', 'Roman English')))


@app.post('/api/video')
def add_video():
    data = request.get_json(silent=True) or request.form
    title = clean(data.get('title'), 100)
    if not title:
        return jsonify(error='Video title is required'), 400
    vals = [title, clean(data.get('topic'), 180), clean(data.get('url'), 500)]
    nums = []
    for key in ('views','likes','comments','subscribers'):
        try: nums.append(max(0, int(data.get(key, 0) or 0)))
        except (TypeError, ValueError): nums.append(0)
    with db() as con:
        con.execute('INSERT INTO videos(title,topic,url,views,likes,comments,subscribers,posted_on,notes) VALUES(?,?,?,?,?,?,?,?,?)',
                    (*vals, *nums, clean(data.get('posted_on'), 20) or date.today().isoformat(), clean(data.get('notes'), 500)))
    return jsonify(ok=True)


@app.post('/api/idea')
def add_idea():
    data = request.get_json(silent=True) or request.form
    idea = clean(data.get('idea'), 300)
    if not idea: return jsonify(error='Idea is required'), 400
    with db() as con: con.execute('INSERT INTO ideas(idea) VALUES(?)', (idea,))
    return jsonify(ok=True)


@app.post('/api/idea/<int:idea_id>/done')
def done_idea(idea_id):
    with db() as con: con.execute("UPDATE ideas SET status='Used' WHERE id=?", (idea_id,))
    return jsonify(ok=True)


@app.get('/health')
def health(): return jsonify(status='ok', product='HAMROON Growth Bot V1')


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False)
