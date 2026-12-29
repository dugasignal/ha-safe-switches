# Release notes

## 1.1.2 · 2026-12-29

- Open documentation and issue reports on GitHub from Home Assistant and the card.
- Restrict the card to switches registered by Safe Switches and validate release
  durations before rendering them. The card waits for the entity registry at startup.
- Reload saved settings after a failed dashboard edit. If a change was only
  partly saved, reopen the editor and check the label and protection rule.
- Pin CI actions and container images. Run HACS validation only on GitHub.

## 1.1.1 · 2026-12-27

- Remove the last protected switch in the integration options without reinstalling.
- Clear obsolete visibility records when a source is deleted.
- Clarify the direction selector in the dashboard editor.
- Run the full test suite nightly and cover the editor and its WebSocket command.

## 1.1.0 · 2026-12-27

- Select an optional Home Assistant entity label alongside manual selections.
- Manage registered switches and edit individual rules from the card as an administrator.
- Override source visibility per switch. Changing protection settings ends all active releases.

## 1.0.1

New wrappers default to the source entity ID plus `_secured` in every language.
Existing wrapper IDs, including manual renames, remain unchanged on upgrade.

## 1.0.0 · 2026-12-25

- Choose which direction to guard, allow one protected command and set a preferred card duration per switch.
- Check expiration before forwarding commands. Track registered sources across renames and reject replacements with a different registry ID.
- Add a visual card editor, filters, compact layout, confirmation, progress and locking of visible switches.
- Localize wrapper names and provide English and German setup guides.

### Upgrade from 0.1.0

Check previously hidden entities manually. Safe Switches now restores only sources it recorded hiding itself. Existing rules default to protecting both directions. Reloading locks all wrappers. Refresh the browser after updating.

## 0.1.0

Initial guarded switches, lock and unlock services, UI configuration and bundled card.
