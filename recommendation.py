import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def recommend_movies(movies, selected_movie, number=5):
    if movies.empty:
        return pd.DataFrame()

    movies = movies.copy()
    movies["overview"] = movies["overview"].fillna("")
    movies["title"] = movies["title"].fillna("")

    movies["combined_features"] = (
        movies["title"] + " " + movies["overview"]
    )

    tfidf = TfidfVectorizer(stop_words="english")
    tfidf_matrix = tfidf.fit_transform(movies["combined_features"])

    similarity = cosine_similarity(tfidf_matrix)

    if selected_movie not in movies["title"].values:
        return pd.DataFrame()

    movie_index = movies[movies["title"] == selected_movie].index[0]
    scores = list(enumerate(similarity[movie_index]))

    scores = sorted(scores, key=lambda x: x[1], reverse=True)
    scores = [item for item in scores if item[0] != movie_index]

    recommended_indices = [item[0] for item in scores[:number]]

    return movies.iloc[recommended_indices]