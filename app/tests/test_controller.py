from laser_on_off.controller import PowerController


class FakeMqtt:
    def __init__(self):
        self.commands = []

    def publish_power(self, value):
        self.commands.append(value)
        return True


def test_running_turns_on_and_pause_keeps_on():
    mqtt = FakeMqtt()
    c = PowerController(mqtt, cooldown_seconds=10, completion_min_progress=99)
    c.on_snapshot("running", 10, now=0)
    c.on_snapshot("paused", 20, now=1)
    assert mqtt.commands == ["ON", "ON"]


def test_completed_job_turns_off_after_cooldown():
    mqtt = FakeMqtt()
    c = PowerController(mqtt, cooldown_seconds=10, completion_min_progress=99)
    c.on_snapshot("running", 100, now=0)
    c.on_snapshot("idle", None, now=1)
    assert mqtt.commands == ["ON"]
    c.on_snapshot("idle", None, now=10)
    assert mqtt.commands == ["ON"]
    c.on_snapshot("idle", None, now=11)
    assert mqtt.commands == ["ON", "OFF"]


def test_interrupted_job_does_not_turn_off():
    mqtt = FakeMqtt()
    c = PowerController(mqtt, cooldown_seconds=1, completion_min_progress=99)
    c.on_snapshot("running", 35, now=0)
    c.on_snapshot("idle", None, now=1)
    c.on_snapshot("idle", None, now=100)
    assert mqtt.commands == ["ON"]


def test_missing_progress_does_not_turn_off():
    mqtt = FakeMqtt()
    c = PowerController(mqtt, cooldown_seconds=1, completion_min_progress=99)
    c.on_snapshot("running", None, now=0)
    c.on_snapshot("idle", None, now=1)
    c.on_snapshot("idle", None, now=100)
    assert mqtt.commands == ["ON"]


def test_initial_idle_never_turns_off():
    mqtt = FakeMqtt()
    c = PowerController(mqtt, cooldown_seconds=1, completion_min_progress=99)
    c.on_snapshot("idle", None, now=0)
    c.on_snapshot("idle", None, now=10)
    assert mqtt.commands == []
