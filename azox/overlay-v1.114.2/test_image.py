"""Run inside the built image: image edit answers parse when a backend leaves out zero token counts."""

import httpx

from litellm.llms.openai.image_edit.transformation import OpenAIImageEditConfig


def usage_of(body):
    response = httpx.Response(200, json={"created": 1, "data": [{"b64_json": "AA=="}], **body})
    parsed = OpenAIImageEditConfig().transform_image_edit_response("m", response, None)
    assert parsed.data[0].b64_json == "AA=="
    u = parsed.usage
    d = u.input_tokens_details
    return u.input_tokens, u.output_tokens, u.total_tokens, d.text_tokens, d.image_tokens


ZERO = (0, 0, 0, 0, 0)
assert usage_of({"usage": {"total_tokens": 0, "input_tokens_details": {"text_tokens": 0, "image_tokens": 0}}}) == ZERO
assert usage_of({"usage": {"total_tokens": 0}}) == ZERO
assert usage_of({"usage": {"total_tokens": 0, "input_tokens_details": {}}}) == ZERO
assert usage_of({"usage": {"input_tokens": None, "input_tokens_details": None}}) == ZERO
assert usage_of({}) == ZERO
assert usage_of({"usage": None}) == ZERO
full = {
    "input_tokens": 5,
    "output_tokens": 7,
    "total_tokens": 12,
    "input_tokens_details": {"text_tokens": 2, "image_tokens": 3},
}
assert usage_of({"usage": full}) == (5, 7, 12, 2, 3)
assert usage_of({"usage": {"input_tokens": 5, "total_tokens": 5}}) == (5, 0, 5, 0, 0)
try:
    usage_of({"usage": {"input_tokens": "many"}})
except ValueError:
    pass
else:
    raise AssertionError("a non-numeric count must still fail")
print("image edit usage ok")
