# Road Hazard Monitoring System

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)

## Project Overview

The Road Hazard Monitoring System is a web-based application designed to improve road safety by identifying, reporting, monitoring, and analyzing road hazards.

The system provides interactive maps, GPS-based location detection, hazard management, weather updates, risk analysis, and safety recommendations to help commuters make informed travel decisions.

## Key Features

- Interactive dashboard for road hazard monitoring.
- Road hazard reporting and management.
- GPS-based location detection.
- Interactive maps using Leaflet.js.
- Hazard status tracking and updates.
- Weather-based hazard information.
- Risk analysis with graphical visualization.
- Road safety recommendations.
- Dedicated commuter interface.
- SQLite database for hazard records.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Backend development |
| Flask | Web application framework |
| HTML5 | Frontend structure |
| CSS3 | User interface styling |
| JavaScript | Interactive functionality |
| SQLite | Database management |
| Leaflet.js | Interactive maps |
| Chart.js | Data visualization |
| Geolocation API | GPS location detection |

## System Architecture

User Interface → Flask Backend → SQLite Database

The frontend communicates with the Flask backend to process hazard reports, retrieve records, display interactive maps, and generate risk analysis.

## Project Structure

```text
road-hazard-system/
├── static/
│   ├── chart.min.js
│   ├── leaflet.css
│   └── leaflet.js
├── templates/
│   ├── about.html
│   ├── add_hazard.html
│   ├── base.html
│   ├── commuter.html
│   ├── dashboard.html
│   ├── map_view.html
│   ├── recommendations.html
│   ├── records.html
│   └── risk_analysis.html
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/rahulyadav1711/road-hazard-system.git
cd road-hazard-system
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

macOS / Linux:

```bash
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

### 6. Open in your browser

http://127.0.0.1:5000

Note: The local SQLite database is excluded from version control. Database initialization may be required before first use.

## Applications

- Road safety management
- Hazard reporting and monitoring
- Smart city infrastructure
- Commuter safety assistance
- Road maintenance planning

## Future Enhancements

- Real-time traffic integration.
- Automated hazard notifications.
- Mobile application support.
- User authentication and role-based access.
- Advanced route safety analysis.
- Cloud deployment.

## Developer

**Rahul Kumar**

Electronics and Communication Engineering

Sir M. Visvesvaraya Institute of Technology

GitHub: [rahulyadav1711](https://github.com/rahulyadav1711)

---

Developed to improve road safety through technology and data-driven hazard monitoring.
