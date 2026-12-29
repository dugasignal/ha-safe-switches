import assert from "node:assert/strict";

import {
  buildGroups,
  formatDuration,
  formatRemaining,
  getLanguage,
  getTranslations,
  normalizeConfig,
  SafeSwitchesCard,
} from "../../custom_components/safe_switches/frontend/safe-switches-card.js";

function managedSwitch({
  id,
  sourceId,
  sourceName,
  state = "off",
  locked = true,
  expiresAt = null,
  name,
}) {
  return {
    entity_id: id,
    state,
    attributes: {
      friendly_name: name || `${sourceName || sourceId} (geschützt)`,
      safe_switches_managed: true,
      locked,
      unlock_expires_at: expiresAt,
      source_entity_id: sourceId,
    },
  };
}

function makeHass() {
  return {
    language: "de",
    states: {
      "switch.plug_kitchen": managedSwitch({
        id: "switch.plug_kitchen",
        sourceId: "switch.kitchen",
        sourceName: "Kühlschrank",
        state: "on",
      }),
      "switch.plug_office": managedSwitch({
        id: "switch.plug_office",
        sourceId: "switch.office",
        sourceName: "Drucker",
        state: "off",
        locked: false,
        expiresAt: "2026-12-25T12:05:00+00:00",
      }),
      "switch.plug_bath": managedSwitch({
        id: "switch.plug_bath",
        sourceId: "switch.bath",
        sourceName: "Bad Licht",
        state: "unavailable",
        locked: true,
      }),
      "switch.plug_loose": managedSwitch({
        id: "switch.plug_loose",
        sourceId: "switch.loose",
        sourceName: "Ohne Raum",
        state: "off",
        locked: true,
      }),
      "switch.kitchen": {
        entity_id: "switch.kitchen",
        state: "on",
        attributes: { friendly_name: "Kühlschrank" },
      },
      "switch.office": {
        entity_id: "switch.office",
        state: "off",
        attributes: { friendly_name: "Drucker" },
      },
      "switch.loose": {
        entity_id: "switch.loose",
        state: "off",
        attributes: { friendly_name: "Ohne Raum" },
      },
      "switch.unmanaged": {
        entity_id: "switch.unmanaged",
        state: "off",
        attributes: { friendly_name: "Nicht geschützt" },
      },
    },
    entities: {
      "switch.plug_kitchen": { platform: "safe_switches" },
      "switch.plug_office": { platform: "safe_switches" },
      "switch.plug_bath": { platform: "safe_switches" },
      "switch.plug_loose": { platform: "safe_switches" },
      "switch.kitchen": { area_id: "kitchen" },
      "switch.office": { device_id: "office_device" },
      "switch.bath": { area_id: "bath" },
    },
    devices: {
      office_device: { area_id: "office" },
    },
    areas: {
      kitchen: { name: "Küche" },
      office: { name: "Büro" },
      bath: { name: "Bad" },
    },
  };
}

Deno.test("groups managed switches by source area and appends no-room last", () => {
  const hass = makeHass();
  const t = getTranslations("de");
  const groups = buildGroups(hass, t);

  assert.deepEqual(
    groups.map((group) => group.name),
    ["Bad", "Büro", "Küche", "Ohne Raum"],
  );
  assert.deepEqual(
    groups.map((group) => group.items.map((item) => item.entityId)),
    [
      ["switch.plug_bath"],
      ["switch.plug_office"],
      ["switch.plug_kitchen"],
      ["switch.plug_loose"],
    ],
  );

  const kitchen = groups.find((group) => group.key === "kitchen");
  const item = kitchen.items[0];
  assert.equal(item.name, "Kühlschrank");
  assert.equal(item.isOn, true);
  assert.equal(item.available, true);
  assert.equal(item.locked, true);
  assert.equal(item.expiresAt, null);

  const office = groups.find((group) => group.key === "office").items[0];
  assert.equal(office.locked, false);
  assert.equal(office.expiresAt, Date.parse("2026-12-25T12:05:00+00:00"));

  const bath = groups.find((group) => group.key === "bath").items[0];
  assert.equal(bath.available, false);
  assert.equal(bath.isOn, false);
});

Deno.test("unmanaged switches are ignored and missing sources fall back to guard name", () => {
  const hass = makeHass();
  hass.entities["switch.plug_missing"] = { platform: "safe_switches" };
  hass.states["switch.plug_missing"] = managedSwitch({
    id: "switch.plug_missing",
    sourceId: "switch.gone",
    sourceName: "Fallback",
    name: "Eigener Name (geschützt)",
  });
  const t = getTranslations("de");
  const groups = buildGroups(hass, t);
  const all = groups.flatMap((group) => group.items);
  assert.equal(all.some((item) => item.entityId === "switch.unmanaged"), false);
  const missing = all.find((item) => item.entityId === "switch.plug_missing");
  assert.equal(missing.name, "Eigener Name (geschützt)");
});

Deno.test("formatRemaining renders minutes and hours", () => {
  assert.equal(formatRemaining(0), "0:00");
  assert.equal(formatRemaining(-1000), "0:00");
  assert.equal(formatRemaining(61_000), "1:01");
  assert.equal(formatRemaining(3_661_000), "1:01:01");
});

Deno.test("formatDuration handles durations and permanent releases", () => {
  const t = getTranslations("de");
  assert.equal(formatDuration(30, t), "30 s");
  assert.equal(formatDuration(300, t), "5 Min");
  assert.equal(formatDuration(3600, t), "1 Std");
  assert.equal(formatDuration(null, t), "Dauerhaft");
});

Deno.test("normalizeConfig applies defaults and validates duration", () => {
  assert.deepEqual(normalizeConfig({}), {
    title: null,
    unlockDuration: 300,
  });
  assert.deepEqual(
    normalizeConfig({ title: "  Schalter  ", unlock_duration: 900 }),
    {
      title: "Schalter",
      unlockDuration: 900,
    },
  );
  assert.equal(normalizeConfig({ unlock_duration: null }).unlockDuration, null);
  assert.equal(normalizeConfig({ unlock_duration: 0 }).unlockDuration, null);
  assert.equal(normalizeConfig({ unlock_duration: -5 }).unlockDuration, 300);
  assert.equal(normalizeConfig({ unlock_duration: "abc" }).unlockDuration, 300);
});

Deno.test("language selection falls back to English", () => {
  assert.equal(getLanguage({ language: "de-DE" }), "de");
  assert.equal(getLanguage({ language: "en" }), "en");
  assert.equal(getLanguage({}), "en");
  assert.equal(getTranslations("de").locked, "Gesperrt");
  assert.equal(getTranslations("fr").locked, "Locked");
});

function createCard(hass, config = {}) {
  SafeSwitchesCard.prototype.attachShadow = function attachShadow() {
    this.shadowRoot = {
      innerHTML: "",
      addEventListener() {},
      querySelectorAll() {
        return [];
      },
    };
    return this.shadowRoot;
  };
  const card = new SafeSwitchesCard();
  card.setConfig(config);
  card.hass = hass;
  return card;
}

function clickAction(card, action, entity, duration) {
  const dataset = { action, entity };
  if (duration !== undefined) dataset.duration = String(duration);
  return card._handleClick({
    target: {
      closest: () => ({ dataset }),
    },
  });
}

Deno.test("card renders locked switches with disabled toggle and release button", () => {
  const hass = makeHass();
  const card = createCard(hass);
  const html = card.shadowRoot.innerHTML;

  assert.match(html, /Kühlschrank/);
  assert.match(html, /Küche/);
  assert.match(html, /Ohne Raum/);
  assert.match(html, /Freigeben \(5 Min\)/);
  assert.match(
    html,
    /data-action="toggle" data-entity="switch\.plug_kitchen" disabled/,
  );
  assert.match(html, /Gesperrt/);
  assert.match(html, /Freigegeben/);
  assert.match(html, /Nicht verfügbar/);
  assert.doesNotMatch(html, /Nicht geschützt/);
});

Deno.test("card empty state is shown when no protected switches exist", () => {
  const hass = makeHass();
  hass.states = {
    "switch.unmanaged": hass.states["switch.unmanaged"],
  };
  const card = createCard(hass);
  assert.match(card.shadowRoot.innerHTML, /Keine geschützten Switches/);
});

Deno.test("card unlock, lock and toggle actions call expected services", async () => {
  const hass = makeHass();
  hass.states["switch.plug_office"].attributes.unlock_expires_at = null;
  const calls = [];
  hass.callService = (domain, service, data) => {
    calls.push([domain, service, data]);
    return Promise.resolve();
  };
  const card = createCard(hass, { unlock_duration: 900 });
  assert.match(
    card.shadowRoot.innerHTML,
    /data-action="unlock" data-entity="switch\.plug_kitchen" data-duration="900"/,
  );

  await clickAction(card, "unlock", "switch.plug_kitchen", 900);
  assert.deepEqual(calls.at(-1), [
    "safe_switches",
    "unlock",
    { entity_id: "switch.plug_kitchen", duration: 900 },
  ]);

  await clickAction(card, "unlock-menu", "switch.plug_kitchen");
  assert.match(card.shadowRoot.innerHTML, /Wie lange freigeben\?/);
  await clickAction(card, "unlock-option", "switch.plug_kitchen", 60);
  assert.deepEqual(calls.at(-1), [
    "safe_switches",
    "unlock",
    { entity_id: "switch.plug_kitchen", duration: 60 },
  ]);

  await clickAction(card, "unlock-option", "switch.plug_kitchen", "");
  assert.deepEqual(calls.at(-1), [
    "safe_switches",
    "unlock",
    { entity_id: "switch.plug_kitchen" },
  ]);

  await clickAction(card, "lock", "switch.plug_office");
  assert.deepEqual(calls.at(-1), [
    "safe_switches",
    "lock",
    { entity_id: "switch.plug_office" },
  ]);

  await clickAction(card, "toggle", "switch.plug_office");
  assert.deepEqual(calls.at(-1), [
    "switch",
    "turn_on",
    { entity_id: "switch.plug_office" },
  ]);
});

Deno.test("card shows an error banner when a service call fails", async () => {
  const hass = makeHass();
  hass.callService = () => Promise.reject(new Error("The switch is locked"));
  const card = createCard(hass);
  await clickAction(card, "lock", "switch.plug_kitchen");
  assert.match(card.shadowRoot.innerHTML, /Aktion fehlgeschlagen/);
  assert.match(card.shadowRoot.innerHTML, /The switch is locked/);
  card.disconnectedCallback();
});

Deno.test("filtered locking, directional protection and single use", async () => {
  const hass = makeHass();
  const id = "switch.plug_kitchen";
  Object.assign(hass.states[id].attributes, {
    protection: "turn_on",
    default_seconds: 45,
  });
  const calls = [];
  hass.callService = (...args) => calls.push(args);
  const card = createCard(hass, {
    areas: ["kitchen"],
    entities: [id],
    compact: true,
  });
  assert.doesNotMatch(
    card.shadowRoot.innerHTML,
    /Drucker|data-entity="switch.plug_kitchen" disabled/,
  );
  assert.match(card.shadowRoot.innerHTML, /45 s/);
  await clickAction(card, "once", id, 45);
  await clickAction(card, "lock-all");
  assert.deepEqual(calls, [
    ["safe_switches", "unlock", { entity_id: id, once: true, duration: 45 }],
    ["safe_switches", "lock", { entity_id: [id] }],
  ]);
  assert.equal(normalizeConfig({ unlock_duration: 86401 }).unlockDuration, 300);
  card.disconnectedCallback();
});

Deno.test("management controls follow admin status even on empty cards", async () => {
  const hass = makeHass();
  const card = createCard(hass);
  assert.doesNotMatch(card.shadowRoot.innerHTML, /data-action="manage"/);
  hass.user = { is_admin: true };
  card.hass = hass;
  assert.match(
    card.shadowRoot.innerHTML,
    /data-action="manage" data-entity="switch.kitchen"/,
  );
  hass.states = {};
  card.hass = hass;
  assert.match(card.shadowRoot.innerHTML, /Schalter verwalten/);
  hass.user = { is_admin: false };
  card.hass = hass;
  assert.doesNotMatch(card.shadowRoot.innerHTML, /data-action="manage"/);
  let called = false;
  hass.callWS = () => {
    called = true;
  };
  await clickAction(card, "manage", "switch.kitchen");
  assert.equal(called, false);
  card.disconnectedCallback();
});

Deno.test("registry ownership is required even if state attributes match", async () => {
  const hass = makeHass();
  const id = "switch.plug_kitchen";
  const entities = hass.entities;
  delete hass.entities;
  const card = createCard(hass);
  assert.deepEqual(card.visible, []);
  assert.ok(!card._countdownTimer);
  hass.entities = entities;
  card.hass = hass;
  assert.ok(card.visible.includes(id));
  hass.entities[id].platform = "mqtt";
  hass.callService = () => assert.fail("stale control accepted");
  await clickAction(card, "unlock", id, 60);
  const calls = [];
  hass.callService = (...args) => calls.push(args);
  await clickAction(card, "lock-all");
  assert.deepEqual(calls[0][2].entity_id, card.visible.filter((v) => v !== id));
  card.hass = hass;
  assert.ok(!card.visible.includes(id));
  delete hass.entities["switch.plug_office"];
  card.hass = hass;
  assert.ok(!card._countdownTimer);
  card.disconnectedCallback();
});

Deno.test("unknown directions protect both actions and stale clicks are ignored", async () => {
  const hass = makeHass();
  const id = "switch.plug_kitchen";
  hass.states[id].attributes.protection = "constructor";
  hass.callService = () => assert.fail("state data unavailable");
  const card = createCard(hass, { entities: [id] });
  assert.match(
    card.shadowRoot.innerHTML,
    /data-action="toggle" data-entity="switch\.plug_kitchen" disabled/,
  );
  assert.doesNotMatch(card.shadowRoot.innerHTML, /native code/);
  delete hass.states;
  await clickAction(card, "toggle", id);
  await clickAction(card, "lock-all");
  card.hass = null;
  await clickAction(card, "unlock", id, 60);
  card.disconnectedCallback();
});

Deno.test("only bounded integer durations reach both release controls", async () => {
  const hass = makeHass();
  const id = "switch.plug_kitchen";
  const card = createCard(hass, { entities: [id], unlock_duration: 90 });
  await clickAction(card, "unlock-menu", id);
  for (
    const value of [
      0,
      -1,
      0.1,
      86401,
      NaN,
      Infinity,
      true,
      "60",
      [60],
      {},
      '60" data-extra="bad',
      1,
      86400,
    ]
  ) {
    hass.states[id].attributes.default_seconds = value;
    card.hass = hass;
    const html = card.shadowRoot.innerHTML;
    const expected = value === 1 || value === 86400 ? value : 90;
    for (const action of ["once", "unlock"]) {
      assert.ok(html.includes(
        `data-action="${action}" data-entity="${id}" data-duration="${expected}"`,
      ));
    }
    assert.doesNotMatch(html, /data-extra/);
  }
  card.disconnectedCallback();
});
