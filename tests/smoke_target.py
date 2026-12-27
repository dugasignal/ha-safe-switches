"""Exercise guard commands against the target HA package without pytest plugins."""

import asyncio
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from homeassistant.config_entries import ConfigEntries
from homeassistant.const import __version__ as ha_version
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from custom_components.safe_switches import config_flow, switch
from custom_components.safe_switches.management import register_management
from custom_components.safe_switches.registry import label_sources


async def main():
    assert ha_version == "2026.12.3"
    assert config_flow.SafeSwitchesConfigFlow.VERSION == 1
    with TemporaryDirectory() as directory:
        hass = HomeAssistant(directory)
        hass.config_entries = ConfigEntries(hass, {})
        await hass.config_entries.async_initialize()
        register_management(hass)
        dr.async_setup(hass)
        await dr.async_load(hass, load_empty=True)
        await lr.async_load(hass, load_empty=True)
        await er.async_load(hass, load_empty=True)
        label = lr.async_get(hass).async_create("Safe Switches")
        registry = er.async_get(hass)
        item = registry.async_get_or_create("switch", "demo", "test")
        options = {"label": label.label_id}
        registry.async_update_entity(item.entity_id, labels={label.label_id})
        assert label_sources(hass, options) == [item.entity_id]
        registry.async_update_entity(item.entity_id, labels=set())
        assert not label_sources(hass, options)
        print("Management registration and label selection passed on", ha_version)
        source = "switch.fridge"
        hass.states.async_set(source, "on")
        guard = switch.SafeSwitchEntity(
            hass, source, SimpleNamespace(data={}, options={})
        )
        guard.hass = hass
        calls = []

        async def record(call):
            calls.append(call.data["entity_id"])

        hass.services.async_register("switch", "turn_off", record)
        guard.unlock(60, once=True)
        await guard.async_turn_off()
        try:
            await guard.async_turn_off()
        except ServiceValidationError as exc:
            assert exc.translation_key == "locked"
        else:
            raise AssertionError("Second command was allowed")
        assert calls == [source]
        print("Single-use guard passed on", ha_version)


if __name__ == "__main__":
    asyncio.run(main())
