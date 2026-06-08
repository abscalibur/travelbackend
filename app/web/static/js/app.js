const config = JSON.parse(document.getElementById("app-config").textContent);
const state = {
  token: localStorage.getItem("eventDiscovery.accessToken"),
  refreshToken: localStorage.getItem("eventDiscovery.refreshToken"),
  user: JSON.parse(localStorage.getItem("eventDiscovery.user") || "null"),
  selectedEventId: localStorage.getItem("eventDiscovery.selectedEventId"),
  events: [],
  markers: [],
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

function setStatus(message, data = null) {
  const text = data ? `${message}\n${JSON.stringify(data, null, 2)}` : message;
  $("#statusBox").textContent = text;
}

function saveSession(payload) {
  state.token = payload.access_token;
  state.refreshToken = payload.refresh_token || state.refreshToken;
  state.user = payload.user || state.user;
  localStorage.setItem("eventDiscovery.accessToken", state.token || "");
  if (state.refreshToken) {
    localStorage.setItem("eventDiscovery.refreshToken", state.refreshToken);
  }
  if (state.user) {
    localStorage.setItem("eventDiscovery.user", JSON.stringify(state.user));
  }
  renderSession();
}

function clearSession() {
  state.token = null;
  state.refreshToken = null;
  state.user = null;
  localStorage.removeItem("eventDiscovery.accessToken");
  localStorage.removeItem("eventDiscovery.refreshToken");
  localStorage.removeItem("eventDiscovery.user");
  renderSession();
}

function renderSession() {
  const label = $("#sessionLabel");
  const logout = $("#logoutButton");
  if (state.user && state.token) {
    label.textContent = `${state.user.email} (${state.user.role})`;
    logout.hidden = false;
    const profileFields = $("#profileForm").elements;
    profileFields.full_name.value = state.user.full_name || "";
    profileFields.avatar_url.value = state.user.avatar_url || "";
  } else {
    label.textContent = "Signed out";
    logout.hidden = true;
  }
}

async function api(path, options = {}, retry = true) {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (state.token) {
    headers.set("Authorization", `Bearer ${state.token}`);
  }

  const response = await fetch(`${config.apiPrefix}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && retry && state.refreshToken) {
    const refreshed = await fetch(`${config.apiPrefix}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: state.refreshToken }),
    });
    if (refreshed.ok) {
      const tokenPayload = await refreshed.json();
      saveSession({ access_token: tokenPayload.access_token });
      return api(path, options, false);
    }
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = data?.error?.message || data?.detail || response.statusText;
    throw new Error(Array.isArray(message) ? JSON.stringify(message) : message);
  }
  return data;
}

function formObject(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function optionalNumber(value) {
  return value === "" || value == null ? null : Number(value);
}

function categoryPayload(value) {
  return value ? [value] : null;
}

function formatDate(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function safeImageUrl(value) {
  if (!value) return "";
  try {
    const url = new URL(value, window.location.origin);
    if (url.pathname === "/static/web/poster-placeholder") {
      return "";
    }
    if (url.hostname === "localhost" && url.port && url.port !== window.location.port) {
      return "";
    }
    return url.href;
  } catch {
    return "";
  }
}

function posterMarkup(value) {
  const url = safeImageUrl(value);
  return url ? `<img src="${escapeHtml(url)}" alt="" onerror="fallbackPoster(this)">` : "";
}

function detailMediaMarkup(value) {
  const url = safeImageUrl(value);
  if (!url) return '<div class="detail-image" role="img" aria-label="Event poster"></div>';
  return `<img class="detail-image" src="${escapeHtml(url)}" alt="" onerror="fallbackPoster(this)">`;
}

function fallbackPoster(img) {
  if (img.classList.contains("detail-image")) {
    img.removeAttribute("src");
  }
  img.classList.add("is-hidden");
}

function renderEventCard(event, { admin = false } = {}) {
  const status = event.status ? `<span class="badge blue">${escapeHtml(event.status)}</span>` : "";
  const distance = event.distance_text ? `<span class="badge">${escapeHtml(event.distance_text)}</span>` : "";
  const city = event.city || event.venue?.city || "";
  const pendingActions = admin
    ? `<div class="detail-actions">
        <button data-admin-approve="${event.id}" type="button">Approve</button>
        <button data-admin-reject="${event.id}" type="button">Reject</button>
        <button data-admin-unpublish="${event.id}" type="button">Unpublish</button>
      </div>`
    : "";
  return `
    <article class="event-card" data-event-id="${event.id}">
      <div class="poster">
        ${posterMarkup(event.thumbnail_url || event.poster_url)}
      </div>
      <div>
        <h3>${escapeHtml(event.name || event.title)}</h3>
        <p class="muted">${escapeHtml(event.short_description || event.address_line || "")}</p>
        <p>${escapeHtml(event.venue_name || event.venue?.name || "")}${city ? `, ${escapeHtml(city)}` : ""}</p>
        <div class="event-meta">
          <span class="badge">${escapeHtml(event.category || "event")}</span>
          ${distance}
          ${status}
          <span class="badge blue">${escapeHtml(formatDate(event.start_at || event.timing?.start_at))}</span>
        </div>
        ${pendingActions}
      </div>
    </article>
  `;
}

function renderEvents(events) {
  state.events = events;
  $("#eventCount").textContent = String(events.length);
  $("#eventsList").classList.toggle("empty-state", events.length === 0);
  $("#eventsList").innerHTML = events.length
    ? events.map((event) => renderEventCard(event)).join("")
    : "No matching events";
}

function renderMarkers(markers) {
  state.markers = markers;
  $("#markerCount").textContent = String(markers.length);
  $("#markerList").classList.toggle("empty-state", markers.length === 0);
  $("#markerList").innerHTML = markers.length
    ? markers
        .map(
          (marker) => `
          <div class="marker-row">
            <div>
              <strong>${escapeHtml(marker.title)}</strong>
              <div class="muted">${escapeHtml(marker.category)} · ${marker.latitude}, ${marker.longitude}</div>
            </div>
            <span class="badge">${escapeHtml(marker.distance_text || "area")}</span>
          </div>
        `,
        )
        .join("")
    : "No markers";
}

async function loadMe() {
  if (!state.token) return;
  const user = await api("/users/me");
  state.user = user;
  localStorage.setItem("eventDiscovery.user", JSON.stringify(user));
  renderSession();
}

function nearbyPayload() {
  const form = $("#nearbyForm");
  const data = formObject(form);
  return {
    latitude: Number(data.latitude),
    longitude: Number(data.longitude),
    radius_km: Number(data.radius_km),
    category: categoryPayload(data.category),
    limit: 50,
    offset: 0,
  };
}

async function searchNearby() {
  const data = await api("/events/nearby", {
    method: "POST",
    body: JSON.stringify(nearbyPayload()),
  });
  renderEvents(data.events || []);
  setStatus("Nearby search complete", data.query);
  return data;
}

async function loadMarkers() {
  const payload = nearbyPayload();
  const data = await api("/events/map-markers", {
    method: "POST",
    body: JSON.stringify({
      latitude: payload.latitude,
      longitude: payload.longitude,
      radius_km: payload.radius_km,
      category: payload.category,
    }),
  });
  renderMarkers(data.markers || []);
  setStatus("Markers loaded", { count: data.markers?.length || 0 });
  return data;
}

async function searchArea() {
  const payload = nearbyPayload();
  const delta = Number(payload.radius_km || 10) / 110;
  const data = await api("/events/search-area", {
    method: "POST",
    body: JSON.stringify({
      north_east: {
        latitude: payload.latitude + delta,
        longitude: payload.longitude + delta,
      },
      south_west: {
        latitude: payload.latitude - delta,
        longitude: payload.longitude - delta,
      },
      category: payload.category,
    }),
  });
  renderMarkers(data.markers || []);
  setStatus("Area search complete", { count: data.markers?.length || 0 });
  return data;
}

async function selectEvent(eventId) {
  state.selectedEventId = eventId;
  localStorage.setItem("eventDiscovery.selectedEventId", eventId);
  const location = nearbyPayload();
  const detail = await api(`/events/${eventId}?latitude=${location.latitude}&longitude=${location.longitude}`);
  renderEventDetail(detail);
  await api(`/events/${eventId}/view`, {
    method: "POST",
    body: JSON.stringify({ source: "list" }),
  });
  setStatus("Event selected", { id: eventId, name: detail.name });
}

function renderEventDetail(event) {
  $("#eventDetail").classList.remove("empty-state");
  $("#eventDetail").innerHTML = `
    ${detailMediaMarkup(event.poster_url || event.thumbnail_url)}
    <h3>${escapeHtml(event.name)}</h3>
    <p>${escapeHtml(event.description)}</p>
    <div class="detail-meta">
      <span class="badge">${escapeHtml(event.category)}</span>
      <span class="badge blue">${escapeHtml(event.status)}</span>
      <span class="badge">${escapeHtml(event.distance?.text || "distance unavailable")}</span>
      <span class="badge">${escapeHtml(event.pricing?.entry_fee ?? "Free")} ${escapeHtml(event.pricing?.currency || "")}</span>
    </div>
    <p class="muted">${escapeHtml(event.venue?.name)}, ${escapeHtml(event.venue?.address_line)}, ${escapeHtml(event.venue?.city)}</p>
    <p class="muted">${escapeHtml(formatDate(event.timing?.start_at))} - ${escapeHtml(formatDate(event.timing?.end_at))}</p>
    <div class="detail-actions">
      <button data-favorite="${event.id}" type="button">Favorite</button>
      <button data-unfavorite="${event.id}" type="button">Unfavorite</button>
      <button data-directions="${event.id}" type="button">Directions</button>
    </div>
    <div class="interaction-row">
      <select id="interactionType">
        ${config.interactionTypes.map((type) => `<option value="${type}">${type}</option>`).join("")}
      </select>
      <button data-interaction="${event.id}" type="button">Track</button>
    </div>
    <div class="report-row">
      <select id="reportReason">
        ${config.reportReasons.map((reason) => `<option value="${reason}">${reason}</option>`).join("")}
      </select>
      <input id="reportMessage" type="text" placeholder="Report note">
      <button data-report="${event.id}" type="button">Report</button>
    </div>
  `;
}

async function favorite(eventId) {
  const data = await api(`/events/${eventId}/favorite`, { method: "POST" });
  setStatus("Favorite updated", data);
}

async function unfavorite(eventId) {
  const data = await api(`/events/${eventId}/favorite`, { method: "DELETE" });
  setStatus("Favorite removed", data);
}

async function directions(eventId) {
  const location = nearbyPayload();
  const params = new URLSearchParams({
    from_latitude: location.latitude,
    from_longitude: location.longitude,
  });
  const data = await api(`/events/${eventId}/directions?${params.toString()}`);
  setStatus("Directions loaded", data.destination);
  window.open(data.google_maps_url, "_blank", "noopener,noreferrer");
}

async function trackInteraction(eventId) {
  const data = await api(`/events/${eventId}/interactions`, {
    method: "POST",
    body: JSON.stringify({
      interaction_type: $("#interactionType").value,
      metadata: { source: "web_ui" },
    }),
  });
  setStatus("Interaction tracked", data);
}

async function reportEvent(eventId) {
  const data = await api(`/events/${eventId}/report`, {
    method: "POST",
    body: JSON.stringify({
      reason: $("#reportReason").value,
      message: $("#reportMessage").value || null,
    }),
  });
  setStatus("Report submitted", data);
}

async function loadFavorites() {
  const data = await api("/users/me/favorites");
  const events = data.events || [];
  $("#favoritesList").classList.toggle("empty-state", events.length === 0);
  $("#favoritesList").innerHTML = events.length
    ? events.map((event) => renderEventCard(event)).join("")
    : "No favorites";
  setStatus("Favorites loaded", { count: events.length });
}

async function loadOrganizer() {
  const data = await api("/organizer/profile/me");
  const fields = $("#organizerForm").elements;
  fields.display_name.value = data.display_name || "";
  fields.bio.value = data.bio || "";
  fields.contact_email.value = data.contact_email || "";
  fields.website_url.value = data.website_url || "";
  setStatus("Organizer profile loaded", data);
}

async function createOrganizer() {
  const data = formObject($("#organizerForm"));
  const result = await api("/organizer/profile", {
    method: "POST",
    body: JSON.stringify({
      display_name: data.display_name,
      bio: data.bio || null,
      contact_email: data.contact_email || null,
      website_url: data.website_url || null,
    }),
  });
  setStatus("Organizer profile saved", result);
  await loadMe();
}

function localDateTime(date) {
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

function fillSampleEvent() {
  const fields = $("#eventForm").elements;
  const now = new Date();
  const start = new Date(now.getTime() + 10 * 24 * 60 * 60 * 1000);
  const end = new Date(start.getTime() + 5 * 60 * 60 * 1000);
  fields.name.value = `Rooftop Session ${Math.floor(Math.random() * 1000)}`;
  fields.category.value = "party";
  fields.short_description.value = "Rooftop music and local guest list.";
  fields.description.value = "A functional test event submitted from the web console for the local discovery flow.";
  fields.start_at.value = localDateTime(start);
  fields.end_at.value = localDateTime(end);
  fields.timezone.value = "Asia/Kolkata";
  fields.venue_name.value = "Skyline Rooftop";
  fields.address_line.value = "100 Feet Road, Indiranagar";
  fields.city.value = "Bangalore";
  fields.state.value = "Karnataka";
  fields.country.value = "India";
  fields.postal_code.value = "560038";
  fields.latitude.value = "12.9368";
  fields.longitude.value = "77.6268";
  fields.poster_url.value = `${window.location.origin}/static/web/img/poster-placeholder.svg`;
  fields.entry_fee.value = "799";
  fields.currency.value = "INR";
  fields.min_age.value = "21";
  fields.capacity.value = "150";
  fields.tags.value = "DJ, rooftop, nightlife";
}

async function generatePosterUrl() {
  const fields = $("#eventForm").elements;
  const name = fields.name.value || "poster";
  const data = await api("/media/upload-url", {
    method: "POST",
    body: JSON.stringify({ file_name: `${name}.jpg`, content_type: "image/jpeg", purpose: "event_poster" }),
  });
  fields.poster_url.value = data.file_url;
  setStatus("Poster URL generated", data);
}

function eventPayload() {
  const data = formObject($("#eventForm"));
  return {
    name: data.name,
    description: data.description,
    short_description: data.short_description || null,
    category: data.category,
    start_at: new Date(data.start_at).toISOString(),
    end_at: new Date(data.end_at).toISOString(),
    timezone: data.timezone,
    poster_url: data.poster_url,
    thumbnail_url: data.poster_url,
    venue_name: data.venue_name,
    address_line: data.address_line,
    city: data.city,
    state: data.state || null,
    country: data.country,
    postal_code: data.postal_code || null,
    latitude: Number(data.latitude),
    longitude: Number(data.longitude),
    entry_fee: optionalNumber(data.entry_fee),
    currency: data.currency || null,
    min_age: optionalNumber(data.min_age),
    capacity: optionalNumber(data.capacity),
    tags: data.tags ? data.tags.split(",").map((tag) => tag.trim()).filter(Boolean) : null,
  };
}

async function submitEvent() {
  const data = await api("/events", {
    method: "POST",
    body: JSON.stringify(eventPayload()),
  });
  state.selectedEventId = data.id;
  localStorage.setItem("eventDiscovery.selectedEventId", data.id);
  setStatus("Event submitted", data);
}

async function patchSelectedEvent() {
  if (!state.selectedEventId) throw new Error("No selected event");
  const payload = eventPayload();
  payload.name = `${payload.name} Updated`;
  const data = await api(`/events/${state.selectedEventId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
  setStatus("Event patched", data);
}

async function cancelSelectedEvent() {
  if (!state.selectedEventId) throw new Error("No selected event");
  const data = await api(`/events/${state.selectedEventId}/cancel`, { method: "POST" });
  setStatus("Event cancelled", data);
}

async function deleteSelectedEvent() {
  if (!state.selectedEventId) throw new Error("No selected event");
  const data = await api(`/events/${state.selectedEventId}`, { method: "DELETE" });
  setStatus("Event deleted", data);
}

async function loadStats() {
  const stats = await api("/admin/stats");
  $("#statsGrid").classList.remove("empty-state");
  $("#statsGrid").innerHTML = Object.entries(stats)
    .map(([key, value]) => `<div class="stat-tile"><strong>${value}</strong><span>${escapeHtml(key)}</span></div>`)
    .join("");
  setStatus("Stats loaded", stats);
}

async function loadAdminEvents() {
  const status = $("#adminStatusFilter").value;
  const data = await api(`/admin/events${status ? `?status=${encodeURIComponent(status)}` : ""}`);
  const events = data.events || [];
  $("#adminEventsList").classList.toggle("empty-state", events.length === 0);
  $("#adminEventsList").innerHTML = events.length
    ? events.map((event) => renderEventCard(event, { admin: true })).join("")
    : "No events";
  setStatus("Admin events loaded", { count: events.length });
}

async function adminAction(eventId, action) {
  const options = { method: "POST" };
  if (action === "reject") {
    options.body = JSON.stringify({ reason: "Rejected from web admin flow" });
  }
  const data = await api(`/admin/events/${eventId}/${action}`, options);
  setStatus(`Event ${action}`, data);
  await loadAdminEvents();
}

async function updateProfile(event) {
  const data = formObject(event.currentTarget);
  const result = await api("/users/me", {
    method: "PATCH",
    body: JSON.stringify({
      full_name: data.full_name || null,
      avatar_url: data.avatar_url || null,
    }),
  });
  setStatus("Profile updated", result);
  await loadMe();
}

function bindForms() {
  $("#loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = formObject(event.currentTarget);
    await runTask("Signed in", async () => {
      const payload = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify(data),
      });
      saveSession(payload);
      return payload.user;
    });
  });

  $("#registerForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = formObject(event.currentTarget);
    await runTask("Account created", async () => {
      const payload = await api("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: data.full_name || null,
          email: data.email,
          password: data.password,
        }),
      });
      saveSession(payload);
      return payload.user;
    });
  });

  $("#nearbyForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await runTask("Nearby search complete", searchNearby);
  });

  $("#profileForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await runTask("Profile updated", () => updateProfile(event));
  });

  $("#organizerForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await runTask("Organizer profile saved", createOrganizer);
  });

  $("#eventForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await runTask("Event submitted", submitEvent);
  });
}

function bindClicks() {
  $("#logoutButton").addEventListener("click", async () => {
    await runTask("Signed out", async () => {
      if (state.token) {
        await api("/auth/logout", { method: "POST" });
      }
      clearSession();
      return { status: "signed_out" };
    });
  });

  $("#mapMarkersButton").addEventListener("click", () => runTask("Markers loaded", loadMarkers));
  $("#searchAreaButton").addEventListener("click", () => runTask("Area searched", searchArea));
  $("#loadFavoritesButton").addEventListener("click", () => runTask("Favorites loaded", loadFavorites));
  $("#loadOrganizerButton").addEventListener("click", () => runTask("Organizer profile loaded", loadOrganizer));
  $("#fillEventButton").addEventListener("click", fillSampleEvent);
  $("#posterUrlButton").addEventListener("click", () => runTask("Poster URL generated", generatePosterUrl));
  $("#patchEventButton").addEventListener("click", () => runTask("Event patched", patchSelectedEvent));
  $("#cancelEventButton").addEventListener("click", () => runTask("Event cancelled", cancelSelectedEvent));
  $("#deleteEventButton").addEventListener("click", () => runTask("Event deleted", deleteSelectedEvent));
  $("#loadStatsButton").addEventListener("click", () => runTask("Stats loaded", loadStats));
  $("#loadAdminEventsButton").addEventListener("click", () => runTask("Admin events loaded", loadAdminEvents));

  document.addEventListener("click", async (event) => {
    const tab = event.target.closest("[data-view-target]");
    if (tab) {
      showView(tab.dataset.viewTarget);
      return;
    }

    const eventCard = event.target.closest("[data-event-id]");
    if (eventCard && !event.target.closest("button")) {
      await runTask("Event selected", () => selectEvent(eventCard.dataset.eventId));
      return;
    }

    const favoriteButton = event.target.closest("[data-favorite]");
    if (favoriteButton) {
      await runTask("Favorite updated", () => favorite(favoriteButton.dataset.favorite));
      return;
    }

    const unfavoriteButton = event.target.closest("[data-unfavorite]");
    if (unfavoriteButton) {
      await runTask("Favorite removed", () => unfavorite(unfavoriteButton.dataset.unfavorite));
      return;
    }

    const directionsButton = event.target.closest("[data-directions]");
    if (directionsButton) {
      await runTask("Directions loaded", () => directions(directionsButton.dataset.directions));
      return;
    }

    const interactionButton = event.target.closest("[data-interaction]");
    if (interactionButton) {
      await runTask("Interaction tracked", () => trackInteraction(interactionButton.dataset.interaction));
      return;
    }

    const reportButton = event.target.closest("[data-report]");
    if (reportButton) {
      await runTask("Report submitted", () => reportEvent(reportButton.dataset.report));
      return;
    }

    const approveButton = event.target.closest("[data-admin-approve]");
    if (approveButton) {
      await runTask("Event approved", () => adminAction(approveButton.dataset.adminApprove, "approve"));
      return;
    }

    const rejectButton = event.target.closest("[data-admin-reject]");
    if (rejectButton) {
      await runTask("Event rejected", () => adminAction(rejectButton.dataset.adminReject, "reject"));
      return;
    }

    const unpublishButton = event.target.closest("[data-admin-unpublish]");
    if (unpublishButton) {
      await runTask("Event unpublished", () => adminAction(unpublishButton.dataset.adminUnpublish, "unpublish"));
    }
  });
}

function showView(viewName) {
  $$(".tab-button").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.viewTarget === viewName);
  });
  $$(".view").forEach((view) => {
    view.classList.toggle("is-active", view.id === `${viewName}View`);
  });
}

async function runTask(successMessage, task) {
  try {
    const data = await task();
    setStatus(successMessage, data);
    return data;
  } catch (error) {
    setStatus("Error", { message: error.message });
    throw error;
  }
}

function renderSeedAccounts() {
  $("#seedAccounts").innerHTML = config.seedAccounts
    .map(
      (account) => `
        <button type="button" data-seed-email="${account.email}" data-seed-password="${account.password}">
          ${account.label}
        </button>
      `,
    )
    .join("");

  $("#seedAccounts").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-seed-email]");
    if (!button) return;
    const fields = $("#loginForm").elements;
    fields.email.value = button.dataset.seedEmail;
    fields.password.value = button.dataset.seedPassword;
    await runTask("Signed in", async () => {
      const payload = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: button.dataset.seedEmail,
          password: button.dataset.seedPassword,
        }),
      });
      saveSession(payload);
      return payload.user;
    });
  });
}

async function boot() {
  renderSeedAccounts();
  renderSession();
  bindForms();
  bindClicks();
  fillSampleEvent();
  if (state.token) {
    await runTask("Session restored", loadMe);
  }
}

boot().catch((error) => setStatus("Boot error", { message: error.message }));
