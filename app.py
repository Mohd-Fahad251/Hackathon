import os
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, render_template_string, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from google import genai

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-123')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///marketmate.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
ai_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
MODEL_ID = "gemini-2.5-flash"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    business_name = db.Column(db.String(120), default="My Business")
    industry = db.Column(db.String(80), default="Technology")
    target_audience = db.Column(db.String(200), default="General Consumers")
    brand_voice = db.Column(db.String(80), default="Professional & Friendly")


class Campaign(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    channel = db.Column(db.String(50), nullable=False)
    budget = db.Column(db.Float, default=0.0)
    roi_estimate = db.Column(db.Float, default=140.0)
    scheduled_date = db.Column(db.String(20), nullable=False)


class GeneratedContent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content_type = db.Column(db.String(50), nullable=False)
    platform = db.Column(db.String(50), nullable=False)
    prompt_topic = db.Column(db.String(200), nullable=False)
    generated_text = db.Column(db.Text, nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


with app.app_context():
    db.create_all()


CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --sky-top: #1d7afc;
  --sky-mid: #4ea8ff;
  --sky-soft: #eaf4ff;
  --bg: #eef4fb;
  --surface: rgba(255, 255, 255, 0.92);
  --surface-tint: linear-gradient(160deg, #ffffff 0%, #f1f7ff 100%);
  --ink: #0f172a;
  --muted: #5b6b82;
  --line: #dbe7f5;
  --blue: #1677ff;
  --blue-dark: #0958d9;
  --dark-pill: #0b1220;
  --danger: #e11d48;
  --shadow: 0 10px 30px rgba(22, 119, 255, 0.08);
}

* { box-sizing: border-box; }

body {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
  margin: 0;
  min-height: 100vh;
  color: var(--ink);
  background:
    radial-gradient(ellipse 90% 45% at 50% 0%, rgba(29, 122, 252, 0.22), transparent 70%),
    radial-gradient(circle at 85% 18%, rgba(78, 168, 255, 0.18), transparent 45%),
    var(--bg);
}

nav {
  background: linear-gradient(90deg, #0f5ce6 0%, #2589ff 55%, #48a7ff 100%);
  color: #fff;
  padding: 0.95rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 6px 20px rgba(15, 92, 230, 0.22);
}

.brand {
  font-size: 1.35rem;
  font-weight: 800;
  color: #fff;
  text-decoration: none;
  letter-spacing: -0.02em;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.brand-badge {
  background: var(--dark-pill);
  color: #7cc4ff;
  font-size: 0.72rem;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  font-weight: 700;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.user-chip {
  background: rgba(255, 255, 255, 0.18);
  backdrop-filter: blur(8px);
  padding: 0.38rem 0.85rem;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 600;
  color: #fff;
}

.wrap {
  max-width: 1160px;
  margin: 1.8rem auto 3rem;
  padding: 0 1.2rem;
}

.hero-banner {
  background: linear-gradient(135deg, #1269f5 0%, #389bff 60%, #7cc4ff 100%);
  color: #fff;
  border-radius: 22px;
  padding: 2.6rem 1.8rem;
  text-align: center;
  box-shadow: 0 16px 36px rgba(18, 105, 245, 0.24);
  margin-bottom: 1.4rem;
}

.hero-banner h1 {
  margin: 0 0 0.6rem;
  font-size: clamp(2rem, 4vw, 2.8rem);
  font-weight: 800;
  letter-spacing: -0.03em;
}

.hero-banner p {
  margin: 0 auto 1.4rem;
  max-width: 600px;
  color: rgba(255, 255, 255, 0.92);
  font-size: 1rem;
}

.card {
  background: var(--surface-tint);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 1.35rem 1.45rem;
  margin-bottom: 1.1rem;
  box-shadow: var(--shadow);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.card:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 34px rgba(22, 119, 255, 0.13);
}

.card h2 {
  margin: 0 0 0.2rem;
  font-size: 1.55rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.card h3 {
  margin: 0 0 0.8rem;
  font-size: 1.05rem;
  font-weight: 700;
}

.sub-pill {
  display: inline-block;
  background: var(--sky-soft);
  color: var(--blue-dark);
  padding: 0.28rem 0.75rem;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 600;
}

.grid2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 1.15rem;
}

.kpis {
  display: flex;
  gap: 0.85rem;
  flex-wrap: wrap;
}

.kpi {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 0.8rem 1.15rem;
  min-width: 130px;
  box-shadow: var(--shadow);
}

.kpi span {
  display: block;
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.kpi b {
  display: block;
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--ink);
  margin-top: 0.15rem;
}

.kpi-highlight {
  background: var(--dark-pill);
  border-color: var(--dark-pill);
}

.kpi-highlight span { color: #93c5fd; }
.kpi-highlight b { color: #fff; }

.tabs {
  display: flex;
  gap: 0.45rem;
  flex-wrap: wrap;
  margin: 1.2rem 0;
  padding: 0.4rem;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid var(--line);
  border-radius: 999px;
}

.tab {
  padding: 0.52rem 1.05rem;
  border: none;
  background: transparent;
  color: var(--muted);
  border-radius: 999px;
  cursor: pointer;
  font-weight: 700;
  font-size: 0.86rem;
  transition: all 0.18s ease;
}

.tab:hover {
  color: var(--blue-dark);
  background: var(--sky-soft);
}

.tab.active {
  background: var(--dark-pill);
  color: #fff;
  box-shadow: 0 6px 16px rgba(11, 18, 32, 0.22);
}

.panel { display: none; animation: popIn 0.2s ease; }
.panel.active { display: block; }

@keyframes popIn {
  from { opacity: 0; transform: translateY(5px); }
  to { opacity: 1; transform: translateY(0); }
}

label {
  display: block;
  font-size: 0.84rem;
  font-weight: 700;
  color: #334155;
}

input, select, textarea {
  width: 100%;
  padding: 0.62rem 0.8rem;
  margin: 0.35rem 0 0.85rem;
  border: 1px solid #cfe0f5;
  border-radius: 12px;
  background: #fff;
  color: var(--ink);
  font-family: inherit;
  font-size: 0.92rem;
}

input:focus, select:focus, textarea:focus {
  outline: none;
  border-color: var(--blue);
  box-shadow: 0 0 0 3px rgba(22, 119, 255, 0.14);
}

.btn {
  background: linear-gradient(135deg, #1677ff, #3b9eff);
  color: #fff;
  border: none;
  padding: 0.62rem 1.15rem;
  border-radius: 999px;
  cursor: pointer;
  font-weight: 700;
  font-size: 0.88rem;
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  box-shadow: 0 6px 16px rgba(22, 119, 255, 0.24);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 22px rgba(22, 119, 255, 0.32);
}

.btn-dark {
  background: var(--dark-pill);
  color: #fff;
  box-shadow: 0 6px 16px rgba(11, 18, 32, 0.22);
}

.btn-light {
  background: #fff;
  color: var(--blue-dark);
  box-shadow: 0 6px 16px rgba(11, 18, 32, 0.14);
}

.btn-del {
  background: #ffe4e6;
  color: var(--danger);
  box-shadow: none;
  padding: 0.32rem 0.65rem;
  font-size: 0.78rem;
}

.btn-del:hover {
  background: var(--danger);
  color: #fff;
}

pre {
  background: linear-gradient(160deg, #0b192c 0%, #102a4c 100%);
  color: #e6f2ff;
  padding: 1rem 1.15rem;
  border-radius: 16px;
  white-space: pre-wrap;
  max-height: 360px;
  overflow: auto;
  font-size: 0.88rem;
  line-height: 1.55;
  border: 1px solid rgba(124, 196, 255, 0.22);
}

table { width: 100%; border-collapse: collapse; }
th {
  font-size: 0.76rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  padding: 0.65rem 0.55rem;
  border-bottom: 1.5px solid var(--line);
  text-align: left;
}
td {
  padding: 0.68rem 0.55rem;
  border-bottom: 1px solid #edf3fb;
  font-size: 0.89rem;
}

.flash {
  padding: 0.75rem 1.1rem;
  border-radius: 14px;
  margin-bottom: 1rem;
  background: #dbeafe;
  color: #1e3a8a;
  font-weight: 600;
}
"""

JS = """
function showTab(id,el){
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  el.classList.add('active');
  if(id==='p-analytics') drawCharts();
}
async function apiPost(url,body){
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  return r.json();
}
document.getElementById('f-content')?.addEventListener('submit',async e=>{
  e.preventDefault(); const out=document.getElementById('o-content'); out.textContent='Generating with AI...';
  const d=await apiPost('/api/content',{content_type:cType.value,platform:cPlat.value,topic:cTopic.value});
  out.textContent=d.content||d.error;
});
document.getElementById('f-strat')?.addEventListener('submit',async e=>{
  e.preventDefault(); const out=document.getElementById('o-strat'); out.textContent='Building strategy...';
  const d=await apiPost('/api/strategy',{goal:sGoal.value,budget:sBudget.value});
  out.textContent=d.strategy||d.error;
});
document.getElementById('f-aud')?.addEventListener('submit',async e=>{
  e.preventDefault(); const out=document.getElementById('o-aud'); out.textContent='Analyzing audience...';
  const d=await apiPost('/api/audience',{competitor:aComp.value});
  out.textContent=d.analysis||d.error;
});
document.getElementById('f-camp')?.addEventListener('submit',async e=>{
  e.preventDefault();
  const d=await apiPost('/api/campaigns',{title:mTitle.value,channel:mChan.value,budget:mBud.value,scheduled_date:mDate.value});
  if(d.id) location.reload(); else alert(d.error||'Error');
});
async function delCamp(id){
  if((await fetch('/api/campaigns/'+id,{method:'DELETE'})).ok) location.reload();
}
document.getElementById('f-prof')?.addEventListener('submit',async e=>{
  e.preventDefault();
  const d=await apiPost('/api/profile',{business_name:pBiz.value,industry:pInd.value,target_audience:pAud.value,brand_voice:pVoice.value});
  alert(d.message||'Saved');
});
let ch1,ch2;
async function drawCharts(){
  const d=await (await fetch('/api/analytics')).json();
  ch1?.destroy(); ch2?.destroy();
  ch1=new Chart(bChart,{type:'doughnut',data:{labels:d.channels,datasets:[{data:d.budgets,backgroundColor:['#1677ff','#0b1220','#38bdf8','#60a5fa']}]}});
  ch2=new Chart(eChart,{type:'line',data:{labels:d.months,datasets:[{label:'Engagement',data:d.engagement,borderColor:'#1677ff',backgroundColor:'rgba(22,119,255,0.12)',tension:0.35,fill:true}]}});
}
"""

HTML_BASE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MarketMate AI</title><style>{{css|safe}}</style><script src="https://cdn.jsdelivr.net/npm/chart.js"></script></head><body>
<nav><a class="brand" href="/">MarketMate AI <span class="brand-badge">AI ANALYTICS</span></a>
<div class="nav-right">
{% if current_user.is_authenticated %}
<span class="user-chip">{{current_user.username}}</span>
<a class="btn btn-light" href="/dashboard">Dashboard</a>
<a class="btn btn-dark" href="/logout">Logout</a>
{% else %}
<a class="btn btn-light" href="/login">Login / Register</a>
{% endif %}
</div></nav><div class="wrap">
{% for _,m in get_flashed_messages(with_categories=true) %}<div class="flash">{{m}}</div>{% endfor %}
{{body|safe}}</div><script>{{js|safe}}</script></body></html>"""

HOME_HTML = """<div class="hero-banner">
<h1>Smart AI Marketing & Analytics</h1>
<p>Turn campaign ideas, audience insights, and content copy into high-converting growth from one clean workspace.</p>
<a class="btn btn-light" href="/login">Launch Workspace</a></div>
<div class="grid2">
<div class="card"><span class="sub-pill">AI Studio</span><h3>Content & Strategy AI</h3><p>Generate posts, ads, and channel plans tailored to your brand voice.</p></div>
<div class="card"><span class="sub-pill">Insights</span><h3>Campaigns & Analytics</h3><p>Track budgets, ROI estimates, and engagement trends with live charts.</p></div>
</div>"""

AUTH_HTML = """<div class="grid2">
<form class="card" method="post"><h3>Login</h3><input type="hidden" name="act" value="login">
<label>Email</label><input type="email" name="email" required><label>Password</label><input type="password" name="password" required>
<button class="btn btn-dark" type="submit">Login</button></form>
<form class="card" method="post"><h3>Create Account</h3><input type="hidden" name="act" value="reg">
<label>Username</label><input name="username" required><label>Business Name</label><input name="business_name" required>
<label>Email</label><input type="email" name="email" required><label>Password</label><input type="password" name="password" required>
<button class="btn" type="submit">Create Account</button></form></div>"""

DASH_HTML = """<div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem">
<div><h2>{{current_user.business_name}}</h2><span class="sub-pill">{{current_user.industry}} • {{current_user.brand_voice}}</span></div>
<div class="kpis">
<div class="kpi"><span>Campaigns</span><b>{{campaigns|length}}</b></div>
<div class="kpi"><span>Total Budget</span><b>${{"%.2f"|format(total_budget)}}</b></div>
<div class="kpi kpi-highlight"><span>Est. Avg ROI</span><b>{{avg_roi}}%</b></div>
</div></div>

<div class="tabs">
<button class="tab active" onclick="showTab('p-cont',this)">Content AI</button>
<button class="tab" onclick="showTab('p-strat',this)">Strategy AI</button>
<button class="tab" onclick="showTab('p-aud',this)">Audience AI</button>
<button class="tab" onclick="showTab('p-camp',this)">Campaigns</button>
<button class="tab" onclick="showTab('p-analytics',this)">Analytics</button>
<button class="tab" onclick="showTab('p-prof',this)">Profile</button></div>

<div id="p-cont" class="panel active"><div class="grid2">
<form class="card" id="f-content"><h3>Generate Content</h3>
<label>Type</label><select id="cType"><option>Social Media Post</option><option>Ad Copy</option><option>Email</option></select>
<label>Platform</label><select id="cPlat"><option>Instagram</option><option>LinkedIn</option><option>Google Ads</option></select>
<label>Topic</label><textarea id="cTopic" rows="3" required></textarea><button class="btn" type="submit">Generate</button></form>
<div class="card"><h3>AI Output</h3><pre id="o-content">Ready...</pre></div></div>
<div class="card"><h3>Recent History</h3>{% for x in contents %}<p><b>{{x.content_type}} ({{x.platform}}):</b> {{x.generated_text[:140]}}...</p>{% endfor %}</div></div>

<div id="p-strat" class="panel"><div class="grid2">
<form class="card" id="f-strat"><h3>Marketing Strategy</h3>
<label>Goal</label><input id="sGoal" required><label>Budget ($)</label><input type="number" id="sBudget" value="1000">
<button class="btn" type="submit">Recommend</button></form>
<div class="card"><h3>Strategy Plan</h3><pre id="o-strat">Ready...</pre></div></div></div>

<div id="p-aud" class="panel"><div class="grid2">
<form class="card" id="f-aud"><h3>Audience & Competitor</h3>
<label>Competitor</label><input id="aComp" placeholder="Optional"><button class="btn" type="submit">Analyze</button></form>
<div class="card"><h3>Audience Insights</h3><pre id="o-aud">Ready...</pre></div></div></div>

<div id="p-camp" class="panel"><div class="grid2">
<form class="card" id="f-camp"><h3>Add Campaign</h3>
<label>Title</label><input id="mTitle" required><label>Channel</label><select id="mChan"><option>Instagram</option><option>Google Ads</option><option>Email</option></select>
<label>Budget ($)</label><input type="number" id="mBud" value="500"><label>Date</label><input type="date" id="mDate" required>
<button class="btn" type="submit">Save Campaign</button></form>
<div class="card"><h3>Active Campaigns</h3><table><tr><th>Title</th><th>Channel</th><th>Budget</th><th>Date</th><th></th></tr>
{% for c in campaigns %}<tr><td>{{c.title}}</td><td>{{c.channel}}</td><td>${{c.budget}}</td><td>{{c.scheduled_date}}</td>
<td><button class="btn btn-del" onclick="delCamp({{c.id}})">X</button></td></tr>{% endfor %}</table></div></div></div>

<div id="p-analytics" class="panel"><div class="grid2">
<div class="card"><h3>Budget by Channel</h3><canvas id="bChart"></canvas></div>
<div class="card"><h3>Engagement Trend</h3><canvas id="eChart"></canvas></div></div></div>

<div id="p-prof" class="panel"><form class="card" id="f-prof" style="max-width:520px"><h3>Business Profile</h3>
<label>Business Name</label><input id="pBiz" value="{{current_user.business_name}}" required>
<label>Industry</label><input id="pInd" value="{{current_user.industry}}" required>
<label>Target Audience</label><input id="pAud" value="{{current_user.target_audience}}" required>
<label>Brand Voice</label><input id="pVoice" value="{{current_user.brand_voice}}" required>
<button class="btn" type="submit">Save Profile</button></form></div>"""


def page(body, **ctx):
    return render_template_string(HTML_BASE, css=CSS, js=JS, body=render_template_string(body, **ctx), **ctx)


def ask_ai(prompt):
    if not ai_client:
        return None, "GEMINI_API_KEY missing in .env"
    try:
        r = ai_client.models.generate_content(model=MODEL_ID, contents=prompt)
        return r.text, None
    except Exception as e:
        return None, str(e)


@app.route('/')
def index():
    return redirect(url_for('dashboard')) if current_user.is_authenticated else page(HOME_HTML)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        pw = request.form.get('password', '')
        if not email or not pw:
            flash('Email and password required.')
            return redirect(url_for('login'))
        if request.form.get('act') == 'reg':
            u = request.form.get('username', '').strip()
            if not u or User.query.filter((User.email == email) | (User.username == u)).first():
                flash('Invalid or duplicate user.')
                return redirect(url_for('login'))
            user = User(username=u, email=email, password_hash=generate_password_hash(pw),
                        business_name=request.form.get('business_name', 'My Business').strip())
            db.session.add(user); db.session.commit(); login_user(user)
            return redirect(url_for('dashboard'))
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, pw):
            login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid credentials.')
    return page(AUTH_HTML)


@app.route('/logout')
@login_required
def logout():
    logout_user(); return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    camps = Campaign.query.filter_by(user_id=current_user.id).all()
    conts = GeneratedContent.query.filter_by(user_id=current_user.id).order_by(GeneratedContent.id.desc()).limit(8).all()
    tot = sum(c.budget for c in camps)
    roi = round(sum(c.roi_estimate for c in camps) / len(camps), 1) if camps else 0
    return page(DASH_HTML, campaigns=camps, contents=conts, total_budget=tot, avg_roi=roi)


@app.post('/api/content')
@login_required
def api_content():
    d = request.get_json() or {}
    topic = (d.get('topic') or '').strip()
    if not topic: return jsonify({'error': 'Topic required'}), 400
    txt, err = ask_ai(f"Write a {d.get('content_type')} for {d.get('platform')} for {current_user.business_name} ({current_user.industry}, audience: {current_user.target_audience}, voice: {current_user.brand_voice}) about: {topic}")
    if err: return jsonify({'error': err}), 500
    db.session.add(GeneratedContent(user_id=current_user.id, content_type=d.get('content_type','Post'), platform=d.get('platform','Web'), prompt_topic=topic, generated_text=txt))
    db.session.commit()
    return jsonify({'content': txt})


@app.post('/api/strategy')
@login_required
def api_strategy():
    d = request.get_json() or {}
    goal = (d.get('goal') or '').strip()
    if not goal: return jsonify({'error': 'Goal required'}), 400
    txt, err = ask_ai(f"Marketing strategy for {current_user.business_name} ({current_user.industry}). Goal: {goal}. Budget: ${d.get('budget',1000)}. Give channels, weekly plan, and KPIs.")
    return jsonify({'error': err}, 500) if err else jsonify({'strategy': txt})


@app.post('/api/audience')
@login_required
def api_audience():
    d = request.get_json() or {}
    comp = (d.get('competitor') or '').strip()
    txt, err = ask_ai(f"Create 2 buyer personas and brief SWOT for {current_user.business_name} targeting {current_user.target_audience}. Competitor: {comp or 'General'}.")
    return jsonify({'error': err}, 500) if err else jsonify({'analysis': txt})


@app.post('/api/campaigns')
@login_required
def api_add_camp():
    d = request.get_json() or {}
    title = (d.get('title') or '').strip()
    if not title: return jsonify({'error': 'Title required'}), 400
    c = Campaign(user_id=current_user.id, title=title, channel=d.get('channel','Instagram'),
                 budget=float(d.get('budget') or 0), scheduled_date=d.get('scheduled_date') or datetime.utcnow().strftime('%Y-%m-%d'))
    db.session.add(c); db.session.commit()
    return jsonify({'id': c.id}), 201


@app.delete('/api/campaigns/<int:cid>')
@login_required
def api_del_camp(cid):
    c = Campaign.query.filter_by(id=cid, user_id=current_user.id).first()
    if not c: return jsonify({'error': 'Not found'}), 404
    db.session.delete(c); db.session.commit()
    return jsonify({'ok': True})


@app.post('/api/profile')
@login_required
def api_profile():
    d = request.get_json() or {}
    current_user.business_name = (d.get('business_name') or current_user.business_name).strip()
    current_user.industry = (d.get('industry') or current_user.industry).strip()
    current_user.target_audience = (d.get('target_audience') or current_user.target_audience).strip()
    current_user.brand_voice = (d.get('brand_voice') or current_user.brand_voice).strip()
    db.session.commit()
    return jsonify({'message': 'Profile saved!'})


@app.get('/api/analytics')
@login_required
def api_analytics():
    camps = Campaign.query.filter_by(user_id=current_user.id).all()
    ch = {}
    for c in camps:
        ch[c.channel] = ch.get(c.channel, 0) + c.budget
    if not ch:
        ch = {'Instagram': 300, 'Google Ads': 500, 'Email': 150}
    return jsonify({'channels': list(ch.keys()), 'budgets': list(ch.values()),
                    'months': ['Jan','Feb','Mar','Apr','May','Jun'], 'engagement': [100,160,220,300,390,480]})


if __name__ == '__main__':
    app.run(debug=True)