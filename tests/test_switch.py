"""Behaviour tests for the Safe Switches guard entities and services."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.safe_switches.const import (
    ATTR_LOCKED,
    ATTR_MANAGED,
    ATTR_SOURCE_ENTITY_ID,
    ATTR_UNLOCK_EXPIRES_AT,
    DOMAIN,
    SERVICE_LOCK,
    SERVICE_UNLOCK,
)


async def _setup_entry(hass: HomeAssistant, entry) -> None:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_guard_mirrors_source_and_is_locked_by_default(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """A guard mirrors its source, starts locked and hides the source."""
    plug = add_source_switch("switch.plug", state="off", name="Kühlschrank")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)

    guards = guard_entities()
    assert len(guards) == 1
    guard_id = guards[0]
    assert guard_id == "switch.plug_secured"
    guard = hass.states.get(guard_id)
    assert guard is not None
    assert guard.state == "off"
    assert guard.attributes[ATTR_MANAGED] is True
    assert guard.attributes[ATTR_SOURCE_ENTITY_ID] == plug
    assert guard.attributes[ATTR_LOCKED] is True
    assert guard.attributes[ATTR_UNLOCK_EXPIRES_AT] is None
    assert guard.attributes["friendly_name"] == "Kühlschrank (protected)"

    ent_reg = er.async_get(hass)
    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.INTEGRATION
    guard_entry = ent_reg.async_get(guard_id)
    assert guard_entry is not None
    assert guard_entry.area_id is None
    assert guard_entry.device_id is None

    hass.states.async_set(plug, "on", {"friendly_name": "Kühlschrank"})
    await hass.async_block_till_done()
    guard = hass.states.get(guard_id)
    assert guard.state == "on"

    hass.states.async_set(plug, "unavailable", {"friendly_name": "Kühlschrank"})
    await hass.async_block_till_done()
    assert hass.states.get(guard_id).state == "unavailable"


@pytest.mark.parametrize("old_id", ["plug_geschuetzt", "plug_protected", "my_fridge"])
async def test_existing_wrapper_keeps_id(
    hass, add_source_switch, make_entry, guard_entities, old_id
):
    """Simulate an upgrade with an existing registry entry."""
    source = add_source_switch("switch.plug")
    entry = make_entry([source])
    registry = er.async_get(hass)
    previous = registry.async_get_or_create(
        "switch", DOMAIN, source, suggested_object_id=old_id, config_entry=entry
    )
    await _setup_entry(hass, entry)
    assert guard_entities() == [f"switch.{old_id}"]
    assert registry.async_get(previous.entity_id).id == previous.id


async def test_locked_guard_rejects_switch_commands(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """Locked guards refuse turn_on, turn_off and toggle."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]

    for service in ("turn_on", "turn_off", "toggle"):
        with pytest.raises(ServiceValidationError) as exc_info:
            await hass.services.async_call(
                "switch",
                service,
                {"entity_id": guard_id},
                blocking=True,
            )
        assert exc_info.value.translation_key == "locked"


async def test_unlocked_guard_forwards_to_source(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """When released, switch commands reach the source switch."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]
    entity = hass.data[DOMAIN][entry.entry_id].entities[plug]

    await hass.services.async_call(
        DOMAIN, SERVICE_UNLOCK, {"entity_id": guard_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(guard_id).attributes[ATTR_LOCKED] is False

    with patch.object(entity, "_async_call_source", new=AsyncMock()) as forward:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": guard_id}, blocking=True
        )
        forward.assert_awaited_once_with("turn_on")
        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": guard_id}, blocking=True
        )
        forward.assert_awaited_with("turn_off")
        await hass.services.async_call(
            "switch", "toggle", {"entity_id": guard_id}, blocking=True
        )
        assert forward.await_count == 3

    hass.states.async_set(plug, "off", {"friendly_name": "Plug"})


async def test_timed_unlock_relocks_automatically(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """A timed release writes an expiry and relocks when it passes."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]

    await hass.services.async_call(
        DOMAIN,
        SERVICE_UNLOCK,
        {"entity_id": guard_id, "duration": 60},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(guard_id)
    assert state.attributes[ATTR_LOCKED] is False
    assert state.attributes[ATTR_UNLOCK_EXPIRES_AT] is not None

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
    await hass.async_block_till_done()
    state = hass.states.get(guard_id)
    assert state.attributes[ATTR_LOCKED] is True
    assert state.attributes[ATTR_UNLOCK_EXPIRES_AT] is None


async def test_lock_service_and_source_target(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """Services accept the source entity id and lock immediately."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]

    await hass.services.async_call(
        DOMAIN, SERVICE_UNLOCK, {"entity_id": plug}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(guard_id).attributes[ATTR_LOCKED] is False

    await hass.services.async_call(
        DOMAIN, SERVICE_LOCK, {"entity_id": plug}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(guard_id).attributes[ATTR_LOCKED] is True


async def test_service_without_guard_target_raises(
    hass: HomeAssistant, add_source_switch, make_entry
) -> None:
    """Targeting an unprotected switch raises a validation error."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    other = add_source_switch("switch.other", state="off", name="Other")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)

    with pytest.raises(ServiceValidationError) as exc_info:
        await hass.services.async_call(
            DOMAIN, SERVICE_LOCK, {"entity_id": other}, blocking=True
        )
    assert exc_info.value.translation_key == "no_protected_switch"


async def test_reload_locks_again(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """A reload of the entry resets guards to locked."""
    plug = add_source_switch("switch.plug", state="off", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]

    await hass.services.async_call(
        DOMAIN, SERVICE_UNLOCK, {"entity_id": guard_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(guard_id).attributes[ATTR_LOCKED] is False

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    guards = guard_entities()
    assert len(guards) == 1
    assert hass.states.get(guards[0]).attributes[ATTR_LOCKED] is True


async def test_hide_sources_can_be_disabled(
    hass: HomeAssistant, add_source_switch, make_entry
) -> None:
    """With hiding disabled the source stays visible."""
    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug], hide_sources=False)
    await _setup_entry(hass, entry)

    ent_reg = er.async_get(hass)
    assert ent_reg.async_get(plug).hidden_by is None


async def test_user_hidden_source_is_not_unhidden(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """A source hidden by the user keeps its USER hider."""
    plug = add_source_switch("switch.plug", name="Plug")
    ent_reg = er.async_get(hass)
    ent_reg.async_update_entity(plug, hidden_by=er.RegistryEntryHider.USER)
    entry = make_entry([plug])
    await _setup_entry(hass, entry)

    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.USER
    assert len(guard_entities()) == 1

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.USER


async def test_removing_entry_restores_source_visibility(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """Removing the integration unhides sources hidden by the integration."""
    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    ent_reg = er.async_get(hass)
    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.INTEGRATION

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert ent_reg.async_get(plug).hidden_by is None
    assert guard_entities() == []


async def test_unavailable_source_keeps_metadata_and_rejects_forwarding(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """An unavailable source keeps guard attributes but cannot be switched."""
    plug = add_source_switch("switch.plug", state="unavailable", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    guard_id = guard_entities()[0]
    guard = hass.states.get(guard_id)

    assert guard.state == "unavailable"
    assert guard.attributes[ATTR_MANAGED] is True
    assert guard.attributes[ATTR_SOURCE_ENTITY_ID] == plug
    assert guard.attributes[ATTR_LOCKED] is True

    await hass.services.async_call(
        DOMAIN, SERVICE_UNLOCK, {"entity_id": guard_id}, blocking=True
    )
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError) as exc_info:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": guard_id}, blocking=True
        )
    assert exc_info.value.translation_key == "source_unavailable"


async def test_unload_restores_sources_and_setup_hides_again(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """Unloading restores visibility; setting up again hides the source."""
    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)
    ent_reg = er.async_get(hass)
    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.INTEGRATION

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert guard_entities() == []
    assert ent_reg.async_get(plug).hidden_by is None

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert ent_reg.async_get(plug).hidden_by == er.RegistryEntryHider.INTEGRATION
    assert len(guard_entities()) == 1


async def test_frontend_card_is_registered(
    hass: HomeAssistant, add_source_switch, make_entry
) -> None:
    """The bundled card script is registered as an extra frontend module."""
    from custom_components.safe_switches.const import DATA_FRONTEND_REGISTERED

    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug])
    await _setup_entry(hass, entry)

    assert hass.data.get(DATA_FRONTEND_REGISTERED) is True


async def test_missing_source_creates_repair_issue(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """A protected source that no longer exists yields a repair issue."""
    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug, "switch.missing"])
    await _setup_entry(hass, entry)

    issue_reg = ir.async_get(hass)
    issue_id = "source_missing_switch.missing"
    assert issue_reg.async_get_issue(DOMAIN, issue_id) is not None
    missing_guard = next(
        state
        for state in hass.states.async_all("switch")
        if state.attributes.get(ATTR_SOURCE_ENTITY_ID) == "switch.missing"
    )
    assert missing_guard.state == "unavailable"

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "entities": [plug],
            "hide_sources": True,
        },
    )
    await hass.async_block_till_done()
    assert issue_reg.async_get_issue(DOMAIN, issue_id) is None
    assert len(guard_entities()) == 1


async def test_once_and_late_timer(hass, add_source_switch, make_entry):
    source = add_source_switch("switch.fridge")
    entry = make_entry([source])
    await _setup_entry(hass, entry)
    guard = hass.data[DOMAIN][entry.entry_id].entities[source]
    await hass.services.async_call(
        DOMAIN, SERVICE_UNLOCK, {"entity_id": source, "once": True}, blocking=True
    )
    with patch.object(guard, "_async_call_source", new=AsyncMock()) as forward:
        await guard.async_turn_on()
        with pytest.raises(ServiceValidationError):
            await guard.async_turn_on()
        guard.unlock(10)
        with (
            patch.object(
                dt_util, "utcnow", return_value=dt_util.utcnow() + timedelta(seconds=11)
            ),
            pytest.raises(ServiceValidationError),
        ):
            await guard.async_turn_off()
        forward.assert_awaited_once_with("turn_on")


async def test_foreign_hidden(hass, add_source_switch, make_entry):
    source = add_source_switch("switch.fridge")
    registry = er.async_get(hass)
    registry.async_update_entity(source, hidden_by=er.RegistryEntryHider.INTEGRATION)
    entry = make_entry([source])
    await _setup_entry(hass, entry)
    await hass.config_entries.async_remove(entry.entry_id)
    assert registry.async_get(source).hidden_by == er.RegistryEntryHider.INTEGRATION


async def test_rename_keeps_wrapper(
    hass, add_source_switch, make_entry, guard_entities
):
    source = add_source_switch("switch.fridge")
    entry = make_entry([source])
    await _setup_entry(hass, entry)
    before = guard_entities()
    er.async_get(hass).async_update_entity(source, new_entity_id="switch.cold")
    await hass.async_block_till_done()
    assert entry.options["entities"] == ["switch.cold"]
    assert before == guard_entities()
    assert hass.states.get(before[0]).attributes[ATTR_SOURCE_ENTITY_ID] == "switch.cold"


async def test_direction_rule_flow(hass, add_source_switch, make_entry):
    source = add_source_switch("switch.fridge", state="off")
    entry = make_entry([source])
    await _setup_entry(hass, entry)
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    for data in [
        {"entities": [source], "hide_sources": True, "edit_rule": True},
        {"source": source},
        {"direction": "turn_off", "once": True, "seconds": 60},
    ]:
        result = await flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    guard = hass.data[DOMAIN][entry.entry_id].entities[source]
    with patch.object(guard, "_async_call_source", new=AsyncMock()) as forward:
        await guard.async_toggle()
        forward.assert_awaited_once_with("turn_on")
        with pytest.raises(ServiceValidationError):
            await guard.async_turn_off()
        guard.unlock()
        await guard.async_turn_off()
        with pytest.raises(ServiceValidationError):
            await guard.async_turn_off()


async def test_replacement_is_not_adopted(
    hass, add_source_switch, make_entry, guard_entities
):
    source = add_source_switch("switch.fridge")
    entry = make_entry([source])
    await _setup_entry(hass, entry)
    registry = er.async_get(hass)
    assert registry.async_get(source).id in entry.data["hidden"]
    registry.async_remove(source)
    hass.states.async_remove(source)
    await hass.async_block_till_done()
    assert entry.data["hidden"] == []
    replacement = registry.async_get_or_create(
        "switch", "demo", "replacement", suggested_object_id="fridge"
    )
    assert replacement.entity_id == source
    hass.states.async_set(source, "on")
    await hass.async_block_till_done()
    assert registry.async_get(source).hidden_by is None
    assert hass.states.get(guard_entities()[0]).state == "unavailable"
    guard = hass.data[DOMAIN][entry.entry_id].entities[source]
    guard.unlock()
    with pytest.raises(ServiceValidationError):
        await guard.async_turn_off()
