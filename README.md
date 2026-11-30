# Kansas City Urban Mobility Platform

A Streamlit prototype for exploring Kansas City public transit. Its Live
Tracking page consumes KCATA Swiftly GTFS-Realtime vehicle-position and trip
update feeds and displays live vehicle locations on a map.

## Features

- **Live Tracking:** KCATA vehicle positions, trip updates, a route filter, and
  an interactive map.
- **Scheduled route shapes (optional):** When a valid RideKC/KCATA GTFS
  Schedule feed is installed locally, selecting a route overlays its scheduled
  shape on the live map.
- **Overview:** A small, hard-coded sample of simulated vehicles, explicitly
  labelled as demo data.
- **Analytics:** Navigation is present, but analytics are not implemented yet.

The app does not fetch or install the static GTFS Schedule feed automatically.
Without that data, the live Swiftly feeds can still be displayed, but the page
shows a warning and scheduled route shapes are unavailable.

## Requirements

- Python 3 (the project has been run with Python 3.13).
- A Swiftly API key with access to the KCATA GTFS-Realtime **trip updates** and
  **vehicle positions** endpoints to use Live Tracking.
- Network access to the Swiftly API.
- Optional: a valid KCATA/RideKC GTFS Schedule feed for scheduled route shapes.

Install the project's Python dependencies from `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
```

Dependencies currently include Streamlit, pandas, pydeck, and
`gtfs-realtime-bindings`. No database server or backend API is required to run
the current Streamlit app.

## Run locally (Windows / PowerShell)

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app\main.py
```

If PowerShell does not allow activating the virtual environment, you can invoke
its Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app\main.py
```

Streamlit opens the app in a browser. Use the navigation menu to choose
**Overview**, **Live Tracking**, or **Analytics**.

## Swiftly API key

The Live Tracking service reads the key from either the
`SWIFTLY_API_KEY` environment variable or Streamlit's local secrets file. The
recommended local setup is to create `.streamlit/secrets.toml` (next to
`config.toml`) with:

```toml
SWIFTLY_API_KEY = "your_swiftly_api_key"
```

Replace the example value with your key on your computer. Do not put a real key
in this README, source code, screenshots, issue reports, or chat messages.
`.streamlit/secrets.toml` is listed in `.gitignore` and must never be committed.
If a key is exposed, revoke it in Swiftly and use a newly issued key.

Alternatively, set the environment variable in the PowerShell window before
starting Streamlit:

```powershell
$env:SWIFTLY_API_KEY = "your_swiftly_api_key"
python -m streamlit run app\main.py
```

`.env.example` is a placeholder/template; this app does not automatically load
a `.env` file. Configure a real key using Streamlit secrets or the environment
variable instead. For hosted deployments, configure the key in the hosting
platform's secret/environment-variable settings, not in the repository.

## Live data and request limits

The app requests these KCATA feeds from Swiftly:

- Vehicle positions:
  `https://api.goswift.ly/real-time/kcata/gtfs-rt-vehicle-positions`
- Trip updates:
  `https://api.goswift.ly/real-time/kcata/gtfs-rt-trip-updates`

The API key is sent to Swiftly in the `Authorization` request header. Feed
responses are GTFS-Realtime Protocol Buffer messages and are decoded by
`gtfs-realtime-bindings`.

The page checks for updates every 20 seconds, while each feed response
(including fetch errors) is cached for 90 seconds. This avoids making a new
request on every page refresh. Under normal use in one running app instance,
the two feeds together make about 20 upstream requests per 15 minutes. Swiftly's
configured limit is 180 requests per 15 minutes. The app cache is local to the
running Streamlit app; restarts, multiple app instances, or other consumers of
the same API key can change total usage. Do not treat the cache as a global
quota manager.

Authentication errors, rate limits, network errors, and invalid feed responses
are reported in the Live Tracking page. The UI can display live vehicles even
when the optional static schedule files are unavailable.

## Optional static GTFS Schedule data

To enable scheduled route shapes, obtain a valid KCATA/RideKC GTFS Schedule
feed from its authorized source, extract it, and place these files here:

```text
data/
└── ridekc_gtfs/
    ├── routes.txt
    ├── trips.txt
    └── shapes.txt
```

The app requires these files to be non-empty and to contain the expected GTFS
columns. It uses route IDs and trip shape IDs to select and draw the route
shape. The repository currently contains empty placeholders for these three
files; they are not usable schedule data.

## Tests

Run the unit tests from the project root:

```powershell
python -m unittest discover -s tests -v
```

The current tests cover Swiftly feed decoding, request headers and URLs,
invalid feed handling, and caching of request errors. They use mocked HTTP
responses and do not require a real API key or make requests to Swiftly.

## Project layout

```text
app/
├── main.py                  # Streamlit navigation and app entry point
├── pages/
│   ├── overview.py          # Demo overview page
│   ├── live_tracking.py     # Live map, route filter, and trip updates
│   └── analytics.py         # Analytics placeholder
├── services/
│   ├── data_service.py      # Demo vehicles and local GTFS Schedule loading
│   ├── swiftly_service.py   # Swiftly requests, caching, and GTFS-RT decoding
│   └── data_loader.py       # Empty placeholder
└── components/              # Empty chart, map, and metric module placeholders
backend/                     # Empty future backend scaffolding
database/                    # Empty future database scaffolding
data/ridekc_gtfs/            # Location for optional static GTFS files
tests/
└── test_swiftly_service.py  # Swiftly service unit tests
.streamlit/
├── config.toml              # Streamlit configuration (currently empty)
└── secrets.toml             # Local API key; ignored by Git
requirements.txt             # Python dependencies
Dockerfile                   # Empty; no Docker image can be built yet
```

The current app is a Streamlit prototype. Backend routes/schemas/services,
database models/connection, reusable chart/map/metric components, and
analytics are not implemented yet.

## Docker

The root `Dockerfile` is currently empty. It may have been created as a
placeholder for future containerization; it does not install dependencies,
configure the app, or build a runnable image as it stands. You can run the app
directly with the local Python steps above. If Docker support is added later,
pass `SWIFTLY_API_KEY` to the container through a runtime environment variable
or secret manager—never copy the key into the image or Dockerfile.

## GitHub and secret safety

The local `.streamlit/secrets.toml` and `.env` files are ignored by Git. Before
publishing, verify the key file is ignored and not staged:

```powershell
git check-ignore -v .streamlit/secrets.toml
git status --short
```

Keep API credentials out of commits, even in a private repository. If a
credential is accidentally committed or shared, revoke it with Swiftly; deleting
the file in a later commit does not remove it from Git history.

## This is an Independent Computer Science Project
This project is an independent project that I created with the help of python tools, AI Models, and API request that everything is still in the works or me making it much better in the future. So, some files might be empty for a reason as this project is to not be rushed.


Author: JaVion Briscoe 3rd Year Computer Science Student @ University of Missouri Kansas-City
