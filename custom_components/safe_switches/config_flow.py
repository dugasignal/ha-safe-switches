"""Config and options flow for Safe Switches."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    LabelSelector,
    NumberSelector,
    SelectSelector,
)

from .const import CONF_ENTITIES, CONF_HIDE_SOURCES, DOMAIN, NAME
from .registry import (
    async_delete_source_issue,
    async_restore_source_visibility,
    label_sources,
    protected_sources,
)


def _entity_selector_config(
    hass: HomeAssistant,
    keep_entities: list[str] | None = None,
) -> dict[str, Any]:
    """Return the switch selector config without config/diagnostic entities.

    Entities that are already protected are kept selectable so existing
    selections remain valid when editing the options.
    """
    ent_reg = er.async_get(hass)
    keep = set(keep_entities or [])
    exclude_entities: list[str] = []
    for reg_entry in ent_reg.entities.values():
        if not reg_entry.entity_id.startswith("switch."):
            continue
        if reg_entry.platform == DOMAIN or (
            reg_entry.entity_category
            in (EntityCategory.CONFIG, EntityCategory.DIAGNOSTIC)
            and reg_entry.entity_id not in keep
        ):
            exclude_entities.append(reg_entry.entity_id)

    return {
        "domain": "switch",
        "multiple": True,
        "reorder": True,
        "exclude_entities": sorted(exclude_entities),
    }


def _normalise_entities(value: Any) -> list[str]:
    """Return a de-duplicated list of selected entity ids."""
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, list):
        values = value
    else:
        values = []
    return list(dict.fromkeys(str(item) for item in values if item))


def _validate_entities(hass: HomeAssistant, entities: list[str]) -> dict[str, str]:
    """Validate selected entity ids and return form errors."""
    if not entities:
        return {CONF_ENTITIES: "no_entities"}

    ent_reg = er.async_get(hass)
    for entity_id in entities:
        if not entity_id.startswith("switch."):
            return {CONF_ENTITIES: "invalid_domain"}
        reg_entry = ent_reg.async_get(entity_id)
        if reg_entry is None and hass.states.get(entity_id) is None:
            return {CONF_ENTITIES: "unknown_entity"}
        if reg_entry is not None and reg_entry.platform == DOMAIN:
            return {CONF_ENTITIES: "cannot_protect_own_entity"}
    return {}


def _validate_selection(hass, entities, values, *, allow_empty=False):
    label = values.get("label")
    if label and not lr.async_get(hass).async_get_label(label):
        return {"label": "unknown_label"}
    if not entities and (label or allow_empty):
        return {}
    return _validate_entities(hass, entities)


def _existing_entities(hass: HomeAssistant, entities: list[str]) -> list[str]:
    """Keep only selected entities that still exist."""
    ent_reg = er.async_get(hass)
    return [
        entity_id
        for entity_id in entities
        if ent_reg.async_get(entity_id) is not None
        or hass.states.get(entity_id) is not None
    ]


class SafeSwitchesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of Safe Switches."""

    VERSION = 1

    async def async_step_user(
        self, user_input: Mapping[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick the switches to protect."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        if user_input is not None:
            entities = _normalise_entities(user_input.get(CONF_ENTITIES))
            errors = _validate_selection(self.hass, entities, user_input)
            if not errors:
                return self.async_create_entry(
                    title=NAME,
                    data={},
                    options={
                        **(
                            {"label": user_input["label"]}
                            if user_input.get("label")
                            else {}
                        ),
                        CONF_ENTITIES: entities,
                        CONF_HIDE_SOURCES: bool(
                            user_input.get(CONF_HIDE_SOURCES, True)
                        ),
                    },
                )

        defaults = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        "label", description={"suggested_value": defaults.get("label")}
                    ): LabelSelector(),
                    vol.Optional(
                        CONF_ENTITIES,
                        default=defaults.get(CONF_ENTITIES, []),
                    ): EntitySelector(_entity_selector_config(self.hass)),
                    vol.Required(
                        CONF_HIDE_SOURCES,
                        default=defaults.get(CONF_HIDE_SOURCES, True),
                    ): BooleanSelector(),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SafeSwitchesOptionsFlow:
        """Create the options flow."""
        return SafeSwitchesOptionsFlow()


class SafeSwitchesOptionsFlow(OptionsFlowWithReload):
    """Manage which switches are protected."""

    def _selection(self):
        entry = self.config_entry
        return (
            entry.options,
            entry.data.get("refs"),
            label_sources(self.hass, entry.options),
        )

    async def async_step_init(
        self, user_input: Mapping[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user change the protected switches and visibility option."""
        current = self.config_entry.options
        errors: dict[str, str] = {}
        if user_input is None:
            self.initial_selection = self._selection()

        if user_input is not None:
            entities = _normalise_entities(user_input.get(CONF_ENTITIES))
            errors = _validate_selection(
                self.hass, entities, user_input, allow_empty=True
            )
            if not errors:
                self.pending = {
                    CONF_ENTITIES: entities,
                    CONF_HIDE_SOURCES: bool(user_input.get(CONF_HIDE_SOURCES, True)),
                }
                if user_input.get("label"):
                    self.pending["label"] = user_input["label"]
                self.targets = list(
                    dict.fromkeys(entities + label_sources(self.hass, self.pending))
                )
                rules = {
                    k: dict(v)
                    for k, v in current.get("rules", {}).items()
                    if k in self.targets
                }
                if rules:
                    self.pending["rules"] = rules
                if user_input.get("edit_rule") and self.targets:
                    return await self.async_step_rule()
                return self.finish()

        defaults = user_input or {
            "label": current.get("label"),
            CONF_ENTITIES: _existing_entities(
                self.hass, list(current.get(CONF_ENTITIES, []))
            ),
            CONF_HIDE_SOURCES: bool(current.get(CONF_HIDE_SOURCES, True)),
        }
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional("edit_rule", default=False): BooleanSelector(),
                    vol.Optional(
                        "label", description={"suggested_value": defaults.get("label")}
                    ): LabelSelector(),
                    vol.Optional(
                        CONF_ENTITIES,
                        default=defaults.get(CONF_ENTITIES, []),
                    ): EntitySelector(
                        _entity_selector_config(
                            self.hass, current.get(CONF_ENTITIES, [])
                        )
                    ),
                    vol.Required(
                        CONF_HIDE_SOURCES,
                        default=defaults.get(CONF_HIDE_SOURCES, True),
                    ): BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_rule(self, user_input=None):
        if user_input is not None:
            self.selected = user_input["source"]
            return await self.async_step_settings()
        return self.async_show_form(
            step_id="rule",
            data_schema=vol.Schema(
                {vol.Required("source"): SelectSelector({"options": self.targets})}
            ),
        )

    async def async_step_settings(self, user_input=None):
        if user_input is not None:
            self.pending.setdefault("rules", {}).setdefault(self.selected, {}).update(
                user_input
            )
            return self.finish()
        rule = self.pending.get("rules", {}).get(self.selected, {})
        return self.async_show_form(
            step_id="settings",
            description_placeholders={"source": self.selected},
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "direction", default=rule.get("direction", "both")
                    ): SelectSelector(
                        {
                            "options": ["both", "turn_on", "turn_off"],
                            "translation_key": "direction",
                        }
                    ),
                    vol.Required(
                        "once", default=rule.get("once", False)
                    ): BooleanSelector(),
                    vol.Required(
                        "seconds", default=rule.get("seconds", 0)
                    ): NumberSelector(
                        {"min": 0, "max": 86400, "step": 1, "mode": "box"}
                    ),
                }
            ),
        )

    def finish(self):
        # A dashboard editor or registry change may have updated the selection
        # while the user was stepping through the options forms.
        if self._selection() != self.initial_selection or set(self.targets) != (
            set(self.pending[CONF_ENTITIES])
            | set(label_sources(self.hass, self.pending))
        ):
            return self.async_abort(reason="selection_changed")
        for source in set(protected_sources(self.config_entry)) - set(self.targets):
            async_restore_source_visibility(self.hass, self.config_entry, source)
            async_delete_source_issue(self.hass, source)
        return self.async_create_entry(data=self.pending)
