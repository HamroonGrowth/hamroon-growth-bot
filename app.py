
import os
import re
import sqlite3
import random
from datetime import date
from flask import Flask, request, jsonify, render_template

DB_PATH = os.getenv('HAMROON_DB', 'hamroon.db')

app = Flask(__name__)


# DATABASE CONNECTION
def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


# CREATE DATABASE TABLES
def init_db():
    with db() as con:
        con.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                topic TEXT,
                url TEXT,
                views INTEGER DEFAULT 0,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                subscribers INTEGER DEFAULT 0,
                posted_on TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        con.execute('''
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idea TEXT NOT NULL,
                status TEXT DEFAULT 'Idea',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')


# CLEAN USER INPUT
def clean(s, limit=500):
    return re.sub(r'\s+', ' ', (s or '').strip())[:limit]


# HAMROON V2 TEMPLATE SEO GENERATOR
def make_seo(topic, language='Both'):

    topic = clean(topic, 180) or 'Funny entertainment'

    language = clean(language, 30).lower()

    # FIVE TITLE OPTIONS
    title_options = [
        f"Wait Until You See This 😂 | {topic}",
        f"End Tak Dekho 😂 | {topic}",
        f"You Won't Expect This! 🤣 | {topic}",
        f"Ye Kya Ho Gaya Bhai? 😭 | {topic}",
        f"Must Watch Funny Moment 😂 | {topic}"
    ]

    title = random.choice(title_options)

    # ENGLISH DESCRIPTION
    english_description = (
        f"Enjoy this entertaining Short about {topic}!\n\n"
        "Watch till the end and enjoy the moment.\n"
        "If you like this video, LIKE, COMMENT and "
        "SUBSCRIBE to HAMROON for more entertainment!"
    )

    # ROMAN ENGLISH DESCRIPTION
    roman_description = (
        f"{topic} 😂\n\n"
        "Video ko end tak zaroor dekhein!\n"
        "Agar video pasand aaye toh LIKE karein, "
        "COMMENT karein aur HAMROON ko SUBSCRIBE "
        "karna na bhoolein!\n\n"
        "Aise hi entertaining videos ke liye "
        "HAMROON ke saath jude rahein!"
    )

    # LANGUAGE SELECTION
    if language == 'english':
        description = english_description

    elif language in ('roman english', 'roman'):
        description = roman_description

    else:
        description = (
            "ENGLISH:\n"
            + english_description
            + "\n\nROMAN ENGLISH:\n"
            + roman_description
        )

    description += (
        "\n\nPLAY. BEAT. IMAGINE.\n\n"
        "Follow HAMROON for more entertainment!"
    )

    # TOPIC-BASED KEYWORDS
    words = re.findall(r'[A-Za-z0-9]+', topic.lower())

    topic_tag = ''.join(
        word.capitalize() for word in words[:3]
    ) or 'Funny'

    # HASHTAGS
    hashtags = (
        f"#Shorts #HAMROON #Entertainment #{topic_tag}"
    )

    # YOUTUBE SEARCH TAGS
    tags = list(dict.fromkeys(
        [topic] + words[:8] + [
            'HAMROON',
            'YouTube Shorts',
            'entertainment',
            'comedy shorts',
            'funny videos'
        ]
    ))

    # FINAL SEO RESULT
    return {
        'title': title[:100],
        'title_options': title_options,
        'description': description,
        'english_description': english_description,
        'roman_description': roman_description,
        'hashtags': hashtags,
        'tags': ', '.join(tags)
    }


# MAIN DASHBOARD
@app.get('/')
def dashboard():

    with db() as con:

        videos = con.execute(
            'SELECT * FROM videos ORDER BY id DESC LIMIT 30'
        ).fetchall()

        ideas = con.execute(
            'SELECT * FROM ideas ORDER BY id DESC LIMIT 20'
        ).fetchall()

        totals = con.execute('''
            SELECT
                COALESCE(SUM(views), 0) views,
                COALESCE(SUM(likes), 0) likes,
                COALESCE(SUM(comments), 0) comments,
                COALESCE(SUM(subscribers), 0) subscribers
            FROM videos
        ''').fetchone()

    return render_template(
        'index.html',
        videos=videos,
        ideas=ideas,
        totals=totals
    )


# SEO API
@app.post('/api/seo')
def seo():

    data = request.get_json(silent=True) or request.form

    result = make_seo(
        data.get('topic', ''),
        data.get('language', 'Both')
    )

    return jsonify(result)


# SAVE VIDEO DETAILS
@app.post('/api/video')
def add_video():

    data = request.get_json(silent=True) or request.form

    title = clean(data.get('title'), 100)

    if not title:
        return jsonify(error='Video title is required'), 400

    vals = [
        title,
        clean(data.get('topic'), 180),
        clean(data.get('url'), 500)
    ]

    nums = []

    for key in ('views', 'likes', 'comments', 'subscribers'):

        try:
            nums.append(max(0, int(data.get(key, 0) or 0)))

        except (TypeError, ValueError):
            nums.append(0)

    with db() as con:

        con.execute('''
            INSERT INTO videos (
                title, topic, url, views, likes,
                comments, subscribers, posted_on, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            *vals,
            *nums,
            clean(data.get('posted_on'), 20) or date.today().isoformat(),
            clean(data.get('notes'), 500)
        ))

    return jsonify(ok=True)


# SAVE CONTENT IDEA
@app.post('/api/idea')
def add_idea():

    data = request.get_json(silent=True) or request.form

    idea = clean(data.get('idea'), 300)

    if not idea:
        return jsonify(error='Idea is required'), 400

    with db() as con:

        con.execute(
            'INSERT INTO ideas(idea) VALUES(?)',
            (idea,)
        )

    return jsonify(ok=True)


# MARK IDEA AS USED
@app.post('/api/idea/<int:idea_id>/done')
def done_idea(idea_id):

    with db() as con:

        con.execute(
            "UPDATE ideas SET status='Used' WHERE id=?",
            (idea_id,)
        )

    return jsonify(ok=True)


# APPLICATION HEALTH CHECK
@app.get('/health')
def health():

    return jsonify(
        status='ok',
        product='HAMROON Growth Bot V2'
    )


# START APPLICATION
if __name__ == '__main__':

    init_db()

    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', '5000')),
        debug=False
    )
