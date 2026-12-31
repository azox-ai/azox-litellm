import pathlib
import sys

p = pathlib.Path("/app/.venv/lib/python3.13/site-packages/litellm/llms/openai/image_edit/transformation.py")
src = p.read_text()

helper_anchor = "def _upload_file_name(upload: object, default_name: str) -> object:\n"
return_anchor = (
    "        return ImageResponse(**_ImageResponseFields(**keyword_arguments(raw_response_json, ImageResponse)))\n"
)
for anchor in (helper_anchor, return_anchor):
    if src.count(anchor) != 1:
        sys.exit(f"anchor count {src.count(anchor)}: {anchor.strip()}")

helper = """def _with_zeros(counts: Mapping[str, object], names: Sequence[str]) -> dict[str, object]:
    return {**counts, **{name: 0 for name in names if counts.get(name) is None}}


def _with_omitted_token_counts(body: object) -> object:
    if not isinstance(body, dict) or not isinstance(body.get("usage"), dict):
        return body
    usage = _with_zeros(body["usage"], ("input_tokens", "output_tokens", "total_tokens"))
    details = usage.get("input_tokens_details")
    if details is None or isinstance(details, dict):
        usage["input_tokens_details"] = _with_zeros(details or {}, ("text_tokens", "image_tokens"))
    return {**body, "usage": usage}


"""
src = src.replace(helper_anchor, helper + helper_anchor, 1)
src = src.replace(
    return_anchor, return_anchor.replace("(raw_response_json,", "(_with_omitted_token_counts(raw_response_json),"), 1
)
p.write_text(src)
print("patched image edit")
