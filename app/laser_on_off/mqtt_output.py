"""MQTT output with reconnect handling and pending-command retry."""
from __future__ import annotations

import logging
import threading

import paho.mqtt.client as mqtt


class MqttOutput:
    def __init__(self, config: dict):
        self.config = config
        self.topic = config["topic"]
        self.qos = int(config.get("qos", 1))
        self.connected = threading.Event()
        self.pending: str | None = None
        self.lock = threading.Lock()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=config.get("client_id", "laser_on_off_windows"),
            protocol=mqtt.MQTTv311,
        )
        username = config.get("username", "")
        if username:
            self.client.username_pw_set(username, config.get("password") or None)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            logging.info("MQTT connected")
            self.connected.set()
            self.flush()
        else:
            logging.error("MQTT connection refused: %s", reason_code)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()
        logging.warning("MQTT disconnected: %s", reason_code)

    def start(self):
        self.client.connect(
            self.config["host"], int(self.config.get("port", 1883)), keepalive=30
        )
        self.client.loop_start()

    def publish_power(self, value: str) -> bool:
        if value not in {"ON", "OFF"}:
            raise ValueError("MQTT power command must be ON or OFF")
        with self.lock:
            self.pending = value
        return self.flush()

    def flush(self) -> bool:
        if not self.connected.is_set():
            logging.warning("MQTT offline; command queued: %s", self.pending)
            return False
        with self.lock:
            value = self.pending
            if value is None:
                return True
            info = self.client.publish(self.topic, value, qos=self.qos, retain=False)
        try:
            info.wait_for_publish(timeout=5)
            if info.is_published():
                with self.lock:
                    if self.pending == value:
                        self.pending = None
                logging.info("MQTT published %s -> %s", self.topic, value)
                return True
        except (RuntimeError, ValueError) as exc:
            logging.error("MQTT publish failed: %s", exc)
        logging.error("MQTT publish not confirmed; will retry")
        return False

    def close(self):
        self.client.loop_stop()
        self.client.disconnect()
