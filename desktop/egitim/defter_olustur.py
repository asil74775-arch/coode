# defter_olustur.py — coode_9b_colab.ipynb dosyasını üretir (kod araçları ve veri üretici deftere gömülür)
# Kullanım: python defter_olustur.py
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KOD_TOOLS = open(os.path.join(HERE, "..", "kod_tools.py"), encoding="utf-8").read()
VERI_URET = open(os.path.join(HERE, "veri_uret.py"), encoding="utf-8").read()
KUR_BAT = open(os.path.join(HERE, "YEREL_MODEL_KUR.bat"), encoding="utf-8").read().replace("\r\n", "\n")

cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s, form=False):
    meta = {"cellView": "form"} if form else {}
    cells.append({"cell_type": "code", "metadata": meta, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md("""
# Coode 9B · Coodekod: kod yazan, PC'yi kullanan yerel model

Qwen 3.8 9B'yi Coode için eğitir: **Türkçe sohbet + Coodekod sekmesindeki araçlar** (dosya okuma, yazma, düzenleme, komut çalıştırma).
Sonunda **GGUF Q4_K_M** (yaklaşık 5,5 GB) çıkar; RTX 4060 Laptop'un 8 GB belleğine sığar, Ollama ile çalışır.

**Nasıl çalıştırılır**
1. Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU**.
2. Aşağıdaki **Ayarlar** hücresine (isteğe bağlı) Groq anahtarını yapıştır. Anahtar varsa Groq'taki büyük model (Qwen 3.8 27B) ek örnekler üretir; yoksa yalnızca hazır veriyle eğitir.
3. Çalışma zamanı → **Tümünü çalıştır**. Drive izni isteyince onay ver.
4. Sekmeyi açık bırak. Her şey Drive'daki `Coode` klasörüne kaydedilir; bağlantı koparsa yine **Tümünü çalıştır** de, kaldığı yerden devam eder.

Sabah Drive > `Coode` klasöründe `coode-9b.gguf` ve `Modelfile` olur. PC'de `YEREL_MODEL_KUR.bat` ile kurulur.
""")

code(r'''
#@title Ayarlar { display-mode: "form" }
GROQ_KEY = ""  #@param {type:"string"}
#@markdown GROQ_KEY isteğe bağlı: boş kalırsa yalnızca hazır veriyle eğitir.
HF_TOKEN = ""  #@param {type:"string"}
#@markdown HF_TOKEN isteğe bağlı: model Hugging Face'te izin istiyorsa (gated) huggingface.co/settings/tokens'tan al.
KULLANICI = "Ahmet Selim"  #@param {type:"string"}
BASE_MODEL = ""  #@param {type:"string"}
#@markdown BASE_MODEL boşsa Qwen 3.8 9B Hugging Face'te otomatik bulunur.
DISTILL_DAKIKA = 60  #@param {type:"integer"}
#@markdown Groq ile ek örnek üretmeye ayrılan en fazla süre (dakika). 0 = kapalı.
EPOCHS = 3  #@param {type:"integer"}
YENIDEN_EGIT = False  #@param {type:"boolean"}
#@markdown YENIDEN_EGIT: işaretlersen Drive'daki eski eğitim (adaptör, ara kayıtlar, GGUF) silinir ve baştan eğitilir. Groq örnekleri korunur.
MODEL_ADI = "coode-9b"
GROQ_MODEL = "qwen/qwen3.8-27b"
MAX_LEN = 4096
LORA_R = 16
print("Ayarlar tamam.")
''', form=True)

code(r'''
# 1) Drive ve klasörler (her şey burada saklanır, bağlantı koparsa devam eder)
import os, json, time, glob, shutil, sys, traceback
from google.colab import drive
drive.mount("/content/drive")
DRIVE = "/content/drive/MyDrive/Coode"
CKPT  = f"{DRIVE}/egitim_ckpt"
os.makedirs(CKPT, exist_ok=True)
DURUM_DOSYA = f"{DRIVE}/durum.txt"
def durum(s):
    satir = time.strftime("%H:%M:%S ") + s
    print(satir)
    with open(DURUM_DOSYA, "a", encoding="utf-8") as f:
        f.write(satir + "\n")
if YENIDEN_EGIT:
    for yol in (f"{DRIVE}/egitim_bitti.txt", f"{DRIVE}/{MODEL_ADI}.gguf"):
        if os.path.exists(yol): os.remove(yol)
    for yol in (CKPT, f"{DRIVE}/coode-9b-lora"):
        shutil.rmtree(yol, ignore_errors=True)
    os.makedirs(CKPT, exist_ok=True)
durum("Başladı. GPU: " + os.popen("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader").read().strip())
''')

code(r'''
# 2) Paketler
# Unsloth kendi uyumlu trl/transformers sürümlerini kurar; ayrıca yükseltme yapılmaz
!pip install -q unsloth
import importlib.metadata as _md
durum("Paketler kuruldu: unsloth " + _md.version("unsloth") + ", trl " + _md.version("trl") + ", transformers " + _md.version("transformers"))
''')

code("# 3) Coode kod araçları ve veri üretici (uygulamadakiyle birebir aynı)\n"
     "os.makedirs('/content/kod/egitim', exist_ok=True)\n"
     f"open('/content/kod/kod_tools.py', 'w', encoding='utf-8').write({KOD_TOOLS!r})\n"
     f"open('/content/kod/egitim/veri_uret.py', 'w', encoding='utf-8').write({VERI_URET!r})\n"
     "!cd /content/kod/egitim && python veri_uret.py /content/hazir.jsonl\n"
     f"KUR_BAT = {KUR_BAT!r}\n"
     "sys.path.insert(0, '/content/kod')\n"
     "from kod_tools import KOD_SYSTEM, KOD_TOOLS, KodTools, parse_args\n"
     "durum('Hazır veri: ' + str(sum(1 for _ in open('/content/hazir.jsonl', encoding='utf-8'))) + ' örnek')\n")

code(r'''
# 4) (İsteğe bağlı) Groq'taki Qwen 3.8 27B ile ek örnek üret: gerçek araç çağrıları, Colab'da gerçekten çalıştırılır
import requests, random, re
EK = f"{DRIVE}/groq_ornekler.jsonl"
GOREVLER = [
  "Şunu yapan bir Python programı yaz ve çalıştırıp dene: {}",
  "Bana küçük bir program lazım: {}. Yaz, dene, hata çıkarsa düzelt.",
  "{} programı yazar mısın? Çalıştırıp sonucu göster.",
]
KONULAR = [
  "iki tarih arasındaki gün farkını hesaplayan", "bir metni sezar şifresiyle şifreleyen ve çözen", "çarpım tablosunu düzgün tablo olarak yazdıran",
  "roma rakamlarını sayıya çeviren", "bir listedeki tekrar eden elemanları bulan", "basit bir banka hesabı sınıfı (para yatır, çek, bakiye)",
  "yazı tura simülasyonu yapan", "girilen yılın artık yıl olup olmadığını bulan", "bir cümledeki sesli harfleri sayan",
  "matris çarpımı yapan", "sayıyı yazıya çeviren (123 -> yüz yirmi üç)", "kronometre sınıfı", "ikilik tabana çeviren",
  "kelime oyunu: karıştırılmış kelimeyi bulma", "öğrenci kayıt sistemi (sınıflarla)", "en büyük ortak böleni bulan",
  "markdown tablosu üreten", "bir klasördeki dosyaları uzantıya göre sayan", "basit bir yığın (stack) veri yapısı",
  "tic tac toe tahtasını yazdırıp kazananı bulan", "QR olmadan basit bir barkod kontrol basamağı hesaplayan", "kredi taksit hesaplayan",
  "sıcaklık verisinden haftalık ortalama çıkaran", "anagram kontrolü yapan", "Collatz dizisini yazdıran", "pascal üçgenini yazdıran",
  "basit bir envanter yönetimi (json'a kaydeden)", "hız-zaman-yol problemi çözen", "şifre gücünü puanlayan", "metni ters çeviren ve kelime sırasını tersine çeviren",
  "HTML sayfası: tıklayınca sayaç artan buton", "flask kullanmadan http.server ile merhaba dünya sunucusu (çalıştırmadan yaz)",
  "unittest ile test edilen bir toplama fonksiyonu", "bir dosyadaki satırları alfabetik sıralayan", "basit bir quiz oyunu (sorular listede, otomatik cevaplarla test modu)",
]
GOREV_LISTE = [g.format(k) for k in KONULAR for g in GOREVLER]
random.Random(1).shuffle(GOREV_LISTE)
WIN = "C:\\Users\\Kullanici\\Coode Projeler"

def groq_model_bul():
    try:
        ids = [m["id"] for m in requests.get("https://api.groq.com/openai/v1/models",
               headers={"Authorization": f"Bearer {GROQ_KEY}"}, timeout=20).json()["data"]]
        for pat in (r"qwen3\.8-27b$", r"qwen3\.8.*27b", r"qwen3\.8"):
            hit = [i for i in ids if re.search(pat, i, re.I)]
            if hit:
                return hit[0]
        print("Groq'ta Qwen 3.8 bulunamadı. Modeller:", ids)
    except Exception as e:
        print("Groq model listesi alınamadı:", e)
    return None

def groq_cagir(msgs):
    for deneme in range(6):
        r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=120,
            headers={"Authorization": f"Bearer {GROQ_KEY}"},
            json={"model": TEACHER, "messages": msgs, "tools": KOD_TOOLS, "tool_choice": "auto",
                  "temperature": 0.4, "max_tokens": 3000, "reasoning_format": "hidden"})
        if r.status_code == 429:
            bekle = float(r.headers.get("retry-after", 20))
            if bekle > 600 or "per day" in r.text:
                raise RuntimeError("GUNLUK_LIMIT")
            time.sleep(min(bekle, 60) + 1); continue
        if r.status_code >= 500:
            time.sleep(10); continue
        if r.status_code == 400 and "tool" in r.text:
            return None
        r.raise_for_status()
        return r.json()["choices"][0]["message"]
    return None

def gorev_coz(gorev):
    root = f"/content/sandbox/{abs(hash(gorev))}"
    shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
    t = KodTools(root, timeout=30)
    sys_msg = {"role": "system", "content": KOD_SYSTEM + f"\n\nÇalışma klasörü: {WIN}"}
    msgs = [sys_msg, {"role": "user", "content": gorev}]
    son_kod = None
    for _ in range(12):
        m = groq_cagir(msgs)
        if m is None:
            return None
        calls = m.get("tool_calls") or []
        if not calls:
            icerik = (m.get("content") or "").strip()
            if not icerik or son_kod not in (None, 0) or len(msgs) < 4:
                return None
            msgs.append({"role": "assistant", "content": icerik})
            return {"messages": msgs}
        calls = [{"id": c["id"], "type": "function", "function": {"name": c["function"]["name"],
                  "arguments": re.sub(r"\bpython3\b", "python", c["function"]["arguments"] or "{}")}} for c in calls]
        msgs.append({"role": "assistant", "content": (m.get("content") or "").strip(), "tool_calls": calls})
        for c in calls:
            a = parse_args(c["function"]["arguments"])
            out = t.run(c["function"]["name"], a)
            if c["function"]["name"] == "run_command":
                m2 = re.match(r"çıkış kodu (-?\d+)", out); son_kod = int(m2.group(1)) if m2 else None
                if "Zaman aşımı" in out: son_kod = None
            out = out.replace(root + "/", WIN + "\\").replace(root, WIN).replace("python3", "python")
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": out})
    return None

if GROQ_KEY.strip() and DISTILL_DAKIKA > 0:
    TEACHER = groq_model_bul()
    yapilan = set()
    if os.path.exists(EK):
        for l in open(EK, encoding="utf-8"):
            try: yapilan.add(json.loads(l)["messages"][1]["content"])
            except Exception: pass
    durum(f"Groq örnekleri: öğretmen {TEACHER}, önceden {len(yapilan)} örnek var")
    bitis = time.time() + DISTILL_DAKIKA * 60
    eklenen = 0
    if TEACHER:
        for gorev in GOREV_LISTE:
            if time.time() > bitis: break
            if gorev in yapilan: continue
            try:
                ornek = gorev_coz(gorev)
            except RuntimeError as e:
                if "GUNLUK_LIMIT" in str(e):
                    durum("Groq günlük limiti doldu, eldekilerle devam."); break
                ornek = None
            except Exception as e:
                print("atlandı:", gorev, "->", str(e)[:120]); ornek = None
            if ornek:
                with open(EK, "a", encoding="utf-8") as f:
                    f.write(json.dumps(ornek, ensure_ascii=False) + "\n")
                eklenen += 1
                print(f"[{eklenen}] {gorev}")
    durum(f"Groq örnekleri bitti: bu oturumda {eklenen} yeni")
else:
    durum("Groq anahtarı yok, yalnızca hazır veriyle eğitilecek.")
''')

code(r'''
# 5) Temel modeli bul ve 4-bit yükle
from huggingface_hub import list_models, login
if HF_TOKEN.strip():
    login(HF_TOKEN.strip())
if not BASE_MODEL:
    def ara(**kw):
        try: return [m.id for m in list_models(limit=300, **kw)]
        except Exception as e: print("arama hatası:", e); return []
    adaylar = ara(author="unsloth", search="Qwen3.8") + ara(author="Qwen", search="Qwen3.8")
    if not any("9B" in a.upper() for a in adaylar):
        adaylar += ara(search="Qwen3.8-9B")
    print("Bulunanlar:", *adaylar, sep="\n  ")
    def uygun(m):
        u = m.upper()
        return "9B" in u and not any(x in u for x in ("GGUF", "AWQ", "GPTQ", "FP8", "-BASE", "INT4", "INT8", "MLX", "VL"))
    dokuz = [m for m in adaylar if uygun(m)]
    if not dokuz:
        raise SystemExit("Qwen 3.8 9B bulunamadı. Hugging Face'te doğru adı bul, Ayarlar'daki BASE_MODEL'e yaz ve tekrar Tümünü çalıştır.")
    # Önce Unsloth'un 4-bit sürümü (daha hızlı iner), sonra resmi instruct
    dokuz.sort(key=lambda m: ("BNB-4BIT" not in m.upper(), "unsloth" not in m, "BASE" in m.upper(), len(m)))
    BASE_MODEL = dokuz[0]
durum("Temel model: " + BASE_MODEL)

from unsloth import FastLanguageModel
import torch
model, tokenizer = FastLanguageModel.from_pretrained(model_name=BASE_MODEL, max_seq_length=MAX_LEN, load_in_4bit=True, dtype=None)
model = FastLanguageModel.get_peft_model(
    model, r=LORA_R, lora_alpha=LORA_R * 2, lora_dropout=0, bias="none",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    use_gradient_checkpointing="unsloth", random_state=42)
# Qwen 3.5/3.8 gibi görsel+metin modellerde Unsloth bir "processor" döndürür; metin tokenizer'ı içindedir
tokenizer = getattr(tokenizer, "tokenizer", tokenizer)
assert tokenizer.convert_tokens_to_ids("<|im_start|>") != tokenizer.unk_token_id, "Bu model ChatML (<|im_start|>) kullanmıyor"
durum(f"Model yüklendi, GPU bellek {torch.cuda.memory_allocated() / 1e9:.1f} GB")
''')

code(r'''
# 6) Veriyi Ollama'nın Qwen araç şablonuyla birebir aynı biçime çevir
from datasets import Dataset

def go_json(o):
    """Ollama (Go) JSON'u gibi: boşluksuz, sözlük anahtarları sıralı."""
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

def arac_satiri(t):
    f = t["function"]
    p = f["parameters"]
    fn = '{"name":%s,"description":%s,"parameters":{"type":"object","required":%s,"properties":%s}}' % (
        json.dumps(f["name"], ensure_ascii=False), json.dumps(f["description"], ensure_ascii=False),
        go_json(p["required"]), go_json(p["properties"]))
    return '{"type": "function", "function": %s}' % fn

ARAC_BLOK = ("\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n"
    "You are provided with function signatures within <tools></tools> XML tags:\n<tools>"
    + "".join("\n" + arac_satiri(t) for t in KOD_TOOLS) +
    "\n</tools>\n\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n"
    "<tool_call>\n{\"name\": <function-name>, \"arguments\": <args-json-object>}\n</tool_call>")

def bicimle(msgs):
    araclı = any(m.get("tool_calls") for m in msgs) or (msgs[0]["role"] == "system" and msgs[0]["content"].startswith(KOD_SYSTEM[:40]))
    out = ""
    if msgs[0]["role"] == "system":
        out += "<|im_start|>system\n" + msgs[0]["content"] + (ARAC_BLOK if araclı else "") + "<|im_end|>\n"
        msgs = msgs[1:]
    for m in msgs:
        if m["role"] == "user":
            out += "<|im_start|>user\n" + m["content"] + "<|im_end|>\n"
        elif m["role"] == "assistant":
            out += "<|im_start|>assistant\n"
            if m.get("content"):
                out += m["content"]
                if m.get("tool_calls"): out += "\n"
            if m.get("tool_calls"):
                out += "<tool_call>\n"
                for c in m["tool_calls"]:
                    out += '{"name": "%s", "arguments": %s}\n' % (c["function"]["name"], go_json(parse_args(c["function"]["arguments"])))
                out += "</tool_call>"
            out += "<|im_end|>\n"
        elif m["role"] == "tool":
            out += "<|im_start|>user\n<tool_response>\n" + m["content"] + "\n</tool_response><|im_end|>\n"
    return out

ornekler = [json.loads(l) for l in open("/content/hazir.jsonl", encoding="utf-8")]
if os.path.exists(f"{DRIVE}/groq_ornekler.jsonl"):
    ornekler += [json.loads(l) for l in open(f"{DRIVE}/groq_ornekler.jsonl", encoding="utf-8") if l.strip()]
if os.path.exists(f"{DRIVE}/coode_dataset.jsonl"):   # kendi eklediğin sohbetler (instruction/response)
    for l in open(f"{DRIVE}/coode_dataset.jsonl", encoding="utf-8"):
        o = json.loads(l)
        ornekler.append({"messages": [{"role": "system", "content": "Sen Coode'sun. Ahmet Selim Şentürk tarafından geliştirilen, Türkçe konuşan kişisel bir yapay zeka asistanısın."},
                                      {"role": "user", "content": o["instruction"]}, {"role": "assistant", "content": o["response"]}]})
# Kullanıcı adını kişiselleştir
for o in ornekler:
    for m in o["messages"]:
        if m["role"] == "assistant" and m.get("content", "").startswith("Merhaba!"):
            m["content"] = m["content"].replace("Merhaba!", f"Merhaba {KULLANICI.split()[0]}!", 1)

metinler = [bicimle(o["messages"]) for o in ornekler]
uzun = [len(tokenizer(t).input_ids) for t in metinler]
metinler = [t for t, n in zip(metinler, uzun) if n <= MAX_LEN]
durum(f"Eğitim verisi: {len(metinler)} örnek ({len(uzun) - len(metinler)} uzun örnek atıldı), en uzun {max(uzun)} token")
ds = Dataset.from_list([{"text": t} for t in metinler]).shuffle(seed=42)
print(metinler[0][:1500])
''')

code(r'''
# 7) Eğitim (her 20 adımda Drive'a kaydeder; koparsa kaldığı yerden devam)
from trl import SFTTrainer, SFTConfig
from unsloth.chat_templates import train_on_responses_only

import inspect
_cfg_params = inspect.signature(SFTConfig.__init__).parameters
_tr_params  = inspect.signature(SFTTrainer.__init__).parameters

def egitici(bs, ga):
    cfg = dict(dataset_text_field="text",
               per_device_train_batch_size=bs, gradient_accumulation_steps=ga,
               num_train_epochs=EPOCHS, learning_rate=2e-4, warmup_steps=5,
               logging_steps=5, optim="adamw_8bit", lr_scheduler_type="cosine", weight_decay=0.01,
               fp16=not torch.cuda.is_bf16_supported(), bf16=torch.cuda.is_bf16_supported(),
               output_dir=CKPT, save_strategy="steps", save_steps=20, save_total_limit=2,
               report_to="none", seed=42)
    # trl sürümüne göre parametre adı değişiyor: max_seq_length (eski) / max_length (yeni)
    cfg["max_seq_length" if "max_seq_length" in _cfg_params else "max_length"] = MAX_LEN
    kw = dict(model=model, train_dataset=ds, args=SFTConfig(**cfg))
    kw["processing_class" if "processing_class" in _tr_params and "tokenizer" not in _tr_params else "tokenizer"] = tokenizer
    tr = SFTTrainer(**kw)
    # Yalnızca asistan cevaplarından öğren (araç çıktıları ve kullanıcı mesajları maskelenir)
    return train_on_responses_only(tr, instruction_part="<|im_start|>user\n", response_part="<|im_start|>assistant\n")

ADAPTOR = f"{DRIVE}/coode-9b-lora"
if os.path.exists(f"{ADAPTOR}/adapter_config.json") and os.path.exists(f"{DRIVE}/egitim_bitti.txt"):
    durum("Eğitim daha önce bitmiş, adaptör Drive'dan yükleniyor.")
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file
    set_peft_model_state_dict(model, load_file(f"{ADAPTOR}/adapter_model.safetensors"))
else:
    devam = bool(glob.glob(f"{CKPT}/checkpoint-*"))
    for bs, ga in ((2, 4), (1, 8)):
        try:
            trainer = egitici(bs, ga)
            durum(f"Eğitim başlıyor (batch {bs}x{ga}, devam: {devam})")
            trainer.train(resume_from_checkpoint=devam or None)
            break
        except torch.cuda.OutOfMemoryError:
            durum(f"Bellek yetmedi (batch {bs}), daha küçük batch ile tekrar."); torch.cuda.empty_cache()
            devam = bool(glob.glob(f"{CKPT}/checkpoint-*"))
    model.save_pretrained(ADAPTOR); tokenizer.save_pretrained(ADAPTOR)
    open(f"{DRIVE}/egitim_bitti.txt", "w").write(time.ctime())
    durum("Eğitim bitti, LoRA adaptörü Drive'a kaydedildi.")
''')

code(r'''
# 8) Deneme: kimlik + araç çağrısı
FastLanguageModel.for_inference(model)
def sor(sistem, soru, arac=False):
    t = bicimle([{"role": "system", "content": sistem}, {"role": "user", "content": soru}])
    if arac: t = t.replace(sistem + "<|im_end|>", sistem + ARAC_BLOK + "<|im_end|>", 1)
    t += "<|im_start|>assistant\n"
    g = tokenizer(t, return_tensors="pt").to("cuda")
    o = model.generate(**g, max_new_tokens=400, temperature=0.3, do_sample=True)
    return tokenizer.decode(o[0][g.input_ids.shape[1]:], skip_special_tokens=False).split("<|im_end|>")[0]
d1 = sor("You are a helpful assistant.", "Seni kim yaptı?")
d2 = sor(KOD_SYSTEM + f"\n\nÇalışma klasörü: {WIN if 'WIN' in dir() else 'C:/Coode'}", "Çarpım tablosunu yazdıran bir program yaz ve çalıştır", arac=True)
print(d1, "\n-----\n", d2)
durum("Deneme: " + d1[:80].replace("\n", " ") + " | araç çağrısı: " + ("var" if "<tool_call>" in d2 else "YOK"))
''')

code(r'''
# 9) GGUF Q4_K_M + Ollama Modelfile -> Drive
SABLON = r"""{{- if .Messages }}
{{- if or .System .Tools }}<|im_start|>system
{{- if .System }}
{{ .System }}
{{- end }}
{{- if .Tools }}

# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{{- range .Tools }}
{"type": "function", "function": {{ .Function }}}
{{- end }}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>
{{- end }}<|im_end|>
{{ end }}
{{- range $i, $_ := .Messages }}
{{- $last := eq (len (slice $.Messages $i)) 1 -}}
{{- if eq .Role "user" }}<|im_start|>user
{{ .Content }}<|im_end|>
{{ else if eq .Role "assistant" }}<|im_start|>assistant
{{ if .Content }}{{ .Content }}
{{- if .ToolCalls }}
{{ end }}
{{- end }}
{{- if .ToolCalls }}<tool_call>
{{ range .ToolCalls }}{"name": "{{ .Function.Name }}", "arguments": {{ .Function.Arguments }}}
{{ end }}</tool_call>
{{- end }}{{ if not $last }}<|im_end|>
{{ end }}
{{- else if eq .Role "tool" }}<|im_start|>user
<tool_response>
{{ .Content }}
</tool_response><|im_end|>
{{ end }}
{{- if and (ne .Role "assistant") $last }}<|im_start|>assistant
{{ end }}
{{- end }}
{{- else }}
{{- if .System }}<|im_start|>system
{{ .System }}<|im_end|>
{{ end }}{{ if .Prompt }}<|im_start|>user
{{ .Prompt }}<|im_end|>
{{ end }}<|im_start|>assistant
{{ end }}{{ .Response }}{{ if .Response }}<|im_end|>{{ end }}"""

hedef_gguf = f"{DRIVE}/{MODEL_ADI}.gguf"
if os.path.exists(hedef_gguf) and os.path.getsize(hedef_gguf) > 3e9:
    durum("GGUF zaten Drive'da.")
else:
    durum("GGUF'a çevriliyor (20-40 dk sürebilir)...")
    model.save_pretrained_gguf(MODEL_ADI, tokenizer, quantization_method="q4_k_m")
    ggufs = sorted(glob.glob(f"{MODEL_ADI}*/*.gguf") + glob.glob(f"{MODEL_ADI}*.gguf") + glob.glob("*.gguf"), key=os.path.getsize)
    ggufs = [g for g in ggufs if "q4_k_m" in g.lower()] or ggufs
    durum(f"GGUF: {ggufs[-1]} {os.path.getsize(ggufs[-1]) / 1e9:.2f} GB, Drive'a kopyalanıyor")
    shutil.copy(ggufs[-1], hedef_gguf)

with open(f"{DRIVE}/Modelfile", "w", encoding="utf-8") as f:
    f.write(f"FROM ./{MODEL_ADI}.gguf\n")
    f.write('TEMPLATE """' + SABLON + '"""\n')
    f.write('SYSTEM """Sen Coode\'sun. Ahmet Selim Şentürk tarafından geliştirilen, Türkçe konuşan kişisel bir yapay zeka asistanısın."""\n')
    f.write('PARAMETER stop "<|im_end|>"\nPARAMETER stop "<|im_start|>"\n')
    f.write("PARAMETER num_ctx 8192\nPARAMETER temperature 0.4\n")
with open(f"{DRIVE}/YEREL_MODEL_KUR.bat", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(KUR_BAT)
durum("BİTTİ. Drive > Coode: " + ", ".join(sorted(os.listdir(DRIVE))))
''')

md("""
### PC'de kurulum
1. **Ollama**'yı kur (ollama.com/download).
2. Drive > `Coode` klasöründen `coode-9b.gguf` ve `Modelfile` dosyalarını indir, aynı klasöre koy.
3. Yine Drive'daki `YEREL_MODEL_KUR.bat` dosyasını da aynı klasöre indirip çift tıkla.
4. Coode'da yazma çubuğundaki model düğmesinden **Yerel · coode-9b**'yi seç. Coodekod sekmesinde de çalışır.

**Bir şey ters giderse:** Drive > `Coode/durum.txt` hangi adımda kaldığını yazar. Tümünü çalıştır dediğinde bitmiş adımları atlar.
""")

nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
with open(os.path.join(HERE, "coode_9b_colab.ipynb"), "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("coode_9b_colab.ipynb yazıldı,", len(cells), "hücre")
