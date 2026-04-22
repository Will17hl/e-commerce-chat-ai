const state = {
  products: [],
  selectedProduct: null,
  sessionId: localStorage.getItem("chatSessionId") || crypto.randomUUID(),
  activeView: "home-view",
  toastTimer: null,
};

const elements = {
  brandFilter: document.getElementById("brand-filter"),
  categoryFilter: document.getElementById("category-filter"),
  searchFilter: document.getElementById("search-filter"),
  productIdInput: document.getElementById("product-id-input"),
  findProduct: document.getElementById("find-product"),
  reloadProducts: document.getElementById("reload-products"),
  resetFilters: document.getElementById("reset-filters"),
  productsGrid: document.getElementById("products-grid"),
  productsEmpty: document.getElementById("products-empty"),
  resultsCount: document.getElementById("results-count"),
  productDetail: document.getElementById("product-detail"),
  productVisual: document.getElementById("product-visual"),
  productVisualName: document.getElementById("product-visual-name"),
  productVisualSubtitle: document.getElementById("product-visual-subtitle"),
  productTemplate: document.getElementById("product-card-template"),
  messageTemplate: document.getElementById("message-template"),
  chatMessages: document.getElementById("chat-messages"),
  chatForm: document.getElementById("chat-form"),
  chatInput: document.getElementById("chat-input"),
  sessionIdInput: document.getElementById("session-id"),
  clearHistory: document.getElementById("clear-history"),
  sessionBadge: document.getElementById("session-badge"),
  sessionShortBadge: document.getElementById("session-short-badge"),
  homeSessionBadge: document.getElementById("home-session-badge"),
  productSessionBadge: document.getElementById("product-session-badge"),
  healthBadge: document.getElementById("health-badge"),
  homeHealthBadge: document.getElementById("home-health-badge"),
  summaryHealthBadge: document.getElementById("summary-health-badge"),
  productHealthBadge: document.getElementById("product-health-badge"),
  productCount: document.getElementById("product-count"),
  homeProductCount: document.getElementById("home-product-count"),
  chatNotice: document.getElementById("chat-notice"),
  featuredProductName: document.getElementById("featured-product-name"),
  featuredProductCopy: document.getElementById("featured-product-copy"),
  views: document.querySelectorAll(".view"),
  navLinks: document.querySelectorAll(".topnav__link"),
  viewButtons: document.querySelectorAll("[data-view-target]"),
  quickCategoryButtons: document.querySelectorAll("[data-quick-category]"),
  promptButtons: document.querySelectorAll("[data-prompt]"),
  toast: document.getElementById("toast"),
};

async function apiFetch(path, options = {}) {
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    throw new Error(errorPayload.detail || `Error ${response.status}`);
  }

  return response.json();
}

function formatCurrency(value) {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(value);
}

function shortenSessionId(value) {
  if (!value) {
    return "...";
  }

  if (value.length <= 12) {
    return value;
  }

  return `${value.slice(0, 8)}...${value.slice(-4)}`;
}

function showToast(message, variant = "success") {
  clearTimeout(state.toastTimer);
  elements.toast.textContent = message;
  elements.toast.classList.remove("hidden", "toast--success", "toast--error");
  elements.toast.classList.add(variant === "error" ? "toast--error" : "toast--success");

  state.toastTimer = setTimeout(() => {
    elements.toast.classList.add("hidden");
    elements.toast.classList.remove("toast--success", "toast--error");
  }, 3200);
}

function setActiveView(viewId) {
  state.activeView = viewId;

  elements.views.forEach((view) => {
    view.classList.toggle("is-active", view.id === viewId);
  });

  elements.navLinks.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.viewTarget === viewId);
  });

  window.scrollTo({ top: 0, behavior: "smooth" });
}

function persistSessionId(value) {
  state.sessionId = value.trim() || crypto.randomUUID();
  localStorage.setItem("chatSessionId", state.sessionId);

  elements.sessionIdInput.value = state.sessionId;
  elements.sessionBadge.textContent = state.sessionId;
  elements.homeSessionBadge.textContent = state.sessionId;
  elements.productSessionBadge.textContent = state.sessionId;
  elements.sessionShortBadge.textContent = shortenSessionId(state.sessionId);
}

function showNotice(message, variant = "error") {
  elements.chatNotice.textContent = message;
  elements.chatNotice.classList.remove("hidden", "notice--error", "notice--success");
  elements.chatNotice.classList.add(
    variant === "success" ? "notice--success" : "notice--error"
  );
}

function clearNotice() {
  elements.chatNotice.textContent = "";
  elements.chatNotice.classList.add("hidden");
  elements.chatNotice.classList.remove("notice--error", "notice--success");
}

function updateProductCounters(count) {
  const label = String(count);
  elements.productCount.textContent = label;
  elements.homeProductCount.textContent = label;
}

function updateFeaturedProduct(product) {
  if (!product) {
    elements.featuredProductName.textContent = "Aun no has seleccionado uno";
    elements.featuredProductCopy.textContent =
      "Elige un modelo desde el catalogo para destacarlo aqui.";
    return;
  }

  elements.featuredProductName.textContent = product.name;
  elements.featuredProductCopy.textContent = `${product.brand} · ${product.category} · Talla ${product.size} · ${formatCurrency(product.price)}`;
}

function fillFilterOptions() {
  const brands = [...new Set(state.products.map((product) => product.brand))].sort();
  const categories = [...new Set(state.products.map((product) => product.category))].sort();

  elements.brandFilter.innerHTML = '<option value="">Todas</option>';
  elements.categoryFilter.innerHTML = '<option value="">Todas</option>';

  brands.forEach((brand) => {
    const option = document.createElement("option");
    option.value = brand;
    option.textContent = brand;
    elements.brandFilter.appendChild(option);
  });

  categories.forEach((category) => {
    const option = document.createElement("option");
    option.value = category;
    option.textContent = category;
    elements.categoryFilter.appendChild(option);
  });
}

function getFilteredProducts() {
  const term = elements.searchFilter.value.trim().toLowerCase();

  return state.products.filter((product) => {
    const brandOk =
      !elements.brandFilter.value || product.brand === elements.brandFilter.value;
    const categoryOk =
      !elements.categoryFilter.value ||
      product.category === elements.categoryFilter.value;
    const termOk =
      !term ||
      [
        product.name,
        product.brand,
        product.category,
        product.color,
        product.description,
        String(product.id),
      ]
        .join(" ")
        .toLowerCase()
        .includes(term);

    return brandOk && categoryOk && termOk;
  });
}

function renderProducts() {
  const filteredProducts = getFilteredProducts();
  elements.productsGrid.innerHTML = "";
  elements.productsEmpty.classList.toggle("hidden", filteredProducts.length > 0);
  elements.resultsCount.textContent = `${filteredProducts.length} producto${
    filteredProducts.length === 1 ? "" : "s"
  }`;

  filteredProducts.forEach((product) => {
    const fragment = elements.productTemplate.content.cloneNode(true);
    fragment.querySelector(".tag").textContent = product.category;
    fragment.querySelector(".stock").textContent =
      product.stock > 0 ? `${product.stock} en stock` : "Sin stock";
    fragment.querySelector("h3").textContent = product.name;
    fragment.querySelector(
      ".product-card__meta"
    ).textContent = `${product.brand} · Talla ${product.size} · ${product.color}`;
    fragment.querySelector(".product-card__description").textContent =
      product.description;
    fragment.querySelector(".price").textContent = formatCurrency(product.price);
    fragment.querySelector("button").addEventListener("click", () => {
      showProductDetail(product);
      setActiveView("product-view");
      showToast(`Abriendo ${product.name}`);
    });
    elements.productsGrid.appendChild(fragment);
  });
}

function renderProductVisual(product) {
  if (!product) {
    elements.productVisual.dataset.theme = "";
    elements.productVisual.querySelector(".product-visual__badge").textContent =
      "Sin seleccionar";
    elements.productVisualName.textContent = "Tu proxima referencia aparecera aqui";
    elements.productVisualSubtitle.textContent =
      "El catalogo alimenta esta vista con una presentacion mas elegante.";
    return;
  }

  elements.productVisual.dataset.theme = product.category;
  elements.productVisual.querySelector(".product-visual__badge").textContent =
    `${product.category} · ${product.stock > 0 ? `${product.stock} disponibles` : "Sin stock"}`;
  elements.productVisualName.textContent = product.name;
  elements.productVisualSubtitle.textContent = `${product.brand} en color ${product.color}, talla ${product.size}, por ${formatCurrency(product.price)}.`;
}

function showProductDetail(product) {
  state.selectedProduct = product;
  updateFeaturedProduct(product);
  renderProductVisual(product);

  elements.productDetail.classList.remove("detail-card--empty");
  elements.productDetail.innerHTML = `
    <div class="detail-card__hero">
      <p class="eyebrow">Ficha del producto</p>
      <h3>${product.name}</h3>
      <p>${product.description}</p>
    </div>
    <div class="detail-card__meta-grid">
      <article class="detail-card__meta-item">
        <span>Marca</span>
        <strong>${product.brand}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Categoria</span>
        <strong>${product.category}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Talla</span>
        <strong>${product.size}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Color</span>
        <strong>${product.color}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Precio</span>
        <strong>${formatCurrency(product.price)}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Disponibilidad</span>
        <strong>${product.stock > 0 ? `${product.stock} unidades` : "Sin stock"}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>ID interno</span>
        <strong>${product.id}</strong>
      </article>
      <article class="detail-card__meta-item">
        <span>Perfil de uso</span>
        <strong>${product.category} de alto interes</strong>
      </article>
    </div>
  `;
}

function appendSystemMessage(message) {
  const fragment = elements.messageTemplate.content.cloneNode(true);
  fragment.querySelector(".chat-message__role").textContent = "Sistema";
  fragment.querySelector(".chat-message__text").textContent = message;
  elements.chatMessages.appendChild(fragment);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function renderChatMessages(messages) {
  elements.chatMessages.innerHTML = "";

  if (!messages.length) {
    elements.chatMessages.innerHTML = `
      <div class="chat-message">
        <span class="chat-message__role">Sistema</span>
        <p class="chat-message__text">Todavia no hay mensajes en esta sesion. Empieza pidiendo una recomendacion por uso, talla, marca, color o presupuesto.</p>
      </div>
    `;
    return;
  }

  messages.forEach((message) => {
    const fragment = elements.messageTemplate.content.cloneNode(true);
    fragment.querySelector(".chat-message__role").textContent =
      message.role === "user" ? "Usuario" : "Asistente";
    fragment.querySelector(".chat-message__text").textContent = message.message;
    elements.chatMessages.appendChild(fragment);
  });

  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

async function loadChatHistory() {
  const history = await apiFetch(
    `/chat/history/${encodeURIComponent(state.sessionId)}?limit=10`
  );
  renderChatMessages(history);
}

async function loadProducts() {
  const products = await apiFetch("/products");
  state.products = products;
  updateProductCounters(products.length);
  fillFilterOptions();
  renderProducts();

  if (products.length && !state.selectedProduct) {
    showProductDetail(products[0]);
  } else {
    updateFeaturedProduct(state.selectedProduct);
    renderProductVisual(state.selectedProduct);
  }
}

async function fetchProductById() {
  const productId = elements.productIdInput.value.trim();
  if (!productId) {
    return;
  }

  try {
    const product = await apiFetch(`/products/${productId}`);
    showProductDetail(product);
    clearNotice();
    setActiveView("product-view");
    showToast(`Producto ${product.id} encontrado`);
  } catch (error) {
    showNotice(error.message);
    showToast(error.message, "error");
  }
}

function fillChatInput(message) {
  elements.chatInput.value = message;
  setActiveView("assistant-view");
  elements.chatInput.focus();
}

async function sendChatMessage(event) {
  event.preventDefault();
  const message = elements.chatInput.value.trim();
  if (!message) {
    return;
  }

  persistSessionId(elements.sessionIdInput.value);
  elements.chatInput.value = "";

  try {
    clearNotice();
    await apiFetch("/chat", {
      method: "POST",
      body: JSON.stringify({
        session_id: state.sessionId,
        message,
      }),
    });
    await loadChatHistory();
  } catch (error) {
    const fallbackMessage =
      "No pude responder en este momento. Intenta de nuevo en unos segundos.";
    const messageToShow = error.message || fallbackMessage;
    showNotice(messageToShow);
    appendSystemMessage(messageToShow);
    showToast(messageToShow, "error");
  }
}

async function clearHistory() {
  if (!confirm("¿Seguro que quieres borrar el historial de esta sesion?")) {
    return;
  }

  try {
    await apiFetch(`/chat/history/${encodeURIComponent(state.sessionId)}`, {
      method: "DELETE",
    });
    await loadChatHistory();
    showNotice("Historial eliminado correctamente.", "success");
    showToast("Historial eliminado");
  } catch (error) {
    showNotice(error.message);
    showToast(error.message, "error");
  }
}

async function loadHealth() {
  try {
    const health = await apiFetch("/health");
    const label = `${health.status} · ${new Date(health.timestamp).toLocaleTimeString(
      "es-CO"
    )}`;
    elements.healthBadge.textContent = label;
    elements.homeHealthBadge.textContent = label;
    elements.summaryHealthBadge.textContent = label;
    elements.productHealthBadge.textContent = label;
  } catch (error) {
    elements.healthBadge.textContent = "Error";
    elements.homeHealthBadge.textContent = "Error";
    elements.summaryHealthBadge.textContent = "Error";
    elements.productHealthBadge.textContent = "Error";
  }
}

function resetFilters() {
  elements.brandFilter.value = "";
  elements.categoryFilter.value = "";
  elements.searchFilter.value = "";
  elements.productIdInput.value = "";
  renderProducts();
  showToast("Filtros reiniciados");
}

function registerEvents() {
  elements.brandFilter.addEventListener("change", renderProducts);
  elements.categoryFilter.addEventListener("change", renderProducts);
  elements.searchFilter.addEventListener("input", renderProducts);
  elements.findProduct.addEventListener("click", fetchProductById);
  elements.reloadProducts.addEventListener("click", async () => {
    await loadProducts();
    showToast("Catalogo actualizado");
  });
  elements.resetFilters.addEventListener("click", resetFilters);
  elements.chatForm.addEventListener("submit", sendChatMessage);
  elements.clearHistory.addEventListener("click", clearHistory);
  elements.sessionIdInput.addEventListener("change", async () => {
    persistSessionId(elements.sessionIdInput.value);
    await loadChatHistory();
    showToast("Sesion actualizada");
  });

  elements.viewButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setActiveView(button.dataset.viewTarget);
    });
  });

  elements.quickCategoryButtons.forEach((button) => {
    button.addEventListener("click", () => {
      elements.categoryFilter.value = button.dataset.quickCategory;
      setActiveView("catalog-view");
      renderProducts();
    });
  });

  elements.promptButtons.forEach((button) => {
    button.addEventListener("click", () => {
      fillChatInput(button.dataset.prompt);
    });
  });
}

async function init() {
  persistSessionId(state.sessionId);
  registerEvents();
  await Promise.all([loadHealth(), loadProducts(), loadChatHistory()]);
}

init().catch((error) => {
  console.error(error);
  showNotice(`No se pudo iniciar la interfaz: ${error.message}`);
  showToast(`No se pudo iniciar la interfaz: ${error.message}`, "error");
  setActiveView("assistant-view");
});
