# Safe Switches

<!-- ha-marketplace:exclude-start -->
<p align="center">
  <a href="https://github.com/dugasignal/ha-safe-switches/releases/latest"><img src="https://img.shields.io/github/v/release/dugasignal/ha-safe-switches?label=release&amp;color=ec7435&amp;style=flat-square" alt="Latest release"></a>
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&amp;repository=ha-safe-switches&amp;category=integration"><img src="https://img.shields.io/badge/Marketplace%20%28formerly%20HACS%29-Default-41bdf5?style=flat-square" alt="Open Safe Switches in Marketplace"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-77b300?style=flat-square" alt="MIT"></a>
</p>

<p align="center">
  <a href="https://ko-fi.com/nocci"><img src="https://ko-fi.com/img/githubbutton_sm.svg" height="30" alt="Support on Ko-fi"></a>
  <a href="https://liberapay.com/nocci/donate"><img src="https://liberapay.com/assets/widgets/donate.svg" height="30" alt="Donate via Liberapay"></a>
</p>
<!-- ha-marketplace:exclude-end -->

[Deutsch](README.de.md) · [Release notes](CHANGELOG.md)

Safe Switches adds a protected copy of a Home Assistant switch. You can keep a
fridge plug on your dashboard and require a separate step before turning it off.
Turning it back on can stay unrestricted.

Use the protected switch on dashboards and expose it to voice assistants.
Automations, scripts and scenes can keep using the original switch.
Anyone who can control the original can still switch it directly.

<!-- ha-marketplace:exclude-start -->
[![Open Safe Switches in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&repository=ha-safe-switches&category=integration)
<!-- ha-marketplace:exclude-end -->

![Kitchen dashboard with a locked fridge and a timed release for the coffee machine](docs/card-en.png)

Requires Home Assistant 2026.12.0 or later with the standard frontend and HTTP
integrations. Safe Switches supports `switch` entities only.

<!-- ha-marketplace:exclude-start -->
## Installation

[Open Safe Switches in the Home Assistant Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=dugasignal&repository=ha-safe-switches&category=integration)

Search for **Safe Switches** in **Settings → Marketplace** or in HACS and
install the integration. If it doesn't appear in search yet, select **Add from
link** in the Marketplace and enter `https://github.com/dugasignal/ha-safe-switches`.

For manual installation, copy the `custom_components/safe_switches` directory
from the release into `/config/custom_components/`.

Restart Home Assistant after installation.
<!-- ha-marketplace:exclude-end -->

## Set up a switch

1. Go to **Settings → Devices & services → Add integration → Safe Switches**.
2. Select the original switches. By default, Safe Switches hides them in entity
   pickers. This does not change existing dashboard cards or voice exposure.
3. Edit your dashboard and choose **Add card → By card → Safe Switches**.
   If the card is missing, reload the browser tab. The integration registers
   the card automatically.

For `switch.fridge`, the suggested ID is `switch.fridge_secured`. The protected
switch mirrors the original's state, availability, icon and device class.
Locking it leaves the power state unchanged.

## Manage switches on the dashboard

Administrators can open the gear menu to search registered switches by name,
entity ID or area. This list covers the whole integration regardless of card
filters. Select **Manual** and save to protect a switch. Use the sliders beside
a switch to edit its direction, single-use setting, duration and visibility.
The global visibility setting applies unless overridden. Originals hidden by
a user or another integration stay hidden.

### Select switches by label

Create a label such as “Safe Switches” in Home Assistant and select it under
**Devices & services → Safe Switches → Configure**. The manual list can be
empty when a label is selected. Assign the label to original switch entities
in Home Assistant or in the card's management dialog.

Existing assignments count too. Device and area labels do not apply. Automatic
selection skips disabled, diagnostic and configuration entities and the
protected copies themselves.

A switch stays protected while either checkbox is selected. Clearing **Label**
removes the assignment in Home Assistant and leaves other labels intact.
Clear both boxes and confirm to remove the protected copy and its rule.

Changes to membership or rules reload Safe Switches and end all active releases.
No Home Assistant restart is needed.

## Protect only the off command

Open **Configure → Edit a protection rule**, select the fridge and choose
**Turn off**. Enable single use and set the duration to 60 seconds.

Press **Release** on the card. You now have one minute to turn the fridge off.
The first protected command uses up the release even if the device fails.
Turning the fridge on remains possible while locked.

By default, both directions are protected. A toggle follows the current state.
Releases apply to all users and dashboards. Restarting Home Assistant or saving
integration options locks all protected switches.

## Dashboard card

The card waits for Home Assistant's entity registry and displays only switches
registered by Safe Switches. It groups switches by the area of the source
entity or its device.
Switches without an area appear last. Select a name to open the protected
entity's details. The visual editor and YAML support the same options.

```yaml
type: custom:safe-switches-card
title: Kitchen
areas: [kitchen]
unlock_duration: 300
confirm: true
compact: false
```

| Option | Default | Effect |
| --- | --- | --- |
| `title` | Localized title | Sets the card heading. |
| `areas` | All | Filters by area ID. |
| `entities` | All | Filters by original or protected entity ID. Both filters apply together. |
| `compact` | `false` | Reduces spacing. |
| `confirm` | `false` | Asks before switching from this card. |
| `unlock_duration` | `300` | Release time in seconds. Use `0` or `null` for no timer. |

A positive duration in a switch rule overrides the card default. A rule value
of zero uses the card default. The menu offers single use, preset times and
release without a timer. **Lock visible switches** affects only the filtered list.

## Actions

### `safe_switches.unlock`

This example allows one protected command for up to a minute.

```yaml
action: safe_switches.unlock
target:
  entity_id: switch.fridge_secured
data:
  once: true
  duration: 60
```

| Field | Required | Description |
| --- | --- | --- |
| `once` | no | Set true for one protected command. A configured single-use rule always applies. |
| `duration` | no | Seconds until the wrapper locks again, `1`–`86400`. Omit for permanent release until manual lock or restart. |

### `safe_switches.lock`

Relocks the targeted wrappers immediately.

Both actions accept the original or protected entity ID. Device, area and
label targets work when they include a protected source. The protected copy
does not inherit these assignments, so existing area automations still reach
the original. An action raises an error if no protected switch matches.

## Upgrades and removal

Existing IDs stay unchanged on upgrade, including manual renames. Registered
sources follow entity ID changes. If a repair reports a missing source and a
replacement uses the same ID, remove the old selection and save before adding
the replacement. You can save an empty selection in the integration options.

Removing a selection removes its protected copy. Safe Switches restores only
originals it recorded hiding. Check previously hidden entities manually after
upgrading from 0.1.0, which did not store that information.

## Report a bug or suggest a change

For suspected vulnerabilities, email [reports@devnoc.de](mailto:reports@devnoc.de)
privately. See the [security policy](https://github.com/dugasignal/ha-safe-switches/security/policy).

Check the [GitHub issues](https://github.com/dugasignal/ha-safe-switches/issues)
and [Forgejo issues](https://devnoc.de/nocci/ha-safe-switches/issues) first.
If someone has reported the same problem, add any new details there.
Otherwise, open **one** issue on [GitHub](https://github.com/dugasignal/ha-safe-switches/issues/new/choose)
or [Forgejo](https://devnoc.de/nocci/ha-safe-switches/issues/new/choose).
English and German are both welcome.

For a **bug report**, include both versions (Home Assistant Core and Safe
Switches), what you did, what you expected and what happened. Mention whether
you used the original switch or its protected copy. Share only relevant excerpts
and remove private details, passwords and tokens.

For a **feature request**, describe a concrete situation and how you would
like Safe Switches to behave.

<!-- ha-marketplace:exclude-start -->
## Development

The [Forgejo repository](https://devnoc.de/nocci/ha-safe-switches) is the
source of truth. GitHub checks for updates to main and version tags twice
an hour. Workflow changes may require a direct push to the mirror.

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
uvx playwright@1.66.1 install chromium --only-shell
uv run --no-project --with playwright==1.66.1 python tests/frontend/dialog.py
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
<!-- ha-marketplace:exclude-end -->
