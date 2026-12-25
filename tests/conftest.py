"""Test fixtures for Safe Switches."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.safe_switches.const import (
    ATTR_MANAGED,
    CONF_ENTITIES,
    CONF_HIDE_SOURCES,
    DOMAIN,
    NAME,
)

pytest_plugins = ["pytest_homeassistant_custom_component"]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow Home Assistant to load custom integrations in all tests."""
    yield


@pytest.fixture
def add_source_switch(hass):
    """Add a fake source switch to the state machine and entity registry."""
    from homeassistant.helpers import entity_registry as er

    def _add(
        entity_id: str = "switch.plug",
        state: str = "off",
        name: str = "Plug",
        platform: str = "test",
    ) -> str:
        ent_reg = er.async_get(hass)
        domain, object_id = entity_id.split(".", 1)
        reg_entry = ent_reg.async_get(entity_id)
        if reg_entry is None:
            reg_entry = ent_reg.async_get_or_create(
                domain,
                platform,
                f"{platform}:{entity_id}",
                suggested_object_id=object_id,
            )
        actual_entity_id = reg_entry.entity_id
        hass.states.async_set(actual_entity_id, state, {"friendly_name": name})
        return actual_entity_id

    return _add


@pytest.fixture
def make_entry(hass):
    """Create and add a Safe Switches config entry."""

    def _make(
        entities: list[str],
        hide_sources: bool = True,
        entry_id: str = "safe_switches",
    ) -> MockConfigEntry:
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=NAME,
            entry_id=entry_id,
            data={},
            options={
                CONF_ENTITIES: entities,
                CONF_HIDE_SOURCES: hide_sources,
            },
        )
        entry.add_to_hass(hass)
        return entry

    return _make


@pytest.fixture
def guard_entities(hass):
    """Return the entity ids of all guard switches in the state machine."""

    def _get() -> list[str]:
        return [
            state.entity_id
            for state in hass.states.async_all("switch")
            if state.attributes.get(ATTR_MANAGED) is True
        ]

    return _get
