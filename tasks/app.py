#!/usr/bin/env python3
from flask import Flask, jsonify, render_template_string
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

WIKI_URL = "https://oldschool.runescape.wiki/w/Demonic_Pacts_League/Tasks"
FETCH_HEADERS = {"User-Agent": "RuneScape-Task-Tracker/1.0 (personal use)", "Accept": "text/html"}

_tasks_cache = None

def fetch_tasks():
    global _tasks_cache
    if _tasks_cache is not None:
        return _tasks_cache
    r = requests.get(WIKI_URL, headers=FETCH_HEADERS)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    table = soup.find_all("table")[2]
    rows = table.find_all("tr")[1:]
    tasks = []
    for row in rows:
        cells = row.find_all(["td", "th"])
        if len(cells) < 5:
            continue
        area = cells[0].get("data-sort-value", "Unknown")
        name = cells[1].get_text(strip=True)
        try:
            pts = int(cells[4].get_text(strip=True))
        except ValueError:
            continue
        if pts <= 10:   diff = "Easy"
        elif pts <= 30: diff = "Medium"
        elif pts <= 100: diff = "Hard"
        elif pts <= 250: diff = "Elite"
        else:            diff = "Master"
        tasks.append({"area": area, "name": name, "pts": pts, "diff": diff})
    _tasks_cache = tasks
    return tasks

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Demonic Pacts League Tasks</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: sans-serif; background: #1a1a2e; color: #e0e0e0; display: flex; height: 100vh; overflow: hidden; }

  .panel { display: flex; flex-direction: column; padding: 16px; overflow: hidden; }
  #areas-panel { width: 200px; border-right: 1px solid #333; flex-shrink: 0; }
  #tasks-panel { flex: 1; }
  #summary-panel { width: 280px; border-left: 1px solid #333; flex-shrink: 0; }

  h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 1px; color: #aaa; margin-bottom: 10px; }

  .scroll { overflow-y: auto; flex: 1; }

  /* Areas */
  .area-btn {
    display: block; width: 100%; text-align: left; padding: 7px 10px;
    margin-bottom: 4px; border-radius: 5px; border: 1px solid #333;
    background: #16213e; color: #ccc; cursor: pointer; font-size: 13px;
  }
  .area-btn.active { background: #0f3460; border-color: #e94560; color: #fff; }

  /* Toolbar */
  #toolbar { display: flex; gap: 8px; margin-bottom: 10px; align-items: center; flex-wrap: wrap; }
  #toolbar select, #toolbar input {
    background: #16213e; border: 1px solid #333; color: #ccc;
    padding: 5px 8px; border-radius: 4px; font-size: 13px;
  }
  #select-all-btn, #clear-btn {
    padding: 5px 10px; border-radius: 4px; border: 1px solid #444;
    background: #0f3460; color: #ccc; cursor: pointer; font-size: 12px;
  }

  /* Task table */
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th { text-align: left; padding: 6px 8px; color: #888; font-weight: 600;
       border-bottom: 1px solid #333; position: sticky; top: 0; background: #1a1a2e; }
  th.sortable { cursor: pointer; user-select: none; }
  th.sortable:hover { color: #ccc; }
  th.sort-asc::after  { content: ' ▲'; font-size: 10px; }
  th.sort-desc::after { content: ' ▼'; font-size: 10px; }
  td { padding: 5px 8px; border-bottom: 1px solid #222; }
  tr:hover td { background: #16213e; }
  tr.checked td { background: #0f2040; }
  td.pts { font-weight: bold; color: #f5c518; }
  .diff-Easy   { color: #6bcb77; }
  .diff-Medium { color: #4d96ff; }
  .diff-Hard   { color: #ff6b6b; }
  .diff-Elite  { color: #c77dff; }
  .diff-Master { color: #ff9f1c; }

  /* Summary */
  #total-box { background: #0f3460; border-radius: 8px; padding: 14px; margin-bottom: 14px; text-align: center; }
  #total-pts { font-size: 32px; font-weight: bold; color: #f5c518; }
  #total-count { font-size: 13px; color: #aaa; margin-top: 4px; }
  #selected-list { font-size: 12px; }
  #selected-list .sel-item { display: flex; justify-content: space-between; align-items: center;
    padding: 5px 0; border-bottom: 1px solid #222; gap: 8px; }
  #selected-list .sel-name { flex: 1; color: #ddd; }
  #selected-list .sel-pts { color: #f5c518; font-weight: bold; white-space: nowrap; }
  #selected-list .sel-rm { cursor: pointer; color: #666; font-size: 16px; flex-shrink: 0; }
  #selected-list .sel-rm:hover { color: #e94560; }
  #no-selection { color: #555; font-style: italic; font-size: 13px; padding-top: 8px; }
</style>
</head>
<body>

<div class="panel" id="areas-panel">
  <h2>Areas</h2>
  <div class="scroll" id="area-list"></div>
</div>

<div class="panel" id="tasks-panel">
  <h2>Tasks</h2>
  <div id="toolbar">
    <select id="diff-filter">
      <option value="">All difficulties</option>
      <option>Easy</option><option>Medium</option><option>Hard</option>
      <option>Elite</option><option>Master</option>
    </select>
    <input id="search" type="text" placeholder="Search tasks...">
    <button id="select-all-btn">Select all visible</button>
    <button id="clear-btn">Clear all</button>
  </div>
  <div class="scroll">
    <table>
      <thead><tr><th></th><th class="sortable" data-col="pts">Pts</th><th class="sortable" data-col="diff">Diff</th><th class="sortable" data-col="area">Area</th><th class="sortable" data-col="name">Task</th></tr></thead>
      <tbody id="task-tbody"></tbody>
    </table>
  </div>
</div>

<div class="panel" id="summary-panel">
  <h2>Selected</h2>
  <div id="total-box">
    <div id="total-pts">0</div>
    <div id="total-count">0 tasks selected</div>
  </div>
  <div class="scroll" id="selected-list"><div id="no-selection">No tasks selected yet.</div></div>
</div>

<script>
let allTasks = [];
let selectedAreas = new Set();
let checkedTasks = new Set();
let sortCol = 'pts', sortDir = -1;  // -1 = desc, 1 = asc
const DIFF_ORDER = {Easy:0, Medium:1, Hard:2, Elite:3, Master:4};

fetch('/api/tasks').then(r => r.json()).then(data => {
  allTasks = data;
  renderAreas();
  renderTasks();
});

function renderAreas() {
  const areas = [...new Set(allTasks.map(t => t.area))].sort();
  const el = document.getElementById('area-list');
  el.innerHTML = areas.map(a =>
    `<button class="area-btn ${selectedAreas.has(a) ? 'active' : ''}" data-area="${a}">${a}</button>`
  ).join('');
  el.querySelectorAll('.area-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const a = btn.dataset.area;
      if (selectedAreas.has(a)) selectedAreas.delete(a);
      else selectedAreas.add(a);
      btn.classList.toggle('active');
      renderTasks();
    });
  });
}

function getVisible() {
  const diff = document.getElementById('diff-filter').value;
  const search = document.getElementById('search').value.toLowerCase();
  return allTasks
    .filter(t => selectedAreas.size === 0 || selectedAreas.has(t.area))
    .filter(t => !diff || t.diff === diff)
    .filter(t => !search || t.name.toLowerCase().includes(search))
    .sort((a, b) => {
      let av = a[sortCol], bv = b[sortCol];
      if (sortCol === 'pts') return sortDir * (bv - av);
      if (sortCol === 'diff') return sortDir * (DIFF_ORDER[av] - DIFF_ORDER[bv]);
      return sortDir * av.localeCompare(bv);
    });
}

function renderTasks() {
  const tasks = getVisible();
  const tbody = document.getElementById('task-tbody');
  if (tasks.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" style="color:#555;padding:20px;text-align:center">Select an area to see tasks.</td></tr>';
    return;
  }
  tbody.innerHTML = tasks.map(t => {
    const chk = checkedTasks.has(t.name) ? 'checked' : '';
    return `<tr class="${chk ? 'checked' : ''}" data-name="${escHtml(t.name)}">
      <td><input type="checkbox" ${chk} data-name="${escHtml(t.name)}"></td>
      <td class="pts">${t.pts}</td>
      <td class="diff-${t.diff}">${t.diff}</td>
      <td>${t.area}</td>
      <td>${escHtml(t.name)}</td>
    </tr>`;
  }).join('');
  tbody.querySelectorAll('input[type=checkbox]').forEach(cb => {
    cb.addEventListener('change', () => toggle(cb.dataset.name, cb.checked));
  });
}

function toggle(name, on) {
  if (on) checkedTasks.add(name);
  else checkedTasks.delete(name);
  // update row class without full re-render
  document.querySelectorAll(`tr[data-name="${CSS.escape(name)}"]`).forEach(tr => {
    tr.classList.toggle('checked', on);
  });
  renderSummary();
}

function renderSummary() {
  const selected = allTasks.filter(t => checkedTasks.has(t.name));
  const total = selected.reduce((s, t) => s + t.pts, 0);
  document.getElementById('total-pts').textContent = total.toLocaleString();
  document.getElementById('total-count').textContent = `${selected.length} task${selected.length !== 1 ? 's' : ''} selected`;
  const list = document.getElementById('selected-list');
  if (selected.length === 0) {
    list.innerHTML = '<div id="no-selection">No tasks selected yet.</div>';
    return;
  }
  const sorted = [...selected].sort((a, b) => b.pts - a.pts);
  list.innerHTML = sorted.map(t =>
    `<div class="sel-item">
      <span class="sel-name">${escHtml(t.name)}</span>
      <span class="sel-pts">${t.pts}</span>
      <span class="sel-rm" data-name="${escHtml(t.name)}" title="Remove">&#x2715;</span>
    </div>`
  ).join('');
  list.querySelectorAll('.sel-rm').forEach(btn => {
    btn.addEventListener('click', () => {
      const name = btn.dataset.name;
      checkedTasks.delete(name);
      const cb = document.querySelector(`input[data-name="${CSS.escape(name)}"]`);
      if (cb) { cb.checked = false; cb.closest('tr').classList.remove('checked'); }
      renderSummary();
    });
  });
}

document.getElementById('select-all-btn').addEventListener('click', () => {
  getVisible().forEach(t => checkedTasks.add(t.name));
  renderTasks(); renderSummary();
});
document.getElementById('clear-btn').addEventListener('click', () => {
  checkedTasks.clear(); renderTasks(); renderSummary();
});
document.getElementById('diff-filter').addEventListener('change', renderTasks);
document.getElementById('search').addEventListener('input', renderTasks);

document.querySelectorAll('th.sortable').forEach(th => {
  th.addEventListener('click', () => {
    if (sortCol === th.dataset.col) sortDir *= -1;
    else { sortCol = th.dataset.col; sortDir = sortCol === 'pts' ? -1 : 1; }
    document.querySelectorAll('th.sortable').forEach(t => t.classList.remove('sort-asc','sort-desc'));
    th.classList.add(sortDir === 1 ? 'sort-asc' : 'sort-desc');
    renderTasks();
  });
});

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/tasks")
def api_tasks():
    return jsonify(fetch_tasks())

if __name__ == "__main__":
    app.run(debug=True, port=5000)
