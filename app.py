import streamlit as st
import pandas as pd
import ast
import requests
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Movie Recommendation System",
    page_icon="🎬",
    layout="wide"
)


# ---------------- TMDB API KEY ----------------

try:
    API_KEY = st.secrets.get("TMDB_API_KEY", "")
except Exception:
    API_KEY = os.getenv("TMDB_API_KEY", "")

IMAGE_URL = "https://image.tmdb.org/t/p/w500"


# ---------------- APP TITLE ----------------

st.title("🎬 Movie Recommendation System")
st.write("Find your favourite movies and discover similar movies!")


# ---------------- LOAD CSV FILES ----------------

@st.cache_data
def load_data():

    movies = pd.read_csv("tmdb_5000_movies.csv")
    credits = pd.read_csv("tmdb_5000_credits.csv")

    # Merge movies and credits
    df = movies.merge(
        credits,
        left_on="id",
        right_on="movie_id",
        how="inner",
        suffixes=("_movies", "_credits")
    )

    # Select correct title column
    if "title_movies" in df.columns:
        df["movie_title"] = df["title_movies"]
    elif "title" in df.columns:
        df["movie_title"] = df["title"]
    else:
        raise ValueError("Movie title column not found in CSV")

    # Convert JSON-like data safely
    def convert(value):
        try:
            if pd.isna(value):
                return []
            return ast.literal_eval(value)
        except (ValueError, SyntaxError, TypeError):
            return []

    # Extract genres
    def get_genres(value):
        data = convert(value)
        return " ".join(
            item.get("name", "") for item in data
        )

    # Extract keywords
    def get_keywords(value):
        data = convert(value)
        return " ".join(
            item.get("name", "") for item in data
        )

    # Extract top 3 cast members
    def get_cast(value):
        data = convert(value)
        return " ".join(
            item.get("name", "") for item in data[:3]
        )

    # Extract director
    def get_director(value):
        data = convert(value)

        for item in data:
            if item.get("job") == "Director":
                return item.get("name", "")

        return ""

    df["genres_text"] = df["genres"].apply(get_genres)
    df["keywords_text"] = df["keywords"].apply(get_keywords)
    df["cast_text"] = df["cast"].apply(get_cast)
    df["director_text"] = df["crew"].apply(get_director)

    df["overview"] = df["overview"].fillna("")

    # Create recommendation tags
    df["tags"] = (
        df["overview"].astype(str) + " " +
        df["genres_text"] + " " +
        df["keywords_text"] + " " +
        df["cast_text"] + " " +
        df["director_text"]
    )

    df["tags"] = df["tags"].str.lower()

    # Remove empty titles and duplicate movies
    df = df.dropna(subset=["movie_title"])
    df = df.drop_duplicates(subset=["id"])

    df = df.reset_index(drop=True)

    return df


# ---------------- LOAD MOVIE DATA ----------------

try:
    movies_df = load_data()

except FileNotFoundError:
    st.error(
        "CSV files not found! Keep both CSV files "
        "in the same folder as app.py."
    )
    st.stop()

except Exception as e:
    st.error(f"Error loading movie data: {e}")
    st.stop()


# ---------------- TF-IDF MODEL ----------------

@st.cache_resource
def create_similarity(data):

    tfidf = TfidfVectorizer(
        max_features=5000,
        stop_words="english"
    )

    vectors = tfidf.fit_transform(data["tags"])

    similarity = cosine_similarity(vectors)

    return similarity


similarity = create_similarity(movies_df)


# ---------------- FETCH MOVIE POSTER ----------------

@st.cache_data(show_spinner=False, ttl=86400)
def fetch_poster(movie_id, api_key):

    if not api_key:
        return None

    url = f"https://api.themoviedb.org/3/movie/{movie_id}"

    params = {
        "api_key": api_key
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        if response.status_code != 200:
            return None

        data = response.json()

        poster_path = data.get("poster_path")

        if poster_path:
            return IMAGE_URL + poster_path

        return None

    except requests.RequestException:
        return None


# ---------------- GET POSTER ----------------

def get_poster(movie):

    # First check whether poster_path exists in CSV
    if "poster_path" in movie.index:

        path = movie["poster_path"]

        if pd.notna(path) and str(path).strip():
            path = str(path).strip()

            if path.startswith("http"):
                return path

            return IMAGE_URL + path

    # If CSV has no poster path, use TMDB API
    return fetch_poster(int(movie["id"]), API_KEY)


# ---------------- RECOMMENDATION FUNCTION ----------------

def recommend(movie_name):

    movie_index = movies_df[
        movies_df["movie_title"] == movie_name
    ].index[0]

    distances = list(enumerate(similarity[movie_index]))

    movies_list = sorted(
        distances,
        reverse=True,
        key=lambda x: x[1]
    )

    recommended_movies = []

    for item in movies_list[1:6]:

        movie_index = item[0]

        movie = movies_df.iloc[movie_index]

        recommended_movies.append(movie)

    return recommended_movies


# ---------------- SEARCH MOVIE ----------------

st.subheader("🔍 Search Your Movie")

movie_names = sorted(
    movies_df["movie_title"].astype(str).unique().tolist()
)

selected_movie = st.selectbox(
    "Select a Movie",
    movie_names
)


# ---------------- SHOW SELECTED MOVIE ----------------

if st.button("Show Movie Details", type="primary"):

    selected_rows = movies_df[
        movies_df["movie_title"] == selected_movie
    ]

    if not selected_rows.empty:

        movie = selected_rows.iloc[0]

        st.subheader("🎥 Selected Movie")

        col1, col2 = st.columns([1, 3])

        with col1:

            poster = get_poster(movie)

            if poster:
                st.image(poster, use_container_width=True)
            else:
                st.info("Poster Not Available")

        with col2:

            st.header(movie["movie_title"])

            rating = movie.get("vote_average", "N/A")

            release_date = movie.get("release_date", "N/A")

            overview = movie.get(
                "overview",
                "No overview available"
            )

            st.write("⭐ Rating:", rating)
            st.write("📅 Release Date:", release_date)
            st.write("🎭 Genres:", movie["genres_text"])
            st.write("👨‍🎤 Cast:", movie["cast_text"])
            st.write("🎬 Director:", movie["director_text"])
            st.write("📝 Overview:", overview)

    # ---------------- RECOMMENDED MOVIES ----------------

    st.divider()

    st.subheader("🍿 Recommended Movies")

    recommendations = recommend(selected_movie)

    cols = st.columns(5)

    for i, movie in enumerate(recommendations):

        with cols[i]:

            st.markdown(f"**{movie['movie_title']}**")

            poster = get_poster(movie)

            if poster:
                st.image(poster, use_container_width=True)
            else:
                st.info("Poster Not Available")

            st.caption(
                f"⭐ Rating: {movie.get('vote_average', 'N/A')}"
            )

            st.caption(
                f"📅 {movie.get('release_date', 'N/A')}"
            )