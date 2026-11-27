import streamlit as st
import pandas as pd
import requests
import os
from pathlib import Path
from dotenv import load_dotenv

from recommendation import recommend_movies

# Load TMDB API Key
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
API_KEY = os.getenv("TMDB_API_KEY")

# Page Configuration
st.set_page_config(
    page_title="Movie Recommendation System",
    page_icon="🎬",
    layout="wide"
)

# App Title
st.title("🎬 Movie Recommendation System")
st.write("Discover movies you may love!")

# Fetch Popular Movies
@st.cache_data
def get_movies():
    url = "https://api.themoviedb.org/3/movie/popular"

    params = {
        "api_key": API_KEY,
        "language": "en-US",
        "page": 1
    }

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()
    return pd.DataFrame(data.get("results", []))


# Main Application
if not API_KEY:
    st.error("TMDB API Key not found. Please check your .env file.")

else:
    try:
        movies = get_movies()

        if movies.empty:
            st.warning("No movies found.")

        else:
            st.subheader("Choose Your Favourite Movie")

            selected_movie = st.selectbox(
                "Select a Movie",
                movies["title"].tolist()
            )

            if st.button("Recommend Movies 🎬"):

                recommendations = recommend_movies(
                    movies,
                    selected_movie,
                    number=5
                )

                st.subheader("Recommended Movies")

                if recommendations.empty:
                    st.info("No recommendations found.")

                else:
                    for _, movie in recommendations.iterrows():

                        col1, col2 = st.columns([1, 3])

                        with col1:
                            poster_path = movie.get("poster_path")

                            if pd.notna(poster_path) and poster_path:
                                poster_url = (
                                    "https://image.tmdb.org/t/p/w500"
                                    + poster_path
                                )
                                st.image(poster_url, width=180)

                            else:
                                st.write("Poster not available")

                        with col2:
                            st.subheader(movie["title"])

                            st.write(
                                movie.get(
                                    "overview",
                                    "No description available"
                                )
                            )

                            st.write(
                                "⭐ Rating:",
                                movie.get("vote_average", "N/A")
                            )

                        st.divider()

    except requests.exceptions.RequestException as error:
        st.error(f"TMDB API Error: {error}")

    except Exception as error:
        st.error(f"Something went wrong: {error}")