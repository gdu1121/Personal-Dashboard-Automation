<<<<<<< HEAD
# Personal Daily Dashboard — first implementation

This starter implements the approved first-semester scope:

1. Current date and time.
2. NOAA hourly weather forecast.
3. Commute duration and traffic estimate.
4. A small decision engine that recommends a departure time.

It does **not** include calendar integration.

## Project structure

```text
Personal_Daily_Dashboard/
├── backend/
│   ├── app.py
│   ├── config.py
│   └── services/
│       ├── weather_service.py
│       ├── route_service.py
│       └── decision_engine.py
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── tests/
│   └── test_decision_engine.py
├── .env.example
└── requirements.txt
```

## 1. Open the project in VS Code

Extract the ZIP, then open the extracted `Personal_Daily_Dashboard` folder in VS Code.

Open the VS Code terminal in that folder.

## 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If `.venv` is located in the parent folder instead of the project folder,
activate or use that environment directly:

```powershell
# Run from the project folder
..\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 3. Configure API access

Copy `.env.example` to a new file named `.env`.

In PowerShell:

```powershell
Copy-Item .env.example .env
```

Then edit `.env`:

- `GOOGLE_MAPS_API_KEY`: create a Google Maps Platform key and enable **Routes API**.
- `WEATHER_LATITUDE` and `WEATHER_LONGITUDE`: enter the coordinates for the destination's weather forecast.
- `WEATHER_LOCATION_NAME`: enter a readable label for that location.
- `NOAA_USER_AGENT`: replace the example contact email with an email you are comfortable sharing.
- `TIME_ZONE`: use the destination's IANA time zone, such as `America/New_York`.

Do not upload `.env` or share your API key publicly.

### Why does the project need coordinates for NOAA?

The National Weather Service API uses latitude and longitude to identify the correct forecast office and hourly forecast grid. The app calls `/points/{latitude},{longitude}` first, then follows the hourly forecast URL returned by NOAA.

The weather location should be near the destination. This first version does not automatically geocode addresses.

## 4. Start the dashboard

From the project root:

```bash
python -m backend.app
```

Or, on Windows, use the included launcher, which finds a virtual environment
inside or immediately above the project folder:

```powershell
.\start_dashboard.ps1
```

Open:

```text
http://127.0.0.1:5000
```

After submitting a commute plan, the dashboard refreshes route and weather
information every five minutes while the page is visible. Live refresh stops
when an update can no longer be calculated (for example, if the selected arrival
time has passed); submit a new future arrival time to resume updates.

Enter a starting address, destination, and arrival time, then press **Build my commute plan**.
Arrival times, the clock, and displayed results use the configured `TIME_ZONE`,
regardless of the computer's browser time zone. A nonexistent local time during
the spring daylight-saving transition is rejected; the first occurrence is
used if a fall transition repeats a local time.

## 5. Run the tests

From the project root:

```bash
python -m unittest discover -s tests -v
```

The default test suite uses mocked provider responses and does not call NOAA or
Google:

```bash
python -m unittest discover -s tests -v
```

To explicitly run live integration checks, set `RUN_LIVE_API_TESTS=1` in the
environment and run the same command. These checks use the configured NOAA
coordinates and make two Google Routes requests for a public route; Google
Routes requests may incur billing.

## How the decision engine works

- For driving, Google first returns a traffic-unaware baseline. The app uses
  that duration to estimate a departure time, then asks Google for a
  traffic-aware route at that future time.
- Google returns a route duration and a typical/static duration.
- The difference is displayed as the traffic delay.
- The traffic-aware route duration is already traffic-adjusted, so the program does not add that delay twice.
- For public transit, the route request uses the requested arrival time.
- NOAA supplies the hourly forecast closest to the estimated departure time.
- Starter rules add a weather buffer: rain = 10 minutes; snow/ice or thunderstorms = 20 minutes; strong winds = at least 10 minutes.
- The app subtracts the route duration plus weather buffer from the requested arrival time.

These weather buffers are transparent project rules, not predictions made by NOAA. They can be adjusted after testing.

## API references

- NOAA / National Weather Service: https://www.weather.gov/documentation/services-web-api
- Google Routes API: https://developers.google.com/maps/documentation/routes
- Google traffic-aware routing: https://developers.google.com/maps/documentation/routes/config_trade_offs

## Known first-version limitations

- Google Routes API requires an API key and may require billing to be enabled. Review the current Google Maps Platform pricing and quotas before using it.
- Google future traffic estimates are requested only for estimated departures within seven days; farther-out driving trips show typical travel time instead.
- NOAA forecasts the configured weather point, not every segment of the route.
- Weather buffers are simple rules for the class prototype, not guaranteed travel-time predictions.
- This version is a local development app, not a deployed public service.
=======
# Personal-Dashboard-Automation
>>>>>>> e3dc7a760e9260c6725291c08e6c855235afe417
