# <img src="docs/icon.svg" width="40" alt=""> Safe Switches

[Deutsch](README.de.md) · [Release notes](CHANGELOG.md)

![German card preview with sample switches](docs/card.png)

A Home Assistant custom integration and bundled Lovelace card that protect
`switch.*` entities from accidental toggling on dashboards and in voice
assistants — while automations, scripts and scenes keep using the original
switches unchanged.

Safe Switches is an accidental-toggle guard, **not** a security or access-control
system. It has no PIN, no admin restriction and no per-user permissions.

## What it does

- Creates one guarded wrapper `switch.*` entity for every protected source
  switch (`switch.<source_object_id>_secured` by default since 1.0.1).
- By default, locked wrappers reject `turn_on`, `turn_off` and `toggle` with a translated
  error message.
- Locked wrappers start locked after every Home Assistant restart.
- Unlocking a wrapper allows switching it for a chosen duration, or until it is
  locked manually or Home Assistant restarts.
- The wrapper mirrors the source state, availability, icon and device class.
- Optionally hides the original switches in the entity registry (only entities
  hidden by Safe Switches itself, never ones hidden by the user).
- Ships a dependency-free Lovelace card that lists protected switches grouped by
  room, with **Freigeben** (release), duration menu and **Sperren** (lock).
- UI and error messages are translated to German and English.

Wrapper names use the Home Assistant system language. English names use
`(protected)`. Existing entity IDs are retained.

## Requirements

- Home Assistant **2026.12.0** or newer (2026.12.3 tested reference release).
- `frontend` and `http` integrations (part of the default Home Assistant setup).

## Installation

### Manual

1. Copy `custom_components/safe_switches` into your Home Assistant
   `configuration/custom_components/` directory. The repository lives at
   `https://devnoc.de/nocci/ha-safe-switches`:

   ```bash
   git clone ssh://git@devnoc.de:2022/nocci/ha-safe-switches.git /tmp/ha-safe-switches
   cp -r /tmp/ha-safe-switches/custom_components/safe_switches \
     /config/custom_components/
   ```

2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for
   **Safe Switches**.
4. Select the `switch.*` entities you want to protect. Decide whether the
   originals should be hidden in the interface (enabled by default).

### HACS / Marketplace

In Settings → Marketplace → Add from link, enter
`https://github.com/dugasignal/ha-safe-switches`. In HACS, add the same URL
as a custom repository of type **Integration**. Install Safe Switches,
restart Home Assistant and continue with step 3 above.

Forgejo is the source of truth. GitHub Actions checks for fast-forward updates
to main and new version tags twice an hour. Changes to GitHub workflow files
may require a direct push by a maintainer. Avoid editing the mirror directly.

## Configuration

Everything is configured through the UI:

- **Initial setup:** select protected switches and whether originals should be
  hidden.
- **Options:** open the Safe Switches integration → **Configure** to add or
  remove protected switches or toggle hiding of originals.
- Removing a switch from the integration removes its wrapper. Removing the
  integration or disabling it restores originals that Safe Switches had hidden.
  If a protected switch disappears, a repair issue tells you which one is
  missing.

### Per-switch rules

Open Configure, enable Edit a protection rule, choose a source and save its
direction, single-use setting and preferred duration. Repeat for other switches.
Protecting only turn_off permits turning a device on while locked. Toggle follows
the current source state. The first protected command consumes a single-use
release before forwarding, even if the device fails. An unprotected command
does not consume it. A positive duration overrides the card default only.
Changing options reloads the integration and locks all wrappers.

On upgrade from 0.1.0, check previously hidden switches manually. Older versions
did not record who hid them. Registered sources follow renames after the first
1.0 setup. For a replacement with a different registry ID, remove the old
selection and save before adding the replacement.

## Lovelace card

The integration serves and registers the card automatically as a frontend extra
module. No manual Lovelace resource setup is required. Add the card through the
dashboard YAML editor:

```yaml
type: custom:safe-switches-card
title: Sichere Schalter   # optional
unlock_duration: 300      # optional, seconds; default 300
```

### Options

| Option | Type | Description |
| --- | --- | --- |
| `areas` | list | Area IDs to include. |
| `entities` | list | Source or wrapper IDs. Both filters apply together. Empty lists show all. |
| `confirm` | boolean | Ask before switching from this card. |
| `compact` | boolean | Reduce spacing. |
| `title` | string | Optional card heading. Defaults to the localized title. |
| `unlock_duration` | number \| null | Default release duration in seconds when pressing **Freigeben**. Defaults to `300` (5 minutes). Use `0` or `null` for a permanent release until locked manually or restart. |

### Card behaviour

- Only protected wrappers are shown, grouped by the source switch's room
  (`area_id` on the source entity or its device). Switches without a room appear
  under **Ohne Raum** at the end.
- **Locked:** the toggle is disabled for protected directions; **Freigeben** releases the wrapper for the
  default duration; the dropdown offers 1, 5, 15 and 60 minutes plus
  **Dauerhaft** (until locked or Home Assistant restarts).
- **Released:** the toggle is active, the row shows the remaining time (if
  timed) and **Sperren** relocks immediately.
- Unavailable source switches are shown as unavailable; their toggle stays
  disabled.
- Clicking the switch name opens the normal more-info dialog for the wrapper.

Choose **Single use** in the menu to allow one protected command for at most
the default duration. **Lock visible switches** applies only to the filtered list.

Releasing a wrapper applies globally to that wrapper on all dashboards until the
timer expires, it is locked manually, or Home Assistant restarts.

## Services (actions)

The integration registers two actions:

### `safe_switches.unlock`

| Field | Required | Description |
| --- | --- | --- |
| `once` | no | Set true for one protected command. A configured single-use rule always applies. |
| `duration` | no | Seconds until the wrapper locks again, `1`–`86400`. Omit for permanent release until manual lock or restart. |

### `safe_switches.lock`

Relocks the targeted wrappers immediately.

Both actions accept wrapper entity IDs **or** the protected source switch entity
IDs as `entity_id` target. Targets may be explicit entity IDs, devices, areas or
labels only if they resolve to a wrapper/source entity ID; wrappers intentionally
have no area, device or label so area/device/label automations keep hitting the
originals. If a target matches no protected switch, the action raises a
translated error.

Example: release a wrapper and switch the original in an automation:

```yaml
actions:
  - action: safe_switches.unlock
    target:
      entity_id: switch.kaffeemaschine_secured
    data:
      duration: 600
  - action: switch.turn_on
    target:
      entity_id: switch.kaffeemaschine
```

## Automations and voice assistants

- Automations, scenes and scripts can keep using the original `switch.*`
  entities; they are never blocked by Safe Switches.
- To get the protection on a dashboard or in voice control, reference the
  guarded wrapper (`switch.*_secured` for new installations) there instead of the original.
- Hiding originals only removes them from Home Assistant's entity pickers; it
  does not delete them or stop automations that already reference them.
- Voice assistants and third-party clients must be exposed to the wrapper, not
  the original switch, or they bypass the guard.

## Limitations

- Scope is limited to `switch.*` entities. Lights (`light.*`) are not supported.
- The original switch remains callable through direct service calls or API
  access; hiding it and updating dashboards/voice exposure is what prevents
  accidental use.
- Unlocking is global per wrapper, not per dashboard or per user.
- All wrappers lock on Home Assistant restart.
- Wrapper entities intentionally carry no area, device or label, so
  area/device/label-targeted automations never accidentally hit a locked wrapper
  instead of the original switch. The card resolves the room from the source
  entity instead.
- The bundled card needs the Home Assistant frontend integration.
- After updating the integration, hard-refresh the browser if an older card
  script was cached.

## Development

Tests use Python 3.14 with
[`pytest-homeassistant-custom-component`](https://github.com/MatthewFlamm/pytest-homeassistant-custom-component)
and Deno for the frontend helpers.

```bash
uv venv --python 3.14.2 .venv
uv pip install --python .venv/bin/python -r requirements_test.txt

.venv/bin/python -m pytest -q
.venv/bin/ruff check custom_components tests
.venv/bin/ruff format --check custom_components tests
deno test tests/frontend/card.test.js
```

The test harness currently pins Home Assistant 2026.10.4 through
`pytest-homeassistant-custom-component==0.13.375`; the integration itself
targets Home Assistant 2026.12.0+ and only uses APIs available there. The
`requirements_test.txt` pins `habluetooth==7.1.2` because newer releases are not
compatible with that harness.

Run the separate target smoke test and build the installation archive with

```bash
uv run --no-project --python 3.14.2 --with homeassistant==2026.12.3 python -m tests.smoke_target
python3 scripts/package.py
```

## License

MIT
