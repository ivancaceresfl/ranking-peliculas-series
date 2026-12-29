(() => {
  const dataUrl = "data/semana.json";
  const filter = document.getElementById("platform-filter");
  const sourceLabel = document.getElementById("source-label");
  const updatedDate = document.getElementById("updated-date");
  const loadingState = document.getElementById("loading-state");
  const errorState = document.getElementById("error-state");
  const emptyState = document.getElementById("empty-state");
  const movieGrid = document.getElementById("movie-grid");
  const logo = document.getElementById("tmdb-logo");
  const logoFallback = document.getElementById("tmdb-logo-fallback");
  let platforms = [];

  function formatDate(value) {
    if (!value) {
      return "—";
    }
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return "Fecha no disponible";
    }

    const date = new Date(`${value}T00:00:00`);
    const [year, month, day] = value.split("-").map(Number);
    if (Number.isNaN(date.getTime())
      || date.getFullYear() !== year
      || date.getMonth() + 1 !== month
      || date.getDate() !== day) {
      return "Fecha no disponible";
    }
    return new Intl.DateTimeFormat("es-BO", {
      day: "numeric",
      month: "long",
      year: "numeric",
    }).format(date);
  }

  function showState(state) {
    loadingState.hidden = state !== "loading";
    errorState.hidden = state !== "error";
    emptyState.hidden = state !== "empty";
    movieGrid.hidden = state !== "movies";
  }

  function sourceDescription(platform) {
    if (platform.fuente === "netflix") {
      return `Más vistas en Netflix · Semana del ${formatDate(platform.fecha_semana)}`;
    }
    if (platform.fuente === "tmdb") {
      return "Populares según TMDB";
    }
    return "Fuente no especificada";
  }

  function renderSelectedPlatform() {
    const selectedPlatform = platforms[Number(filter.value)];
    movieGrid.replaceChildren();

    if (!selectedPlatform || !Array.isArray(selectedPlatform.peliculas)
      || selectedPlatform.peliculas.length === 0) {
      sourceLabel.textContent = selectedPlatform
        ? sourceDescription(selectedPlatform)
        : "";
      showState("empty");
      return;
    }

    sourceLabel.textContent = sourceDescription(selectedPlatform);
    const fragment = document.createDocumentFragment();
    selectedPlatform.peliculas.forEach((movie) => {
      fragment.append(PeliculasUI.createMovieCard(movie));
    });
    movieGrid.append(fragment);
    showState("movies");
  }

  function populatePlatforms(data) {
    if (!data || !Array.isArray(data.plataformas)) {
      throw new Error("Formato de datos inválido");
    }

    platforms = data.plataformas.filter((platform) =>
      platform
      && typeof platform.nombre === "string"
      && Array.isArray(platform.peliculas)
    );
    updatedDate.textContent = formatDate(data.actualizado);
    if (typeof data.actualizado === "string"
      && /^\d{4}-\d{2}-\d{2}$/.test(data.actualizado)) {
      updatedDate.dateTime = data.actualizado;
    } else {
      updatedDate.removeAttribute("datetime");
    }
    filter.replaceChildren();

    platforms.forEach((platform, index) => {
      const option = document.createElement("option");
      option.value = String(index);
      option.textContent = platform.nombre;
      filter.append(option);
    });

    filter.disabled = platforms.length === 0;
    if (platforms.length === 0) {
      sourceLabel.textContent = "";
      showState("empty");
      return;
    }

    const netflixIndex = platforms.findIndex((platform) =>
      platform.fuente === "netflix"
      || platform.nombre.toLocaleLowerCase("es") === "netflix"
    );
    filter.value = String(netflixIndex >= 0 ? netflixIndex : 0);
    renderSelectedPlatform();
  }

  filter.addEventListener("change", renderSelectedPlatform);
  logo.addEventListener("load", () => {
    logo.hidden = false;
    logoFallback.hidden = true;
  });
  fetch("img/tmdb-logo.svg", { method: "HEAD" })
    .then((response) => {
      if (response.ok) {
        logo.src = "img/tmdb-logo.svg";
      }
    })
    .catch((error) => {
      console.warn("No se pudo comprobar la imagen oficial de TMDB.", error);
    });

  async function loadWeeklyData() {
    showState("loading");
    try {
      const response = await fetch(dataUrl, { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      populatePlatforms(await response.json());
    } catch {
      filter.disabled = true;
      sourceLabel.textContent = "";
      showState("error");
    }
  }

  loadWeeklyData();
})();