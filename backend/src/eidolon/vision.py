"""Looking at pictures the producer sends: asks the deployment's vision model (阿里云百炼
qwen-vl) what a picture shows, in Chinese, for the character to reply to it as if she saw it.

OpenAI-compatible `POST {base_url}/chat/completions`, the picture as an `image_url` data URL.
Nothing of what is asked or answered is logged: it is about the user.
"""

import base64
import logging

import httpx

from eidolon.config import VisionSettings

log = logging.getLogger(__name__)

TIMEOUT = 60.0
"""How long the vision model may take to look at a picture, in seconds."""
MAX_IMAGE_BYTES = 5 * 1024 * 1024
"""The largest picture a user may send, in bytes."""
MAX_DESCRIPTION_LENGTH = 800
"""The most of what the vision model answers, in characters, the character is told."""
MEDIA_TYPES = ("image/jpeg", "image/png", "image/webp")
"""What a picture may be, by its content type."""

_INSTRUCTIONS = """\
你看一张制作人发给《偶像大师 闪耀色彩》283 事务所偶像的图片。请用中文客观、具体地描述图里有什么，供这位偶像回应时参考。
- 说清主体、场景、动作、表情等看得见的东西；不要猜图外的事，不要编造。
- 如果是文字较多的截图，把关键的文字也说出来。
- 不要用第二人称称呼制作人，不要编造制作人没说过的话。
- 最多 200 字。"""


class VisionError(RuntimeError):
    """The vision model could not describe the picture."""


class Vision:
    """The deployment's vision model; asks it to describe a picture."""

    def __init__(
        self, settings: VisionSettings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(transport=transport, timeout=TIMEOUT)

    async def describe(self, image: bytes, media_type: str, caption: str | None = None) -> str:
        """What the picture shows, in Chinese; `caption` is what the producer said with it."""
        prompt = _INSTRUCTIONS
        if caption:
            prompt += f"\n制作人附了一句：{caption}"
        body = {
            "model": self._settings.model,
            "messages": [
                {"role": "system", "content": "你是图片描述助手，只用中文描述。"},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{media_type};base64,"
                                f"{base64.b64encode(image).decode('ascii')}"
                            },
                        },
                    ],
                },
            ],
        }
        try:
            res = await self._client.post(
                f"{self._settings.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self._settings.api_key}"},
                json=body,
            )
        except httpx.HTTPError as e:
            raise VisionError(f"连不上视觉模型：{e}") from None
        if res.status_code != 200:
            raise VisionError(f"视觉模型出错（{res.status_code}）")
        try:
            content = res.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise VisionError("视觉模型的回答里没有能用的描述") from None
        if isinstance(content, list):  # some services answer with text parts
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        text = content.strip() if isinstance(content, str) else ""
        if not text:
            raise VisionError("视觉模型没有描述出任何内容")
        return text[:MAX_DESCRIPTION_LENGTH]

    async def aclose(self) -> None:
        await self._client.aclose()
