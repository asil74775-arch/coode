# localfix.py — yerel Göktürk modelinin çıktısını toparlar.
# Küçük model bazen cevabını bitirdikten sonra durmaz; araç etiketleri (<tool_call>…),
# sohbet işaretleri (<|im_end|>) ve yarım JSON kalıntıları üretir. Bunlar kullanıcıya gösterilmez.
import json
import re

TOOL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)
JUNK = ("<tool_call>", "</tool_call>", "<|im_end|>", "<|im_start|>", "<|endoftext|>",
        "<tool_response>", "</tool_response>", "<|eot_id|>", "<|end|>")

# Yerel model için daha tutarlı örnekleme (tekrar ve dağılmayı azaltır)
SAMPLING = {"temperature": 0.3, "top_p": 0.9, "repeat_penalty": 1.15}
STOP = ["<|im_end|>", "<|im_start|>", "<|endoftext|>", "<tool_response>"]
STOP_NO_TOOLS = STOP + ["<tool_call>", "</tool_call>"]


def parse_calls(content: str, known: set) -> list[dict]:
    """Model araç çağrısını düz metin yazdıysa yakalar; yalnızca gerçekten var olan araçlar kabul edilir."""
    calls = []
    for raw in TOOL_RE.findall(content or ""):
        try:
            d = json.loads(raw)
        except Exception:
            continue
        name = d.get("name", "")
        if name not in known:
            continue
        args = d.get("arguments", {})
        calls.append({"id": f"call_{len(calls)}", "type": "function",
                      "function": {"name": name,
                                   "arguments": args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)}})
    return calls


def clean(text: str) -> str:
    """Cevabı ilk kalıntı işaretinde keser, tekrar eden satırları atar."""
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    t = t.lstrip()
    # baştaki işaretleri at
    while True:
        for j in JUNK:
            if t.startswith(j):
                t = t[len(j):].lstrip()
                break
        else:
            break
    cut = min((i for i in (t.find(j) for j in JUNK) if i >= 0), default=-1)
    if cut >= 0:
        t = t[:cut]
    # aynı satır art arda tekrar ediyorsa kes
    out, seen = [], {}
    for line in t.split("\n"):
        k = line.strip()
        if k:
            seen[k] = seen.get(k, 0) + 1
            if seen[k] > 2:
                break
        out.append(line)
    t = "\n".join(out).rstrip()
    # kapanmamış kod bloğu kaldıysa kapat
    if t.count("```") % 2:
        t += "\n```"
    return t.strip()
