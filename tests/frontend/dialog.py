"""Exercise the card's management dialog in Chromium."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

CARD = Path("custom_components/safe_switches/frontend/safe-switches-card.js")

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(4000)
    page.set_content("<safe-switches-card></safe-switches-card>")
    page.add_script_tag(path=str(CARD), type="module")
    page.wait_for_function('!!customElements.get("safe-switches-card")')
    page.evaluate("""() => {
      const card = document.querySelector("safe-switches-card");
      const rule = {manual:false, labeled:false, once:false, direction:"both",
                    seconds:0, hide:null};
      card.setConfig({});
      card.hass = {user:{is_admin:true}, language:"de", states:{},
        callWS: async msg => {
          if (msg.changes) {window.saved = msg; return {saved:1};}
          return {label:"safe", name:"Safe Switches", items:{
            "switch.coffee":{...rule, ref:"a"}, "switch.fan":{...rule, ref:"b"}
          }};
        }};
    }""")
    page.locator("[data-action=manage]").click()
    save = page.locator("dialog [type=submit]")
    expect(save).to_be_disabled()
    page.locator("[type=search]").fill("coffee")
    row = page.locator("article:visible")
    expect(row).to_have_count(1)
    row.locator("[name=labeled]").check()
    row.locator("summary").click()
    direction = row.get_by_label("Richtung")
    direction.select_option(label="Ausschalten")
    row.locator("[name=once]").check()
    row.locator("[name=seconds]").fill("30")
    save.click()
    expect(page.locator("dialog")).to_have_count(0)
    message = page.evaluate("window.saved")
    assert message["type"] == "safe_switches/manage"
    assert message["label"] == "safe"
    (change,) = message["changes"]
    assert change["source"] == "switch.coffee"
    assert change["before"]["ref"] == "a"
    assert change["labeled"] and not change["manual"]
    assert change["direction"] == "turn_off"
    assert change["once"] and change["seconds"] == 30
    page.evaluate("""() => {
      const card = document.querySelector("safe-switches-card");
      const id = "switch.test";
      const attributes = {safe_switches_managed:true, locked:true,
                          default_seconds:'5" data-extra="bad'};
      card.hass = {...card.hass, states:{[id]:{entity_id:id,state:"on",attributes}},
                   entities:{[id]:{platform:"mqtt"}}};
    }""")
    unlock = page.locator('[data-action="unlock"]')
    expect(unlock).to_have_count(0)
    page.evaluate("""() => {
      const card = document.querySelector("safe-switches-card");
      card.hass = {...card.hass, entities:{"switch.test":{platform:"safe_switches"}}};
    }""")
    expect(unlock).to_have_attribute("data-duration", "300")
    page.locator('[data-action="unlock-menu"]').click()
    expect(page.locator('[data-action="once"]')).to_have_attribute(
        "data-duration", "300"
    )
    expect(page.locator("[data-extra]")).to_have_count(0)
    browser.close()
