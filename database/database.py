import sqlite3
from pathlib import Path
from datetime import datetime
import json

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "roamai.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            origin TEXT,
            destination TEXT,
            start_date TEXT,
            duration INTEGER,
            travellers INTEGER,
            budget REAL,
            currency TEXT,
            itinerary TEXT,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hotels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            location TEXT,
            price REAL,
            rating REAL,
            description TEXT,
            image_url TEXT,
            source_url TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            location TEXT,
            cuisine TEXT,
            rating REAL,
            price_range TEXT,
            source_url TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attractions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            location TEXT,
            category TEXT,
            description TEXT,
            latitude REAL,
            longitude REAL,
            source_url TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS destinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            country TEXT,
            description TEXT,
            latitude REAL,
            longitude REAL,
            best_season TEXT,
            source_url TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favourites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            place_name TEXT,
            category TEXT,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scraped_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            location TEXT,
            title TEXT,
            description TEXT,
            price REAL,
            source_url TEXT,
            scraped_at TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_trip(origin, destination, start_date, duration,
              travellers, budget, currency, itinerary, user_id=None):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO trips (
            user_id, origin, destination, start_date,
            duration, travellers, budget, currency,
            itinerary, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id, origin, destination, str(start_date),
        duration, travellers, budget, currency,
        json.dumps(itinerary, default=str),
        datetime.now().isoformat()
    ))

    connection.commit()
    connection.close()


def get_saved_trips():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM trips ORDER BY id DESC")
    trips = cursor.fetchall()

    connection.close()
    return trips


def delete_trip(trip_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
    connection.commit()
    connection.close()


def save_favourite(place_name, category="Destination", user_id=None):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO favourites (
            user_id, place_name, category, created_at
        )
        VALUES (?, ?, ?, ?)
    """, (
        user_id, place_name, category,
        datetime.now().isoformat()
    ))

    connection.commit()
    connection.close()


def get_favourites():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM favourites ORDER BY id DESC")
    favourites = cursor.fetchall()

    connection.close()
    return favourites


def delete_favourite(favourite_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM favourites WHERE id = ?", (favourite_id,))
    connection.commit()
    connection.close()


def save_scraped_data(category, location, title,
                      description="", price=None, source_url=""):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO scraped_data (
            category, location, title, description,
            price, source_url, scraped_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        category, location, title, description,
        price, source_url,
        datetime.now().isoformat()
    ))

    connection.commit()
    connection.close()


def get_scraped_data(category=None, location=None):
    connection = get_connection()
    cursor = connection.cursor()

    query = "SELECT * FROM scraped_data WHERE 1=1"
    parameters = []

    if category:
        query += " AND category = ?"
        parameters.append(category)

    if location:
        query += " AND location LIKE ?"
        parameters.append(f"%{location}%")

    cursor.execute(query, parameters)
    data = cursor.fetchall()

    connection.close()
    return data


initialize_database()