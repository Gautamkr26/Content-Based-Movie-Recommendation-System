# =========================
#  IMPORTS
# =========================
import os
import pickle
import requests
import pandas as pd
import streamlit as st
import gdown
from streamlit_lottie import st_lottie
from difflib import get_close_matches

# =========================
#  CONFIGURATION
# =========================
st.set_page_config(
    page_title="Hindi Movie Recommender",
    layout="wide",
    page_icon="🍿"
)

OMDB_API_KEY = "50f6f12f"  # Your OMDB API key
MOVIE_PKL = "movie_hindi.pkl"
SIMILARITY_PKL = "similarity_hindi.pkl"

# Google Drive File IDs
MOVIE_FILE_ID = "1nSXDYH12iQVk1TlWJTZ52_lzccloplXt"
SIMILARITY_FILE_ID = "1MDSi9cPKpu89PTBAlxJVc_Ps5kWskeVk"

# =========================
#  DOWNLOAD DATA IF NOT PRESENT
# =========================
def download_from_drive(file_id, output):
    if not os.path.exists(output):
        url = f"https://drive.google.com/uc?id={file_id}"
        st.write(f"⬇ Downloading {output} from Google Drive...")
        gdown.download(url, output, quiet=False)

download_from_drive(MOVIE_FILE_ID, MOVIE_PKL)
download_from_drive(SIMILARITY_FILE_ID, SIMILARITY_PKL)

# =========================
#  CUSTOM CSS FOR ALIGNMENT
# =========================
st.markdown("""
<style>
.movie-card {
    background-color: #1e1e1e;
    border-radius: 12px;
    padding: 10px;
    text-align: center;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 4px 8px rgba(0,0,0,0.3);
}
.movie-poster {
    border-radius: 10px;
    height: 320px;
    object-fit: cover;
}
.movie-title {
    font-weight: bold;
    margin-top: 8px;
}
.movie-caption {
    font-size: 0.9rem;
    color: #aaa;
    margin-bottom: 6px;
}
.similarity {
    background-color: #2e7d32;
    color: white;
    padding: 2px 6px;
    border-radius: 6px;
    font-size: 0.85rem;
    display: inline-block;
    margin-bottom: 6px;
}
</style>
""", unsafe_allow_html=True)

# =========================
#  LOAD ANIMATION
# =========================
def load_lottieurl(url: str):
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None

animation = load_lottieurl(
    "https://lottie.host/26e5a54a-bd7d-4df9-a1f1-e7c7f895eb48/h2WDQmr1CZ.json"
)

# =========================
#  LOAD DATA (CACHED)
# =========================
@st.cache_data(show_spinner=False)
def load_data():
    with open(MOVIE_PKL, "rb") as f:
        movies_dict = pickle.load(f)
    movies = pd.DataFrame(movies_dict)

    with open(SIMILARITY_PKL, "rb") as f:
        similarity = pickle.load(f)

    for col in movies.columns:
        if movies[col].dtype == "object":
            movies[col] = movies[col].astype(str)

    movies["__search_field"] = (
        movies["movie_name"].str.lower() + " " +
        movies["tags"].fillna("").str.lower()
    )
    return movies, similarity

movies, similarity = load_data()

# =========================
#  FETCH MOVIE DETAILS
# =========================
@st.cache_data(show_spinner=False)
def get_movie_details(imdb_id: str):
    placeholder = {
        "Poster": "https://via.placeholder.com/300x450.png?text=No+Image",
        "Title": imdb_id,
        "Year": "N/A",
        "Genre": "N/A",
        "imdbRating": "N/A"
    }
    if not imdb_id:
        return placeholder

    try:
        url = f"http://www.omdbapi.com/?i={imdb_id}&apikey={OMDB_API_KEY}"
        r = requests.get(url, timeout=5)
        data = r.json()
        if data.get("Response") == "True":
            return {
                "Poster": data.get("Poster", placeholder["Poster"]),
                "Title": data.get("Title", imdb_id),
                "Year": data.get("Year", "N/A"),
                "Genre": data.get("Genre", "N/A"),
                "imdbRating": data.get("imdbRating", "N/A")
            }
    except:
        pass
    return placeholder

# =========================
#  RECOMMENDATION LOGIC
# =========================
def recommend(movie_name: str, top_n: int = 5):
    matched = movies[movies["movie_name"].str.lower() == movie_name.lower()]
    if matched.empty:
        close = get_close_matches(movie_name, movies["movie_name"].tolist(), n=1, cutoff=0.6)
        if close:
            matched = movies[movies["movie_name"] == close[0]]
        else:
            return []

    movie_index = matched.index[0]
    distances = similarity[movie_index]
    scored = sorted(list(enumerate(distances)), key=lambda x: x[1], reverse=True)[1:top_n+1]

    recommendations = []
    for idx, score in scored:
        row = movies.iloc[idx]
        imdb_id = row.get("movie_id", "")
        details = get_movie_details(imdb_id)
        recommendations.append({
            "name": row["movie_name"],
            "poster": details["Poster"],
            "year": details["Year"],
            "genre": details["Genre"],
            "rating": details["imdbRating"],
            "tags": row.get("tags", "No description available."),
            "score": round(float(score), 3)
        })
    return recommendations

# =========================
#  SEARCH HELPER
# =========================
def search_movies(query: str, max_results: int = 10):
    q = query.strip().lower()
    if not q:
        return movies["movie_name"].tolist()[:max_results]

    mask = movies["__search_field"].str.contains(q, na=False)
    results = movies[mask]["movie_name"].tolist()

    if len(results) < max_results:
        fuzzy = get_close_matches(query, movies["movie_name"].tolist(), n=max_results, cutoff=0.5)
        for f in fuzzy:
            if f not in results:
                results.append(f)
    return results[:max_results]

# =========================
#  UI HEADER
# =========================
left_col, right_col = st.columns([3, 1])
with left_col:
    st.title("🎬 Content-Based Movie Recommendation System")
    st.markdown("Discover movies similar to your favourites — Search by **name** or **keyword**.")
with right_col:
    if animation:
        st_lottie(animation, height=180)

st.markdown("---")

# =========================
#  UI SEARCH + SELECT
# =========================
search_input = st.text_input("🔍 Search by name or keyword (Hindi/English)", placeholder="e.g., शोले, action, romance...")
if search_input:
    candidates = search_movies(search_input)
    selected_movie = st.selectbox("Search results", options=candidates)
else:
    selected_movie = st.selectbox("Choose from movie list", options=movies["movie_name"].tolist())

# =========================
#  UI RECOMMENDATIONS
# =========================
if st.button("Recommend") and selected_movie:
    with st.spinner("Fetching recommendations..."):
        recs = recommend(selected_movie)

    if not recs:
        st.error("No recommendations found.")
    else:
        st.success(f"🎯 Recommendations similar to: {selected_movie}")

        cols = st.columns(len(recs))
        for i, rec in enumerate(recs):
            with cols[i]:
                st.markdown(f"""
                <div class="movie-card">
                    <img src="{rec['poster']}" class="movie-poster"/>
                    <div class="movie-title">{rec['name']}</div>
                    <div class="movie-caption">{rec['year']} • {rec['genre']} • ⭐ {rec['rating']}</div>
                    <div class="similarity">Similarity: {rec['score']}</div>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("More Details"):
                    st.write(rec["tags"])
