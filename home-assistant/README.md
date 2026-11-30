# Home Assistant – MQTT automatizace

Tato část projektu přijímá MQTT povel z Windows aplikace a ovládá existující zásuvku Immax. Nevytváří novou MQTT entitu ani nemění integraci zásuvky.

## Předpoklady

- MQTT integrace v Home Assistantu je nakonfigurovaná a připojená k brokeru.
- Windows PC i Home Assistant dosáhnou na stejný MQTT broker.
- Existuje entita:
  `switch.prodluzka_3x_immax_extension_cord_wifi_outlet_3`

## Instalace

1. Otevři Home Assistant → Nastavení → Automatizace a scény → Automatizace.
2. Vytvoř novou automatizaci.
3. V menu editoru zvol Upravit v YAML.
4. Vlož obsah souboru `automation.yaml`.
5. Ulož a povol automatizaci.
6. Zkontroluj, že entity_id zásuvky přesně odpovídá tvé instalaci.

## MQTT kontrakt

- Topic: `laser/engraver/power/set`
- Payload `ON`: zapne stávající zásuvku.
- Payload `OFF`: vypne stávající zásuvku.
- QoS: 1
- Retain: false

Topic musí být stejný v `app/config.json`.

## Ruční test

V Nástroje pro vývojáře → Akce spusť `mqtt.publish` s:
- `topic: laser/engraver/power/set`
- `payload: ON`

Zkontroluj, že se zapne pouze laserová zásuvka. Opakuj s payload `OFF`.

Neprováděj test při práci laseru. Před testem ověř, že laserový modul není aktivní a stroj je v bezpečném stavu.

## Poznámky

- Automatizace reaguje pouze na přesné payloady ON a OFF (bez rozlišení velikosti písmen).
- MQTT příkazy nejsou retained, aby starý povel po restartu brokeru omylem nezměnil stav zásuvky.
- Zabezpeč MQTT broker uživatelským účtem a síťovým firewallem.
