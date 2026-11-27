import os
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("TMDB_API_KEY")

if not API_KEY:
    print("Error: TMDB_API_KEY not found in .env file")
else:
    url = "https://api.themoviedb.org/3/movie/popular"
    params = {"api_key": API_KEY}

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()

        data = response.json()
        print("TMDB API Connected Successfully!")
        print("Popular Movies:")

        for movie in data.get("results", [])[:5]:
            print(movie["title"])

    except requests.exceptions.RequestException as error:
        print("TMDB API Error:", error)