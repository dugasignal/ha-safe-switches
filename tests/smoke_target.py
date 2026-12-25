"""Exercise guard commands against the target HA package without pytest plugins."""

import asyncio
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from homeassistant.const import __version__ as ha_version
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.safe_switches import config_flow, switch


async def main():
    assert ha_version == "2026.12.3"
    assert config_flow.SafeSwitchesConfigFlow.VERSION == 1
    with TemporaryDirectory() as directory:
        hass = HomeAssistant(directory)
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
