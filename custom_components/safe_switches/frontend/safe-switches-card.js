/**
 * Safe Switches Lovelace card.
 *
 * Plain ES module without build step so it can be served directly by the
 * Safe Switches integration.
 */

const CARD_TAG = "safe-switches-card";
const CARD_TYPE = "safe-switches-card";
const MANAGED_ATTR = "safe_switches_managed";
const SOURCE_ATTR = "source_entity_id";
const LOCKED_ATTR = "locked";
const EXPIRES_ATTR = "unlock_expires_at";
const DEFAULT_UNLOCK_DURATION = 300;
const DURATION_OPTIONS = [60, 300, 900, 3600];
const NO_AREA_KEY = "__no_area__";

const TRANSLATIONS = {
  en: {
    manage: "Manage switches",
    search: "Search by name, ID or area",
    manual: "Manual",
    label: "Label",
    both: "Both directions",
    visibility: "Original switch",
    inherit: "Use global setting",
    hide: "Hide",
    show: "Show",
    save: "Save",
    cancel: "Cancel",
    rules: "Protection rule",
    hint:
      "Select manually or assign the configured label. Clear both to remove protection. Saving locks all switches.",
    noLabel:
      "Choose an entity label in the integration options to enable label assignment.",
    seconds: "Seconds (0 uses card default)",
    stale: "Settings changed. Close and reopen the editor.",
    remove: "Remove protection for these switches?",
    none: "No matching switches",

    title: "Safe Switches",
    noArea: "No room",
    emptyTitle: "No protected switches",
    emptyHint:
      "Select switches under Settings → Devices & services → Safe Switches → Configure.",
    once: "Single use",
    all: "Lock visible switches",
    confirm: "Switch this device?",
    compact: "Compact",
    areas: "Areas",
    entities: "Switches",
    duration: "Release (seconds)",
    titleLabel: "Title",
    ask: "Confirm switching",
    direction: "Direction",
    protectOn: "Turn on",
    protectOff: "Turn off",
    turn_on: "On protected",
    turn_off: "Off protected",
    locked: "Locked",
    unlocked: "Released",
    unavailable: "Unavailable",
    on: "On",
    off: "Off",
    release: "Release",
    releasePermanent: "Release permanently",
    lock: "Lock",
    moreDurations: "Other durations",
    durationMenuTitle: "Release for how long?",
    permanent: "Permanently",
    untilLocked: "until locked or restart",
    relocking: "Locking…",
    remaining: "left",
    secondsShort: "s",
    minutesShort: "min",
    hourShort: "h",
    toggleOn: "Switch on",
    toggleOff: "Switch off",
    lockedHint: "Release this switch first",
    defaultBadge: "default",
    dismiss: "Dismiss",
    errorPrefix: "Action failed",
  },
  de: {
    manage: "Schalter verwalten",
    search: "Name, ID oder Raum suchen",
    manual: "Manuell",
    label: "Label",
    both: "Beide Richtungen",
    visibility: "Originalschalter",
    inherit: "Globale Einstellung",
    hide: "Ausblenden",
    show: "Einblenden",
    save: "Speichern",
    cancel: "Abbrechen",
    rules: "Schutzregel",
    hint:
      "Manuell auswählen oder das konfigurierte Label vergeben. Zum Entfernen beide Haken löschen. Speichern sperrt alle Schalter.",
    noLabel:
      "Wähle in den Integrationsoptionen ein Entitätslabel, um es hier zu vergeben.",
    seconds: "Sekunden (0 übernimmt Kartenwert)",
    stale: "Einstellungen geändert. Bitte den Dialog erneut öffnen.",
    remove: "Schutz für diese Schalter entfernen?",
    none: "Keine passenden Schalter",

    title: "Sichere Schalter",
    noArea: "Ohne Raum",
    emptyTitle: "Keine geschützten Switches",
    emptyHint:
      "Wähle Switches unter Einstellungen → Geräte & Dienste → Safe Switches → Konfigurieren aus.",
    once: "Einmalig",
    all: "Sichtbare sperren",
    confirm: "Gerät schalten?",
    compact: "Kompakt",
    areas: "Räume",
    entities: "Schalter",
    duration: "Freigabe (Sekunden)",
    titleLabel: "Titel",
    ask: "Schalten bestätigen",
    direction: "Richtung",
    protectOn: "Einschalten",
    protectOff: "Ausschalten",
    turn_on: "Einschalten geschützt",
    turn_off: "Ausschalten geschützt",
    locked: "Gesperrt",
    unlocked: "Freigegeben",
    unavailable: "Nicht verfügbar",
    on: "An",
    off: "Aus",
    release: "Freigeben",
    releasePermanent: "Dauerhaft freigeben",
    lock: "Sperren",
    moreDurations: "Weitere Dauer",
    durationMenuTitle: "Wie lange freigeben?",
    permanent: "Dauerhaft",
    untilLocked: "bis zum Sperren oder Neustart",
    relocking: "Wird gesperrt…",
    remaining: "übrig",
    secondsShort: "s",
    minutesShort: "Min",
    hourShort: "Std",
    toggleOn: "Einschalten",
    toggleOff: "Ausschalten",
    lockedHint: "Zum Schalten zuerst freigeben",
    defaultBadge: "Standard",
    dismiss: "Schließen",
    errorPrefix: "Aktion fehlgeschlagen",
  },
};

export function getLanguage(hass) {
  const raw =
    (hass && (hass.language || (hass.locale && hass.locale.language))) || "en";
  return String(raw).toLowerCase().startsWith("de") ? "de" : "en";
}

export function getTranslations(language) {
  return TRANSLATIONS[language] || TRANSLATIONS.en;
}

function formatNumber(value) {
  return Number.isInteger(value)
    ? String(value)
    : value.toFixed(1).replace(/\.0$/, "");
}

export function formatDuration(seconds, t) {
  if (seconds === null || seconds === undefined) return t.permanent;
  if (seconds < 60) return `${formatNumber(seconds)} ${t.secondsShort}`;
  if (seconds < 3600) return `${formatNumber(seconds / 60)} ${t.minutesShort}`;
  return `${formatNumber(seconds / 3600)} ${t.hourShort}`;
}

export function formatRemaining(milliseconds) {
  const totalSeconds = Math.max(0, Math.ceil(milliseconds / 1000));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  const two = (value) => String(value).padStart(2, "0");
  if (hours > 0) return `${hours}:${two(minutes)}:${two(seconds)}`;
  return `${minutes}:${two(seconds)}`;
}

export function normalizeConfig(config = {}) {
  const rawDuration = config.unlock_duration;
  let unlockDuration = DEFAULT_UNLOCK_DURATION;
  if (rawDuration === null || rawDuration === 0) {
    unlockDuration = null;
  } else if (
    rawDuration !== undefined &&
    Number.isInteger(Number(rawDuration)) && Number(rawDuration) <= 86400 &&
    Number(rawDuration) > 0
  ) {
    unlockDuration = Number(rawDuration);
  }
  const title = typeof config.title === "string" && config.title.trim()
    ? config.title.trim()
    : null;
  const result = { title, unlockDuration };
  for (const key of ["areas", "entities"]) {
    if (Array.isArray(config[key]) && config[key].length) {
      result[key] = config[key];
    }
  }
  for (const key of ["compact", "confirm"]) {
    if (config[key] === true) result[key] = true;
  }
  return result;
}

function resolveAreaId(hass, wrapperEntityId, sourceEntityId) {
  const registry = (hass && hass.entities) || {};
  const candidates = [registry[sourceEntityId], registry[wrapperEntityId]];
  for (const entry of candidates) {
    if (!entry) continue;
    if (entry.area_id) return entry.area_id;
    const device = entry.device_id ? hass.devices?.[entry.device_id] : null;
    if (device?.area_id) return device.area_id;
  }
  return null;
}

function isManaged(hass, state) {
  // Wait for the registry. State attributes alone cannot establish ownership.
  return state?.entity_id?.startsWith("switch.") &&
    hass.entities?.[state.entity_id]?.platform === "safe_switches" &&
    state.attributes?.[MANAGED_ATTR] === true;
}

function durationSeconds(value) {
  return Number.isInteger(value) && value > 0 && value <= 86400 ? value : 0;
}

export function buildGroups(hass, t, config = {}) {
  const states = (hass && hass.states) || {};
  const language = getLanguage(hass);
  const groups = new Map();

  for (const state of Object.values(states)) {
    if (!isManaged(hass, state)) continue;
    const attrs = state.attributes;

    const sourceEntityId = attrs[SOURCE_ATTR] || null;
    const sourceState = sourceEntityId ? states[sourceEntityId] : null;
    const name = sourceState?.attributes?.friendly_name ||
      attrs.friendly_name ||
      state.entity_id;

    const areaId = resolveAreaId(hass, state.entity_id, sourceEntityId);
    const areaKey = areaId || NO_AREA_KEY;
    if (config.areas && !config.areas.includes(areaKey)) continue;
    if (
      config.entities && !config.entities.includes(state.entity_id) &&
      !config.entities.includes(sourceEntityId)
    ) continue;
    if (!groups.has(areaKey)) {
      groups.set(areaKey, {
        key: areaKey,
        name: areaId ? hass.areas?.[areaId]?.name || areaId : t.noArea,
        noArea: !areaId,
        items: [],
      });
    }

    const expiresRaw = attrs[EXPIRES_ATTR];
    const expiresAt = expiresRaw ? Date.parse(expiresRaw) : NaN;
    const unavailable = state.state === "unavailable" ||
      state.state === "unknown";
    groups.get(areaKey).items.push({
      entityId: state.entity_id,
      sourceEntityId,
      name,
      state: state.state,
      available: !unavailable,
      isOn: state.state === "on",
      direction: ["turn_on", "turn_off"].includes(attrs.protection)
        ? attrs.protection
        : "both",
      once: attrs.single_use,
      defaultOnce: attrs.default_once,
      seconds: durationSeconds(attrs.default_seconds),
      total: durationSeconds(attrs.release_seconds),
      locked: attrs[LOCKED_ATTR] !== false,
      expiresAt: Number.isFinite(expiresAt) ? expiresAt : null,
    });
  }

  const result = [...groups.values()].sort((left, right) => {
    if (left.noArea !== right.noArea) return left.noArea ? 1 : -1;
    return left.name.localeCompare(right.name, language);
  });
  for (const group of result) {
    group.items.sort((left, right) =>
      left.name.localeCompare(right.name, language)
    );
  }
  return result;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function managementDialog(hass, data, source, t) {
  const dialog = document.createElement("dialog");
  dialog.setAttribute("aria-label", t.manage);
  const items = Object.entries(data.items).map(([id, rule]) => {
    const area = resolveAreaId(hass, null, id);
    return {
      id,
      rule,
      name: hass.states[id]?.attributes?.friendly_name || id,
      room: hass.areas?.[area]?.name || t.noArea,
    };
  }).sort((a, b) =>
    a.room.localeCompare(b.room) || a.name.localeCompare(b.name)
  );
  const esc = escapeHtml;
  const checkbox = (name, text, checked) =>
    `<label><input type="checkbox" name="${name}" ${
      checked ? "checked" : ""
    }> ${esc(text)}</label>`;
  const select = (name, text, choices, value) =>
    `<label>${esc(text)}<select name="${esc(name)}">${
      Object.entries(choices).map(([k, v]) =>
        `<option value="${esc(k)}" ${String(value) === k ? "selected" : ""}>${
          esc(v)
        }</option>`
      ).join("")
    }</select></label>`;
  const groups = new Map();
  for (const { id, name, room, rule } of items) {
    if (!groups.has(room)) groups.set(room, []);
    groups.get(room).push(`<article data-source="${esc(id)}">
      <strong>${esc(name)}</strong><small>${esc(id)}</small>
      <div>${checkbox("manual", t.manual, rule.manual)}
      ${
      data.label
        ? checkbox("labeled", t.label + " · " + data.name, rule.labeled)
        : ""
    }</div>
      <details ${source === id ? "open" : ""}><summary>${t.rules}</summary>
        ${
      select("direction", t.direction, {
        both: t.both,
        turn_on: t.protectOn,
        turn_off: t.protectOff,
      }, rule.direction)
    }
        ${checkbox("once", t.once, rule.once)}
        <label>${t.seconds}<input name="seconds" type="number" min="0" max="86400" required value="${
      Number(rule.seconds)
    }"></label>
        ${
      select("hide", t.visibility, {
        null: t.inherit,
        true: t.hide,
        false: t.show,
      }, rule.hide)
    }
      </details></article>`);
  }
  dialog.innerHTML = `<style>
    dialog {color:var(--primary-text-color,inherit); background:var(--card-background-color,white);
      width:min(32rem,94vw);border:0;border-radius:16px;padding:0}
    dialog::backdrop {background:#0007}
    dialog form {display:flex;flex-direction:column;max-height:85dvh;padding:18px;gap:12px}
    dialog h2,dialog p {margin:0}
    dialog p,dialog small {color:var(--secondary-text-color);font-size:0.9em}
    dialog main {overflow:auto;overscroll-behavior:contain}
    dialog article {border-top:1px solid var(--divider-color,#aaa);padding:10px 0;overflow-wrap:anywhere}
    dialog small {display:block}
    dialog article div,dialog footer {display:flex;gap:12px;flex-wrap:wrap}
    dialog footer {justify-content:flex-end}
    dialog label {display:flex;align-items:center;justify-content:space-between;gap:6px;min-height:38px;flex-wrap:wrap}
    dialog select, dialog input:not([type=checkbox]) {background:var(--secondary-background-color,#eee);border:0;padding:9px;color:inherit;border-radius:6px;font:inherit;max-width:100%}
    dialog input[type=number]{width:6em}
    dialog summary {cursor:pointer;color:var(--primary-color);padding:6px 0}
    dialog [role=alert]{color:var(--error-color,red)}
    dialog [hidden]{display:none}
  </style><form>
    <h2>${t.manage}</h2><p>${t.hint} ${data.label ? "" : t.noLabel}</p>
    <input type="search" aria-label="${t.search}" placeholder="${t.search}" autofocus>
    <main>${
    [...groups].map(([room, rows]) =>
      `<section><h3>${esc(room)}</h3>${rows.join("")}</section>`
    ).join("")
  }
    <p class="empty" hidden>${t.none}</p></main>
    <p role="alert" hidden></p>
    <footer><button type="button" class="ss-btn">${t.cancel}</button>
    <button class="ss-btn ss-btn-primary" type="submit" disabled>${t.save}</button></footer>
  </form>`;
  const form = dialog.querySelector("form");
  const search = form.querySelector("[type=search]");
  const save = form.querySelector("[type=submit]");
  const error = form.querySelector("[role=alert]");
  const rows = [...form.querySelectorAll("article")];
  const pending = new Map();
  form.querySelector("[type=button]").onclick = () => dialog.close();
  search.onkeydown = (event) => {
    if (event.key === "Enter") event.preventDefault();
  };
  search.value = source || "";
  search.oninput = () => {
    const query = search.value.toLowerCase().trim();
    rows.forEach((row, i) => {
      const { id, name, room } = items[i];
      row.hidden = !(id + " " + name + " " + room).toLowerCase().includes(
        query,
      );
    });
    for (const section of form.querySelectorAll("section")) {
      section.hidden = !section.querySelector("article:not([hidden])");
    }
    form.querySelector(".empty").hidden = rows.some((row) => !row.hidden);
  };
  search.oninput();
  rows.forEach((row) => {
    const id = row.dataset.source;
    const before = data.items[id];
    const get = (name) => row.querySelector('[name="' + name + '"]');
    get("seconds").oninvalid = () => {
      search.value = "";
      search.oninput();
      row.querySelector("details").open = true;
    };
    row.oninput = () => {
      const manual = get("manual").checked, labeled = !!get("labeled")?.checked;
      const active = manual || labeled;
      row.querySelector("details").hidden = !active;
      get("seconds").disabled = !active;
      const values = {
        manual,
        labeled,
        direction: get("direction").value,
        seconds: active ? Number(get("seconds").value) : 0,
        once: get("once").checked,
        hide: JSON.parse(get("hide").value),
      };
      if (
        (active || before.manual || before.labeled) &&
        Object.keys(values).some((key) => values[key] !== before[key])
      ) {
        pending.set(id, { source: id, before, ...values });
      } else pending.delete(id);
      save.disabled = !pending.size;
    };
    row.oninput();
  });
  form.onsubmit = async (event) => {
    event.preventDefault();
    if (save.disabled) return;
    const changes = [...pending.values()];
    const removed = changes.filter((x) => !x.manual && !x.labeled);
    if (
      removed.length &&
      !globalThis.confirm(
        t.remove + "\\n" + removed.map((x) => x.source).join("\\n"),
      )
    ) return;
    save.disabled = true;
    form.inert = true;
    try {
      await hass.callWS({
        type: "safe_switches/manage",
        label: data.label,
        changes,
      });
      dialog.close();
    } catch (e) {
      form.inert = false;
      save.disabled = false;
      error.hidden = false;
      error.textContent = e.code === "stale" ? t.stale : e.message || String(e);
    }
  };
  return dialog;
}

function lockIcon(locked) {
  if (locked) {
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a5 5 0 0 0-5 5v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5m0 2a3 3 0 0 1 3 3v3H9V7a3 3 0 0 1 3-3"/></svg>';
  }
  return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a5 5 0 0 0-5 5h2a3 3 0 0 1 6 0v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5m-6 12h12v6H6z"/></svg>';
}

const STYLES = `
  :host { display: block; container-type: inline-size; }
  ha-card {
    overflow: hidden;
    color: var(--primary-text-color, #212121);
  }
  .ss-header {
    padding: 16px 16px 8px;
    font-size: 1.25rem;
    font-weight: 500;
  }
  .ss-error {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin: 0 16px 8px;
    padding: 8px 12px;
    border-radius: 8px;
    background: var(--error-color, #db4437);
    color: var(--text-primary-color, #fff);
    font-size: 0.9rem;
  }
  .ss-section { padding: 0 16px 8px; }
  .ss-area {
    margin: 10px 0 4px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--secondary-text-color, #727272);
  }
  .ss-row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 8px 12px;
    padding: 10px 0;
    border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.2));
  }
  .ss-row.is-locked .ss-name { opacity: 0.85; }
  .ss-info {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
    min-width: 0;
    padding: 2px 0;
    border: none;
    background: none;
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .ss-name {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 1rem;
    font-weight: 500;
  }
  .ss-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    font-size: 0.8rem;
    color: var(--secondary-text-color, #727272);
  }
  .ss-badge {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 1px 6px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
  }
  .ss-badge svg { width: 12px; height: 12px; fill: currentColor; }
  .ss-badge-locked {
    color: var(--warning-color, #f57c00);
    background: rgba(127, 127, 127, 0.12);
    background: color-mix(in srgb, var(--warning-color, #f57c00) 14%, transparent);
  }
  .ss-badge-open {
    color: var(--primary-color, #03a9f4);
    background: rgba(127, 127, 127, 0.12);
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, transparent);
  }
  .ss-countdown { font-variant-numeric: tabular-nums; }
  .ss-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: flex-end;
    gap: 6px;
  }
  .ss-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    min-height: 32px;
    padding: 4px 10px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.35));
    border-radius: 16px;
    background: transparent;
    color: var(--primary-text-color, #212121);
    font: inherit;
    font-size: 0.82rem;
    font-weight: 500;
    cursor: pointer;
  }
  .ss-btn svg { width: 14px; height: 14px; fill: currentColor; }
  .ss-btn-primary {
    border-color: var(--primary-color, #03a9f4);
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
  }
  .ss-btn-icon { padding: 4px 8px; min-width: 32px; }
  .ss-btn:hover { filter: brightness(1.05); }
  .ss-btn:focus-visible,
  .ss-toggle:focus-visible,
  .ss-info:focus-visible,
  .ss-menu-item:focus-visible,
  .ss-error button:focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }
  .ss-toggle {
    position: relative;
    flex: none;
    width: 42px;
    height: 24px;
    padding: 0;
    border: none;
    border-radius: 12px;
    background: var(--divider-color, #bdbdbd);
    cursor: pointer;
    transition: background 0.15s ease;
  }
  .ss-toggle::after {
    content: "";
    position: absolute;
    top: 3px;
    left: 3px;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: #fff;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
    transition: transform 0.15s ease;
  }
  .ss-toggle[aria-checked="true"] {
    background: var(--primary-color, #03a9f4);
  }
  .ss-toggle[aria-checked="true"]::after { transform: translateX(18px); }
  .ss-toggle:disabled { opacity: 0.4; cursor: not-allowed; }
  .ss-menu {
    grid-column: 1 / -1;
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin: 2px 0 4px;
    padding: 8px;
    border-radius: 10px;
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
  }
  .ss-menu-title {
    padding: 2px 6px 4px;
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--secondary-text-color, #727272);
  }
  .ss-menu-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 8px;
    border: none;
    border-radius: 6px;
    background: transparent;
    color: var(--primary-text-color, #212121);
    font: inherit;
    font-size: 0.86rem;
    text-align: left;
    cursor: pointer;
  }
  .ss-menu-item:hover { background: rgba(127, 127, 127, 0.15); }
  .ss-menu-hint,
  .ss-menu-default {
    font-size: 0.72rem;
    color: var(--secondary-text-color, #727272);
  }
  .ss-empty {
    padding: 8px 16px 20px;
    color: var(--secondary-text-color, #727272);
  }
  .ss-empty-title { font-size: 0.95rem; font-weight: 500; margin-bottom: 4px; }
  .ss-empty-hint { font-size: 0.84rem; }
  @container (max-width: 470px) {
    .ss-row { grid-template-columns: minmax(0, 1fr); }
    .ss-controls { justify-content: flex-start; }
  }
`;

const BaseElement = typeof HTMLElement !== "undefined" ? HTMLElement : class {};

export class SafeSwitchesCard extends BaseElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._config = normalizeConfig({});
    this._menuEntityId = null;
    this._error = null;
    this._errorTimer = null;
    this._countdownTimer = null;
    this._renderKey = null;
    this._clickHandler = (event) => {
      this._handleClick(event);
    };
    this.shadowRoot.addEventListener("click", this._clickHandler);
  }

  static getConfigElement() {
    return document.createElement("safe-switches-editor");
  }

  static getStubConfig() {
    return { unlock_duration: DEFAULT_UNLOCK_DURATION };
  }

  setConfig(config) {
    if (!config || typeof config !== "object" || Array.isArray(config)) {
      throw new Error("Invalid configuration");
    }
    this._config = normalizeConfig(config);
    this._renderKey = null;
    this._refresh();
  }

  set hass(hass) {
    this._hass = hass;
    this._refresh();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    this._refresh();
  }

  disconnectedCallback() {
    this._dialog?.close();
    this._clearCountdownTimer();
    if (this._errorTimer) {
      clearTimeout(this._errorTimer);
      this._errorTimer = null;
    }
  }

  getCardSize() {
    if (!this._hass) return 1;
    const language = getLanguage(this._hass);
    const t = getTranslations(language);
    const groups = buildGroups(this._hass, t, this._config);
    const items = groups.reduce(
      (count, group) => count + group.items.length,
      0,
    );
    return Math.max(1, Math.ceil((items + groups.length + 1) / 2));
  }

  _refresh() {
    if (this._dialog?.open) {
      if (!this._hass?.user?.is_admin) this._dialog.close();
      return;
    }
    if (!this._hass || !this.shadowRoot) return;
    const language = getLanguage(this._hass);
    const t = getTranslations(language);
    const groups = buildGroups(this._hass, t, this._config);
    const key = JSON.stringify({
      language,
      config: this._config,
      admin: this._hass.user?.is_admin,
      menu: this._menuEntityId,
      error: this._error,
      groups,
    });
    if (key !== this._renderKey) {
      this._renderKey = key;
      this._render(t, groups);
    }
    this._syncCountdownTimer();
  }

  _render(t, groups) {
    const config = this._config;
    const title = config.title || t.title;
    const totalItems = groups.reduce(
      (count, group) => count + group.items.length,
      0,
    );
    this.visible = groups.flatMap((g) => g.items.map((i) => i.entityId));
    const errorBanner = this._error
      ? `<div class="ss-error" role="alert">
          <span>${escapeHtml(t.errorPrefix)}: ${escapeHtml(this._error)}</span>
          <button class="ss-btn" data-action="dismiss-error">${
        escapeHtml(t.dismiss)
      }</button>
        </div>`
      : "";
    const content = totalItems === 0
      ? `<div class="ss-empty">
          <div class="ss-empty-title">${escapeHtml(t.emptyTitle)}</div>
          <div class="ss-empty-hint">${escapeHtml(t.emptyHint)}</div>
        </div>`
      : groups
        .map(
          (group) =>
            `<section class="ss-section">
              <h2 class="ss-area">${escapeHtml(group.name)}</h2>
              ${group.items.map((item) => this._renderRow(item, t)).join("")}
            </section>`,
        )
        .join("");

    this.shadowRoot.innerHTML = `<style>${STYLES}
    .ss-header {display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px}
    progress {width:50px;accent-color:var(--primary-color)}
    ${
      config.compact
        ? ".ss-row{padding:4px 8px;gap:4px}.ss-btn{padding:4px 8px}.ss-area{margin:4px}"
        : ""
    }</style>
      <ha-card>
        <div class="ss-header">${escapeHtml(title)}${
      totalItems
        ? `<button class="ss-btn" data-action="lock-all">${t.all}</button>`
        : ""
    }${this._manageButton(t)}</div>
        ${errorBanner}
        ${content}
      </ha-card>`;
    this._updateCountdowns();
  }

  _renderRow(item, t) {
    const id = escapeHtml(item.entityId);
    const stateText = !item.available
      ? t.unavailable
      : item.isOn
      ? t.on
      : t.off;
    const menuOpen = this._menuEntityId === item.entityId;
    const defaultDuration = item.seconds || this._config.unlockDuration;
    const defaultLabel = defaultDuration === null
      ? t.releasePermanent
      : `${t.release} (${formatDuration(defaultDuration, t)})`;
    const protectedAction = item.direction === "both" ||
      item.direction === (item.isOn ? "turn_off" : "turn_on");
    const toggleDisabled = (item.locked && protectedAction) || !item.available;
    const toggleTitle = item.locked && protectedAction
      ? t.lockedHint
      : item.isOn
      ? t.toggleOff
      : t.toggleOn;
    const countdown = !item.locked && item.expiresAt
      ? `<span class="ss-countdown" data-expires="${item.expiresAt}"></span>${
        item.total
          ? `<progress max="${Number(item.total)}" value="0"></progress>`
          : ""
      }`
      : !item.locked
      ? `<span class="ss-menu-hint">${escapeHtml(t.untilLocked)}</span>`
      : "";
    const badge = item.locked
      ? `<span class="ss-badge ss-badge-locked">${lockIcon(true)}${
        escapeHtml(t.locked)
      }</span>`
      : `<span class="ss-badge ss-badge-open">${lockIcon(false)}${
        escapeHtml(t.unlocked)
      }</span>`;

    const controls = item.locked
      ? `<button class="ss-btn ss-btn-primary" data-action="unlock" data-entity="${id}" data-duration="${
        escapeHtml(defaultDuration ?? "")
      }">${item.defaultOnce ? t.once + " · " : ""}${
        escapeHtml(defaultLabel)
      }</button>
         <button class="ss-btn ss-btn-icon" data-action="unlock-menu" data-entity="${id}" aria-label="${
        escapeHtml(t.moreDurations)
      }" aria-expanded="${menuOpen}" title="${
        escapeHtml(t.moreDurations)
      }">▾</button>`
      : `<button class="ss-btn" data-action="lock" data-entity="${id}">${
        lockIcon(true)
      }${escapeHtml(t.lock)}</button>`;

    const menu = menuOpen
      ? `<div class="ss-menu" role="menu">
          <div class="ss-menu-title">${escapeHtml(t.durationMenuTitle)}</div>
          <button class="ss-menu-item" role="menuitem" data-action="once" data-entity="${id}" data-duration="${
        escapeHtml(defaultDuration ?? "")
      }">${t.once}</button>
          ${
        DURATION_OPTIONS.map(
          (duration) =>
            `<button class="ss-menu-item" role="menuitem" data-action="unlock-option" data-entity="${id}" data-duration="${
              escapeHtml(duration)
            }">
              <span>${escapeHtml(formatDuration(duration, t))}</span>
              ${
              duration === defaultDuration
                ? `<span class="ss-menu-default">${
                  escapeHtml(t.defaultBadge)
                }</span>`
                : ""
            }
            </button>`,
        ).join("")
      }
          <button class="ss-menu-item" role="menuitem" data-action="unlock-option" data-entity="${id}" data-duration="">
            <span>${escapeHtml(t.permanent)}</span>
            <span class="ss-menu-hint">${escapeHtml(t.untilLocked)}</span>
          </button>
        </div>`
      : "";

    return `<div class="ss-row ${item.locked ? "is-locked" : "is-unlocked"} ${
      item.available ? "" : "is-unavailable"
    }">
      <button class="ss-info" data-action="more-info" data-entity="${id}" title="${
      escapeHtml(item.name)
    }">
        <span class="ss-name">${escapeHtml(item.name)}</span>
        <span class="ss-meta">
          <span>${escapeHtml(stateText)}</span>
          ${
      item.direction === "both"
        ? badge
        : escapeHtml(t[item.direction] || t.locked) + " · " +
          (item.locked ? t.locked : t.unlocked)
    }
          ${item.once ? t.once : ""}
          ${countdown}
        </span>
      </button>
      <div class="ss-controls">
        <button class="ss-toggle" role="switch" aria-checked="${item.isOn}" aria-label="${
      escapeHtml(toggleTitle)
    }" title="${
      escapeHtml(toggleTitle)
    }" data-action="toggle" data-entity="${id}" ${
      toggleDisabled ? "disabled" : ""
    }></button>
        ${controls}
        ${this._manageButton(t, item.sourceEntityId)}
      </div>
      ${menu}
    </div>`;
  }

  _manageButton(t, source = "") {
    if (!this._hass.user?.is_admin) return "";
    return `<button class="ss-btn ss-btn-icon" data-action="manage" data-entity="${
      escapeHtml(source)
    }" aria-label="${source ? t.rules : t.manage}" title="${
      source ? t.rules : t.manage
    }"><ha-icon icon="mdi:${
      source ? "tune" : "cog-outline"
    }"></ha-icon></button>`;
  }

  async _manage(source) {
    if (!this._hass.user?.is_admin || this._opening || this._dialog) return;
    const t = getTranslations(getLanguage(this._hass));
    this._opening = true;
    try {
      const data = await this._hass.callWS({ type: "safe_switches/manage" });
      if (!this.isConnected || !this._hass.user?.is_admin) return;
      const dialog = managementDialog(this._hass, data, source, t);
      this._dialog = dialog;
      this.shadowRoot.append(dialog);
      dialog.onclose = () => {
        dialog.remove();
        this._dialog = null;
        this._refresh();
      };
      dialog.showModal();
    } catch (error) {
      this._setError(error.message || String(error));
    } finally {
      this._opening = false;
    }
  }

  async _handleClick(event) {
    if (!this._hass?.states) return;
    const actionElement = event.target?.closest?.("[data-action]");
    if (!actionElement) {
      if (this._menuEntityId) {
        this._menuEntityId = null;
        this._refresh();
      }
      return;
    }

    const action = actionElement.dataset.action;
    const entityId = actionElement.dataset.entity;

    if (action === "manage") return this._manage(entityId);
    if (entityId && !isManaged(this._hass, this._hass.states[entityId])) return;
    if (action === "more-info" && entityId) {
      this.dispatchEvent(
        new CustomEvent("hass-more-info", {
          detail: { entityId },
          bubbles: true,
          composed: true,
        }),
      );
      return;
    }
    if (action === "dismiss-error") {
      this._setError(null);
      return;
    }
    if (action === "unlock-menu" && entityId) {
      this._menuEntityId = this._menuEntityId === entityId ? null : entityId;
      this._refresh();
      return;
    }
    if (action === "lock-all" && this.visible.length) {
      this._menuEntityId = null;
      const guards = this.visible.filter((id) =>
        isManaged(this._hass, this._hass.states[id])
      );
      if (!guards.length) return;
      return this._callService("safe_switches", "lock", { entity_id: guards });
    }
    if (!entityId) return;

    if (this._menuEntityId && action !== "unlock-option") {
      this._menuEntityId = null;
    }

    if (
      action === "once" || action === "unlock" || action === "unlock-option"
    ) {
      const data = { entity_id: entityId };
      if (action === "once") data.once = true;
      const rawDuration = actionElement.dataset.duration;
      if (rawDuration !== undefined && rawDuration !== "") {
        data.duration = Number(rawDuration);
      }
      this._menuEntityId = null;
      await this._callService("safe_switches", "unlock", data);
      return;
    }
    if (action === "lock") {
      this._menuEntityId = null;
      await this._callService("safe_switches", "lock", { entity_id: entityId });
      return;
    }
    if (action === "toggle") {
      const current = this._hass?.states?.[entityId];
      if (
        this._config.confirm &&
        !globalThis.confirm(
          getTranslations(getLanguage(this._hass)).confirm + " " +
            (current?.attributes?.friendly_name || entityId),
        )
      ) return;
      const service = current?.state === "on" ? "turn_off" : "turn_on";
      await this._callService("switch", service, { entity_id: entityId });
    }
  }

  async _callService(domain, service, data) {
    try {
      await this._hass.callService(domain, service, data);
      this._error = null;
    } catch (error) {
      this._setError(error?.message || String(error));
    }
    this._refresh();
  }

  _setError(message) {
    this._error = message;
    if (this._errorTimer) {
      clearTimeout(this._errorTimer);
      this._errorTimer = null;
    }
    if (message) {
      this._errorTimer = setTimeout(() => {
        this._error = null;
        this._errorTimer = null;
        this._refresh();
      }, 6000);
    }
    this._refresh();
  }

  _syncCountdownTimer() {
    if (!this._hass) {
      this._clearCountdownTimer();
      return;
    }
    const hasCountdown = Object.values(this._hass.states || {}).some(
      (state) =>
        isManaged(this._hass, state) &&
        state.attributes?.[LOCKED_ATTR] === false &&
        Boolean(state.attributes?.[EXPIRES_ATTR]),
    );
    if (hasCountdown && !this._countdownTimer) {
      this._countdownTimer = setInterval(() => this._updateCountdowns(), 1000);
    } else if (!hasCountdown) {
      this._clearCountdownTimer();
    }
  }

  _clearCountdownTimer() {
    if (this._countdownTimer) {
      clearInterval(this._countdownTimer);
      this._countdownTimer = null;
    }
  }

  _updateCountdowns() {
    if (!this.shadowRoot || !this._hass) return;
    const t = getTranslations(getLanguage(this._hass));
    const now = Date.now();
    for (const element of this.shadowRoot.querySelectorAll(".ss-countdown")) {
      const expires = Number(element.dataset.expires);
      if (!Number.isFinite(expires)) continue;
      const remaining = expires - now;
      const bar = element.nextElementSibling;
      if (bar?.tagName === "PROGRESS") {
        bar.value = Math.max(0, remaining / 1000);
      }
      element.textContent = remaining > 0
        ? `${formatRemaining(remaining)} ${t.remaining}`
        : t.relocking;
    }
  }
}

if (
  typeof customElements !== "undefined" &&
  !customElements.get(CARD_TAG)
) {
  customElements.define(
    "safe-switches-editor",
    class extends BaseElement {
      setConfig(config) {
        this.config = config;
        this.update();
      }
      set hass(value) {
        this._hass = value;
        this.update();
      }
      update() {
        if (!this.config || !this._hass) return;
        if (!this.form) {
          this.form = document.createElement("ha-form");
          this.append(this.form);
          this.form.schema = [
            { name: "title", selector: { text: {} } },
            {
              name: "unlock_duration",
              selector: {
                number: { min: 0, max: 86400, step: 1, mode: "box" },
              },
            },
            { name: "areas", selector: { area: { multiple: true } } },
            {
              name: "entities",
              selector: { entity: { domain: "switch", multiple: true } },
            },
            ...["compact", "confirm"].map((name) => ({
              name,
              selector: { boolean: {} },
            })),
          ];
          this.form.addEventListener("value-changed", (e) => {
            this.config = { ...e.detail.value, type: this.config.type };
            this.dispatchEvent(
              new CustomEvent("config-changed", {
                detail: { config: this.config },
                bubbles: true,
                composed: true,
              }),
            );
          });
        }
        const t = getTranslations(getLanguage(this._hass));
        this.form.computeLabel = ({ name }) =>
          t[
            ({
              title: "titleLabel",
              confirm: "ask",
              unlock_duration: "duration",
            })[name] || name
          ];
        this.form.hass = this._hass;
        this.form.data = this.config;
      }
    },
  );
  customElements.define(CARD_TAG, SafeSwitchesCard);
}

if (typeof customElements !== "undefined") {
  globalThis.customCards = globalThis.customCards || [];
  if (!globalThis.customCards.some((card) => card.type === CARD_TYPE)) {
    globalThis.customCards.push({
      type: CARD_TYPE,
      name: "Safe Switches",
      description:
        "Shows protected switches grouped by room and lets you release or lock them.",
      preview: false,
      documentationURL: "https://github.com/dugasignal/ha-safe-switches",
    });
  }
}
