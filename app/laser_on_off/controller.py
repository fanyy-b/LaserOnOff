"""Conservative state machine for laser power control."""
from __future__ import annotations

import logging
import time


class PowerController:
    def __init__(self, mqtt_output, cooldown_seconds: float, completion_min_progress: float):
        self.mqtt = mqtt_output
        self.cooldown = max(0.0, float(cooldown_seconds))
        self.completion_min_progress = float(completion_min_progress)
        self.last_state: str | None = None
        self.max_progress: float | None = None
        self.cooldown_started: float | None = None
        self.completion_candidate = False
        self.desired_power: str | None = None

    def _command(self, value: str):
        self.desired_power = value
        self.mqtt.publish_power(value)

    def on_snapshot(self, state: str, progress: float | None, now: float | None = None):
        now = time.monotonic() if now is None else now

        if state in {"running", "paused"}:
            if self.last_state not in {"running", "paused"}:
                logging.info("Job activity detected: %s", state)
                self.max_progress = None
                self.completion_candidate = False
            if progress is not None:
                self.max_progress = max(self.max_progress or 0.0, progress)
                logging.info("Job progress: %.1f%%", progress)
            self.cooldown_started = None
            self._command("ON")

        elif state == "idle":
            if self.last_state in {"running", "paused"}:
                self.completion_candidate = (
                    self.max_progress is not None
                    and self.max_progress >= self.completion_min_progress
                )
                if self.completion_candidate:
                    self.cooldown_started = now
                    logging.info(
                        "Job reached idle after %.1f%%; cooldown started (%ss)",
                        self.max_progress, self.cooldown
                    )
                else:
                    self.cooldown_started = None
                    logging.warning(
                        "Job stopped before completion threshold or progress unavailable "
                        "(last progress=%s). Keeping laser outlet ON; inspect machine and "
                        "switch off manually when safe.",
                        self.max_progress,
                    )

            if self.completion_candidate and self.cooldown_started is not None:
                if now - self.cooldown_started >= self.cooldown:
                    logging.info("Cooldown complete; requesting outlet OFF")
                    self._command("OFF")
                    self.completion_candidate = False
                    self.cooldown_started = None
                    self.max_progress = None

        self.last_state = state

    def on_api_error(self):
        # Never infer idle from a failed API call. Restart cooldown only after
        # a later valid idle snapshot, to avoid switching off during uncertainty.
        if self.completion_candidate:
            self.cooldown_started = None
