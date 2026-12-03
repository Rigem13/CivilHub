const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = { products: [], categories: [], services: [], category: "all", user: null, token: localStorage.getItem("civilhub_token"), authMode: "login" };
const fallbackImage = "https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=800&q=80";

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
  const response = await fetch(`/api${path}`, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
  return data;
}

function toast(message) {
  const node = $("#toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => node.classList.remove("show"), 3600);
}

function showFormMessage(form, message, error = false) {
  const target = $(".form-message", form);
  if (!target) return;
  target.textContent = message;
  target.classList.toggle("error", error);
}

function renderCategories() {
  const select = $("#categoryFilter");
  select.innerHTML = '<option value="all">All categories</option>' + state.categories.map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("");
  $("#categoryChips").innerHTML = ["all", ...state.categories].map(c => `<button class="chip ${state.category === c ? "active" : ""}" data-category="${escapeHtml(c)}">${c === "all" ? "All materials" : escapeHtml(c)}</button>`).join("");
}

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

function renderProducts(products = state.products) {
  const grid = $("#productGrid");
  if (!products.length) {
    grid.innerHTML = '<div class="empty-state">No listings match that search. Try another category or request a quotation.</div>';
    return;
  }
  grid.innerHTML = products.map(p => `<article class="product-card" data-product="${p.id}" tabindex="0" aria-label="View ${escapeHtml(p.name)}"><div class="product-image-wrap"><img src="${escapeHtml(p.image || fallbackImage)}" alt="${escapeHtml(p.name)}" loading="lazy" onerror="this.src='${fallbackImage}'"><span class="product-category">${escapeHtml(p.category)}</span></div><div class="product-info"><h3>${escapeHtml(p.name)}</h3><p>${escapeHtml(p.description)}</p><div class="product-meta"><small>${escapeHtml(p.price)}</small><button data-inquire="${p.id}">Inquire →</button></div></div></article>`).join("");
}

function renderServices() {
  $("#serviceGrid").innerHTML = state.services.map((service, i) => `<article class="service-card"><span class="service-icon">${escapeHtml(service.icon)}</span><h3>${escapeHtml(service.name)}</h3><p>${escapeHtml(service.description)}</p><button data-service="${i}">Request service →</button></article>`).join("");
}

function openProduct(product) {
  if (!product) return;
  $("#productDetail").innerHTML = `<button class="modal-close" id="closeProduct" aria-label="Close">×</button><img src="${escapeHtml(product.image || fallbackImage)}" alt="${escapeHtml(product.name)}"><div class="product-detail-copy"><div class="eyebrow eyebrow-dark">${escapeHtml(product.category)}</div><h2>${escapeHtml(product.name)}</h2><p>${escapeHtml(product.description)}</p><div class="detail-meta"><span>Specifications</span><strong>${escapeHtml(product.specifications)}</strong></div><div class="detail-meta"><span>Supplier</span><strong>${escapeHtml(product.supplier)}</strong></div><div class="detail-meta"><span>Pricing</span><strong>${escapeHtml(product.price)}</strong></div><button class="button button-orange" data-inquire="${product.id}">Submit an Inquiry <span>→</span></button></div>`;
  $("#productModal").classList.add("open");
  $("#productModal").setAttribute("aria-hidden", "false");
}

function closeProduct() {
  $("#productModal").classList.remove("open");
  $("#productModal").setAttribute("aria-hidden", "true");
}

function inquire(product) {
  closeProduct();
  $("#request-quote").scrollIntoView({ behavior: "smooth" });
  const form = $("#quoteForm");
  form.elements.request_type.value = "Materials";
  form.elements.item.value = product.name;
  form.elements.preferred_supplier.value = product.supplier;
  form.elements.details.focus({ preventScroll: true });
}

function openAuth(mode = "login") {
  if (state.user) {
    if (state.user.role === "admin") {
      $("#admin").classList.add("visible");
      $("#admin").scrollIntoView({ behavior: "smooth" });
      loadAdmin().catch(err => toast(err.message));
      return;
    }
    if (state.user.role === "supplier") {
      $("#supplierDashboard").classList.add("visible");
      $("#supplierDashboard").scrollIntoView({ behavior: "smooth" });
      loadSupplier().catch(err => toast(err.message));
      return;
    }
    openProfile();
    return;
  }
  setAuthMode(mode);
  $("#account").classList.add("open");
  $("#account").setAttribute("aria-hidden", "false");
  setTimeout(() => $("#authForm input")?.focus(), 0);
}

function setAuthMode(mode) {
  state.authMode = mode;
  const register = mode === "register";
  $("#authForm").hidden = false;
  $("#profileForm").hidden = true;
  $(".auth-tabs").hidden = false;
  $(".demo-hint").hidden = false;
  $("#resetPanel").hidden = true;
  $("#forgotPassword").hidden = register;
  $$(".auth-tab").forEach(tab => tab.classList.toggle("active", tab.dataset.auth === mode));
  $("#authNameWrap").hidden = !register;
  $("#authNameWrap input").required = register;
  $("#authRoleWrap").hidden = !register;
  $("#authRoleWrap select").required = register;
  $("#authHeading").textContent = register ? "Start building with us." : "Good to have you here.";
  $("#authIntro").textContent = register ? "Create your CivilHub account in just a moment." : "Sign in or create an account to get your projects moving.";
  $("#authSubmit").innerHTML = register ? 'Create Account <span>→</span>' : 'Sign In <span>→</span>';
}

function openProfile() {
  $("#authHeading").textContent = "Your CivilHub profile.";
  $("#authIntro").textContent = "Update your account contact details.";
  $(".auth-tabs").hidden = true;
  $("#authForm").hidden = true;
  $("#resetPanel").hidden = true;
  $(".demo-hint").hidden = true;
  $("#profileForm").hidden = false;
  $("#profileForm").elements.name.value = state.user.name;
  $("#profileForm").elements.email.value = state.user.email;
  $("#account").classList.add("open");
  $("#account").setAttribute("aria-hidden", "false");
}

function renderTable(rows, columns, actions = null) {
  if (!rows.length) return '<p class="empty-state">Nothing to show just yet.</p>';
  return `<table><thead><tr>${columns.map(c => `<th>${escapeHtml(c.label)}</th>`).join("")}${actions ? "<th>Action</th>" : ""}</tr></thead><tbody>${rows.map(row => `<tr>${columns.map(c => `<td>${escapeHtml(c.format ? c.format(row[c.key], row) : (row[c.key] ?? "—"))}</td>`).join("")}${actions ? `<td>${actions(row)}</td>` : ""}</tr>`).join("")}</tbody></table>`;
}

async function loadAdmin() {
  const [stats, suppliers, quotations, services, products, users] = await Promise.all([
    api("/admin/dashboard"), api("/admin/suppliers"), api("/admin/quotations"),
    api("/admin/service-requests"), api("/products"), api("/admin/users")
  ]);
  state.products = products;
  $("#statsGrid").innerHTML = [["Registered users", stats.users], ["Suppliers", stats.suppliers], ["Products", stats.products], ["Quotations", stats.quotations], ["Service requests", stats.service_requests]].map(([label, value]) => `<div class="stat-card"><small>${label}</small><strong>${value}</strong></div>`).join("");
  $("#adminSuppliers").innerHTML = renderTable(suppliers, [{ key: "business_name", label: "Business" }, { key: "contact_person", label: "Contact" }, { key: "categories", label: "Categories" }, { key: "approved", label: "Status", format: value => value ? "Approved" : "Pending" }], s => `<button class="button ${s.approved ? "button-outline" : "button-orange"} button-small" data-approval="${s.id}" data-approved="${!s.approved}">${s.approved ? "Reject" : "Approve"}</button>`);
  $("#adminQuotations").innerHTML = renderTable(quotations, [{ key: "item", label: "Request" }, { key: "contact_person", label: "Contact" }, { key: "location", label: "Location" }, { key: "status", label: "Status" }]);
  $("#adminRequests").innerHTML = renderTable(services, [{ key: "service", label: "Service" }, { key: "contact_person", label: "Contact" }, { key: "location", label: "Location" }, { key: "status", label: "Status" }]);
  $("#adminProducts").innerHTML = renderTable(products, [{ key: "name", label: "Product" }, { key: "category", label: "Category" }, { key: "supplier", label: "Supplier" }], p => `<button class="button button-outline button-small" data-edit-product="${p.id}">Edit</button><button class="button button-outline button-small" data-delete-product="${p.id}">Delete</button>`);
  $("#adminUsers").innerHTML = renderTable(users, [{ key: "name", label: "Name" }, { key: "email", label: "Email" }, { key: "role", label: "Account type" }]);
}

async function loadSupplier() {
  const products = await api("/supplier/products");
  $("#supplierProducts").innerHTML = renderTable(products, [{ key: "name", label: "Product" }, { key: "category", label: "Category" }, { key: "price", label: "Price" }], p => `<button class="button button-outline button-small" data-edit-supplier-product="${p.id}">Edit</button><button class="button button-outline button-small" data-delete-supplier-product="${p.id}">Delete</button>`);
  state.products = products;
}

async function refreshProducts() {
  const params = new URLSearchParams();
  const search = $("#searchInput").value.trim();
  if (search) params.set("search", search);
  if (state.category !== "all") params.set("category", state.category);
  state.products = await api(`/products?${params}`);
  renderProducts();
}

function initEvents() {
  $("#menuToggle").addEventListener("click", () => {
    const expanded = $("#navLinks").classList.toggle("open");
    $("#menuToggle").setAttribute("aria-expanded", String(expanded));
  });
  $$(".nav-links a").forEach(link => link.addEventListener("click", () => $("#navLinks").classList.remove("open")));
  $("#accountButton").addEventListener("click", () => openAuth());
  $("#closeAccount").addEventListener("click", () => $("#account").classList.remove("open"));
  $("#account").addEventListener("click", event => { if (event.target === $("#account")) $("#account").classList.remove("open"); });
  $$(".auth-tab").forEach(tab => tab.addEventListener("click", () => setAuthMode(tab.dataset.auth)));
  $("#forgotPassword").addEventListener("click", () => {
    $("#resetPanel").hidden = false;
    $("#forgotForm").elements.email.value = $("#authForm").elements.email.value;
    $("#forgotForm").elements.email.focus();
  });
  $("#forgotForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const result = await api("/auth/forgot-password", { method: "POST", body: JSON.stringify({ email: form.elements.email.value }) });
      $("#resetForm").hidden = false;
      $("#resetForm").elements.email.value = form.elements.email.value;
      if (result.development_token) $("#resetForm").elements.token.value = result.development_token;
      showFormMessage(form, result.message);
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#profileForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      state.user = await api("/auth/me", { method: "PATCH", body: JSON.stringify(Object.fromEntries(new FormData(form).entries())) });
      $("#accountButton").textContent = state.user.name.split(" ")[0] + " · " + (state.user.role === "supplier" ? "Listings" : "Account");
      showFormMessage(form, "Your profile has been updated.");
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#profileSignOut").addEventListener("click", () => signOut().catch(err => toast(err.message)));
  $("#resetForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const result = await api("/auth/reset-password", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(form).entries())) });
      $("#resetPanel").hidden = true;
      setAuthMode("login");
      $("#authForm").elements.email.value = form.elements.email.value;
      $("#authForm").elements.password.value = "";
      toast(result.message);
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#categoryFilter").addEventListener("change", event => { state.category = event.target.value; renderCategories(); refreshProducts().catch(err => toast(err.message)); });
  $("#categoryChips").addEventListener("click", event => {
    const chip = event.target.closest("[data-category]");
    if (!chip) return;
    state.category = chip.dataset.category;
    $("#categoryFilter").value = state.category;
    renderCategories();
    refreshProducts().catch(err => toast(err.message));
  });
  let searchTimer;
  $("#searchInput").addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => refreshProducts().catch(err => toast(err.message)), 220);
  });
  $("#productGrid").addEventListener("click", event => {
    const inquiryButton = event.target.closest("[data-inquire]");
    if (inquiryButton) {
      event.stopPropagation();
      const product = state.products.find(p => p.id === Number(inquiryButton.dataset.inquire));
      if (product) inquire(product);
      return;
    }
    const card = event.target.closest("[data-product]");
    if (card) openProduct(state.products.find(p => p.id === Number(card.dataset.product)));
  });
  $("#productGrid").addEventListener("keydown", event => {
    if (event.key === "Enter" && event.target.matches("[data-product]")) openProduct(state.products.find(p => p.id === Number(event.target.dataset.product)));
  });
  $("#productDetail").addEventListener("click", event => {
    if (event.target.id === "closeProduct") closeProduct();
    const button = event.target.closest("[data-inquire]");
    if (button) {
      const product = state.products.find(p => p.id === Number(button.dataset.inquire));
      if (product) inquire(product);
    }
  });
  $("#modalBackdrop").addEventListener("click", closeProduct);
  document.addEventListener("keydown", event => { if (event.key === "Escape") { closeProduct(); $("#account").classList.remove("open"); } });
  $("#serviceGrid").addEventListener("click", event => {
    const button = event.target.closest("[data-service]");
    if (!button) return;
    const service = state.services[Number(button.dataset.service)];
    $("#serviceForm").elements.service.value = service.name;
    $("#serviceDialog").showModal();
  });
  $("#supplierForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const response = await api("/suppliers", { method: "POST", body: new FormData(form) });
      showFormMessage(form, response.message);
      form.reset();
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#quoteForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const payload = Object.fromEntries(new FormData(form).entries());
    try {
      const response = await api("/quotations", { method: "POST", body: JSON.stringify(payload) });
      showFormMessage(form, `${response.message} Reference #${response.id}.`);
      form.reset();
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#serviceForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const response = await api("/service-requests", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(form).entries())) });
      $("#serviceDialog").close();
      form.reset();
      toast(`${response.message} Reference #${response.id}.`);
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#authForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form).entries());
    try {
      const result = await api(state.authMode === "login" ? "/auth/login" : "/auth/register", { method: "POST", body: JSON.stringify(values) });
      state.token = result.token;
      state.user = result.user;
      localStorage.setItem("civilhub_token", state.token);
      $("#account").classList.remove("open");
      $("#accountButton").textContent = result.user.name.split(" ")[0] + " · " + ({ admin: "Dashboard", supplier: "Listings" }[result.user.role] || "Account");
      toast(`Welcome, ${result.user.name}.`);
      if (result.user.role === "admin") openAuth();
    } catch (error) { showFormMessage(form, error.message, true); }
  });
  $("#adminRefresh").addEventListener("click", () => loadAdmin().then(() => toast("Dashboard updated.")).catch(err => toast(err.message)));
  $("#signOutButton").addEventListener("click", () => signOut().catch(err => toast(err.message)));
  $("#supplierAddProduct").addEventListener("click", () => openProductEditor());
  $("#supplierProfile").addEventListener("click", openProfile);
  $("#supplierProducts").addEventListener("click", async event => {
    const edit = event.target.closest("[data-edit-supplier-product]");
    const remove = event.target.closest("[data-delete-supplier-product]");
    try {
      if (edit) openProductEditor(state.products.find(p => p.id === Number(edit.dataset.editSupplierProduct)));
      if (remove && confirm("Delete this product listing?")) {
        await api(`/supplier/products/${remove.dataset.deleteSupplierProduct}`, { method: "DELETE" });
        await loadSupplier();
        toast("Product listing removed.");
      }
    } catch (error) { toast(error.message); }
  });
  $("#supplierSignOut").addEventListener("click", () => signOut().catch(err => toast(err.message)));
  $("#adminSuppliers").addEventListener("click", async event => {
    const button = event.target.closest("[data-approval]");
    if (!button) return;
    try {
      await api(`/admin/suppliers/${button.dataset.approval}?approved=${button.dataset.approved}`, { method: "PATCH" });
      await loadAdmin();
      toast(button.dataset.approved === "true" ? "Supplier approved." : "Supplier application rejected.");
    } catch (error) { toast(error.message); }
  });
  $("#addProductButton").addEventListener("click", () => openProductEditor());
  $("#adminProducts").addEventListener("click", async event => {
    const edit = event.target.closest("[data-edit-product]");
    const remove = event.target.closest("[data-delete-product]");
    try {
      if (edit) openProductEditor(state.products.find(p => p.id === Number(edit.dataset.editProduct)));
      if (remove && confirm("Delete this product listing?")) {
        await api(`/admin/products/${remove.dataset.deleteProduct}`, { method: "DELETE" });
        await loadAdmin();
        toast("Product listing removed.");
      }
    } catch (error) { toast(error.message); }
  });
  $("#productEditorForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    const id = data.id;
    delete data.id;
    try {
      const ownerPath = state.user?.role === "supplier" ? "/supplier/products" : "/admin/products";
      await api(id ? `${ownerPath}/${id}` : ownerPath, { method: id ? "PATCH" : "POST", body: JSON.stringify(data) });
      $("#productEditor").close();
      if (state.user?.role === "supplier") {
        await loadSupplier();
        toast("Product listing saved.");
        return;
      }
      const bootstrap = await api("/bootstrap");
      state.products = bootstrap.products;
      state.categories = bootstrap.categories;
      renderCategories();
      renderProducts();
      await loadAdmin();
      toast("Product saved.");
    } catch (error) { toast(error.message); }
  });
}

async function signOut() {
  if (state.token) await api("/auth/logout", { method: "POST" });
  state.token = null;
  state.user = null;
  localStorage.removeItem("civilhub_token");
  $("#admin").classList.remove("visible");
  $("#supplierDashboard").classList.remove("visible");
  $("#account").classList.remove("open");
  $("#accountButton").textContent = "Sign In / Register";
  toast("You have signed out.");
}

function openProductEditor(product = null) {
  const form = $("#productEditorForm");
  form.reset();
  form.elements.id.value = product?.id || "";
  $("#productEditorTitle").textContent = product ? "Edit product" : "Add a product";
  for (const key of ["name", "category", "description", "image", "specifications", "price", "supplier"]) form.elements[key].value = product?.[key] || "";
  if (!product) {
    form.elements.specifications.value = "Available on request";
    form.elements.price.value = "Request a quotation";
    form.elements.supplier.value = "CivilHub Verified Suppliers";
  }
  $("#productEditor").showModal();
}

async function init() {
  initEvents();
  try {
    const data = await api("/bootstrap");
    state.products = data.products;
    state.categories = data.categories;
    state.services = data.services;
    renderCategories();
    renderProducts();
    renderServices();
  } catch (error) { $("#productGrid").innerHTML = `<div class="empty-state">${escapeHtml(error.message)}</div>`; }
  if (state.token) {
    try {
      state.user = await api("/auth/me");
      $("#accountButton").textContent = state.user.name.split(" ")[0] + " · " + ({ admin: "Dashboard", supplier: "Listings" }[state.user.role] || "Account");
      if (state.user.role === "admin") {
        $("#admin").classList.add("visible");
        loadAdmin().catch(err => toast(err.message));
      } else if (state.user.role === "supplier") {
        $("#supplierDashboard").classList.add("visible");
        loadSupplier().catch(err => toast(err.message));
      }
    } catch {
      localStorage.removeItem("civilhub_token");
      state.token = null;
    }
  }
}

document.addEventListener("DOMContentLoaded", init);
