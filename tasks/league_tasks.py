#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup

WIKI_URL = "https://oldschool.runescape.wiki/w/Demonic_Pacts_League/Tasks"
HEADERS = {"User-Agent": "RuneScape-Task-Tracker/1.0 (personal use)", "Accept": "text/html"}

DIFFICULTY_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2, "Elite": 3, "Master": 4}

def fetch_tasks():
    print("Fetching tasks from wiki...")
    r = requests.get(WIKI_URL, headers=HEADERS)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    table = soup.find_all("table")[2]
    rows = table.find_all("tr")[1:]  # skip header

    tasks = []
    for row in rows:
        cells = row.find_all(["td", "th"])
        if len(cells) < 5:
            continue
        area = cells[0].get("data-sort-value", "Unknown")
        name = cells[1].get_text(strip=True)
        pts_text = cells[4].get_text(strip=True)
        try:
            pts = int(pts_text)
        except ValueError:
            continue
        # Infer difficulty from points
        if pts <= 10:
            diff = "Easy"
        elif pts <= 30:
            diff = "Medium"
        elif pts <= 100:
            diff = "Hard"
        elif pts <= 250:
            diff = "Elite"
        else:
            diff = "Master"
        tasks.append({"area": area, "name": name, "pts": pts, "diff": diff})
    return tasks


def pick_from_list(prompt, options, multi=True):
    print(f"\n{prompt}")
    for i, opt in enumerate(options, 1):
        print(f"  {i:>3}. {opt}")
    print()
    raw = input("Enter numbers (e.g. 1 3 5) or 'all': ").strip()
    if raw.lower() == "all":
        return list(options)
    indices = []
    for tok in raw.split():
        try:
            idx = int(tok) - 1
            if 0 <= idx < len(options):
                indices.append(idx)
        except ValueError:
            pass
    return [options[i] for i in indices]


def main():
    tasks = fetch_tasks()
    areas = sorted(set(t["area"] for t in tasks))

    selected_areas = pick_from_list("Select areas:", areas)
    if not selected_areas:
        print("No areas selected.")
        return

    filtered = [t for t in tasks if t["area"] in selected_areas]
    filtered.sort(key=lambda t: (-t["pts"], DIFFICULTY_ORDER.get(t["diff"], 99), t["name"]))

    print(f"\n{'#':>4}  {'Pts':>5}  {'Diff':<8}  {'Area':<22}  Task")
    print("-" * 80)
    names = []
    for i, t in enumerate(filtered, 1):
        print(f"{i:>4}  {t['pts']:>5}  {t['diff']:<8}  {t['area']:<22}  {t['name']}")
        names.append(t["name"])

    selected_names = pick_from_list(
        f"\nSelect tasks to include (1-{len(filtered)}):", names
    )
    if not selected_names:
        print("No tasks selected.")
        return

    chosen = [t for t in filtered if t["name"] in selected_names]
    total = sum(t["pts"] for t in chosen)

    print("\n--- Selected Tasks ---")
    for t in sorted(chosen, key=lambda x: -x["pts"]):
        print(f"  {t['pts']:>5} pts  [{t['diff']}]  {t['name']}")
    print(f"\nTotal: {total:,} points across {len(chosen)} tasks")


if __name__ == "__main__":
    main()
