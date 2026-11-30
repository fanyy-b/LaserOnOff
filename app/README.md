# LaserOnOff – Windows aplikace

Python služba pro Windows 10. Čte stav LightBurn REST API a posílá povely ON/OFF do MQTT. Home Assistant následně ovládá existující chytrou zásuvku.

## Požadavky

- Windows 10
- Python 3.10 nebo novější (při instalaci zaškrtnout Add Python to PATH)
- LightBurn 2.2+
- GRBL/G-code řadič, u kterého LightBurn API vrací `job.state` a `job.progress`
- MQTT broker dostupný z Windows PC (typicky stejný broker jako v Home Assistantu)

## Instalace

1. Stáhni repozitář nebo ZIP z GitHubu.
2. Otevři složku `app`.
3. Spusť `install.bat`. Vytvoří virtuální prostředí, nainstaluje závislosti a zkopíruje ukázkovou konfiguraci.
4. Uprav `config.json` – především MQTT host, port, uživatele a heslo.
5. Spusť LightBurn a ponech ho otevřený.
6. Spusť `pair-lightburn.bat`. V LightBurn potvrď žádost aplikace **LaserOnOff**. Aplikace požaduje pouze oprávnění `state` (čtení stavu).
7. Secret se uloží do `config.json`. Tento soubor nikdy necommituj ani neposílej.

## Konfigurace

V `config.json`:

- `lightburn.base_url`: ponech `http://127.0.0.1:19520`.
- `mqtt.host`: IP adresa MQTT brokeru, nikoli automaticky IP Home Assistantu.
- `mqtt.port`: obvykle 1883.
- `mqtt.username/password`: účet MQTT.
- `mqtt.topic`: musí odpovídat topicu v HA automatizaci.
- `automation.poll_interval_seconds`: interval čtení API, výchozí 0,5 s.
- `automation.cooldown_seconds`: dochlazení, výchozí 45 s.
- `automation.completion_min_progress`: minimální pozorovaný progress, výchozí 99 %. Bez dosažení limitu se zásuvka po přechodu do idle automaticky nevypne.

## Spuštění a log

Spusť `start.bat`. Log je ukládán do `laser_on_off.log`.

Aplikace při startu v režimu `running` nebo `paused` odešle ON. Pokud je LightBurn v idle, zásuvku nemění.

### Chování stavů

| LightBurn stav / událost | Chování |
|---|---|
| `running` | MQTT ON; zásuvka zůstává zapnutá |
| `paused` | MQTT ON; zásuvka zůstává zapnutá |
| `running → idle`, progress ≥ limit | čekání na dochlazení, potom MQTT OFF |
| `running → idle`, progress < limit nebo chybí | pravděpodobné přerušení / neznámý výsledek; zásuvka zůstane ON |
| API nedostupné / 401 | žádné OFF; chyba v logu |
| MQTT nedostupné | povel zůstane čekat na opětovné připojení; žádné automatické OFF při výpadku |

LightBurn API nevrací samostatný stav `error` pro každé přerušení. Přechod do idle po přerušení je proto rozpoznáván konzervativně podle posledního známého progressu. Ověř, že tvůj GRBL kontrolér skutečně poskytuje progress až do 100 %.

## Automatické spouštění

Po ověření lze vytvořit úlohu v Plánovači úloh Windows:
- spouštěč: při přihlášení uživatele;
- akce: cesta k `app/start.bat`;
- pracovní adresář: složka `app`;
- doporučeno spouštět až po přihlášení a spuštění síťového připojení.

## Diagnostika

- `Connection refused`: LightBurn neběží nebo API neposlouchá na portu 19520.
- HTTP 401: znovu spusť párování; zkontroluj, zda LightBurn neběží ve více instancích.
- MQTT connection refused: zkontroluj broker, IP, port, uživatele, heslo a firewall.
- `job.state` je stále idle nebo progress chybí: tento řadič/API neposkytuje potřebná data; automatické vypnutí nepoužívej.

## Bezpečnost

- Aplikace pouze monitoruje API; neotevírá COM port a nezasahuje do GRBL komunikace.
- Secret a MQTT heslo jsou v lokálním `config.json`, který je ignorován Gitem.
- Při výpadku API/MQTT se zásuvka nevypíná.
- Při přerušení úlohy bez dostatečného progressu zůstává zásuvka zapnutá; vypni ji ručně až po kontrole stroje.
- Automatizace není náhradou přímého dohledu nad laserem.
