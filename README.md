# Freesh Tribal Card Checker

Find paper Magic: The Gathering creature printings with a chosen subtype and an inclusive release date range. The report lists cards and sets, followed by a deduplicated, Moxfield-style list. **Reprints are included**; the tool does not determine when a card first appeared.

## Install and try offline

Use Python 3.12. Open a terminal in the checkout.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --demo demo.txt
```

**macOS or Linux**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --demo demo.txt
```

Open `demo.txt` to see the export using fictional cards. It does not contact an API or need a display. Run the offline tests with `python -m unittest -v` (use your virtual-environment interpreter).

## Search for actual cards

Run `python main.py` using the same virtual environment to open the graphical app. It requires Tcl/Tk and a graphical desktop (check with `python -m tkinter`; on Debian/Ubuntu the distro Python normally needs `python3-tk`). Select a subtype and dates and click **Check for Cards**. The report is saved in your current directory. The equivalent terminal command works without Tcl/Tk:

```text
python main.py --tribe Elf --start 2024-01-01 --end 2024-12-31 --output elf-printings.txt
```

Live search requires the Internet and uses the public [Scryfall API](https://scryfall.com/docs/api); no API key is required. Only search parameters are sent. For very wide searches, narrow the date range if the app reaches its 20-page limit. The original project used the Magic: The Gathering SDK, whose [underlying API has announced retirement](https://docs.magicthegathering.io/).

To import into Moxfield, copy only the `1 Card Name` lines at the end of the report, not the headings or details.

Original project by mblystad, developed with help from Copilot and ChatGPT. Card data is provided by Scryfall.
