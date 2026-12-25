"""Pluggable vision-language brain backends:
  1. OpenAICompatBrain: works with ANY OpenAI-compatible multimodal API
  2. HttpChannelBrain: optional custom HTTP companion game-channel backend
"""
from __future__ import annotations

import base64
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

import cv2
import numpy as np

_VLM_SYSTEM_PROMPT = (
    "You are controlling an Android emulator game/app for your user. "
    "Return ONLY valid JSON matching: "
    '{"summary": "...", "say_to_user": null, "immediate_actions": ['
    '{"type": "tap_text", "keywords": ["..."]} | {"type": "tap", "x": 0, "y": 0} | '
    '{"type": "swipe", "x1": 0, "y1": 0, "x2": 0, "y2": 0, "duration_ms": 250}'
    ']}. Never click real-money payment buttons.'
)


def _extract_json_object(text: str) -> Dict[str, Any]:
    s = str(text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, flags=re.S)
    if m:
        s = m.group(1)
    else:
        i, j = s.find("{"), s.rfind("}")
        if i >= 0 and j > i:
            s = s[i : j + 1]
    obj = json.loads(s)
    return obj if isinstance(obj, dict) else {}


class OpenAICompatBrain:
    """Standard OpenAI-compatible multimodal chat completions client."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout_sec: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.timeout_sec = timeout_sec

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def ask(
        self,
        event: str,
        stage_id: str,
        prompt: str,
        state: Dict[str, Any],
        image_bgr: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "openai_compat_not_configured", "playbook": {}}
        content: list[Dict[str, Any]] = [
            {
                "type": "text",
                "text": f"event={event} stage={stage_id}\n{prompt}\nOCR/state={json.dumps(state, ensure_ascii=False)[:1800]}",
            }
        ]
        if image_bgr is not None:
            ok, buf = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 78])
            if ok:
                b64 = base64.b64encode(buf.tobytes()).decode("ascii")
                content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

        body = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": _VLM_SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["choices"][0]["message"]["content"]
            pb = _extract_json_object(raw_text)
            pb.setdefault("event", event)
            pb.setdefault("stage_id", stage_id)
            return {"ok": True, "summary": pb.get("summary", ""), "playbook": pb}
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "playbook": {}}


class HttpChannelBrain:
    """Optional custom HTTP companion game-channel client."""

    def __init__(self, url: str = "", token: str = "", timeout_sec: float = 120.0):
        self.url = url.strip()
        self.token = token
        self.timeout_sec = timeout_sec

    @property
    def enabled(self) -> bool:
        return bool(self.url) and "/disabled" not in self.url

    def ask(
        self,
        event: str,
        stage_id: str,
        prompt: str,
        state: Dict[str, Any],
        image_bgr: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "channel_disabled", "playbook": {}}
        payload: Dict[str, Any] = {"event": event, "stage_id": stage_id, "prompt": prompt, "state": state}
        if image_bgr is not None:
            ok, buf = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if ok:
                payload["image_b64"] = base64.b64encode(buf.tobytes()).decode("ascii")
                payload["image_mime"] = "image/jpeg"
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["X-Owner-Token"] = self.token
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        last_err = ""
        for attempt in range(2):
            req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                last_err = f"HTTPError {e.code}: {e.reason}"
                if e.code in (502, 503, 504) and attempt == 0:
                    time.sleep(2.0)
                    continue
                return {"ok": False, "error": last_err, "playbook": {}}
            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
                return {"ok": False, "error": last_err, "playbook": {}}
        return {"ok": False, "error": last_err, "playbook": {}}
