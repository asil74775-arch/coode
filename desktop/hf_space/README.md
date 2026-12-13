---
title: Göktürk API
emoji: 🤖
colorFrom: green
colorTo: green
sdk: docker
pinned: false
---

# Göktürk API v3.7.2

Göktürk yapay zeka asistanının HF Spaces üzerindeki API sunucusu.  
GPU'suz sistemlerde Göktürk masaüstü uygulamasını bu API üzerinden kullanabilirsiniz.

## Kullanım

Göktürk masaüstü uygulamasında:  
**Ayarlar → Hugging Face API → API URL** alanına bu Space'in URL'sini girin:

```
https://KULLANICI_ADI-coode-api.hf.space
```

## Endpoint'ler

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/health` | GET | Sunucu durumu |
| `/chat`   | POST | Streaming sohbet (SSE) |

## Environment Variables (HF Secrets)

| Değişken | Açıklama |
|----------|----------|
| `MODEL_ID` | HF model repo adı (örn: `kullanici/coode-ft`) |
| `HF_TOKEN` | Private model için HF token |
| `API_KEY`  | İsteğe bağlı API koruması |
