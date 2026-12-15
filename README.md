# 🌍 RoamAI Premium – Smart Travel Planning Platform

<p align="center">
  <b>Plan Smarter. Travel Better. Explore More.</b>
</p>

<p align="center">
  An intelligent travel planning platform that helps travelers discover destinations, explore hotels and restaurants, find attractions, estimate travel expenses, and generate personalized itineraries.
</p>

---

## 📌 About the Project

**RoamAI Premium** is a smart travel planning application designed to simplify the process of organizing trips.

The platform combines web scraping, recommendation algorithms, geographical calculations, and budget optimization to provide useful travel information in one place.

Whether planning a weekend getaway or a longer vacation, RoamAI helps users explore destinations and organize their journeys according to their preferences and budget.

## ✨ Key Features

### 🗺️ Destination Discovery
- Explore travel destinations.
- Discover popular tourist attractions.
- Access destination-related information.
- Explore destinations across different locations.

### 🏨 Hotel Discovery
- Find hotels based on destination.
- View available hotel information.
- Explore accommodation recommendations.
- Sort and filter hotel results.

### 🍽️ Restaurant Discovery
- Discover restaurants near travel destinations.
- Explore different food options.
- View restaurant information and available details.

### 🎯 Attractions & Activities
- Discover famous tourist attractions.
- Explore interesting places to visit.
- Organize attractions into meaningful travel plans.

### 📅 Smart Itinerary Generation
- Generate destination-specific travel itineraries.
- Organize activities day by day.
- Group nearby attractions.
- Include local food experiences and activities.
- Support different trip durations.

### 💰 Budget Optimization
- Estimate travel expenses.
- Calculate transportation costs.
- Organize expenses according to the travel budget.
- Help users make budget-conscious travel decisions.

### 🚗 Route & Distance Calculation
- Calculate geographical distances.
- Optimize travel routes.
- Estimate transportation requirements.

### 🌦️ Weather Information
- Retrieve destination weather information.
- Help travelers plan activities according to weather conditions.

### 📄 PDF Export
- Generate downloadable travel plans.
- Save itinerary information for future reference.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive web application |
| BeautifulSoup | Web scraping |
| Requests | HTTP requests and data retrieval |
| Pandas | Data processing |
| SQLite | Local database management |
| Geopy | Geographical calculations |
| Folium | Interactive maps |
| HTML / CSS | Web interface and styling |
| JSON / CSV | Data storage |
| Python Algorithms | Recommendations, routing and budget optimization |

---

## 📂 Project Structure

```text
RoamAI-Premium/
│
├── algorithms/
│   ├── budget_optimizer.py
│   ├── itinerary_generator.py
│   ├── recommendation.py
│   ├── route_optimizer.py
│   └── transport_calculator.py
│
├── database/
│   └── database.py
│
├── scrapers/
│   ├── attraction_scraper.py
│   ├── destination_scraper.py
│   ├── hotel_scraper.py
│   ├── restaurant_scraper.py
│   └── weather_scraper.py
│
├── utils/
│   ├── currency.py
│   ├── data_cleaner.py
│   ├── distance.py
│   └── pdf_generator.py
│
├── app.py
├── requirements.txt
├── restaurants.csv
├── restaurants.json
├── .gitignore
└── README.md
```

---

## ⚙️ Installation & Setup

Follow these steps to run RoamAI Premium locally.

### 1. Clone the Repository

```bash
git clone https://github.com/LavanyaMahajan2006/RoamAI-Premium.git
```

### 2. Navigate to the Project Directory

```bash
cd RoamAI-Premium
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

**Mac/Linux:**

```bash
source venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser at:

```text
http://localhost:8501
```

---

## 🧠 How RoamAI Works

RoamAI follows a modular architecture:

1. **User Input:** Users provide their destination, travel duration and preferences.
2. **Data Collection:** Scrapers retrieve relevant travel information from available public web sources.
3. **Data Processing:** Retrieved information is cleaned and organized.
4. **Recommendation Engine:** Algorithms help identify relevant travel options.
5. **Itinerary Generation:** Travel activities are organized into a structured day-by-day plan.
6. **Budget Optimization:** Estimated expenses are calculated to help users plan their trips.
7. **PDF Generation:** Users can export their travel plans.

---

## 🌐 Data Sources

The application uses web scraping and publicly accessible data sources to retrieve travel-related information.

Data availability depends on the source website, network connectivity, and its access restrictions.

Hotel prices, availability and other commercial information should be independently verified before booking.

---

## 🎯 Project Objectives

- Simplify travel planning.
- Reduce manual research.
- Help travelers discover accommodation and restaurants.
- Generate organized travel itineraries.
- Support budget-conscious travel decisions.
- Demonstrate practical applications of Python, web scraping and recommendation algorithms.

---

## 🚀 Future Enhancements

- Live hotel booking integration.
- More advanced personalized recommendations.
- Improved real-time travel information.
- Additional international destinations.
- Enhanced interactive maps.
- More detailed budget analytics.

---

## 👩‍💻 Developer

**Lavanya Mahajan**

GitHub: [@LavanyaMahajan2006](https://github.com/LavanyaMahajan2006)

Project Repository: [RoamAI Premium](https://github.com/LavanyaMahajan2006/RoamAI-Premium)

---

<p align="center">
  <b>RoamAI Premium – Your Journey, Intelligently Planned. 🌍</b>
</p>