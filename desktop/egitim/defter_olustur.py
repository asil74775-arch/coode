# defter_olustur.py — gokturk_bilge_9b_colab.ipynb dosyasını üretir
# Göktürk: TÜBİTAK BİLGEM'in açık Bilge-9B-base modeli üzerine, Göktürk kimliği + Türkçe sohbet + Göktürk Kod araçları.
# Kullanım: python defter_olustur.py
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KOD_TOOLS = open(os.path.join(HERE, "..", "kod_tools.py"), encoding="utf-8").read()
VERI_URET = open(os.path.join(HERE, "veri_uret.py"), encoding="utf-8").read()
KUR_BAT = open(os.path.join(HERE, "YEREL_MODEL_KUR.bat"), encoding="utf-8").read().replace("\r\n", "\n")

# ── Sohbet şablonu (GGUF'a gömülür, llama.cpp --jinja ile araç çağrısı ayrıştırılır) ──
DEFAULT_SYS = "Sen Göktürk'sün. Ahmet Selim Şentürk tarafından, TÜBİTAK BİLGEM'in açık Bilge 9B temel modeli üzerine geliştirilen, Türkçe konuşan kişisel bir yapay zeka asistanısın."
TOOLS_HEAD = ("\\n\\n# Tools\\n\\nYou may call one or more functions to assist with the user query.\\n\\n"
              "You are provided with function signatures within <tools></tools> XML tags:\\n<tools>")
TOOLS_TAIL = ("\\n</tools>\\n\\nFor each function call, return a json object with function name and arguments "
              "within <tool_call></tool_call> XML tags:\\n<tool_call>\\n{\\\"name\\\": <function-name>, "
              "\\\"arguments\\\": <args-json-object>}\\n</tool_call>")
CHAT_TEMPLATE = (
"{%- if messages and messages[0].role == 'system' -%}"
"{{- '<|im_start|>system\\n' + messages[0].content -}}"
"{%- else -%}"
"{{- '<|im_start|>system\\n" + DEFAULT_SYS.replace("'", "\\'") + "' -}}"
"{%- endif -%}"
"{%- if tools -%}"
"{{- '" + TOOLS_HEAD + "' -}}"
"{%- for tool in tools -%}{{- '\\n' + (tool | tojson) -}}{%- endfor -%}"
"{{- '" + TOOLS_TAIL.replace('\\"', '"') + "' -}}"
"{%- endif -%}"
"{{- '<|im_end|>\\n' -}}"
"{%- for message in messages -%}"
"{%- if message.role == 'user' -%}"
"{{- '<|im_start|>user\\n' + message.content + '<|im_end|>\\n' -}}"
"{%- elif message.role == 'assistant' -%}"
"{{- '<|im_start|>assistant\\n' -}}"
"{%- if message.content -%}{{- message.content -}}{%- if message.tool_calls -%}{{- '\\n' -}}{%- endif -%}{%- endif -%}"
"{%- if message.tool_calls -%}"
"{%- for tc in message.tool_calls -%}"
"{%- if tc.function is defined -%}{%- set f = tc.function -%}{%- else -%}{%- set f = tc -%}{%- endif -%}"
"{%- if not loop.first -%}{{- '\\n' -}}{%- endif -%}"
"{{- '<tool_call>\\n{\"name\": \"' + f.name + '\", \"arguments\": ' -}}"
"{%- if f.arguments is string -%}{{- f.arguments -}}{%- else -%}{{- f.arguments | tojson -}}{%- endif -%}"
"{{- '}\\n</tool_call>' -}}"
"{%- endfor -%}"
"{%- endif -%}"
"{{- '<|im_end|>\\n' -}}"
"{%- elif message.role == 'tool' -%}"
"{{- '<|im_start|>user\\n<tool_response>\\n' + message.content + '\\n</tool_response><|im_end|>\\n' -}}"
"{%- endif -%}"
"{%- endfor -%}"
"{%- if add_generation_prompt -%}{{- '<|im_start|>assistant\\n' -}}{%- endif -%}"
)


cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s, form=False):
    meta = {"cellView": "form"} if form else {}
    cells.append({"cell_type": "code", "metadata": meta, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md("""
# Göktürk 9B · Bilge 9B tabanlı yerel model

TÜBİTAK BİLGEM'in açık **Bilge-9B-base** modelini Göktürk olarak eğitir: Göktürk kimliği, Türkçe sohbet ve
**Göktürk Kod** araçları (dosya okuma, yazma, düzenleme, komut çalıştırma). Sonunda **GGUF Q4_K_M** (yaklaşık 5,5 GB) çıkar
ve Hugging Face hesabındaki `Gokturk-Bilge-9B-GGUF` deposuna yüklenir. Göktürk uygulaması modeli oradan kendisi indirir;
**Ollama gerekmez**.

**Nasıl çalıştırılır (bir kez)**
1. Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU**.
2. huggingface.co/BILGEM-AI/Bilge-9B-base sayfasında lisans onayı isteniyorsa kabul et.
3. huggingface.co/settings/tokens adresinden **Write** yetkili bir anahtar oluştur, aşağıdaki **Ayarlar**'da `HF_TOKEN`'a yapıştır.
4. Çalışma zamanı → **Tümünü çalıştır**. Drive izni isteyince onay ver, sekmeyi açık bırak.

Her şey Drive'daki `Gokturk` klasörüne kaydedilir; bağlantı koparsa yine **Tümünü çalıştır** de, kaldığı yerden devam eder.
Durum: Drive > `Gokturk/durum.txt`.

Bilge ile geliştirilmiştir. Lisans: https://bilge.gov.tr/license · Göktürk, TÜBİTAK tarafından geliştirilmemiş ya da onaylanmamıştır.
""")

code(r"""
#@title Ayarlar { display-mode: "form" }
HF_TOKEN = ""  #@param {type:"string"}
#@markdown HF_TOKEN gerekli (Write yetkili): Bilge'yi indirmek ve eğitilen modeli yüklemek için.
GROQ_KEY = ""  #@param {type:"string"}
#@markdown GROQ_KEY isteğe bağlı: varsa Groq'taki büyük model Göktürk Kod için ek örnek üretir.
KULLANICI = "Ahmet Selim"  #@param {type:"string"}
BASE_MODEL = "BILGEM-AI/Bilge-9B-base"  #@param {type:"string"}
GENEL_ORNEK = 2500  #@param {type:"integer"}
#@markdown GENEL_ORNEK: temel model sohbet etmeyi öğrensin diye eklenen genel Türkçe talimat örneği sayısı.
DISTILL_DAKIKA = 45  #@param {type:"integer"}
EPOCHS = 2  #@param {type:"integer"}
HF_ACIK = True  #@param {type:"boolean"}
#@markdown HF_ACIK: model deposu herkese açık olsun (uygulama anahtarsız indirebilsin diye gerekli).
YENIDEN_EGIT = False  #@param {type:"boolean"}
#@markdown YENIDEN_EGIT: işaretlersen Drive'daki eski eğitim silinir ve baştan eğitilir. Groq örnekleri korunur.
MODEL_ADI = "gokturk-9b"
REPO_ADI = "Gokturk-Bilge-9B-GGUF"
GGUF_ADI = "gokturk-bilge-9b-q4_k_m.gguf"
GROQ_MODEL = "qwen/qwen3.8-27b"
MAX_LEN = 3072
LORA_R = 16
print("Ayarlar tamam.")
""", form=True)

code(r"""
# 1) Drive ve klasörler (her şey burada saklanır, bağlantı koparsa devam eder)
import os, json, time, glob, shutil, sys, traceback
from google.colab import drive
drive.mount("/content/drive")
DRIVE = "/content/drive/MyDrive/Gokturk"
CKPT  = f"{DRIVE}/egitim_ckpt"
ADAPTOR = f"{DRIVE}/gokturk-9b-lora"
os.makedirs(CKPT, exist_ok=True)
DURUM_DOSYA = f"{DRIVE}/durum.txt"
def durum(s):
    satir = time.strftime("%H:%M:%S ") + s
    print(satir)
    with open(DURUM_DOSYA, "a", encoding="utf-8") as f:
        f.write(satir + "\n")
if YENIDEN_EGIT:
    for yol in (f"{DRIVE}/egitim_bitti.txt", f"{DRIVE}/{GGUF_ADI}", f"{DRIVE}/yuklendi.txt"):
        if os.path.exists(yol): os.remove(yol)
    for yol in (CKPT, ADAPTOR):
        shutil.rmtree(yol, ignore_errors=True)
    os.makedirs(CKPT, exist_ok=True)
if not HF_TOKEN.strip():
    raise SystemExit("HF_TOKEN boş. huggingface.co/settings/tokens adresinden Write yetkili anahtar oluşturup Ayarlar'a yapıştır.")
durum("Başladı. GPU: " + os.popen("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader").read().strip())
""")

code(r"""
# 2) Paketler
!pip install -q unsloth
import importlib.metadata as _md
durum("Paketler kuruldu: unsloth " + _md.version("unsloth") + ", transformers " + _md.version("transformers"))
""")

code("# 3) Göktürk Kod araçları ve veri üretici (uygulamadakiyle birebir aynı)\n"
     "os.makedirs('/content/kod/egitim', exist_ok=True)\n"
     f"open('/content/kod/kod_tools.py', 'w', encoding='utf-8').write({KOD_TOOLS!r})\n"
     f"open('/content/kod/egitim/veri_uret.py', 'w', encoding='utf-8').write({VERI_URET!r})\n"
     "!cd /content/kod/egitim && python veri_uret.py /content/hazir.jsonl\n"
     f"KUR_BAT = {KUR_BAT!r}\n"
     f"CHAT_TEMPLATE = {CHAT_TEMPLATE!r}\n"
     f"DEFAULT_SYS = {DEFAULT_SYS!r}\n"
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
WIN = "C:\\Users\\Kullanici\\Göktürk Projeler"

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


code(r"""
# 5) Bilge 9B'yi 4-bit yükle
from huggingface_hub import login, HfApi
login(HF_TOKEN.strip())
HF_USER = HfApi().whoami()["name"]
REPO = f"{HF_USER}/{REPO_ADI}"
durum(f"Hugging Face: {HF_USER} · temel model {BASE_MODEL} · hedef depo {REPO}")

from unsloth import FastLanguageModel
import torch
try:
    model, tokenizer = FastLanguageModel.from_pretrained(model_name=BASE_MODEL, max_seq_length=MAX_LEN,
                                                         load_in_4bit=True, dtype=None, token=HF_TOKEN.strip())
except Exception as e:
    durum("Model yüklenemedi: " + str(e)[:300])
    raise SystemExit("Bilge indirilemedi. huggingface.co/" + BASE_MODEL + " sayfasında lisansı kabul ettiğinden ve HF_TOKEN'ın doğru olduğundan emin ol.")
model = FastLanguageModel.get_peft_model(
    model, r=LORA_R, lora_alpha=LORA_R * 2, lora_dropout=0, bias="none",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    use_gradient_checkpointing="unsloth", random_state=42)
tokenizer = getattr(tokenizer, "tokenizer", tokenizer)

def tek_token(t):
    try:
        return len(tokenizer(t, add_special_tokens=False).input_ids) == 1
    except Exception:
        return False
# Bilge'nin sözlüğünde <|im_start|>/<|im_end|> tek token ise onları kullan; değilse düz metin + EOS ile bitir
OZEL = tek_token("<|im_start|>") and tek_token("<|im_end|>")
if OZEL:
    tokenizer.eos_token = "<|im_end|>"
EOS_ID = tokenizer.convert_tokens_to_ids("<|im_end|>") if OZEL else tokenizer.eos_token_id
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
# Cevap sonu işareti: ChatML özel token değilse Bilge'nin kendi bitiş token'ı kullanılır.
# Böylece model cevabı bitirince doğrudan EOS üretir ve durur (llama.cpp EOS'ta kesin durur).
BITIS = "<|im_end|>" if OZEL else tokenizer.eos_token
ESABLON = CHAT_TEMPLATE.replace("<|im_end|>", BITIS)
tokenizer.chat_template = ESABLON
open(f"{DRIVE}/bitis.txt", "w", encoding="utf-8").write(BITIS)
durum(f"Model yüklendi, GPU bellek {torch.cuda.memory_allocated() / 1e9:.1f} GB · ChatML özel token: {OZEL} · EOS {tokenizer.eos_token!r} · cevap sonu {BITIS!r}")
""")

code(r"""
# 6) Veri: Göktürk kimliği + Göktürk Kod örnekleri + genel Türkçe talimatlar; yalnızca asistan cevaplarından öğrenir
from datasets import Dataset, load_dataset
import random

ornekler = [json.loads(l) for l in open("/content/hazir.jsonl", encoding="utf-8")]
if os.path.exists(f"{DRIVE}/groq_ornekler.jsonl"):
    ornekler += [json.loads(l) for l in open(f"{DRIVE}/groq_ornekler.jsonl", encoding="utf-8") if l.strip()]
if os.path.exists(f"{DRIVE}/gokturk_dataset.jsonl"):   # kendi eklediğin sohbetler (instruction/response)
    for l in open(f"{DRIVE}/gokturk_dataset.jsonl", encoding="utf-8"):
        o = json.loads(l)
        ornekler.append({"messages": [{"role": "user", "content": o["instruction"]}, {"role": "assistant", "content": o["response"]}]})
ozel_sayi = len(ornekler)

# Genel Türkçe talimat verisi (temel model sohbet etmeyi buradan öğrenir). İlk bulunan kullanılır.
ADAYLAR = ["merve/turkish_instructions", "TFLai/Turkish-Alpaca", "malhajar/alpaca-gpt4-tr",
           "atasoglu/databricks-dolly-15k-tr", "BrewInteractive/alpaca-tr", "umarigan/openhermes_tr"]
def sutun(row, adlar):
    for a in adlar:
        for k in row:
            if k.lower() == a and isinstance(row[k], str):
                return row[k].strip()
    return ""
genel = []
for ad in ADAYLAR:
    if len(genel) >= GENEL_ORNEK or GENEL_ORNEK <= 0:
        break
    try:
        d = load_dataset(ad, split="train", token=HF_TOKEN.strip())
    except Exception as e:
        print("atlandı:", ad, str(e)[:120]); continue
    idx = list(range(len(d))); random.Random(7).shuffle(idx)
    for i in idx:
        r = d[i]
        q = sutun(r, ["instruction", "talimat", "soru", "question", "prompt"])
        x = sutun(r, ["input", "giriş", "girdi", "context", "bağlam"])
        a = sutun(r, ["output", "çıktı", "response", "cevap", "answer", "yanıt"])
        if not q or not a or len(a) < 20 or len(q) + len(x) + len(a) > 6000:
            continue
        if any(w in (q + a) for w in ("OpenAI", "ChatGPT", "GPT-3", "GPT-4", "dil modeliyim", "language model")):
            continue
        genel.append({"messages": [{"role": "user", "content": q + ("\n\n" + x if x else "")}, {"role": "assistant", "content": a}]})
        if len(genel) >= GENEL_ORNEK:
            break
    durum(f"Genel veri: {ad} -> toplam {len(genel)}")
# Genel veri gelmediyse ve Groq anahtarı varsa: Groq'taki büyük model genel Türkçe soru-cevap üretir
GENEL_EK = f"{DRIVE}/groq_genel.jsonl"
if os.path.exists(GENEL_EK):
    genel += [json.loads(l) for l in open(GENEL_EK, encoding="utf-8") if l.strip()]
if len(genel) < GENEL_ORNEK // 2 and GROQ_KEY.strip():
    import requests
    ogretmen = globals().get("TEACHER") or groq_model_bul()
    def groq_metin(msgs, mt=1400):
        for _ in range(6):
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=120,
                headers={"Authorization": f"Bearer {GROQ_KEY}"},
                json={"model": ogretmen, "messages": msgs, "temperature": 0.6, "max_tokens": mt, "reasoning_format": "hidden"})
            if r.status_code == 429:
                bekle = float(r.headers.get("retry-after", 20))
                if bekle > 600 or "per day" in r.text:
                    raise RuntimeError("GUNLUK_LIMIT")
                time.sleep(min(bekle, 60) + 1); continue
            if r.status_code >= 500:
                time.sleep(10); continue
            r.raise_for_status()
            return (r.json()["choices"][0]["message"].get("content") or "").strip()
        return ""
    GENEL_KONU = ["Türk tarihi", "Osmanlı tarihi", "Cumhuriyet tarihi", "dünya tarihi", "Türkiye coğrafyası", "dünya coğrafyası",
        "fizik", "kimya", "biyoloji", "matematik", "Türk edebiyatı", "dünya edebiyatı", "sağlık ve beslenme", "günlük hayat",
        "teknoloji", "bilgisayar ve internet", "ekonomi ve para", "spor", "sanat ve müzik", "felsefe", "Türkçe dil bilgisi",
        "yemek ve mutfak", "astronomi", "çevre ve iklim", "psikoloji", "ders çalışma ve sınavlar", "iş ve kariyer", "hukuk temel bilgileri"]
    CEVAP_SYS = ("Türkçe cevap ver. Doğru, net ve konuya uygun uzunlukta yaz; gerekirse başlık ve madde kullan. "
                 "Emin olmadığın bilgiyi yazma. Emoji kullanma. Kendinden, yapay zekadan ya da modelden bahsetme.")
    bitis_t = time.time() + 40 * 60
    durum(f"Genel veri az ({len(genel)}); Groq ile genel soru-cevap üretiliyor (en fazla 40 dk)")
    try:
        while ogretmen and len(genel) < GENEL_ORNEK and time.time() < bitis_t:
            for konu in random.sample(GENEL_KONU, len(GENEL_KONU)):
                if len(genel) >= GENEL_ORNEK or time.time() > bitis_t: break
                liste = groq_metin([{"role": "user", "content": f"'{konu}' konusunda birbirinden farklı 8 Türkçe soru ya da istek yaz "
                    "(bazıları kısa soru, bazıları 'anlat', 'özetle', 'karşılaştır' gibi istek olsun). Yalnızca soruları, her satıra bir tane yaz."}], 600)
                for q in [re.sub(r"^\s*[-*\d.)]+\s*", "", l).strip() for l in liste.splitlines()]:
                    if len(q) < 8: continue
                    a = groq_metin([{"role": "system", "content": CEVAP_SYS}, {"role": "user", "content": q}])
                    if len(a) < 20: continue
                    o = {"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]}
                    genel.append(o)
                    with open(GENEL_EK, "a", encoding="utf-8") as f:
                        f.write(json.dumps(o, ensure_ascii=False) + "\n")
                durum(f"Groq genel veri: {len(genel)}")
    except RuntimeError as e:
        durum("Groq günlük limiti doldu, eldekilerle devam.")
if len(genel) < 300:
    raise SystemExit(f"Genel Türkçe veri yüklenemedi (yalnızca {len(genel)} örnek). Bu durumda model her soruya kimlik cevabı verir. "
                     "Ayarlar'a GROQ_KEY ekleyip bu hücreyi tekrar çalıştır ya da Hugging Face'te çalışan bir Türkçe talimat veri setinin adını ADAYLAR listesine ekle.")
ornekler += genel

# Kimlik örnekleri toplamın %5'ini geçmesin; yoksa model her soruya 'beni şu yaptı' der
def kimlik_mi(o):
    if any(m.get("tool_calls") for m in o["messages"]): return False
    a = " ".join(m.get("content") or "" for m in o["messages"] if m["role"] == "assistant")
    return "Şentürk" in a or "Ben Göktürk" in a
kimlik = [o for o in ornekler if kimlik_mi(o)]
sinir = max(40, len(ornekler) // 20)
if len(kimlik) > sinir:
    random.Random(3).shuffle(kimlik)
    ornekler = [o for o in ornekler if not kimlik_mi(o)] + kimlik[:sinir]
    durum(f"Kimlik örnekleri {len(kimlik)} -> {sinir} (toplamın %5'i)")

# Kullanıcı adını kişiselleştir
for o in ornekler:
    for m in o["messages"]:
        if m["role"] == "assistant" and (m.get("content") or "").startswith("Merhaba!"):
            m["content"] = m["content"].replace("Merhaba!", f"Merhaba {KULLANICI.split()[0]}!", 1)

def duzelt(msgs):
    out = []
    for m in msgs:
        m = dict(m); m["content"] = m.get("content") or ""
        if m.get("tool_calls"):
            m["tool_calls"] = [{"id": c.get("id", "c"), "type": "function",
                                "function": {"name": c["function"]["name"], "arguments": parse_args(c["function"]["arguments"])}}
                               for c in m["tool_calls"]]
        out.append(m)
    return out

def aracli(msgs):
    return any(m.get("tool_calls") for m in msgs) or (msgs[0]["role"] == "system" and msgs[0]["content"].startswith(KOD_SYSTEM[:40]))

def yaz(msgs, tools, gen=False):
    return tokenizer.apply_chat_template(msgs, tools=tools, tokenize=False, add_generation_prompt=gen)

def kodla(t):
    return tokenizer(t, add_special_tokens=False).input_ids

BOS = [tokenizer.bos_token_id] if tokenizer.bos_token_id is not None and getattr(tokenizer, "add_bos_token", False) else []

def ornekle(msgs):
    msgs = duzelt(msgs)
    tools = KOD_TOOLS if aracli(msgs) else None
    ids, lab, onceki = list(BOS), [-100] * len(BOS), ""
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        on = yaz(msgs[:i], tools, gen=True)
        tam = yaz(msgs[:i + 1], tools)
        if not on.startswith(onceki) or not tam.startswith(on):
            return None
        a = kodla(on[len(onceki):]); ids += a; lab += [-100] * len(a)
        c = kodla(tam[len(on):])
        if EOS_ID not in c:          # bitiş token'ı metinden tanınmadıysa elle ekle
            c = c + [EOS_ID]
        ids += c; lab += c
        onceki = tam
    if not any(x != -100 for x in lab) or len(ids) > MAX_LEN:
        return None
    return {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": lab}

satirlar, atilan = [], 0
for o in ornekler:
    r = ornekle(o["messages"])
    if r: satirlar.append(r)
    else: atilan += 1
random.Random(42).shuffle(satirlar)
ds = Dataset.from_list(satirlar)
durum(f"Eğitim verisi: {len(satirlar)} örnek (Göktürk'e özel {ozel_sayi}, genel {len(genel)}, atılan {atilan})")
print(yaz(duzelt(ornekler[0]["messages"]), None)[:1200])
""")

code(r"""
# 7) Eğitim (her 25 adımda Drive'a kaydeder; koparsa kaldığı yerden devam)
from transformers import Trainer, TrainingArguments, DataCollatorForSeq2Seq

def egitici(bs, ga):
    import inspect
    kw = dict(
        output_dir=CKPT, per_device_train_batch_size=bs, gradient_accumulation_steps=ga,
        num_train_epochs=EPOCHS, learning_rate=2e-4, warmup_steps=10, logging_steps=5,
        optim="adamw_8bit", lr_scheduler_type="cosine", weight_decay=0.01,
        fp16=not torch.cuda.is_bf16_supported(), bf16=torch.cuda.is_bf16_supported(),
        save_strategy="steps", save_steps=25, save_total_limit=2, report_to="none", seed=42,
        group_by_length=True, remove_unused_columns=False)
    # transformers sürümleri arasında kaldırılan ayarları atla (ör. group_by_length)
    izinli = set(inspect.signature(TrainingArguments.__init__).parameters)
    atilan = [k for k in kw if k not in izinli]
    if atilan:
        print("Bu transformers sürümünde olmayan ayarlar atlandı:", ", ".join(atilan))
    args = TrainingArguments(**{k: v for k, v in kw.items() if k in izinli})
    col = DataCollatorForSeq2Seq(tokenizer, padding=True, label_pad_token_id=-100, pad_to_multiple_of=8)
    return Trainer(model=model, args=args, train_dataset=ds, data_collator=col)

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
""")

code(r"""
# 8) Deneme: kimlik + araç çağrısı
FastLanguageModel.for_inference(model)
def sor(msgs, tools=None):
    t = yaz(msgs, tools, gen=True)
    g = tokenizer(t, return_tensors="pt", add_special_tokens=False).to("cuda")
    o = model.generate(**g, max_new_tokens=300, temperature=0.3, do_sample=True, eos_token_id=EOS_ID)
    return tokenizer.decode(o[0][g.input_ids.shape[1]:], skip_special_tokens=False).split(BITIS)[0].split("<|im_end|>")[0]
d1 = sor([{"role": "user", "content": "Seni kim yaptı?"}])
d2 = sor([{"role": "user", "content": "Merhaba, kendini tanıtır mısın?"}])
d3 = sor([{"role": "system", "content": KOD_SYSTEM + "\n\nÇalışma klasörü: C:/Gokturk"},
          {"role": "user", "content": "Çarpım tablosunu yazdıran bir program yaz ve çalıştır"}], KOD_TOOLS)
print(d1, "\n-----\n", d2, "\n-----\n", d3)
durum("Deneme: " + d1[:80].replace("\n", " ") + " | araç çağrısı: " + ("var" if "<tool_call>" in d3 else "YOK"))
""")

code(r"""
# 9) GGUF Q4_K_M -> Drive ve Hugging Face (uygulama buradan indirir)
# Bağlantı koptuysa: Ayarlar, 1) ve 3) hücrelerini çalıştırıp doğrudan bu hücreye geçebilirsin.
from huggingface_hub import login, HfApi
if "REPO" not in globals():
    login(HF_TOKEN.strip())
    REPO = f"{HfApi().whoami()['name']}/{REPO_ADI}"
hedef_gguf = f"{DRIVE}/{GGUF_ADI}"
if os.path.exists(hedef_gguf) and os.path.getsize(hedef_gguf) > 3e9:
    durum("GGUF zaten Drive'da.")
else:
    durum("GGUF'a çevriliyor (20-40 dk sürebilir)...")
    import json, re, subprocess, sys, tarfile, urllib.request
    # 1) Birleştirilmiş 16-bit model (önceki denemeden kaldıysa tekrar birleştirmez)
    if not os.path.exists(f"{MODEL_ADI}/config.json") or not glob.glob(f"{MODEL_ADI}/*.safetensors"):
        model.save_pretrained_merged(MODEL_ADI, tokenizer, save_method="merged_16bit")
    tokenizer.save_pretrained(MODEL_ADI)

    # 2) llama.cpp dönüştürücüsü
    LC = "/root/.unsloth/llama.cpp"
    if not os.path.isdir(LC) or not (glob.glob(f"{LC}/*convert_hf_to_gguf.py")):
        LC = "/content/llama.cpp"
        if not os.path.isdir(LC):
            subprocess.run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp", LC], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf", "sentencepiece", "protobuf"], check=False)
    donustur = (glob.glob(f"{LC}/unsloth_convert_hf_to_gguf.py") or glob.glob(f"{LC}/convert_hf_to_gguf.py"))[0]

    # 3) Bilge'nin ön-belirteçleyicisini llama.cpp tanımıyor: tokenizer.json'daki kurala göre eşleştir
    with open(f"{MODEL_ADI}/tokenizer.json", encoding="utf-8") as f:
        pre = json.dumps(json.load(f).get("pre_tokenizer"), ensure_ascii=False)
    if r"\\p{N}{1,3}" in pre:
        PRE = "llama-bpe"
    elif r"\\p{N}" in pre and "(?i:'s" in pre:
        PRE = "qwen2"
    elif '"Split"' not in pre and "ByteLevel" in pre:
        PRE = "gpt-2"
    else:
        PRE = "qwen2"
    print("Ön-belirteçleyici:", PRE, "\n", pre[:400])
    hata = 'raise NotImplementedError("BPE pre-tokenizer was not recognized - update get_vocab_base_pre()")'
    for py in glob.glob(f"{LC}/**/*.py", recursive=True):
        s = open(py, encoding="utf-8").read()
        if hata in s:
            s = re.sub(r"^(\s*)" + re.escape(hata), r'\1res = __import__("os").environ.get("GGUF_PRE", "qwen2")', s, flags=re.M)
            open(py, "w", encoding="utf-8").write(s)
            print("Yamalandı:", py)

    # 4) f16 GGUF
    F16 = f"/content/{MODEL_ADI}-f16.gguf"
    if not os.path.exists(F16):
        subprocess.run([sys.executable, donustur, MODEL_ADI, "--outfile", F16, "--outtype", "f16"],
                       check=True, env={**os.environ, "GGUF_PRE": PRE})

    # 5) Q4_K_M (llama-quantize yoksa hazır llama.cpp paketini indirir)
    q = [p for p in glob.glob(f"{LC}/**/llama-quantize", recursive=True) + glob.glob("/content/lcbin/**/llama-quantize", recursive=True) if os.access(p, os.X_OK)]
    if not q:
        rel = json.load(urllib.request.urlopen("https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"))
        url = [a["browser_download_url"] for a in rel["assets"] if a["name"].endswith("bin-ubuntu-x64.tar.gz")][0]
        urllib.request.urlretrieve(url, "/content/lcbin.tar.gz")
        os.makedirs("/content/lcbin", exist_ok=True)
        tarfile.open("/content/lcbin.tar.gz").extractall("/content/lcbin")
        q = glob.glob("/content/lcbin/**/llama-quantize", recursive=True)
        os.chmod(q[0], 0o755)
    Q4 = f"/content/{MODEL_ADI}.Q4_K_M.gguf"
    env = {**os.environ, "LD_LIBRARY_PATH": os.path.dirname(q[0]) + ":" + os.environ.get("LD_LIBRARY_PATH", "")}
    subprocess.run([q[0], F16, Q4, "Q4_K_M"], check=True, env=env)
    durum(f"GGUF: {Q4} {os.path.getsize(Q4) / 1e9:.2f} GB, Drive'a kopyalanıyor")
    shutil.copy(Q4, hedef_gguf)
    os.remove(F16)

_b = f"{DRIVE}/bitis.txt"
BITIS = globals().get("BITIS") or (open(_b, encoding="utf-8").read().strip() if os.path.exists(_b) else "<|im_end|>")
with open(f"{DRIVE}/chat_template.jinja", "w", encoding="utf-8") as f:
    f.write(CHAT_TEMPLATE.replace("<|im_end|>", BITIS))
# Ollama ile kullanmak isteyenler için (isteğe bağlı)
SABLON = '''{{- if .System }}<|im_start|>system
{{ .System }}<|im_end|>
{{ end }}{{- range .Messages }}<|im_start|>{{ if eq .Role "tool" }}user
<tool_response>
{{ .Content }}
</tool_response>{{ else }}{{ .Role }}
{{ .Content }}{{ end }}<|im_end|>
{{ end }}<|im_start|>assistant
'''.replace("<|im_end|>", BITIS)
with open(f"{DRIVE}/Modelfile", "w", encoding="utf-8") as f:
    f.write(f"FROM ./{MODEL_ADI}.gguf\n")
    Q3 = chr(34) * 3
    f.write('TEMPLATE ' + Q3 + SABLON + Q3 + '\n')
    f.write('SYSTEM ' + Q3 + DEFAULT_SYS + Q3 + '\n')
    f.write('PARAMETER stop "<|im_end|>"\nPARAMETER stop "<|im_start|>"\n')
    if BITIS != "<|im_end|>":
        f.write(f'PARAMETER stop "{BITIS}"\n')
    f.write("PARAMETER num_ctx 8192\nPARAMETER temperature 0.4\n")
with open(f"{DRIVE}/YEREL_MODEL_KUR.bat", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(KUR_BAT)

# Hugging Face'e yükle: GGUF + sohbet şablonu + lisans ve NOTICE (Bilge lisansı gereği) + açıklama
from huggingface_hub import hf_hub_download
api = HfApi()
api.create_repo(REPO, repo_type="model", private=not HF_ACIK, exist_ok=True)
paket = "/content/hf_paket"; os.makedirs(paket, exist_ok=True)
for ad in ("LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE", "NOTICE.md", "NOTICE.txt"):
    try:
        shutil.copy(hf_hub_download(BASE_MODEL, ad, token=HF_TOKEN.strip()), f"{paket}/{ad}")
    except Exception:
        pass
if not any(os.path.exists(f"{paket}/{a}") for a in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
    open(f"{paket}/LICENSE", "w", encoding="utf-8").write("Bilge Community License v1.0\nTam metin: https://bilge.gov.tr/license\n")
README = f'''---
license: other
license_name: bilge-community-license-v1.0
license_link: https://bilge.gov.tr/license
base_model: {BASE_MODEL}
language:
- tr
tags:
- gguf
- gokturk
- bilge
---
# Göktürk-Bilge-9B (GGUF, Q4_K_M)

Göktürk uygulamasının yerel modeli. Ahmet Selim Şentürk tarafından **{BASE_MODEL}** temel modeli üzerine
Göktürk kimliği, Türkçe sohbet ve Göktürk Kod araçlarıyla ince ayar yapılarak eğitilmiştir.

**Bilge ile geliştirilmiştir.** Lisans: Bilge Community License v1.0 (https://bilge.gov.tr/license).
Bu model TÜBİTAK tarafından geliştirilmemiş, onaylanmamış ya da desteklenmemektedir.

- Dosya: `{GGUF_ADI}` (llama.cpp / Göktürk uygulaması)
- Sohbet şablonu: `chat_template.jinja` (ChatML, araç çağrısı `<tool_call>`)
'''
open(f"{paket}/README.md", "w", encoding="utf-8").write(README)
shutil.copy(f"{DRIVE}/chat_template.jinja", f"{paket}/chat_template.jinja")
api.upload_folder(folder_path=paket, repo_id=REPO, repo_type="model", commit_message="Göktürk: açıklama, lisans, şablon")
if not os.path.exists(f"{DRIVE}/yuklendi.txt"):
    durum("GGUF Hugging Face'e yükleniyor (5,5 GB, 5-15 dk)...")
    api.upload_file(path_or_fileobj=hedef_gguf, path_in_repo=GGUF_ADI, repo_id=REPO, repo_type="model",
                    commit_message="Göktürk 9B GGUF Q4_K_M")
    open(f"{DRIVE}/yuklendi.txt", "w").write(time.ctime())
durum(f"BİTTİ. Model: https://huggingface.co/{REPO} · Göktürk'te Ayarlar > Yerel model > 'Göktürk modelini indir ve kur'.")
""")

md("""
### Sonrası
- Göktürk açılınca modeli kendisi bulur ve **İndir ve kur** diye sorar (ya da Ayarlar > Yerel model > *Göktürk modelini indir ve kur*).
  Ollama gerekmez; indirme bir kez yapılır (yaklaşık 5,5 GB).
- Depo adı farklıysa Ayarlar'daki depo kutusuna `kullaniciadi/Gokturk-Bilge-9B-GGUF` yaz.
- Ollama ile kullanmak istersen: Drive > `Gokturk` klasöründeki `.gguf`, `Modelfile` ve `YEREL_MODEL_KUR.bat` aynı klasöre indirip bat dosyasını çalıştır.

**Bir şey ters giderse:** Drive > `Gokturk/durum.txt` hangi adımda kaldığını yazar. Tümünü çalıştır dediğinde bitmiş adımları atlar.
""")

nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
      "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 0}
with open(os.path.join(HERE, "gokturk_bilge_9b_colab.ipynb"), "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("gokturk_bilge_9b_colab.ipynb yazıldı,", len(cells), "hücre")
