# STIP Project — What's Done & What To Do Next (By Domain)

> Historical team planning notes. For current features, the Torino trial and the local setup, see the [project README](../README.md).

This document is split into 5 sections — one for each area of the project. Each section has two parts:
- **What's Done** — explained simply, so you understand what already exists
- **What To Do Next** — clear steps for what you need to build

You only NEED to read your own section carefully, but skimming the others helps you understand how your part connects to everyone else's.

---

# 1. MACHINE LEARNING (Student 3)

## What's Done So Far

Offline training uses UTD19 detector readings. The first trial used detector `2499` in Torino to forecast average speed in km/h 30 minutes ahead. The [README](../README.md#prepare-utd19-locally-with-duckdb) describes the DuckDB and Python commands.

## What To Do Next

Evaluate additional UTD19 detectors and prepare the trained speed-forecasting candidate for backend serving.

---

# 2. BACKEND (Student 2)

## What's Done So Far

**We built a small web server using FastAPI (a Python tool).** Think of it as the "waiter" that takes requests from the website and brings back answers from the AI model.

**It has 2 things working right now:**
1. A simple "are you alive?" check — visiting the server's address shows a message confirming it's running.
2. Five-minute road reading storage and retrieval endpoints backed by the local Firestore emulator (`POST /traffic/readings` and `GET /roads/{road}/readings`).

**We fixed a tricky problem called CORS.** Basically, browsers block a website from talking to a server unless the server specifically says "I trust requests from this website." We had to add a small setting to allow our frontend to talk to our backend.

**We tested it and confirmed it works** — both through FastAPI's own built-in test page, and through the actual React website clicking a button and getting a real answer back.

## What To Do Next

1. **Connect the UTD19 speed-forecasting model** once the ML team finalizes the serving interface for 30-minute speed predictions.

2. **Expand road reading queries** to support historical aggregates and multiple detectors.

3. **Wait for Student 4 (Database)** to finish setting up the database, then connect your server to it — so every prediction request gets saved and can be looked back on later (for daily/weekly reports).

4. **Wait for Student 5 (IoT)** to be ready, then build a feature that can receive data sent from the ESP32 sensor devices.

5. If the ML person changes which features their model uses, update your code to match — talk to them regularly so you're not caught off guard.

---

# 3. FRONTEND (Student 1)

## What's Done So Far

**We set up a working React website** (the actual thing people will click around on) using a tool called Vite.

**We built one test page.** Right now it just has one button. When clicked, it sends a request (currently with fixed/made-up example info, not real user choices) to the backend, and shows the predicted congestion number on screen.

**We confirmed it's actually connected** — clicking the button really does talk to our real backend and real AI model, and shows a real answer, not fake/pretend data.

## What To Do Next

1. **Turn the one hardcoded button into a real form.** Add:
   - A dropdown to pick the Area (ask Student 2/Backend for the list once their `/roads` feature is ready)
   - A dropdown to pick the specific Road
   - A dropdown to pick Weather
   - A number box for Incident Reports
   Then send whatever the user picked (not fixed example data) to the backend.

2. **Add a live map.** Use Leaflet (a free map tool) with OpenStreetMap (free map data, no cost, no login needed). This becomes the main screen users see.

3. **Show the prediction visually.** Once you get a congestion number back, show it clearly — maybe color-coded (green = low congestion, yellow = medium, red = high).

4. Don't touch the Backend or ML code directly — if you need something different from the server, ask Student 2 to build it, rather than editing their files yourself.

---

# 4. DATABASE + ROUTING (Student 4)

## What's Done So Far

**Nothing yet** — this part hasn't been started. You have a clean, empty slate, which also means you're not blocked by anyone.

## What To Do Next

1. **Install PostgreSQL** (a free database program) on your laptop.

2. **Design 2 simple tables:**
   - One table to store every prediction that gets made (columns: timestamp, area, road, weather, incidents, predicted congestion number)
   - One table listing all roads with their real-world coordinates (columns: area, road name, latitude, longitude) — needed so the map can actually place roads correctly

3. **Find the coordinates for each road/area** shown on the city map — you can search Google Maps or OpenStreetMap for each area/road name and note down its latitude/longitude.

4. **Set up OSRM** (a free route-finding tool). Get it running, and test it by asking it to find a route between any two points, just to prove it works.

5. Once your database is ready, tell Student 2 (Backend) so they can connect the server to it.

---

# 5. IoT / HARDWARE (Student 5)

## What's Done So Far

**Nothing yet** — this part hasn't been started either. You're also free to begin immediately, independent of everyone else.

## What To Do Next

1. **Gather your parts**: ESP32 board, ultrasonic sensor, IR sensor, DHT11 (temperature/humidity), rain sensor, LDR (light sensor). Costs and part names are listed in the original project document.

2. **Start simple — just get the ESP32 connected to Wi-Fi first.** Don't attach any sensors yet. Just prove the board itself works and can connect to the internet.

3. **Add sensors ONE AT A TIME.** First get the vehicle-counting sensor working alone and confirm it counts correctly. Then add the weather sensors one by one. Don't wire everything at once — it makes mistakes much harder to find.

4. **Once individual sensors work, send their readings over Wi-Fi.** You'll need Student 2 (Backend) to build a place for this data to be sent to first — coordinate with them on timing.

5. **Take photos and notes as you go** — you'll need these for the final project report and presentation, and it's much easier to document while doing it than to remember later.

---

# Quick Summary Table (Everyone, At a Glance)

| Domain | Person | Status | Next Big Task |
|---|---|---|---|
| Machine Learning | Student 3 | ✅ UTD19 speed candidate | Review validation error against the weekday and time baseline |
| Backend | Student 2 | ✅ Working API | Add roads list + all-predictions endpoint |
| Frontend | Student 1 | ✅ Basic test page works | Build real form + map |
| Database + Routing | Student 4 | ⬜ Not started | Set up PostgreSQL + OSRM |
| IoT/Hardware | Student 5 | ⬜ Not started | Get ESP32 + Wi-Fi working first |

**No one needs to wait on anyone else to start today.**
