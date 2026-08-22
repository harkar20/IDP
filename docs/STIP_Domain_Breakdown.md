# STIP Project — What's Done & What To Do Next (By Domain)

This document is split into 5 sections — one for each area of the project. Each section has two parts:
- **What's Done** — explained simply, so you understand what already exists
- **What To Do Next** — clear steps for what you need to build

You only NEED to read your own section carefully, but skimming the others helps you understand how your part connects to everyone else's.

---

# 1. MACHINE LEARNING (Student 3)

## What's Done So Far

**We found and checked a dataset.** We're using a Bengaluru traffic dataset from Kaggle. It has about 9,000 rows of data covering 8 areas of the city (like Koramangala, Indiranagar, Whitefield, etc.) and their main roads.

**We checked if the data was actually good.** Before building anything, we tested it carefully:
- It has no missing/broken values — clean data
- It does NOT have time-of-day info (just one entry per road per day) — so we can't predict "next 30 minutes" exactly like originally planned. We can only predict general patterns for a road.
- Day of the week barely affects congestion in this data (Monday and Saturday are almost the same)
- Weather barely affects congestion either
- The ROAD itself matters a LOT — some roads are always busy (Koramangala ~94/100), some are always calm (Electronic City ~54/100)

**We built 3 "guessers" to test how good our AI actually is:**
1. A dumb guesser that always says "80.7" no matter what road you ask about — it was wrong by about 19.8 points on average
2. A smarter guesser that just remembers each road's average — it was wrong by about 15.8 points on average
3. Our real AI model (Random Forest) — first attempt was wrong by only 2.8 points, which seemed AMAZING but was actually **fake/cheating** (it was using clues that basically already contained the answer). We fixed this by removing those clues, and the honest result was 14.06 points — still better than the dumb guessers, just not unrealistically perfect.

**We saved the trained model** as two files: `congestion_model.pkl` (the actual trained AI) and `encoders.pkl` (a helper file that converts text like "Koramangala" into numbers the model understands). Both live in the `/ml` folder.

## What To Do Next

1. **Try to make the model better.** Right now we only use 4 pieces of info (Area, Road, Weather, Incident Reports). Try adding a few more from the dataset — Public Transport Usage, Parking Usage, Pedestrian Count, Roadwork Activity — and see if the "wrongness score" (MAE) goes down. Just add one at a time and check if it helps.

2. **Test "Weekday vs Weekend" instead of exact day.** We found exact day-of-week doesn't help much. Try grouping into just 2 categories (Weekday / Weekend) — sometimes simpler groupings work better than exact days.

3. **Keep a simple table of your results**, like this:

   | Version | Features Used | Wrongness Score (MAE) |
   |---|---|---|
   | v1 | Area, Road, Weather, Incidents | 14.06 |
   | v2 | + Parking Usage | ? |
   | v3 | + Pedestrian Count | ? |

4. **IMPORTANT: if you change which features the model uses, tell the Backend person (Student 2) immediately.** The backend code expects specific inputs — if you change them, the backend will break until it's updated too.

5. Never add back "Average Speed" or "Road Capacity Utilization" as features — remember, these basically already reveal the answer, so using them would be cheating again.

---

# 2. BACKEND (Student 2)

## What's Done So Far

**We built a small web server using FastAPI (a Python tool).** Think of it as the "waiter" that takes requests from the website and brings back answers from the AI model.

**It has 2 things working right now:**
1. A simple "are you alive?" check — visiting the server's address shows a message confirming it's running.
2. A real prediction feature — you send it details (Area, Road, Weather, number of Incidents), and it replies with a predicted congestion number, using the trained AI model from the ML team.

**We fixed a tricky problem called CORS.** Basically, browsers block a website from talking to a server unless the server specifically says "I trust requests from this website." We had to add a small setting to allow our frontend to talk to our backend.

**We tested it and confirmed it works** — both through FastAPI's own built-in test page, and through the actual React website clicking a button and getting a real answer back.

## What To Do Next

1. **Build a new small feature: `GET /roads`.** This should send back a list of all valid Areas, Roads, and Weather options (from the dataset) as a simple list. This is needed so the Frontend team can build dropdown menus instead of people typing things by hand (which causes errors).

2. **Build another feature: `GET /all-predictions`.** This should run the AI model on ALL roads at once and send back all their predicted congestion levels together. This will be used later to color the whole map (a "heatmap") for the Admin Dashboard.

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

3. **Find the coordinates for each road/area** in the dataset — you can search Google Maps or OpenStreetMap for each area/road name and note down its latitude/longitude.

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
| Machine Learning | Student 3 | ✅ Working baseline model | Improve accuracy with more features |
| Backend | Student 2 | ✅ Working API | Add roads list + all-predictions endpoint |
| Frontend | Student 1 | ✅ Basic test page works | Build real form + map |
| Database + Routing | Student 4 | ⬜ Not started | Set up PostgreSQL + OSRM |
| IoT/Hardware | Student 5 | ⬜ Not started | Get ESP32 + Wi-Fi working first |

**No one needs to wait on anyone else to start today.**
