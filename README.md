# LaserOnOff

Automatické ovládání laserového napájení přes **LightBurn REST API → Python → MQTT → Home Assistant**.

Projekt je rozdělen na dvě samostatné části:
- [`app/`](app/README.md) – Python aplikace pro Windows 10, která čte stav LightBurn a publikuje MQTT povely.
- [`home-assistant/`](home-assistant/README.md) – YAML automatizace, která povely MQTT převádí na ovládání existující zásuvky.

## Důležité upozornění ke kompatibilitě

Aplikace vyžaduje **LightBurn 2.2 nebo novější** a řadič, u kterého LightBurn API skutečně poskytuje `job.state` a `job.progress`. Dokumentace LightBurn uvádí, že u Ruida je stav vždy `idle` a průběh není dostupný. Ruida proto není podporován touto metodou.

Aplikace je záměrně nastavena bezpečně:
- při startu během již běžící úlohy odešle `ON`;
- během `running` a `paused` udržuje zásuvku zapnutou;
- automatické `OFF` odešle pouze po pozorovaném běhu, přechodu do `idle` a dosažení nastaveného limitu dokončení (výchozí 99 %);
- při přerušení bez dosažení limitu, chybě API nebo MQTT zásuvku automaticky nevypíná;
- po dokončení čeká na dochlazení.

**Není to bezpečnostní interlock. Laser musí být po celou dobu pod přímým dohledem obsluhy.** Automatizace nenahrazuje nouzové zastavení, kryt, odsávání ani požární dohled.

## Rychlý postup

1. Nastav a otestuj MQTT broker používaný Home Assistantem.
2. Nainstaluj HA automatizaci podle [návodu](home-assistant/README.md).
3. Nainstaluj aplikaci podle [návodu](app/README.md).
4. V aplikaci nastav MQTT broker a spáruj ji s LightBurn.
5. Ověř stavy v testovacím režimu bez zapnutí laseru / bezpečným postupem.
6. Teprve po potvrzení správných stavů povol automatické ovládání.

## Výchozí MQTT kontrakt

| Směr | Topic | Payload |
|---|---|---|
| Python → HA | `laser/engraver/power/set` | `ON` nebo `OFF` |

QoS 1, retain false. MQTT broker musí být dostupný z Windows PC.

## Výchozí HA entita

`switch.prodluzka_3x_immax_extension_cord_wifi_outlet_3`

Tato entita je převzata z dosavadní konfigurace. Pokud se její entity_id v HA změnilo, uprav ho v `home-assistant/automation.yaml`.

## Dokumentace a zdroje

- [LightBurn REST API – oficiální dokumentace](https://github.com/LightBurnSoftware/LightBurn-REST)
- [LightBurn REST API – API reference](https://apidocs.lightburnsoftware.com/)
- [LightBurn REST API – oficiální uživatelská příručka](https://docs.lightburnsoftware.com/latest/Reference/RestAPI/)

## Licence

MIT – viz [LICENSE](LICENSE). LightBurn a Home Assistant jsou samostatné produkty třetích stran.
