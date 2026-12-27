"""Config and options flow tests for Safe Switches."""

from __future__ import annotations

import pytest
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import entity_registry as er

from custom_components.safe_switches.config_flow import (
    _entity_selector_config,
    _validate_entities,
)
from custom_components.safe_switches.const import (
    CONF_ENTITIES,
    CONF_HIDE_SOURCES,
    DOMAIN,
)


async def test_config_flow_creates_entry(
    hass: HomeAssistant, add_source_switch
) -> None:
    """The initial flow stores the selected switches and hide option."""
    plug = add_source_switch("switch.plug", name="Kühlschrank")

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_ENTITIES: [plug], CONF_HIDE_SOURCES: False},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {
        CONF_ENTITIES: [plug],
        CONF_HIDE_SOURCES: False,
    }


async def test_config_flow_validates_selection(
    hass: HomeAssistant, add_source_switch
) -> None:
    """An empty selection yields a form error; the helper rejects invalid ids."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_ENTITIES: [], CONF_HIDE_SOURCES: True},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_ENTITIES: "no_entities"}

    ent_reg = er.async_get(hass)
    guard = ent_reg.async_get_or_create(
        "switch",
        DOMAIN,
        "switch.plug",
        suggested_object_id="plug_geschuetzt",
    )
    assert _validate_entities(hass, []) == {CONF_ENTITIES: "no_entities"}
    assert _validate_entities(hass, ["light.lamp"]) == {CONF_ENTITIES: "invalid_domain"}
    assert _validate_entities(hass, ["switch.unknown"]) == {
        CONF_ENTITIES: "unknown_entity"
    }
    assert _validate_entities(hass, [guard.entity_id]) == {
        CONF_ENTITIES: "cannot_protect_own_entity"
    }


async def test_entity_selector_excludes_config_diagnostic_and_guards(
    hass: HomeAssistant, add_source_switch
) -> None:
    """The picker hides config/diagnostic switches and own guard entities."""
    normal = add_source_switch("switch.normal", name="Normal")
    config_entity = add_source_switch("switch.config", name="Config")
    diagnostic = add_source_switch("switch.diagnostic", name="Diagnostic")
    ent_reg = er.async_get(hass)
    ent_reg.async_update_entity(config_entity, entity_category=EntityCategory.CONFIG)
    ent_reg.async_update_entity(diagnostic, entity_category=EntityCategory.DIAGNOSTIC)
    guard = ent_reg.async_get_or_create(
        "switch",
        DOMAIN,
        "switch.normal",
        suggested_object_id="normal_geschuetzt",
    )

    config = _entity_selector_config(hass)
    assert normal not in config["exclude_entities"]
    assert config_entity in config["exclude_entities"]
    assert diagnostic in config["exclude_entities"]
    assert guard.entity_id in config["exclude_entities"]

    keep_config = _entity_selector_config(hass, [config_entity])
    assert config_entity not in keep_config["exclude_entities"]
    assert diagnostic in keep_config["exclude_entities"]
    assert guard.entity_id in keep_config["exclude_entities"]


async def test_options_flow_adds_and_removes_switches(
    hass: HomeAssistant, add_source_switch, make_entry, guard_entities
) -> None:
    """Options flow updates protections and restores removed source visibility."""
    kitchen = add_source_switch("switch.kitchen", name="Küche")
    office = add_source_switch("switch.office", name="Büro")
    entry = make_entry([kitchen, office])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    ent_reg = er.async_get(hass)
    assert ent_reg.async_get(office).hidden_by == er.RegistryEntryHider.INTEGRATION
    assert len(guard_entities()) == 2

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_ENTITIES: [kitchen], CONF_HIDE_SOURCES: False},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options == {
        CONF_ENTITIES: [kitchen],
        CONF_HIDE_SOURCES: False,
    }
    assert ent_reg.async_get(kitchen).hidden_by is None
    assert ent_reg.async_get(office).hidden_by is None
    assert len(guard_entities()) == 1
    wrappers = er.async_entries_for_config_entry(ent_reg, entry.entry_id)
    assert [w.unique_id for w in wrappers if w.platform == DOMAIN] == [kitchen]


async def test_options_flow_rejects_own_guard(
    hass: HomeAssistant, add_source_switch, make_entry
) -> None:
    """The options flow selector excludes the integration's own guards."""
    plug = add_source_switch("switch.plug", name="Plug")
    entry = make_entry([plug])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    ent_reg = er.async_get(hass)
    guard = next(
        reg_entry.entity_id
        for reg_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if reg_entry.platform == DOMAIN
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"],
            {CONF_ENTITIES: [guard], CONF_HIDE_SOURCES: True},
        )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_ENTITIES: [], CONF_HIDE_SOURCES: True},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_ENTITIES] == []
    assert ent_reg.async_get(guard) is None
    assert ent_reg.async_get(plug).hidden_by is None
