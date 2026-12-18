# Shopping Analyzer

A Python tool to automatically extract and manage Lidl receipt data from your online purchase history.

Ein Python-Tool zum automatischen Extrahieren und Verwalten von Lidl-Kassenbondaten aus Ihrem Online-Kaufverlauf.

---

> [!Important] 
> **📹 YouTube Video Update Notice**
>
> If you came here from a YouTube video, please note: The setup process has **changed** from the video instructions. This tool now uses an **API** instead of web scraping, making it more reliable and faster.
>
> **Please follow the instructions in this README below** instead of the video tutorial, as the old web scraping method is no longer used.

---

## 🇬🇧 English

### Features

- **Browser Login**: Uses your existing Lidl Plus login from your browser, the tool never asks for or stores your password
- **Receipt Extraction**: Downloads all receipt data including items, prices, and dates
- **Smart Updates**: Only downloads new receipts during updates (no duplicates)
- **Data Export**: Saves all data in JSON format for easy analysis
- **Interactive Menu**: User-friendly interface for easy operation

### Prerequisites

- [Python 3.7 or higher](https://www.python.org/downloads/)
- One of these browsers: Firefox, Chrome, Chromium, Edge, Brave or Safari (macOS only)
- Lidl Plus account with online purchase history

### Important Limitation

⚠️ **Data Availability**: Receipt data on the Lidl website is only available from **February 2023 onwards**. The script will automatically stop when it encounters receipts older than February 2023, as this data is no longer accessible on the Lidl website.

### Installation

1. **Clone or download this repository**

   ```bash
   git clone <repository-url>
   cd shopping-analyzer
   ```

   Or download the ZIP file from GitHub and extract it.

2. **Open the folder in a terminal**

   Navigate to the project folder using your preferred terminal (e.g., Terminal on macOS, Command Prompt on Windows, or any terminal of your choice like Warp).

3. **Create a virtual environment (recommended)**

   This ensures that the packages we install only affect this project and don't clutter your entire system:

   ```bash
   python -m venv venv
   ```

4. **Activate the virtual environment**

   **On Mac/Linux:**

   ```bash
   source venv/bin/activate
   ```

   **On Windows:**

   ```cmd
   venv\Scripts\activate
   ```

5. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

Now the project is successfully set up and you can start extracting data from your Lidl+ account!

### Usage

**Step 1: Log in to Lidl Plus in your browser**

Open the [Lidl website](https://www.lidl.de/mla/) in the browser you want to use and log in with your Lidl Plus account. Supported browsers: Firefox, Chrome, Chromium, Edge, Brave and Safari (macOS only).

> [!WARNING] 
> **🔐 Security Notice**: The tool reads your Lidl login cookies from the browser you choose. They grant access to your Lidl Plus account, so they are only kept in memory while the program runs and only sent to the Lidl website. Nothing is written to disk.

⚠️ **Notes for macOS users**:

- **Safari**: macOS only lets programs read Safari's cookies with Full Disk Access. Allow it for your terminal (or VS Code) under System Settings → Privacy & Security → Full Disk Access, then restart the terminal.
- **Chrome, Chromium, Edge, Brave**: macOS asks for your password so the tool can read the browser's key from the keychain. Click "Allow". If you still get a "key for cookie decryption" error, use Firefox or Safari instead.

**Step 2: Run the data extraction script**

```bash
python get_data.py
```

**Step 3: Choose your operation mode**

You'll see a menu with options:

1. Initial Setup - Extract all historical receipt data (choose this for first run)
2. Update Data - Add only new receipts
3. Re-read all receipts - Download all receipts again and replace the stored ones (after an update of this tool)
4. Exit

**Step 4: Choose your browser**

Choose the browser in which you are logged in to Lidl Plus:

1. Firefox
2. Chrome
3. Chromium
4. Edge
5. Brave
6. Safari (macOS only)

💡 **Tip**: You can skip both menus by passing the mode and browser directly, e.g. `python get_data.py update --browser firefox`.

**Step 5: Automated data extraction**

The program will automatically extract data from all your receipts (after 14.02.2022)

⚠️ **Important**: This process may take some time, so grab a coffee or take a short walk! If the process crashes for any reason, simply run it again - the program will resume from where it left off.

**For future updates**: When you want to add new receipts later, run `python get_data.py` again and choose option 2 (Update Data). This will only extract new receipts that aren't already in your data.

**After an update of this tool**: Receipts that are already in `lidl_receipts.json` are not read again, so fixes to how receipts are read only apply to new receipts. To apply them to all your receipts, choose option 3 or run `python get_data.py initial --refresh`. This downloads all receipts again and replaces the stored ones. Your previous data is saved to `lidl_receipts.json.bak` first. Receipts that your Lidl account no longer lists stay as they are.

### Output

The script creates a `lidl_receipts.json` file containing all your receipt data, automatically sorted by date (newest first).

### Data Analysis Dashboard

After collecting your receipt data, you can view and analyze it using the interactive dashboard:

```bash
streamlit run dashboard.py
```

This will start a web-based dashboard accessible at `http://localhost:8501` where you can analyse your shopping history. Pick a time range in the sidebar; the key figures at the top compare it with the period of the same length before. The tabs show:

- **Verlauf (timeline)**: spending per month, week or day, records and a comparison of the years
- **Gewohnheiten (habits)**: on which weekdays and at what times you shop, as charts and a weekday × hour heatmap
- **Warenkorb (basket)**: your most bought articles, the size of your purchases and products you bought for the first time
- **Preise (prices)**: how the regular prices of the articles you buy often have changed, and the price history of any article. Purchases at a weekly offer price are recognised and left out of the comparison.
- **Ersparnisse (savings)**: Lidl Plus, discounts, sticker discounts and deposit returns per month

The times of day need the purchase time, which older versions of this tool did not store. For receipts stored with an older version, run `python get_data.py initial --refresh` once.

---

## 🇩🇪 Deutsch

### Funktionen

- **Login über den Browser**: Nutzt Ihre bestehende Lidl-Plus-Anmeldung im Browser, das Tool fragt nie nach Ihrem Passwort und speichert es nicht
- **Kassenbon-Extraktion**: Lädt alle Kassenbondaten inklusive Artikel, Preise und Daten herunter
- **Intelligente Updates**: Lädt nur neue Kassenbons bei Updates herunter (keine Duplikate)
- **Datenexport**: Speichert alle Daten im JSON-Format für einfache Analyse
- **Interaktives Menü**: Benutzerfreundliche Oberfläche für einfache Bedienung

### Voraussetzungen

- [Python 3.7 oder höher](https://www.python.org/downloads/)
- Einer dieser Browser: Firefox, Chrome, Chromium, Edge, Brave oder Safari (nur macOS)
- Lidl Plus Konto mit Online-Kaufverlauf

### Wichtige Einschränkung

⚠️ **Datenverfügbarkeit**: Kassenbondaten sind auf der Lidl-Website nur ab **Februar 2023** verfügbar. Das Skript stoppt automatisch, wenn es auf ältere Kassenbons stößt, da diese Daten nicht mehr auf der Lidl-Website zugänglich sind.

### Installation

**Schritt-für-Schritt Anleitung:**

1. **Repository herunterladen**

   Laden Sie das Repository von GitHub herunter oder klonen Sie es mit git (falls Sie damit Erfahrung haben):

   ```bash
   git clone <repository-url>
   cd shopping-analyzer
   ```

   Alternativ können Sie die ZIP-Datei herunterladen und entpacken.

2. **Ordner im Terminal öffnen**

   Öffnen Sie den Projektordner in einem Terminal Ihrer Wahl (z.B. "warp" unter macOS, aber jedes Terminal funktioniert).

3. **Python Environment aufsetzen**

   Dies sorgt dafür, dass die Packages nur dieses Projekt beeinflussen und nicht Ihren ganzen Computer:

   ```bash
   python -m venv venv
   ```

4. **Environment aktivieren**

   **Unter Mac/Linux:**

   ```bash
   source venv/bin/activate
   ```

   **Unter Windows:**

   ```cmd
   venv\Scripts\activate
   ```

5. **Benötigte Packages installieren**

   ```bash
   pip install -r requirements.txt
   ```

Jetzt ist das Projekt erfolgreich aufgesetzt und Sie können anfangen, Ihre Daten aus Ihrem Lidl+ Account zu ziehen!

### Verwendung

**Schritt 1: Im Browser bei Lidl Plus anmelden**

Öffnen Sie die [Lidl-Website](https://www.lidl.de/mla/) in dem Browser, den Sie verwenden möchten, und melden Sie sich mit Ihrem Lidl-Plus-Konto an. Unterstützte Browser: Firefox, Chrome, Chromium, Edge, Brave und Safari (nur macOS).

> [!WARNING] 
> **🔐 Sicherheitshinweis**: Das Tool liest Ihre Lidl-Login-Cookies aus dem gewählten Browser. Sie gewähren Zugriff auf Ihr Lidl-Plus-Konto. Deshalb hält das Tool sie nur während der Laufzeit im Arbeitsspeicher und schickt sie ausschließlich an die Lidl-Website. Es wird nichts auf die Festplatte geschrieben.

⚠️ **Hinweise für macOS-Nutzer**:

- **Safari**: macOS erlaubt das Lesen der Safari-Cookies nur mit Festplattenvollzugriff. Erlauben Sie ihn für Ihr Terminal (oder VS Code) unter Systemeinstellungen → Datenschutz & Sicherheit → Festplattenvollzugriff und starten Sie das Terminal danach neu.
- **Chrome, Chromium, Edge, Brave**: macOS fragt nach Ihrem Passwort, damit das Tool den Schlüssel des Browsers aus dem Schlüsselbund lesen kann. Klicken Sie auf „Erlauben“. Tritt trotzdem ein "key for cookie decryption"-Fehler auf, verwenden Sie bitte Firefox oder Safari.

**Schritt 2: Datenextraktions-Skript starten**

```bash
python get_data.py
```

**Schritt 3: Betriebsmodus wählen**

Sie haben die Wahl zwischen:

1. Initial Setup - Alle historischen Kassenbondaten extrahieren (für den ersten Durchlauf)
2. Update Data - Nur neue Kassenbons hinzufügen
3. Alle Kassenbons neu einlesen - Alle Kassenbons erneut herunterladen und die gespeicherten ersetzen (nach einem Update dieses Tools)
4. Exit - Beenden

Wählen Sie "1" für das Initial Setup und bestätigen Sie mit der Enter-Taste.

**Schritt 4: Browser wählen**

Wählen Sie den Browser, in dem Sie bei Lidl Plus angemeldet sind:

1. Firefox
2. Chrome
3. Chromium
4. Edge
5. Brave
6. Safari (nur macOS)

💡 **Tipp**: Beide Menüs lassen sich überspringen, indem Sie Modus und Browser direkt angeben, z. B. `python get_data.py update --browser firefox`.

**Schritt 5: Automatische Datenextraktion**

Nun wird das Programm automatisiert die Daten all Ihrer Kassenbons (nach dem 14.02.2022) extrahieren

⚠️ **Wichtiger Hinweis**: Dieser Prozess kann etwas dauern - holen Sie sich einen Kaffee oder gehen Sie eine kleine Runde spazieren! Sollte der Prozess aus irgendeinem Grund abstürzen, ist das kein Problem. Wiederholen Sie das Ganze einfach - das Programm springt schnell wieder zu der Stelle, wo es aufgehört hat.

**Für künftige Updates**: Wenn Sie Ihre Daten in Zukunft updaten möchten (weil neue Kassenbons hinzugekommen sind), führen Sie einfach wieder `python get_data.py` aus und wählen Sie Option 2. Hierbei werden nur die neuesten, noch nicht vorhandenen Kassenbons extrahiert und zu Ihren Daten hinzugefügt.

**Nach einem Update dieses Tools**: Kassenbons, die schon in der `lidl_receipts.json` stehen, werden nicht erneut eingelesen. Korrekturen beim Auslesen der Kassenbons wirken deshalb nur auf neue Kassenbons. Um sie auf alle Ihre Kassenbons anzuwenden, wählen Sie Option 3 oder führen Sie `python get_data.py initial --refresh` aus. Dabei werden alle Kassenbons erneut heruntergeladen und die gespeicherten ersetzt. Ihre bisherigen Daten werden vorher in `lidl_receipts.json.bak` gesichert. Kassenbons, die Ihr Lidl-Konto nicht mehr anzeigt, bleiben unverändert.

### Ausgabe

Nachdem der Prozess abgeschlossen ist, finden Sie alle extrahierten Daten in der `lidl_receipts.json` Datei. Diese Datei enthält alle Ihre Kassenbondaten, automatisch nach Datum sortiert (neueste zuerst), und ist gleichzeitig die Datenquelle für das Dashboard.

### Datenanalyse-Dashboard

Nach dem Sammeln Ihrer Kassenbondaten können Sie diese mit dem interaktiven Dashboard anzeigen und analysieren.

**Dashboard starten:**

```bash
streamlit run dashboard.py
```

Anschließend können Sie über den Link auf Ihr Dashboard zugreifen. Dies startet ein webbasiertes Dashboard, das unter `http://localhost:8501` erreichbar ist. In der Seitenleiste wählen Sie den Zeitraum; die Kennzahlen oben vergleichen ihn mit dem gleich langen Zeitraum davor. Die Tabs zeigen:

- **Verlauf**: Ausgaben pro Monat, Woche oder Tag, Rekorde und einen Jahresvergleich
- **Gewohnheiten**: an welchen Wochentagen und zu welchen Uhrzeiten Sie einkaufen, als Diagramme und als Heatmap Wochentag × Uhrzeit
- **Warenkorb**: Ihre meistgekauften Artikel, die Größe Ihrer Einkäufe und neu entdeckte Produkte
- **Preise**: wie sich die Normalpreise Ihrer Stammartikel verändert haben, und den Preisverlauf jedes Artikels. Käufe zum Angebotspreis werden erkannt und nicht mitgezählt.
- **Ersparnisse**: Lidl Plus, Preisvorteile, Sticker-Rabatte und Pfandrückgaben pro Monat

Für die Uhrzeiten braucht es die Einkaufszeit, die ältere Versionen dieses Tools nicht gespeichert haben. Für Kassenbons aus einer älteren Version einmal `python get_data.py initial --refresh` ausführen.

---

## 📄 License

This project is licensed under the **GNU Affero General Public License v3.0** (AGPL-3.0).

### Copyright Notice

```text
Shopping Analyzer - Tool to extract and manage Lidl receipt data
Copyright (C) 2025 Lukas Weihrauch

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published
by the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
```

### What this means for you:

- **Freedom to use**: You can use this software for any purpose
- **Freedom to study**: You can examine how the program works and adapt it to your needs
- **Freedom to share**: You can redistribute copies to help others
- **Freedom to improve**: You can distribute copies of your modified versions to benefit the community

### Important AGPL-3.0 Requirements:

- **Network use = Source sharing**: If you run a modified version of this software on a server that others can access over a network, you must make the source code of your modified version available to those users
- **Share improvements**: Any modifications or derivative works must also be licensed under AGPL-3.0
- **Attribution**: You must preserve all copyright notices and license information

For the complete license terms, see the [`LICENCE.md`](./LICENCE.md) file in this repository.

---
