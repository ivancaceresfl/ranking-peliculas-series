(() => {
  const fallbackPoster = "img/no-poster.svg";

  function safePosterUrl(value) {
    if (typeof value !== "string" || value.trim() === "") {
      return fallbackPoster;
    }

    try {
      const url = new URL(value, document.baseURI);
      return url.protocol === "https:" && url.hostname === "image.tmdb.org"
        ? url.href
        : fallbackPoster;
    } catch {
      return fallbackPoster;
    }
  }

  function createMovieCard(movie) {
    const card = document.createElement("article");
    card.className = "movie-card";

    const posterFrame = document.createElement("div");
    posterFrame.className = "poster-frame";

    const position = document.createElement("span");
    position.className = "movie-position";
    position.textContent = String(movie.posicion);
    position.setAttribute("aria-label", `Puesto ${movie.posicion}`);

    const poster = document.createElement("img");
    poster.className = "movie-poster";
    poster.src = safePosterUrl(movie.poster);
    poster.alt = movie.titulo
      ? `Póster de ${movie.titulo}`
      : "Póster no disponible";
    poster.loading = "lazy";
    poster.addEventListener("error", () => {
      if (!poster.src.endsWith("/img/no-poster.svg")) {
        poster.src = fallbackPoster;
      }
    }, { once: true });

    posterFrame.append(position, poster);

    const details = document.createElement("div");
    details.className = "movie-details";

    const heading = document.createElement("h3");
    heading.className = "movie-title";
    const titleText = document.createElement("span");
    titleText.className = "movie-title-text";
    titleText.textContent = movie.titulo || "Título no disponible";
    heading.append(titleText);

    const metadata = document.createElement("p");
    metadata.className = "movie-meta";
    const yearMatch = typeof movie.fecha_estreno === "string"
      ? movie.fecha_estreno.match(/^\d{4}/)
      : null;
    const releaseYear = document.createElement("span");
    releaseYear.className = "movie-year";
    releaseYear.textContent = yearMatch ? yearMatch[0] : "Año —";

    const separator = document.createElement("span");
    separator.className = "movie-meta-separator";
    separator.textContent = "·";
    separator.setAttribute("aria-hidden", "true");

    const score = document.createElement("span");
    score.className = "movie-score";
    const rating = Number(movie.puntuacion);
    score.textContent = Number.isFinite(rating)
      ? `★ ${rating.toFixed(1)}`
      : "Sin puntuación";
    score.setAttribute("aria-label", Number.isFinite(rating)
      ? `Puntuación ${rating.toFixed(1)} de 10`
      : "Sin puntuación disponible");
    metadata.append(releaseYear, separator, score);

    const synopsis = document.createElement("p");
    synopsis.className = "movie-synopsis";
    synopsis.textContent = typeof movie.sinopsis === "string" && movie.sinopsis.trim()
      ? movie.sinopsis.trim()
      : "Sin sinopsis";

    details.append(heading, metadata, synopsis);
    card.append(posterFrame, details);
    return card;
  }

  window.PeliculasUI = { createMovieCard };
})();