import argparse
from datetime import date
from pathlib import Path
import re
import time

import requests


CARD_SEARCH_URL = "https://api.scryfall.com/cards/search"
API_HEADERS = {
    "User-Agent": "MTGTribalcardchecker/1.0",
    "Accept": "application/json;q=0.9,*/*;q=0.8",
}
TRIBES = [
    "Angel", "Beast", "Cat", "Cleric", "Demon", "Dinosaur", "Dragon", "Elf", "Elemental",
    "Faerie", "Goblin", "Human", "Knight", "Merfolk", "Minotaur", "Rat", "Sliver", "Soldier",
    "Spirit", "Vampire", "Warrior", "Wizard", "Zombie",
]


def find_printings(tribe, start_date, end_date):
    """Return paper printings with inclusive release dates, not first-ever printings."""
    if not re.fullmatch(r"[A-Za-z]+(?:[ -][A-Za-z]+)*", tribe):
        raise ValueError("Enter a creature subtype such as Elf or Time Lord.")
    if start_date > end_date:
        raise ValueError("The start date must be on or before the end date.")

    query = f'game:paper type:creature type:"{tribe}" date>={start_date} date<={end_date}'
    cards = []
    for page in range(1, 21):
        if page > 1:
            time.sleep(0.12)
        response = requests.get(
            CARD_SEARCH_URL,
            params={"q": query, "unique": "prints", "order": "released", "page": page},
            headers=API_HEADERS,
            timeout=12,
        )
        payload = response.json()
        if page == 1 and response.status_code == 404 and payload.get("code") == "not_found":
            return []
        response.raise_for_status()
        cards.extend(payload["data"])
        if not payload.get("has_more"):
            return cards
    raise ValueError("Too many results for a single export. Try a shorter date range.")


def write_report(path, tribe, cards):
    lines = sorted({
        f"Name: {card['name']}, Type: {card['type_line']}, Set: {card['set_name']}"
        for card in cards
    }, key=lambda line: (line.casefold(), line))
    if not lines:
        path.write_text(f"No {tribe} printings found in this date range.\n", encoding="utf-8")
        return
    names = sorted({card["name"] for card in cards}, key=lambda name: (name.casefold(), name))
    report = [f"Distinct card and set records: {len(lines)}", "", *lines, "",
              "Unique Cards for Moxfield Import:", *(f"1 {name}" for name in names)]
    path.write_text("\n".join(report) + "\n", encoding="utf-8")


def launch_gui():
    import customtkinter as ctk
    from PIL import Image
    from tkinter import messagebox
    from tkcalendar import Calendar

    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    window = ctk.CTk()
    window.title("Freesh Tribal Card Checker")
    window.geometry("570x720")
    panel = ctk.CTkScrollableFrame(window)
    panel.pack(fill="both", expand=True)

    with Image.open(Path(__file__).resolve().with_name("logo.PNG")) as source:
        logo = ctk.CTkImage(source.copy(), size=(145, 145))
    ctk.CTkLabel(panel, image=logo, text="").pack(pady=12)
    ctk.CTkLabel(panel, text="Creature subtype:").pack(pady=6)
    combo = ctk.CTkComboBox(panel, values=TRIBES)
    combo.set("Elf")
    combo.pack(pady=6)
    ctk.CTkLabel(panel, text="Start Date:").pack(pady=6)
    cal_start = Calendar(panel, selectmode="day", date_pattern="yyyy-mm-dd")
    cal_start.pack(pady=6)
    ctk.CTkLabel(panel, text="End Date:").pack(pady=6)
    cal_end = Calendar(panel, selectmode="day", date_pattern="yyyy-mm-dd")
    cal_end.pack(pady=6)

    def check_cards():
        tribe = combo.get().strip()
        start = cal_start.selection_get()
        end = cal_end.selection_get()
        try:
            cards = find_printings(tribe, start, end)
        except requests.RequestException:
            messagebox.showerror("Card lookup failed", "Could not retrieve cards from Scryfall. Try again later.")
            return
        except ValueError as exc:
            messagebox.showerror("Card lookup failed", str(exc))
            return
        output = Path(f"{start}_to_{end}_printings_{tribe.lower().replace(' ', '-')}.txt")
        try:
            write_report(output, tribe, cards)
        except OSError:
            messagebox.showerror("Could not save report", "Run the app from a directory you can write to.")
            return
        messagebox.showinfo("Report saved", str(output.resolve()))

    ctk.CTkButton(panel, text="Check for Cards", command=check_cards).pack(pady=18)
    window.mainloop()


def main():
    parser = argparse.ArgumentParser(description="Export Magic creature printings by subtype and release date.")
    parser.add_argument("--demo", type=Path, metavar="OUTPUT.txt", help="Write a fictional sample without a GUI or network.")
    parser.add_argument("--tribe", help="Creature subtype (e.g. Elf).")
    parser.add_argument("--start", type=date.fromisoformat, help="First included date, YYYY-MM-DD.")
    parser.add_argument("--end", type=date.fromisoformat, help="Last included date, YYYY-MM-DD.")
    parser.add_argument("--output", type=Path, help="Write live search results to this text file.")
    args = parser.parse_args()
    fields = (args.tribe, args.start, args.end, args.output)
    if args.demo and any(fields):
        parser.error("--demo cannot be combined with live search options.")
    try:
        if args.demo:
            fixtures = [
                {"name": "Copperleaf Guide (fictional)", "type_line": "Creature — Elf Scout", "set_name": "Demo Set"},
                {"name": "Copperleaf Guide (fictional)", "type_line": "Creature — Elf Scout", "set_name": "Demo Reprint"},
            ]
            write_report(args.demo, "Elf", fixtures)
        elif any(fields):
            if not all(fields):
                parser.error("A live search requires --tribe, --start, --end and --output.")
            write_report(args.output, args.tribe, find_printings(args.tribe, args.start, args.end))
        else:
            launch_gui()
    except (requests.RequestException, ValueError, OSError) as exc:
        parser.exit(1, f"Card checker: {exc}\n")


if __name__ == "__main__":
    main()
