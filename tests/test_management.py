"""Label lifecycle and dashboard configuration."""

from unittest.mock import Mock, patch

import pytest
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from custom_components.safe_switches.management import manage


async def test_label_only(hass, add_source_switch, guard_entities):
    source = add_source_switch("switch.fridge")
    registry = er.async_get(hass)
    labels = lr.async_get(hass)
    label = labels.async_create("Safe Switches").label_id
    flow = hass.config_entries.flow
    result = await flow.async_init("safe_switches", context={"source": "user"})
    result = await flow.async_configure(
        result["flow_id"], {"label": label, "hide_sources": True}
    )
    entry = result["result"]
    await hass.async_block_till_done()
    assert not guard_entities()
    registry.async_update_entity(source, labels={label})
    await hass.async_block_till_done()
    assert guard_entities() == ["switch.fridge_secured"]
    assert entry.options["entities"] == []
    assert registry.async_get(source).hidden_by
    assert await hass.config_entries.async_reload(entry.entry_id)
    registry.async_update_entity(guard_entities()[0], labels={label})
    await hass.async_block_till_done()
    assert len(guard_entities()) == 1
    registry.async_update_entity(source, labels=set())
    await hass.async_block_till_done()
    assert not guard_entities()
    assert registry.async_get(source).hidden_by is None
    labels.async_delete(label)
    await hass.async_block_till_done()
    assert "label" not in entry.options
    assert not guard_entities()


async def test_card_admin(
    hass, add_source_switch, make_entry, guard_entities, hass_ws_client
):
    source = add_source_switch("switch.fridge")
    other = add_source_switch("switch.server")
    registry = er.async_get(hass)
    labels = lr.async_get(hass)
    unrelated = labels.async_create("Other").label_id
    registry.async_update_entity(other, labels={unrelated})
    label = labels.async_create("Safe").label_id
    entry = make_entry([source])
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "label": label}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client()
    ids = iter(range(1, 20))

    async def request(**args):
        await client.send_json(
            {"id": next(ids), "type": "safe_switches/manage", **args}
        )
        return await client.receive_json()

    initial = (await request())["result"]
    assert set(initial["items"]) == {source, other}

    def change(data, key, **values):
        before = data["items"][key]
        return {
            "source": key,
            "before": before,
            **{k: v for k, v in before.items() if k != "ref"},
            **values,
        }

    changes = [
        change(initial, source, labeled=True, once=True, hide=False),
        change(initial, other, labeled=True, direction="turn_off", seconds=60),
    ]
    invalid = {**changes[1], "source": guard_entities()[0]}
    rejected = await request(label=label, changes=[changes[0], invalid])
    assert rejected["error"]["code"] == "stale"
    assert not registry.async_get(source).labels
    assert "rules" not in entry.options
    options = hass.config_entries.options
    dialog = await options.async_init(entry.entry_id)
    assert (await request(label=label, changes=changes))["success"]
    await hass.async_block_till_done()
    result = await options.async_configure(
        dialog["flow_id"], {"entities": [source], "hide_sources": True}
    )
    assert result["reason"] == "selection_changed"
    assert len(guard_entities()) == 2
    assert registry.async_get(other).labels == {unrelated, label}
    assert registry.async_get(source).hidden_by is None
    assert entry.options["rules"][other]["direction"] == "turn_off"
    assert (await request(label=label, changes=changes))["error"]["code"] == "stale"
    updated = (await request())["result"]
    assert (
        await request(label=label, changes=[change(updated, other, labeled=False)])
    )["success"]
    await hass.async_block_till_done()
    assert registry.async_get(other).labels == {unrelated}
    assert registry.async_get(other).hidden_by is None
    labels.async_delete(label)
    await hass.async_block_till_done()
    assert guard_entities() == ["switch.fridge_secured"]
    assert entry.options["rules"][source]["once"]
    current = (await request())["result"]
    assert current["label"] is None
    assert (await request(changes=[change(current, source, manual=False)]))["success"]
    await hass.async_block_till_done()
    assert not guard_entities()
    current = (await request())["result"]
    assert (await request(changes=[change(current, other, manual=True)]))["success"]
    await hass.async_block_till_done()
    assert guard_entities() == ["switch.server_secured"]
    assert registry.async_get(other).hidden_by == er.RegistryEntryHider.INTEGRATION


def test_non_admin_denied():
    connection = Mock()
    connection.user.is_admin = False
    with pytest.raises(Unauthorized):
        manage(None, connection, {"id": 1})


async def test_edit_existing_rule_reloads_without_losing_visibility(
    hass, add_source_switch, make_entry
):
    source = add_source_switch("switch.plug")
    entry = make_entry([source])
    rule = {"direction": "both", "seconds": 0, "once": False, "hide": False}
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "rules": {source: rule}}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    for data in (
        {"entities": [source], "hide_sources": True, "edit_rule": True},
        {"source": source},
        {"direction": "turn_off", "seconds": 90, "once": True},
    ):
        result = await flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    entity = hass.data["safe_switches"][entry.entry_id].entities[source]
    assert entity.rule == {
        "direction": "turn_off",
        "seconds": 90,
        "once": True,
        "hide": False,
    }
    assert rule["direction"] == "both"
    assert er.async_get(hass).async_get(source).hidden_by is None


async def test_manual_to_label_preserves_rule(
    hass, add_source_switch, make_entry, guard_entities
):
    source = add_source_switch("switch.lamp")
    label = lr.async_get(hass).async_create("Safe").label_id
    registry = er.async_get(hass)
    registry.async_update_entity(source, labels={label})
    entry = make_entry([source])
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "rules": {source: {"once": True}}}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    old = registry.async_get(guard_entities()[0])
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    await flow.async_configure(
        result["flow_id"], {"entities": [], "label": label, "hide_sources": True}
    )
    await hass.async_block_till_done()
    assert entry.options["entities"] == []
    assert entry.options["rules"][source]["once"]
    assert registry.async_get(guard_entities()[0]).id == old.id
    registry.async_update_entity(source, new_entity_id="switch.lamp2")
    await hass.async_block_till_done()
    assert registry.async_get(guard_entities()[0]).id == old.id
    assert entry.options["rules"]["switch.lamp2"]["once"]
    lr.async_get(hass).async_delete(label)
    await hass.async_block_till_done()
    assert not guard_entities()
    assert registry.async_get("switch.lamp2").hidden_by is None


@pytest.mark.parametrize("failure", ["registry", "options", "schedule"])
async def test_manage_recovers_after_failure(
    hass, add_source_switch, make_entry, failure
):
    source = add_source_switch("switch.lamp")
    label = lr.async_get(hass).async_create("Safe").label_id
    entry = make_entry([source])
    manager = hass.config_entries
    manager.async_update_entry(entry, options={**entry.options, "label": label})
    assert await manager.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    connection = Mock()
    connection.user.is_admin = True
    manage(hass, connection, {"id": 1})
    before = connection.send_result.call_args.args[1]["items"][source]
    change = {k: v for k, v in before.items() if k != "ref"}
    change.update(source=source, before=before, labeled=True)
    target, method = {
        "registry": (er.async_get(hass), "async_update_entity"),
        "options": (manager, "async_update_entry"),
        "schedule": (manager, "async_schedule_reload"),
    }[failure]
    runtime = hass.data["safe_switches"][entry.entry_id]
    original = getattr(target, method)

    def fail_once(*args, **kwargs):
        # HA may start reloading immediately and needs the registry again.
        setattr(target, method, original)
        raise RuntimeError("write failed")

    with (
        patch.object(target, method, fail_once),
        pytest.raises(RuntimeError, match="write failed"),
    ):
        manage(hass, connection, {"id": 2, "label": label, "changes": [change]})
    connection.send_result.assert_called_once()
    await hass.async_block_till_done()
    if failure != "schedule":
        assert hass.data["safe_switches"][entry.entry_id] is not runtime
    manage(hass, connection, {"id": 3})
    connection.send_error.assert_not_called()
    assert connection.send_result.call_args.args[0] == 3
    assert connection.send_result.call_args.args[1]["items"][source]["labeled"] == (
        failure != "registry"
    )
